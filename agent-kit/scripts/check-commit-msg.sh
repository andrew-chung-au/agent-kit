#!/usr/bin/env bash
# Commit-message check for one project: may this commit's protected files pass without
# HUMAN_APPROVED=1? (#258)
#   check-commit-msg.sh <message file> <trailer|approval> <reason> <tree> [merge]   < records
# Called by the repo's commit-msg hook from the project folder. The hook has read what git
# knows and passes it on:
# - The records on standard input are "<new mode> <path>", each ended by a NUL, the path
#   relative to this folder: every path the commit changes or, in a merge of the default
#   branch that could be compared with git's own, every path holding the agent's own content.
#   "+<new mode>": git's own merge of a file the branch doesn't have, which differs from the
#   default branch's version. That is the agent's own content at a live path only.
# - `trailer`: the commit is on an issue branch, so doc paths pass with a `Decision:` trailer.
#   `approval`: nothing but the human's approval will do, and <reason> says why.
# - The tree of the commit to be made (from an older hook, none: the staged files are read).
# - `merge`: the commit is a merge. A file is protected when HEAD's agent-kit.conf or the one in
#   that tree protects it, and a folder with none in HEAD reads the tree's, never the working
#   tree (#328).
# A path is judged here: is it protected (agent-kit.conf), is it a doc path (lib.sh), and does
# the trailer name an open point (decisions.py --trailer, on the ledger the commit will hold).
# Anything it can't check is refused.
# Doc: `process.md`, Decision points
# It reads agent-kit.conf as HEAD holds it, and for a merge as the merge tree holds it too
# (load_guard_conf in lib.sh, #327, #328).
# Doc: `team/software-engineer.md`, Commits
# Doc: `blueprints.md`, Git hooks
set -uo pipefail
here="$(dirname "$0")"
. "$here/lib.sh" || exit 1
if [ "${5:-}" = "merge" ]; then load_guard_conf "${4:-}"; else load_guard_conf; fi
project="$(basename "$(pwd)")"
approve="If the human has approved this specific change, commit with: HUMAN_APPROVED=1 git commit ..."

message="${1:-}"
rule="${2:-}"
reason="${3:-}"

if ! guard_conf_readable; then
  echo "agent-kit [$project]: agent-kit.conf can't be read, so the protected files are unknown." >&2
  echo "  $approve" >&2
  exit 1
fi

docs=()
live=()
links=()
moved=""
while IFS= read -r -d '' record; do
  mode="${record%% *}"
  path="${record#* }"
  [ "${#PROTECTED[@]}" -gt 0 ] && matches_any "$path" "${PROTECTED[@]}" || continue
  if ! is_doc_path "$path"; then
    live+=("$path")
    case "$mode" in +*) moved="$path" ;; esac
  else
    case "$mode" in +*) continue ;; esac
    # A link or a submodule at a doc path takes its text from somewhere the guard doesn't watch.
    case "$mode" in
      000000 | 100644 | 100755) docs+=("$path") ;;
      *) links+=("$path") ;;
    esac
  fi
done

count=$((${#docs[@]} + ${#live[@]} + ${#links[@]}))
[ "$count" -eq 0 ] && exit 0

# refuse REASON PATH...: name the files, say why, and what the way out is.
refuse() {
  local why="$1"
  shift
  echo "agent-kit [$project]: this commit changes protected files, which need human approval:" >&2
  printf '  %s\n' "$@" >&2
  echo "  $why" >&2
  echo "  $approve" >&2
  exit 1
}

if [ "$rule" != "trailer" ]; then
  refuse "${reason:-The check was called without a rule.}" ${docs[@]+"${docs[@]}"} ${live[@]+"${live[@]}"} \
    ${links[@]+"${links[@]}"}
fi
if [ "${#live[@]}" -gt 0 ]; then
  why="They are live files, not kit docs, so a Decision: trailer doesn't cover them."
  [ -n "$moved" ] && why="$why The branch has no $moved, and git carried the branch's own edits of a moved file into it."
  refuse "$why" "${live[@]}"
fi
if [ "${#links[@]}" -gt 0 ]; then
  refuse "Each is a link or a submodule at a doc path, which a Decision: trailer doesn't cover." "${links[@]}"
fi

# Only doc paths are left: one valid trailer in the message lets them pass.
LC_ALL=C
problems=()

# ledger_blob ISSUE: the blob of the issue's ledger as the commit will hold it, or a non-zero
# exit. It must be a plain file.
tree="${4:-$(git write-tree)}"
ledger_blob() {
  local entry mode type blob
  [ -n "$tree" ] && entry="$(git --literal-pathspecs ls-tree "$tree" -- "_docs/records/decisions/$1.jsonl")" || return 1
  entry="${entry%%$'\t'*}"
  read -r mode type blob <<< "$entry"
  case "${mode:-} ${type:-}" in "100644 blob" | "100755 blob") ;; *) return 1 ;; esac
  printf '%s' "$blob"
}

# A line git strips as a comment is no trailer: core.commentChar can be a "D".
comment=""
for key in core.commentString core.commentChar; do
  value="$(git config --get "$key")"
  case "$?" in
    0) [ -n "$value" ] && case "Decision:" in "$value"*) comment="$key" ;; esac ;;
    1) ;;
    *) refuse "git config can't be read, so the message can't be checked." "${docs[@]}" ;;
  esac
done

while IFS= read -r line || [ -n "$line" ]; do
  # Git may cut the message at its scissors line; nothing below one counts.
  case "$line" in *"------------------------ >8 ------------------------"*) break ;; esac
  [[ "$line" =~ ^Decision:\ (D-([1-9][0-9]{0,8})-[1-9][0-9]*)$ ]] || continue
  id="${BASH_REMATCH[1]}"
  issue="${BASH_REMATCH[2]}"
  if [ -n "$comment" ]; then
    problems+=("$id: $comment makes git strip that line as a comment")
  elif ! blob="$(ledger_blob "$issue")"; then
    problems+=("$id: this commit holds no readable _docs/records/decisions/$issue.jsonl")
  elif found="$(git cat-file blob "$blob" | python3 -I -B "$here/decisions.py" --trailer "$id" 2>&1)"; then
    exit 0
  else
    problems+=("$id: ${found:-the ledger check failed}")
  fi
done < "$message"

[ "${#problems[@]}" -gt 0 ] && printf 'agent-kit: trailer %s\n' "${problems[@]}" >&2
refuse "Kit docs also pass on an issue branch with a whole line 'Decision: D-<issue>-<n>', from column 1, naming an open docs or files point whose ledger entry is in the commit." "${docs[@]}"
