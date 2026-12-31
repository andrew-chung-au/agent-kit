# Shared helpers for the agent kit scripts. Sourced, not run.
# Every script runs from the project folder (the one containing agent-kit.conf).

load_conf() {
  if [ ! -f agent-kit.conf ]; then
    echo "agent-kit: no agent-kit.conf in $(pwd). Run the kit setup first (_docs/agent-kit/setup.md)." >&2
    exit 2
  fi
  KIT_DIR="_docs/agent-kit"
  TEST_CMD="make test"
  LINT_CMD=""
  TYPECHECK_CMD=""
  TEST_FILES=()
  FORBIDDEN=()
  ALLOWED=()
  PROTECTED=()
  # shellcheck disable=SC1091
  . ./agent-kit.conf
}

# load_guard_conf: load_conf for the two guard checks only, check-staged.sh and
# check-commit-msg.sh (#327). It reads this folder's agent-kit.conf as HEAD holds it, so an
# edit, a move or a second file in the working tree can't change what is protected. With no
# HEAD (a first commit), or when HEAD holds no such file, it is load_conf: the working tree.
# Sets the same variables, and CONF_SRC to the text it read, which guard_conf_readable checks.
# For a merge it takes the merge tree as an argument and adds that tree's PROTECTED to HEAD's (#328).
load_guard_conf() {
  local prefix entry merge_tree="${1:-}" tree_src="" pattern
  CONF_SRC_TREE=""
  if ! git rev-parse -q --verify 'HEAD^{commit}' >/dev/null 2>&1; then
    load_conf
    CONF_SRC="$(cat ./agent-kit.conf)"
    return
  fi
  prefix="$(git rev-parse --show-prefix)" || {
    echo "agent-kit: git can't name this folder, so the protected files are unknown." >&2
    exit 2
  }
  # A merge (#328): the tree the merge commit will hold is named. Its agent-kit.conf counts with
  # HEAD's, and when HEAD holds none (a folder the merge makes a project) it is the only one. The
  # working tree is never read then.
  if [ -n "$merge_tree" ]; then
    entry="$(git --literal-pathspecs ls-tree --full-tree "$merge_tree" -- "${prefix}agent-kit.conf")" || {
      echo "agent-kit: git can't read the merge's files, so the protected files are unknown." >&2
      exit 2
    }
    case "${entry%% *}" in
      100644 | 100755)
        tree_src="$(git cat-file blob "$merge_tree:${prefix}agent-kit.conf")" || {
          echo "agent-kit: git can't read ${prefix}agent-kit.conf of the merge, so the protected files are unknown." >&2
          exit 2
        }
        ;;
    esac
  fi
  # --full-tree: ls-tree reads a pathspec from the folder it runs in, and prefix is already
  # the path from the repository root (F-327-1: in a nested project it looked for sub/sub/).
  entry="$(git --literal-pathspecs ls-tree --full-tree HEAD -- "${prefix}agent-kit.conf")" || {
    echo "agent-kit: git can't read HEAD, so the protected files are unknown." >&2
    exit 2
  }
  case "${entry%% *}" in
    100644 | 100755)
      CONF_SRC="$(git cat-file blob "HEAD:${prefix}agent-kit.conf")" || {
        echo "agent-kit: git can't read HEAD:${prefix}agent-kit.conf, so the protected files are unknown." >&2
        exit 2
      }
      ;;
    *)
      if [ -z "$tree_src" ]; then load_conf; CONF_SRC="$(cat ./agent-kit.conf)"; return; fi
      CONF_SRC="$tree_src"
      tree_src=""
      ;;
  esac
  KIT_DIR="_docs/agent-kit"
  TEST_CMD="make test"
  LINT_CMD=""
  TYPECHECK_CMD=""
  TEST_FILES=()
  FORBIDDEN=()
  ALLOWED=()
  PROTECTED=()
  eval "$CONF_SRC"
  # The merge's own list adds to HEAD's. It is read in a subshell, so nothing else it sets counts,
  # and only when bash can read it (guard_conf_readable refuses the rest).
  if [ -n "$tree_src" ] && [ "$tree_src" != "$CONF_SRC" ]; then
    CONF_SRC_TREE="$tree_src"
    if bash -n <<< "$tree_src" 2>/dev/null; then
      while IFS= read -r -d '' pattern; do
        PROTECTED+=("$pattern")
      done < <(PROTECTED=(); eval "$tree_src" >/dev/null 2>&1; printf '%s\0' ${PROTECTED[@]+"${PROTECTED[@]}"})
    fi
  fi
}

# guard_conf_readable: whether bash can read the text load_guard_conf took.
guard_conf_readable() {
  bash -n <<< "$CONF_SRC" 2>/dev/null && { [ -z "${CONF_SRC_TREE:-}" ] || bash -n <<< "$CONF_SRC_TREE" 2>/dev/null; }
}

# matches_any PATH PATTERN... : true if PATH matches any pattern ("*" crosses "/").
matches_any() {
  local path="$1"
  shift
  local pat
  for pat in "$@"; do
    # shellcheck disable=SC2053
    [[ "$path" == $pat ]] && return 0
  done
  return 1
}

# is_doc_path PATH : true if PATH (relative to the project folder) is a doc path of the kit
# folder KIT_DIR names: a .md file directly in it, or anything under its procedures/, team/
# or templates/ (process.md, Doc paths and live paths; #258). The rule is fixed here and no
# setting changes it. A KIT_DIR that is empty, ".", absolute or holds ".." gives no doc
# paths. decisions.py holds the same rule in Python, and a test compares the two.
is_doc_path() {
  local kit="${KIT_DIR:-}" rest
  case "$kit" in "" | . | /* | *..*) return 1 ;; esac
  case "$1" in "$kit"/*) rest="${1#"$kit"/}" ;; *) return 1 ;; esac
  case "$rest" in
    procedures/?* | team/?* | templates/?*) return 0 ;;
    */*) return 1 ;;
    ?*.md) return 0 ;;
  esac
  return 1
}

section() { printf '\n== %s ==\n' "$1"; }

# select_default_base: the default base of `make verify` and `make tier-check` when no BASE
# is given (#223, #254). Sets BASE (a resolved commit, or empty when HEAD is unborn) and
# BASE_REASON, and prints the BASE: line and, when the base is HEAD, the note. Candidates,
# in order: origin/main, the remote default branch the remote HEAD names, then local main.
# A candidate that doesn't resolve to a commit, has no merge base, or whose merge base is
# HEAD is skipped, so being on main with unpushed commits still reaches the upstream
# fallback; then the upstream, then HEAD. Git only ever gets a resolved commit or HEAD.
select_default_base() {
  local head_sha default_ref candidate candidate_sha merge_base branch upstream
  local candidates
  head_sha="$(git rev-parse --verify HEAD 2>/dev/null || true)"
  BASE=""
  BASE_REASON=""

  candidates=("origin/main")
  default_ref="$(git symbolic-ref -q --short refs/remotes/origin/HEAD 2>/dev/null || true)"
  [ -n "$default_ref" ] && candidates+=("$default_ref")
  candidates+=("main")
  for candidate in "${candidates[@]}"; do
    candidate_sha="$(git rev-parse --verify --quiet --end-of-options "$candidate^{commit}" 2>/dev/null || true)"
    [ -n "$candidate_sha" ] || continue
    merge_base="$(git merge-base HEAD "$candidate_sha" 2>/dev/null || true)"
    [ -n "$merge_base" ] || continue
    [ "$merge_base" = "$head_sha" ] && continue
    BASE="$merge_base"
    BASE_REASON="merge base with $candidate"
    break
  done

  if [ -z "$BASE" ]; then
    branch="$(git symbolic-ref -q --short HEAD 2>/dev/null || true)"
    upstream="$(git rev-parse --verify --quiet --end-of-options '@{upstream}^{commit}' 2>/dev/null || true)"
    if [ -n "$upstream" ]; then
      BASE="$upstream"
      BASE_REASON="upstream of ${branch:-HEAD}"
    else
      BASE="$head_sha"
      BASE_REASON="HEAD"
    fi
  fi
  echo "BASE: $BASE ($BASE_REASON)"
  if [ -n "$head_sha" ] && [ "$BASE" = "$head_sha" ]; then
    # "covers no change" only when it is true: with uncommitted or untracked files the
    # checks still compare those with HEAD (#293).
    if [ -n "$(git status --porcelain -- . 2>/dev/null)" ]; then
      echo "NOTE: BASE is HEAD, so the checks compare only uncommitted changes with HEAD, and no commit."
    else
      echo "NOTE: BASE is HEAD, so the checks compare HEAD with itself and the run covers no change."
    fi
  fi
}
