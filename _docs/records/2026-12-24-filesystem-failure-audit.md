# Filesystem-failure audit of the kit's scripts and hooks (issue #141)

Date: 2026-12-24
Commit read: `8887aba1bc0ebcd83dedfec88d5a2b21f577c194` (branch `issue-141`, commit date `2026-12-22T19:09:56+11:00`).
The issue was groomed at `eafb8cd`; `8887aba` is later, and every line citation below is at `8887aba`.

This is a read-only investigation. No file under `agent-kit/` or `tests/` changes. The only tracked
file added is this record; `.scratch/` holds the working notes and demonstrations, and nothing was
written outside `.scratch/` by them. No `chmod` was used: the sandbox runs as root, so a permission
bit would not stop a read. Demonstrations patch the call instead (for example `os.scandir`) to raise
`PermissionError`, and say so where they are described.

## C2. Audit set, inventory and documented exit-code contracts

### Audit set at `8887aba`

C2 fixes the audit set as every `.py` and `.sh` file in `agent-kit/scripts/` and
`agent-kit/claude-code/hooks/` at the named commit. There are **38 audited scripts**:

- **35 in `agent-kit/scripts/`**: 22 Python and 13 shell.
- **3 in `agent-kit/claude-code/hooks/`**: all Python.
- Total by language: **25 Python**, **13 shell**.

`agent-kit/scripts/secret-patterns.txt` is present in that folder but is data (the shared secret
patterns), not a script, so it is outside the audit set. `__pycache__` folders are untracked/ignored
build products, not files at the commit.

`agent-kit/githooks/` is **not in the audit set**. C2 names the Python and shell scripts in
`agent-kit/scripts/` and `agent-kit/claude-code/hooks/`; the four files in `agent-kit/githooks/` are
extensionless shell hooks (`lfs-passthrough`, `pre-commit`, `pre-merge-commit`, `pre-push`), so they
are neither `.py` nor `.sh` and are outside the set the criterion fixes. They are still shell scripts
that run in this repository's git flow, so their absence is stated here rather than left implicit;
they are not claimed to be covered by C3's line-level inventory.

### Audited scripts and their documented exit-code contracts

The locations are docstrings/headers in the named commit unless another file is cited. A contract
that leaves an error path without an exit code is marked "undocumented" for that part.

#### Python scripts in `agent-kit/scripts/` (22)

| Script | Documented exit-code contract (location) |
| --- | --- |
| `check-claims.py` | Docstring line 119: prints `doc:line: claim` for each failure and exits 1, or prints one pass line (0). No separate error exit code documented. |
| `check-format.py` | Docstring lines 53-56: `ok` and exit 0, or one line per problem on stderr and exit 1 (including a file, dump or settings that can't be read); usage prints usage and exits 2. |
| `decisions.py` | Docstring lines 46-55: exit 0, or 1 after output when over budget; a refusal exits 1; usage exits 2. |
| `doc-words.py` | Docstring lines 18, 31-37 and 76-77: exit 0 when it printed its report, 2 for bad usage or input. No general error exit otherwise documented. |
| `dup-report.py` | Docstring lines 27-29: exits 0 whenever it runs (a file it cannot read is listed as unreadable, not fatal); exit 2 only for bad usage. |
| `findings.py` | Docstring lines 36-42: exit 0 for output or `none` with no open entry; a refusal exits 1; usage exits 2. |
| `github_api.py` | Docstring lines 32-33: exit 0 with JSON on stdout; 1 with a reason on stderr and nothing on stdout; 2 for a bad command line. |
| `issue-hash.py` | Docstring lines 30-39: exit 0 when body, author, owner and comments were all read; 1 when a read failed (fields print `unknown`); 2 when N is bad. |
| `issue_record.py` | Library imported by `issue-close.sh`'s checker and `next.py`, never run; docstring lines 1-22 document error types (`Refused`, `CannotTell`), no CLI exit-code contract (undocumented as a script). |
| `kit-baseline.py` | Docstring lines 37-39: exit 0 for a clear unique best; 1 when there is no clear best and candidates are listed; 2 for an error, nothing compared (bad argument, symlink, not a git work tree, shallow clone). |
| `kit-check.py` | Docstring lines 36-43: exit 0 every kit and installed file unchanged; 1 something differs (drift, missing, added, modified); 2 error, nothing compared. Lines 42-43 also claim every file call goes through `kit_map.fs()` and a crash never exits 1; that claim is false at this commit (C3). |
| `kit-compare.py` | Docstring lines 28-32: exit 0 identical; 1 something differs; 2 error, nothing compared. Line 31 also claims every file call goes through `kit_map.fs()`; that claim is false for `kit_manifest.kit_files` (C3/C4). |
| `kit-feedback.py` | Docstring lines 32-39: refuses a bad map/root and writes no bundle; lines 41-47 say read-only over both trees and writes only under `.scratch/`. No numbered exit-code contract documented (undocumented). |
| `kit-manifest.py` | Docstring line 25: exit 0 written, 2 refused (with a one-line reason). Write/replace failures are not covered by the written contract (C3/C5). |
| `kit-map.py` | Docstring lines 12-23 and 45: listing form exits 0; `--installed` exits 1 on drift/missing, 0 otherwise; either form exits 2 on a refused map; lines 21-23 claim every filesystem call in `kit-map.py`, `kit-check.py` and `kit-compare.py` goes through `fs()` and never exits 1. Line 82-84 of `fs()` says `Path.resolve()` raises `RuntimeError` "up to 3.12 and OSError after" (stale per comment [13]). |
| `next.py` | Docstring line 69: 0 a step is offered; 3 the step waits for the human; 1 `State: unknown`; 2 usage. |
| `permission-logs-prune.py` | Header lines 1-13 has no exit-code section (undocumented). Code `refuse` defaults to 2 (line 26), but symlink refusal exits 1 (line 40); that split is not documented in the header. |
| `permission-report.py` | Docstring line 21: prints a short line and exits 0 when there are no logs. Usage/bad `SINCE` exits 2 through `refuse` (lines 42-44); no full error exit-code contract documented (undocumented beyond those). |
| `permission_log_lib.py` | Library shared by the logger and report; docstring lines 1-6 documents format and secrets only, no CLI exit-code contract (undocumented). |
| `route-findings.py` | Docstring lines 32-37: exit 0 with output or `none`; a refusal exits 1 (missing/unreadable dump, settings refusal, refused latest QA comment); usage exits 2. |
| `settings.py` | Docstring lines 52-55: a refusal prints one line and exits 1. Usage error exit code is not stated in the docstring (undocumented for usage). |
| `sweep-due.py` | Docstring lines 23-24: exit 0 for the three answers, 1 for `unknown`. Argparse usage exit 2 is not stated in the header (undocumented). |

#### Python hooks in `agent-kit/claude-code/hooks/` (3)

| Script | Documented exit-code contract (location) |
| --- | --- |
| `guard_git.py` | Docstring lines 110-112 and 151-153: exit 0 allows; exit 2 blocks the tool call, and invalid input or an internal error also exits 2 (fails closed). |
| `log_permission.py` | Docstring lines 4-5: observe-only; never prints anything and always exits 0. Lines 17-18: refuses symlinks silently. |
| `verify_on_stop.py` | Docstring lines 13-14: exit 2 blocks the stop and shows the Engineer the failure; exit 0 allows. No explicit error exit code is documented separately; a crash is not specified (undocumented on errors). |

#### Shell scripts in `agent-kit/scripts/` (13)

| Script | Documented exit-code contract (location) |
| --- | --- |
| `assert-clean.sh` | Header lines 5-6: fails closed; if git fails or there is no HEAD, it says why and exits 1, and never prints PASS then. No general 0/1/2 contract header (documented fail-closed behavior only). |
| `bootstrap-project.sh` | Header lines 1-34 has no exit-code section; usage exits 2 (line 41); `die` exits 1 (line 43). Other failures are undocumented. |
| `check-staged.sh` | Header lines 1-4 has no exit-code contract (undocumented); code exits `$fail` 0 or 1 (line 46). |
| `check-tier.sh` | Header lines 11-12: exit 0 allowed; 1 needs a higher tier; 2 bad usage. Git/read failure also exits 1 through `collect_failed` (lines 91-94), colliding with "needs a higher tier". |
| `install-hooks.sh` | Header lines 1-8 has no exit-code section (undocumented); refusals exit 1 (lines 37, 45, 61, 100); filesystem/git failure exits are not specified. |
| `issue-close.sh` | Header lines 109-110: 0 closed; 1 gh failed on the close (no retry); 2 bad N or REASON (no gh command ran); 4 refused or could not check. |
| `issue-comment.sh` | Header lines 38-40: 0 posted; 1 gh failed or printed no URL after target check; 2 bad N, FILE or prefix; 3 secret scan refused; 4 target not allowed or could not check. |
| `issue-create.sh` | Header lines 19-21: 0 filed; 1 gh missing/failed, no valid GITHUB_REPO or no URL; 2 bad FILE or title; 3 secret scan refused. |
| `issue-text-lib.sh` | Sourced helper library; header lines 1-8 has no full contract. Lines 50-52 document helper codes: 1 gh failed, 2 bad argument/file, 3 scanner refused, 4 target issue not allowed. |
| `lib.sh` | Sourced helper library; header lines 1-2 has no exit-code contract. `load_conf` exits 2 when `agent-kit.conf` is missing (lines 5-8); no other contract documented. |
| `pr-open.sh` | Header lines 35-38: 0 opened or an open pull request already exists; 1 gh failed or no URL; 2 bad N, FILE, title or body; 3 secret scan refused; 4 branch refused. |
| `scan-issue-body.sh` | Header lines 12-21: 0 no pattern matched; 1 at least one matched; 2 usage error, FILE missing/unreadable/too large/NUL/invalid UTF-8, or patterns missing/empty/unreadable/unparsable, or anything that stops the scan. |
| `verify.sh` | Header line 10: exit 0 PASS (warnings need a stated reason), 1 FAIL. No error exit 2 is documented; line 47 documents `new_file_diff` 0 clean, 1 a problem or git failed. |

## C3. Unguarded filesystem calls and the contract they should meet

The contract used for each finding below is: **exit 2 for a filesystem or operational error, with a
one-line reason and no partial output; exit 1 only for drift (or the script's explicitly documented
positive/negative answer); a crash must never be read as drift or as a successful run.** Where a
script has no such call it is marked **none found**. Where a call is caught but the catch returns 1
for a filesystem error, that is noted as a contract conflict rather than hidden.

Line numbers are at `8887aba`.

### Python scripts in `agent-kit/scripts/`

- **`check-claims.py`** - **Unguarded; failure is a traceback and exit 1.** There is no try around
  `main` and almost every read/stat is raw: `path.read_text` at 202; `candidate.is_dir` and
  `candidate.exists` at 274; `c.is_file` at 474, `target.resolve`/`doc.resolve` at 478,
  `target.read_text` at 481; `c.is_file` at 527 and `read_text` at 531; `kit.rglob` at 617 and
  `doc.read_text` at 621; `script.read_text` at 648; `(kit / "templates").glob` at 667 and
  `makefile.read_text` at 669; `folder.is_dir` at 680, `folder.iterdir` at 682,
  `script.is_file` at 683, `target.read_text` at 703; `kit.rglob` at 711, `doc.read_text` at 716,
  `candidate.is_file` at 721, `read_text` at 738; `kit.iterdir` at 745, `entry.is_dir` at 748,
  `folder.is_dir` at 751, `folder.iterdir` at 753, `sub.is_dir` at 754,
  `sub.rglob`/`f.is_file` at 756; `blueprints.read_text` at 763; `blueprints.is_file` at 795;
  `Path(__file__).resolve()` at 815, `Path(args.kit).resolve()` at 818 (on Python 3.12 a symlink
  loop raises `RuntimeError`; `.scratch/probe-141.py` confirmed `claims-loop` exits 1 with a
  traceback), and `(kit / "templates" / "Makefile.mk").is_file()` at 819. Exit 1 is the
  claim-failure code (docstring line 119), so a filesystem error reads as a failed claim. Contract
  should be exit 2 for these errors, one line on stderr; 1 stays for actual claim failures.
- **`check-format.py`** - **Unguarded import-time load; caught reads return 1.** Loading
  `settings.py` at 80-83 is raw (missing/unreadable sibling gives a traceback, exit 1). Main's
  `path.is_file`/`path.exists`/`path.read_bytes` at 914, 915 and 918 are inside `except OSError`
  (919-921), and `load_issue_settings` (666-668) and `load_close_dump` (727-729) catch `OSError` to
  `CheckError`; they print a reason and return 1 (lines 829-831, 919-921). The documented contract
  indeed says unreadable input exits 1, so this is a **contract conflict** with the audit rule
  (filesystem error should be exit 2); the import load at 80-83 is genuinely unguarded and should
  exit 2 for an error.
- **`decisions.py`** - **Unguarded import load and ledger listing; caught file read returns 1.**
  Loading `check-format.py` at 66-69 is raw (exit 1 traceback on missing/unreadable sibling).
  `read_file` catches `OSError`/`UnicodeDecodeError` around `path.read_bytes` at 274-278 and raises
  `Refusal`, printed with exit 1 (documented refusal, contract conflict under the audit rule).
  `read_ledger` makes raw `folder.is_dir()` at 318, `folder.iterdir()` at 319 and `path.is_file()`
  at 320 with no catch, so an unreadable ledger folder is a traceback and exit 1; `main` catches
  only `Refusal`. Those three calls should fail with exit 2 and a one-line reason.
- **`doc-words.py`** - **Unguarded; traceback and exit 1.** Loading `check-claims.py` and
  `dup-report.py` at 107-116 is raw. Raw reads/stats/resolves throughout: 140, 150; `self.path.resolve`
  and `path.resolve` at 187, 191, 207; `target.read_text` at 217; `role_file.is_file`/`read_text` at
  227/229; `unit.path.read_text` at 241; `agents.is_file`/`read_text` at 273/274; `Path.resolve` in
  `delta_report` at 295 and 297; `path.is_file`/`path.read_text` at 311; 425/428; `path.is_file` at
  459, `path.read_text` at 461-462; 475/477; `kit.rglob` at 479; 497/500; 511/514; 579; and
  `Path(args.kit).resolve()` at 614 (Python 3.12 symlink-loop `RuntimeError`), `Path.cwd()` at 618
  and 620. `main` catches only `UsageError` (621), so every filesystem failure is a traceback with
  exit 1; should exit 2 with a one-line reason (and printing output at 624 can also raise
  `UnicodeEncodeError` under strict stdout, C5).
- **`dup-report.py`** - **Unguarded resolve loop, walk directories and fallback open; some unreadable
  files are intentionally listed.** `rel` at 56 calls `path.resolve()` and `Path.cwd().resolve()`
  inside `try ... except ValueError` (57-58), so a Python 3.12 symlink-loop `RuntimeError` is not
  caught and exits 1. `collect` calls raw `start.is_symlink`/`exists`/`is_dir` at 86, 88, 94, uses
  `os.walk` without `onerror` at 97 (an unreadable folder is silently skipped), and raw
  `is_symlink` at 99. `regular`/`read` (65-70, 111-133) deliberately catch `OSError` and list a file
  as unreadable (documented lines 27-29); that is not a finding against its contract. In the
  `BrokenPipeError` handler, `os.open(os.devnull, ...)` at 220 is raw and would traceback on failure.
  Resolve, walk and devnull failures should exit 2 for an error; the unreadable-file listing stays
  as documented unless the contract is changed.
- **`findings.py`** - **Unguarded import loads and folder reads; caught file read returns 1.**
  Loading `check-format.py` and `sweep-due.py` at 56-65 is raw. `read_text` catches
  `OSError`/`UnicodeDecodeError` around `path.read_bytes` at 126-130 and raises `Refusal` (exit 1,
  documented refusal; contract conflict under the audit rule). `read_findings` raw
  `folder.is_dir`/`iterdir`/`path.is_file` at 184, 185, 186; `read_rulings` raw `path.exists()` at
  197; `sweep_times` raw `folder.is_dir`/`iterdir`/`path.is_file` at 259, 260, 262; `main` catches
  only `Refusal`. Those raw calls should exit 2 with a one-line reason.
- **`github_api.py`** - **No unguarded traceback/wrong exit found; note caught exit 1 and FIFO.**
  `conf_repo` reads `Path(conf).read_bytes()` at 61 inside `except (OSError, ValueError)`, raising
  `ValueError` so the CLI exits 1 as documented (32-33). That is a caught filesystem error exiting
  1, a contract conflict if the audit's 2-for-error rule applies; no traceback found. A FIFO at the
  conf path blocks `read_bytes` because there is no regular-file check (C5 [4].1).
- **`issue-hash.py`** - **Unguarded import-time sibling load.** Lines 50-51 insert the script
  folder and import `github_api` with no catch; a missing/unreadable sibling (or import error)
  becomes a traceback and exit 1. Should exit 2 for an import error; the gh/read paths themselves
  are guarded and documented (1 read failed, 2 bad N).
- **`issue_record.py`** - **none found.** It has no direct filesystem calls; the lazy
  `import settings` at 43-49 catches `Exception` and reports `CannotTell`. It is a library, not a
  CLI.
- **`kit-baseline.py`** - **Unguarded import load, path validation and realpath.** Loading
  `kit-manifest.py` at 65-72 is raw. `plain_folder` calls raw `path.is_symlink()` at 89 and
  `path.is_dir()` at 91 (unreadable path or failed stat -> traceback exit 1). `live_blobs` catches
  `(KitError, OSError)` at 115-118 and `OSError` around `read_bytes` at 119-122, correctly returning
  exit 2, though it inherits the `kit_files` silent skip (C4). `history` calls raw
  `os.path.realpath` at 157. `main` catches only `BaselineError`. All these raw failures should exit
  2, one line on stderr.
- **`kit-check.py`** - **Unguarded `OSError` around `kit_files`, silent skip and strict stdout.**
  Loading `kit-manifest.py` and `kit-map.py` at 58-66 is raw (exit 1 traceback if a sibling is
  missing). `read_conf`/`read_manifest` use `_fs`/`_read` (79-91) and exit 2 on errors they catch,
  but `kit_manifest.kit_files(kit)` at 182-185 is inside `except kit_manifest.KitError` only;
  `PermissionError`/`OSError` from raw `open`/`lstat`/`is_dir` in `kit-manifest.py` escapes as a
  traceback and exit 1 (the drift code). The `os.walk` silent skip in `kit_files` makes `current`
  incomplete, so a planned manifest match can be reported as `missing ...` with exit 1 instead of
  error exit 2. `print(f"{state} {rel}")` at 209 raises `UnicodeEncodeError` under strict stdout
  for a valid non-ASCII name, after partial output, exit 1 (probe `check-strict-ascii`); should
  fail with exit 2 and no partial output, or print safely. Contract: exit 2 for every filesystem
  or output-encoding error; exit 1 only for real differences; lines 42-43 docstring claim must be
  corrected.
- **`kit-compare.py`** - **Unguarded import load, silent skip and strict stdout.** Loading
  `kit-manifest.py` and `kit-map.py` at 51-59 is raw (traceback exit 1). `kit_files` at 118-119 is
  wrapped by `except (KitError, OSError)` at 120-121, returning exit 2 for raised errors, but the
  `os.walk` silent skip returns partial trees, so `kit-compare` can print `identical` and exit 0
  for a tree it could not read (C4 demo). `print("\n".join(lines))` at 143 raises
  `UnicodeEncodeError` under strict stdout for a valid non-ASCII name (probe
  `compare-strict-ascii`), traceback exit 1 after building the full output; should exit 2 or print
  safely. Line 31 docstring claim is false.
- **`kit-feedback.py`** - **Unguarded import load, symlink-loop scrub, finally cleanup and cwd.**
  Loading `kit-manifest.py`, `kit-check.py` and `kit-map.py` at 62-70 is raw (traceback exit 1).
  `_scrub` calls `Path(raw).resolve()` at 155 inside `except OSError` only (156-157); on Python 3.12
  a symlink loop raises `RuntimeError` and is not caught, so both `feedback-loop-project` and
  `feedback-loop-reference` in the probe exit 1 with a traceback. `_scrub` also calls `Path.cwd()`/
  `Path.home()` at 158 raw. `kit_file_diff` catches `(KitError, OSError)` at 266-270 and returns exit
  2, but inherits the silent skip and produces a false line (C4). In `main`, `tmp.exists()` and
  `tmp.unlink()` in the `finally` at 395-396 are raw (an `OSError` there is a traceback instead of
  the one-line error), and `Path.cwd()` at 400 for the final print is raw. `out.mkdir` at 388 is
  wrapped by `_fs` and returns exit 2 on collision. All raw calls should fail with exit 2 and a
  one-line reason (or be safely ignored only where the contract says so), and write cleanup must
  not mask the original error.
- **`kit-manifest.py`** - **Raw filesystem calls in the shared scanner; write/replace unguarded;
  silent skip.** Raw calls: `open(path, "rb")` at 68, `os.lstat` at 71, `kit.is_symlink`/`kit.is_dir`
  at 77, `os.walk` at 80 with no `onerror` (C4 silent skip), `(here / name).is_symlink()` at 85,
  `os.lstat` at 92. In `main`, the `kit_files(kit)` call at 125 is inside `try ... except
  (KitError, OSError)` (124-128), so the CLI maps raised errors to exit 2, but imported callers such
  as `kit-check.py` catch only `KitError` and receive the raw `OSError`; the library contract is
  not "exit 2" for a caller. `temporary.write_text(...)` at 131 and `os.replace(...)` at 132 are
  outside the `try`; a failure is a traceback exit 1 with no "nothing written" message and leaves
  `MANIFEST.sha256.tmp` behind (probe `manifest-tmpdir`: `IsADirectoryError`, exit 1). Contract:
  every filesystem failure in `kit_files` and in the write/replace step exits 2 with a one-line
  reason; `kit_files` never returns a partial tree; a failed write cleans up its temp file and
  reports nothing written.
- **`kit-map.py`** - **none found for unguarded traceback/wrong exit.** Every direct filesystem
  call in the script is passed through `fs()` at 79-101, which catches `(OSError, RuntimeError,
  ValueError)` at 96 and raises `MapError`; `main` catches `MapError` and exits 2 (362-369). Notes
  outside this C3 entry: `read_utf8` at 106 calls `fs(path.read_bytes)` without checking the path is
  a regular file, so a FIFO blocks (C5 [4].1); `scan_text` uses `splitlines()` at 252 (C5 [4].2);
  `report_lines` at 341-353 prints install paths without escaping Cf/Markdown (C5 [4].3, [5].3);
  the `fs()` docstring at 82-84 is stale about Python 3.12 `Path.resolve()` (C5 [13]).
- **`next.py`** - **Unguarded imports, reflection reads and git helper.** Module imports/loads at
  80-96 (`github_api`, `issue_record`, `settings`, then `issue-hash.py`, `route-findings.py`,
  `decisions.py`) are raw (missing/unreadable sibling -> traceback exit 1). `pending_reflections`
  calls raw `record.is_file`/`record.read_text` at 384, `path.is_file` at 389 and `path.read_text`
  at 391; `git()` at 374-378 calls `subprocess.run` without catching `OSError`/timeout, and a
  missing `git` traceback exits 1 (which the contract uses for `State: unknown`). `main` catches
  only `Unknown`. Filesystem/git failures should exit 2, not `State: unknown` 1.
- **`permission-logs-prune.py`** - **Unguarded; traceback exit 1; refusal split undocumented.**
  No `try`/`except`: raw `FOLDER.is_dir()` at 36, `FOLDER.resolve()` and `Path.cwd().resolve()` at
  39 (loop runtime error possible), `FOLDER.iterdir()` at 43, `path.is_symlink()`/`path.is_file()`
  at 49, and `os.unlink(path)` at 52. Any failure is a traceback exit 1. The symlink refusal at
  line 40 explicitly exits 1 while `refuse` defaults to 2 (line 26), and the header documents
  neither. Contract should make filesystem errors exit 2 with a one-line reason; symlink refusal
  should be documented and consistent (preferably 2 for a refused path).
- **`permission-report.py`** - **Unguarded; traceback exit 1.** Loading `permission_log_lib.py`
  through `Path(__file__).resolve()`/import at 31-32 is raw. `read` opens each log with raw
  `open(path, ...)` at 95 with no `try`; `main` calls raw `FOLDER.is_dir()` at 137 and
  `FOLDER.iterdir()`/`p.is_file()`/`p.is_symlink()` at 138. Failures are tracebacks, exit 1. Should
  exit 2 with one line on stderr; keep "no logs" exit 0 and bad argument exit 2.
- **`permission_log_lib.py`** - **none found for an unguarded call in the script.** `load_patterns`
  wraps `file.read_text` at 21 in `except (OSError, UnicodeDecodeError, re.error)` and returns
  `None`; there is no CLI. Note a FIFO at `secret-patterns.txt` still blocks the read (C5 [4].1).
- **`route-findings.py`** - **Unguarded import load; caught read failures return 1.** Loading
  `check-format.py` at 46-49 is raw (missing/unreadable sibling -> traceback exit 1). Its data reads
  go through `settings`/`issue-hash`/`github_api` helpers; a missing/unreadable dump or settings
  refusal is documented as exit 1 (docstring 32-37), a contract conflict under the audit rule. The
  import load should exit 2; the refusal split is a decision for the contract cleanup.
- **`settings.py`** - **No unguarded traceback found; caught filesystem errors return 1; FIFO
  noted.** `scan` reads `conf.read_bytes()` at 262 and `load_issue` reads `path.read_bytes()` at 483;
  both catch `FileNotFoundError`, `OSError` and `ValueError` and raise `SettingsError`, printed with
  exit 1 (documented refusal, lines 52-55). That is a checked filesystem error exiting 1 rather than
  2; no traceback. A FIFO at either file blocks because there is no regular-file check (C5 [4].1).
- **`sweep-due.py`** - **Unguarded import and folder reads; traceback exit 1.** Lines 36-37 add the
  script folder and import `github_api` raw (missing/unreadable sibling -> traceback exit 1).
  `newest_entry` calls raw `folder.is_dir()` at 51, `folder.iterdir()` at 52 and `path.is_file()` at
  54; `main` catches only `ValueError` from `closed_since` (100-105), returning 1 (`unknown`). A
  filesystem failure in `newest_entry` is a traceback with exit 1, and any other filesystem failure
  should be exit 2 (1 remains the documented `unknown` answer).

### Python hooks in `agent-kit/claude-code/hooks/`

- **`guard_git.py`** - **none found.** It makes no direct filesystem calls; its git subprocess
  helper catches `(OSError, SubprocessError, ValueError)` and `main` catches `Exception`, returning
  exit 2 as its fail-closed contract documents (110-112, 151-153). No traceback or wrong exit found.
- **`log_permission.py`** - **none found.** Raw calls are `open` at 69 (`has_marker`), `os.lstat` at
  78 (`is_symlink`), `os.open` at 85 (`write`), `folder.mkdir` at 98 (`append`), `path.stat()`/
  `path.exists()` at 103, `import permission_log_lib` at 123, and `os.getcwd` at 124. Every one is
  inside `main`'s `try` catching `OSError` (126-128) and `Exception` (129-130), and `main` always
  returns 0 (131) per its observe-only contract; it prints only the existing `not logged` line for
  non-symlink errors. No traceback or wrong exit found. (A FIFO at the day's log path is not listed
  as a C5 item; the file is opened read-only by `has_marker` and could block, reasoned only.)
- **`verify_on_stop.py`** - **Unguarded; traceback exit 1 instead of exit 2.** `fingerprint` catches
  `OSError` around `read_bytes` at 81-83 and skips that path, but `main` has no exception guard:
  raw `STATE.mkdir(parents=True, exist_ok=True)` at 100; `last_pass.exists()`/`read_text()` at 105;
  `blocks_file.unlink(missing_ok=True)` at 106; `(STATE / "last-run.log").write_text(log)` at 113;
  `last_pass.write_text(fp)` at 116; `blocks_file.unlink(missing_ok=True)` at 117;
  `blocks_file.exists()`/`read_text()` at 120; `blocks_file.write_text(...)` at 128; also
  `os.chdir(...)` at 92 and `git()`'s `subprocess.run` at 33-36 (which also ignores non-zero return
  codes). A failure is a traceback exit 1, which does not satisfy the hook's exit 2 block contract;
  it should fail closed with exit 2 and a one-line reason (logging to its state/log where safe).
  The `fingerprint` skip is deliberate and should remain only if the contract says an unreadable
  untracked file is not a verify error.

### Shell scripts in `agent-kit/scripts/`

For shell scripts, "filesystem call" includes file commands and git commands that read the working
tree/index. A checked failure that exits the script's documented non-error code is noted; a failure
that is swallowed or reported as success/drift is a finding.

- **`assert-clean.sh`** - **none found as an unguarded call.** `git status` at 8 is checked at 9-13
  and `git rev-parse --short HEAD` at 19 is checked at 20-22; both exit 1 with a message, matching
  the documented fail-closed contract (lines 5-6). Contract note: its error exit is 1, not 2; a
  shell contract cleanup (C7) should decide whether to distinguish "assert-clean failed" from an
  operational error; no traceback or silent success found.
- **`bootstrap-project.sh`** - **Unguarded failures become wrong exit codes (1 or command status)
  rather than 2.** `set -euo pipefail` at 35 stops on a failure, but the status is the command's
  status (usually 1; git clone/ls-files can be 128), not the audit's error code 2. Raw calls
  include `cp` at 148, 152, 214; `cmp` at 149, 187, 221; `mkdir` at 185, 190, 210, 213, 229, 244;
  `find` at 226; `rm -rf` at 236; `git clone` at 164, 170; `git remote add` at 178;
  `git ls-files` process substitutions at 215, 223; and `git config` at 198. Line 192 (`chmod +x`)
  is cited only as a filesystem call site and was never run by this audit or its demos. Contract:
  filesystem/git errors exit 2 with a one-line reason; usage already exits 2 (line 41), deliberate
  refusals `die` currently exit 1 (line 43) and need an explicit contract decision.
- **`check-staged.sh`** - **Unguarded git reads can hide checks or misreport whitespace.** The
  `git diff --cached --relative --name-status --no-renames -z` process substitution at 22 is not
  checked; if git fails, the while loop sees an empty list and the script can miss forbidden or
  protected files and exit 0. `git diff --cached --check -- .` at 41 is wrapped only in `if !`;
  any git failure is reported as whitespace failure (`fail=1`) instead of error 2. `exit "$fail"`
  at 46 is documented nowhere (header lines 1-4). Contract: git/filesystem failure exits 2 with a
  one-line reason; 1 is only an actual check violation; 0 only when all checks ran cleanly.
- **`check-tier.sh`** - **Error exit collides with the documented "needs a higher tier" code 1.**
  `collect_failed` at 91-94 exits 1 for git/read failures called at 98-99 (`git diff --numstat`),
  115-116 (`git ls-files --others`), and 120-121 (`grep -c` reading a changed file). Contract lines
  11-12 reserve 1 for "needs a higher tier" and 2 for bad usage. A git or file-read failure should
  exit 2 with a reason, so a caller cannot read an error as a tier result.
- **`install-hooks.sh`** - **Unguarded file/git failures can continue and end 0.** There is no
  `set -e`. Raw calls include `grep` at 21-22 and `sed` at 25 (inside `is_lfs_hook`/`version_of`),
  `git rev-parse` at 32 and 50, `git config` at 41 (`|| true`) and 103, `find` at 56 (stderr
  discarded), `mkdir -p` at 69, `cp` at 78, 83, 88, 90 (`&& echo` suppresses failure status),
  `chmod +x` at 95, and `git config core.hooksPath` at 103. Refusals exit 1 at 37, 45, 61, 100,
  with no full contract; a failed copy or config can be followed by a successful echo and exit 0.
  Contract: an operational failure exits 2 with a one-line reason; 0 only after all hooks are
  installed/current and `core.hooksPath` is set; refusals documented.
- **`lib.sh`** - **Unguarded source of `agent-kit.conf`.** `load_conf` checks only `[ -f
  agent-kit.conf ]` at 5-8 (exit 2 if missing) and then sources `. ./agent-kit.conf` at 18 with no
  readability/parse check; an existing but unreadable or malformed conf can make the source fail
  while the caller continues with defaults. `select_default_base`'s git calls intentionally fall
  back with `|| true` by design. Contract: an unreadable/unloadable conf exits 2 with a reason;
  sourced helpers should document their exit codes.
- **`verify.sh`** - **No error exit contract; unchecked git reads can turn failures into PASS/FAIL
  or empty lists.** Header line 10 documents only 0 PASS and 1 FAIL. Raw git calls: `git diff
  --stat "$BASE"` at 34 (unchecked); `git ls-files --others --exclude-standard -z` in the process
  substitution at 40 (failure yields no untracked files); `git diff --check "$BASE"` at 67
  (failure sets `ws_fail=1`, reported as whitespace FAIL instead of error 2); `git diff --relative
  --name-status --no-renames -z` in the process substitution at 88 (failure hides changed tests);
  `git diff -U0` at 107 (unchecked command substitution); and `git rev-parse`/`git status` at
  145-148 tolerate failures with `|| true`/empty. `new_file_diff`'s comment at 47 says git failure
  is treated like a problem. Contract: an operational git/filesystem failure exits 2 with a
  one-line reason; 1 stays FAIL for actual verify findings; 0 only when all checks ran.
- **`issue-close.sh`** - **none found.** Its arguments, reads, stats and symlink checks go through
  the shared helpers (`issue-text-lib.sh`, `lib.sh` and the Python checker); git failures are
  routed to `die 4` and gh failures to the documented codes (header 109-110). Import/runtime
  failures are caught and turned into the documented refusal path.
- **`issue-comment.sh`** - **none found.** Reads and argument checks are through the helpers; the
  patterns file open is caught (`(OSError, UnicodeDecodeError, re.error)` -> scan refusal/withheld
  output), `mktemp` has a checked fallback and trap, and gh failures map to documented codes
  (38-40).
- **`issue-create.sh`** - **none found.** Argument/file checks and reads go through
  `issue-text-lib.sh`; gh failures exit 1 and scan refusals exit 3 as documented (19-21).
- **`issue-text-lib.sh`** - **none found.** `read_b64` returns failure and its callers check it;
  the file loaders check `stat`/`head`/size/NUL/UTF-8/read results and call `die 2`; the helper
  codes are documented at 50-52.
- **`pr-open.sh`** - **none found.** Argument/file checks go through the helpers; branch git
  checks are guarded and route refusals to `die 4`, and gh failures map to 35-38.
- **`scan-issue-body.sh`** - **none found.** Pattern/file reads are checked for missing/unreadable/
  too large/NUL/invalid UTF-8/grep failure before scanning; the `while ... done < "$patterns"` at
  88 runs only after those checks. Contract 12-21. It calls `load_conf` (line 46), which inherits
  `lib.sh`'s unreadable-source caveat.

## C4. `kit-manifest.kit_files` silent skip and its callers

### Where the skip happens

In `agent-kit/scripts/kit-manifest.py`, `def kit_files` (lines 75-105) walks with
`os.walk(kit, followlinks=False)` at line 80 and passes no `onerror` callback. Python's `os.walk`
silently ignores an `OSError` from listing a subdirectory when `onerror` is `None`, so the
subdirectory and every file below it disappear from the returned dict. The code only checks
symlinks on directory entries (85-86) and files (93-94); there is no detection of an unreadable
folder and no error is added to `found`. Raw `open` (68), `lstat` (71, 92), `is_dir`/`is_symlink`
(77) can additionally raise `OSError` that the CLI catches at 124-128 but imported callers receive
raw.

### Callers that depend on it

- **`kit-check.py`** calls `kit_manifest.kit_files(kit)` at 182-185 inside `except
  kit_manifest.KitError` only. A raised `OSError` escapes as a traceback, exit 1 (C3). The silent
  skip returns a partial `current`: files recorded in the manifest but omitted from `current` are
  printed as `missing ...` (lines 201-209), and `kit-check` exits 1 (the drift code) instead of
  exit 2. It also inherits the non-UTF-8 check at 99-100, which now refuses before printing.
- **`kit-compare.py`** calls `kit_manifest.kit_files` for both roots at 118-119 inside `except
  (KitError, OSError)` (120-121). Raised errors correctly become exit 2, but when `kit_files`
  silently omits an unreadable folder it receives partial trees and can print
  `kit-compare: identical` with exit 0.
- **`kit-feedback.py`** (`kit_file_diff`, 264-270) calls `kit_files` on `project_kit` and
  `reference` inside `except (KitError, OSError)` at 266-270. A partial project tree makes the
  diff report a file that exists only behind the unreadable folder as `missing`, even when the
  reference has it; `build_bundle` puts that line in `## Kit files that differ` at 324-326 and
  exits 0. This is the reverse-import case from comment [5].1 and [6].4.
- **`kit-baseline.py`** (`live_blobs`, 113-122) also consumes `kit_files` inside `except
  (KitError, OSError)`; a skipped folder makes its live blob set incomplete and can affect
  baseline candidates silently. It is an additional caller beyond the three C4 names.

### Demonstration: `kit-compare` prints "identical" for an unreadable tree

The demonstration is `.scratch/c4-demo-141.py`, run from the repository root with:

```
python3 -B .scratch/c4-demo-141.py
```

It writes only under a fresh `.scratch/c4-demo-141-run/` (it refuses to run if that folder already
exists) and never uses `chmod`; it patches `os.scandir` to raise
`PermissionError(13, "Permission denied", path)` for one target directory, simulating an unreadable
folder. The steps it performed:

1. Created tree A with `a.txt` and `sub/only-in-a.txt`, and tree B with only `a.txt` (both under
   `.scratch/c4-demo-141-run/`).
2. Patched `os.scandir` so a listing of `A/sub` raises `PermissionError`.
3. Called `kit_manifest.kit_files(A)`: printed `tree A keys: ['a.txt']` (the file inside `sub` is
   silently absent, no error).
4. Ran `kit-compare.main(["A", "B"])` from `.scratch/c4-demo-141-run/` with the same patch. It
   printed `unchanged a.txt` and `kit-compare: identical`, and returned exit code 0.
5. For the reverse import, created `.scratch/c4-demo-141-run/rev/project/kit/` with `a.txt`,
   `sub/f.txt` and `installed-files.txt`, and a `reference/` kit with `a.txt` and `sub/f.txt`. It
   ran `kit-feedback.main(["project", "reference"])` from `rev/` with `os.scandir` patched for
   `project/kit/sub`. It printed exit code 0 and wrote
   `.scratch/c4-demo-141-run/rev/.scratch/kit-feedback-20261224T081621Z/bundle.md`; its changed-kit
   line is `missing sub/f.txt` (shown in the bundle read by this audit), even though the file exists
   in the project kit.

### Contract a fix should meet

- `kit_files` must fail closed: pass an `onerror` callback to `os.walk` (or walk with its own
  `scandir` loop) that turns any `OSError`/`PermissionError` into a `KitError` naming the relative
  folder, so no partial dict is ever returned. Keep the existing refusal checks for symlinks,
  non-regular files, invalid UTF-8, control/invisible characters, and the exclusions for
  `MANIFEST.sha256`, `__pycache__` and `*.pyc`.
- Every caller (`kit-check`, `kit-compare`, `kit-feedback`, `kit-baseline`) must catch
  `(KitError, OSError)` and exit 2 with one-line `kit-compare:`/`kit-check:`/`kit-feedback:`/
  `kit-baseline:` reason, with nothing compared and no bundle written; `kit-check` currently catches
  only `KitError` at 184 and must widen. `kit-compare` must not print `identical`, and `kit-feedback`
  must not write a bundle, after any incomplete scan.
- Tests must patch `os.scandir`, `os.walk`, `os.lstat` or `open` to raise `PermissionError` /
  `OSError` (never `chmod`, since the sandbox runs as root), cover both roots of a comparison and
  the project/reference sides of the reverse import, and assert exit 2 with no output/bundle for
  each caller; add a regression test that an unreadable subfolder is not skipped.

## C5. Accounting for every filesystem-failure item in the issue's comments

Status is at `8887aba` unless stated. "Fixed" means the item was addressed by a later change already
in this commit; "Still present" means the code or behavior described is still there; "Out of audit"
means it is outside this investigation with the reason given. Every enumerated item and note in the
`Orchestrator:` comments up to 2026-11-23 is listed, plus the later 2026-12-23 note [13] so nothing
is lost. Comments [0], [10], [11] and [12] raise no new filesystem-failure items; [10] is the
backlog review (process only), and [13] is accounted for at the end.

### Comment [1], 2026-11-04T05:05:29Z (#114 QA launch 2)

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1a | `kit-manifest.py` is outside `fs()` routing and outside the guard test; raw `is_symlink`, `is_dir`, `lstat`, `open` calls | **Still present** | Raw calls at `kit-manifest.py` 68, 71, 77, 80, 85, 92; `tests/test_kit_fs_errors.py:375` lists only three scripts. C3/C4. |
| 1b | `kit-check` exits 1 with a `PermissionError` traceback on an unreadable kit file because it catches only `KitError` | **Still present** | `kit-check.py` 182-185 catches `kit_manifest.KitError` only; raw `OSError` from `kit_files` escapes. C3 entry. |
| 1c | `kit_files` silently skips an unreadable subfolder, so `kit-compare` can print `identical` | **Still present** | `kit-manifest.py:80` `os.walk` has no `onerror`; demo in C4 prints `identical`, exit 0. |
| 2 | `kit-check` prints a non-UTF-8 kit file name with `print(f"{state} {rel}")`; under strict stdout it raises `UnicodeEncodeError` after partial output, exit 1; `kit-compare` already refuses such names | **Fixed** (for non-UTF-8 names) | `kit_files` now refuses any `Cs` (lone surrogate from invalid UTF-8) at `kit-manifest.py:99-100`; `kit-check` catches `KitError` at 184 and exits 2; probe `check-non-utf8-name` returned `rc=2` with `kit-check: a kit file name is not valid UTF-8: 'b\udcff'`. The separate valid non-ASCII strict-stdout case is still present (row [3].2). |
| also | The guard test covers only its listed files, and its self-test did not run the real matcher; consider one guard for every script | **Still present** | `tests/test_kit_fs_errors.py:366-407`: `FILES` line 375 is three scripts; self-test 402-407 re-implements the matcher on a hardcoded snippet instead of calling `self.calls()`. C6. |

### Comment [2], 2026-11-04T05:08:55Z

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | `kit-check` exits 1 with a `PermissionError` traceback on an unreadable kit file; `kit-compare` already catches `(KitError, OSError)` | **Still present** for `kit-check` | Same as [1].1b: `kit-check.py:182-185`; `kit-compare.py:117-121` catch is present. |
| 2 | Guard covers only three scripts; self-test re-implements the matcher instead of running `calls()` | **Still present** | Same as [1] "also": `tests/test_kit_fs_errors.py:375`, 402-407. |
| 3 | Three docstrings (`kit-map.py`, `kit-check.py`, `kit-compare.py`) say "a crash never exits 1"; false until item 1 is fixed | **Still present** | `kit-check.py:42-43` and `kit-compare.py:31` are false at this commit (uncaught `OSError` / strict stdout); `kit-map.py:21-23` claims all three scripts route every file call through `fs()`, which `kit-check`/`kit-compare` loading `kit-manifest` violates, and its `fs()` docstring 82-84 is stale. |
| 4 | The `UnicodeEncodeError` and silent-skip items already added above | **Still present** (silent skip and valid non-ASCII case), non-UTF-8 name fixed | Cross-reference [1].1c, [1].2 and [3].2. |

### Comment [3], 2026-11-04T05:32:06Z

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | Import-time load failures: `kit-check.py` (~62), `kit-compare.py` (59) and `kit-manifest.py` sibling loads die with uncaught `FileNotFoundError`, traceback exit 1; evaluate an import guard that exits 2, its cost, and whether a test should cover it | **Still present** | Raw module loads in `kit-check.py:58-66`, `kit-compare.py:51-59`, `kit-feedback.py:62-70`, `kit-baseline.py:65-72`, `check-format.py:80-83`, `decisions.py:66-69`, `doc-words.py:107-116`, `findings.py:56-65`, `issue-hash.py:50-51`, `next.py:80-96`, `permission-report.py:31-32`, `route-findings.py:46-49`, `sweep-due.py:36-37`. Answer: a small import guard that reports exit 2 is worth its low cost (it changes a misleading exit 1 to an error, and is testable by mocking/moving a sibling in a `.scratch` copy); it is proposed in C7 #5, with tests in #6. |
| 2 | Valid non-ASCII names under strict stdout (`PYTHONIOENCODING=ascii:strict`) give `UnicodeEncodeError` in `kit-check` and `kit-compare`; check every script that prints a path | **Still present** | Probe `compare-strict-ascii` and `check-strict-ascii` both returned `rc=1` with `UnicodeEncodeError` at `kit-compare.py:143` and `kit-check.py:209` respectively. The same direct `print` pattern exists in path-reporting scripts (for example `kit-map.py:341-353` report lines, `doc-words.py:624`, `permission-report.py`, `dup-report.py`); no shared stdout encoding guard exists. Proposed in C7 #9. |
| 3 | `make` reports any non-zero script exit as rc 2, so `make kit-compare` with differences shows rc 2 while the script exits 1; say whether the exit-code contract is for make targets or the scripts | **Still present as make behavior** | `make` itself maps any non-zero recipe status to 2; no make-target exit-code contract is documented. Contracts are stated per script (C2); `kit-compare.py:28` documents script code 1 for differences, while `make kit-compare` shows 2. Proposed as a light documentation decision in C7 #12. |

### Comment [4], 2026-11-04T06:02:31Z

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | FIFO at `agent-kit.conf` or kit `MANIFEST.sha256` makes `kit-check` hang: `kit_map.read_utf8` does `read_bytes()` with no regular-file check; socket exits 2; check every reader for FIFO/socket/device | **Still present** | Probe `fifo-conf` and `fifo-manifest` both `TIMEOUT` (5 s subprocess timeout; 2 s in probe) with `kit-check`; socket-manifest returned `rc=2` (`cannot read the manifest ... No such device or address`). `kit-map.py:104-110` reads bytes without `is_file`; other readers with no regular-file check include `settings.py:262,483`, `github_api.py:61`, `permission-report.py:95`, `permission_log_lib.py:21`, `check-claims.py`, `doc-words.py`, `findings.py`. Proposed in C7 #3. |
| 2 | `scan_text` compares `splitlines()`, so CRLF or no final newline reports `unchanged` (exit 0) although bytes differ; BOM reports drift; `kit-compare` calls it `modified`; should `unchanged` be byte-exact? | **Still present** | `kit-map.py:252` `kit_text.splitlines(), installed_text.splitlines()` drops line endings and final newline; probe `scan-text-bytes` returned `findings: 0`, `hashes-equal: False` for `a\nb\n` vs `a\r\nb\r\n`. Answer: the manifest and `kit-check`'s pristine comparison are byte-exact (SHA-256), so `unchanged` should mean byte-exact unless an `allowed` rule explicitly changes the line model; the current text comparison violates that. Proposed decision/fix in C7 #9. |
| 3 | Bidi/zero-width (Unicode Cf) characters in a map install path print raw in the report line; exit code cannot be hidden | **Still present** | `kit-map.py` `CONTROL` at line 72 does not include Cf; `parse_map` at 181 checks only `CONTROL`; `report_lines` at 341-353 prints `report.install` raw; `kit-check.py:212-214` and `kit-feedback.py:319-331` also render these paths; `kit-manifest.py` refuses Cf names at 101-103, so map data has a separate gap. Proposed in C7 #7/#9. |
| 4 | A `KIT_DIR` reached through a symlinked parent folder is accepted, so kit files are read from outside the repo (read-only; same as old code) | **Still present** | Probe `check-symlink-parent` with `KIT_DIR="lnk/kit"` and `lnk` a symlink returned `rc=0` (`unchanged a.txt`, no claim). `kit-check.py:115-117` validates only plain/relative components, not symlinks; `kit-feedback.py:184` checks only the final component; `kit-compare.py:84-88` and `kit-baseline.py:89` check each component. Treat once for every `KIT_DIR` consumer in C7 #8. |
| 5 | stdout on `/dev/full` exits 120, not 1 | **Still present (reasoned, not run)** | Not demonstrated: writing to `/dev/full` is outside `.scratch/`, and the issue's write boundary says not to run a demonstration that writes outside `.scratch/`. Reasoned from CPython's exit: an unhandled stdout flush `ENOSPC`/`OSError` at shutdown exits 120; scripts do not catch flush errors (only `dup-report.py:214-220` catches `BrokenPipeError` and redirects, not `ENOSPC`). Proposed output-contract cleanup in C7 #9. |
| 6 | No size cap: 60,000 map entries took 11 s; a 300,000-line manifest took 33 s | **Still present (code-inspected; timings from comment)** | No size/count limit is present in `kit-map.py` parsing, `kit-check.py` manifest reading, or the other readers; they read full files/lines into memory. The cited timings are from the QA comment; this audit did not re-run the large timing cases. Proposed in C7 #3. |
| process | Process note on the old Heavy second-launch wording | **Out of audit** | Out of scope by the issue's Out-of-scope section: #199 (03a) answered the process question with the patchwork guard (`agent-kit/team/software-engineer.md`, Patchwork guard) and the impact-and-scope rule (`agent-kit/procedures/formats.md`, Scope; `agent-kit/team/qa-engineer.md`). This record proposes no process text. |

### Comment [5], 2026-11-04T06:53:08Z (#116 QA)

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | `kit_manifest.kit_files()` uses raw `os.walk`/stats and skips an unreadable subfolder silently; reverse import gives exit 0 and false bundle line `missing sub/f.txt`; rank this above the others; `kit-check`/`kit-compare` probably share it | **Still present**, ranked first in C7 | C4 demo confirms `kit_files` partial tree, `kit-compare` prints `identical` exit 0, and `kit-feedback` exits 0 with `missing sub/f.txt` in the bundle. `kit-check` shares the partial tree and reports drift; `kit-baseline` also calls it. |
| 2 | A bundle folder made in the same second as another gives a misleading `cannot read ...: File exists` message | **Fixed** (message wording); collision behavior remains | Probe `bundle-same-second` (fixed timestamp via `time.strftime`) gave `first=0 second=2` with `kit-feedback: cannot create the bundle folder (File exists); nothing written`; the misleading `cannot read ...` wording is gone at `kit-feedback.py:388`, which uses `_fs(out.mkdir, failed="cannot create the bundle folder")`. It still refuses a same-second collision with exit 2 rather than making a unique folder; proposed as a separate bundle edge-case decision in C7 #11. |
| 3 | A kit file name such as `## Changed installed file: x.md` forges a heading in the bundle's changed-files list; check every script that writes a name into Markdown or a report | **Still present** | `kit-feedback.py:324-326` writes `f"{state} {rel}"` and 331 writes `## Changed installed file: {report.install}` without escaping; `kit-map.py:341-353` report lines and `kit-check.py:209`/`kit-compare.py:143` print raw names. `kit-manifest.py:101-103` refuses control/invisible characters but ordinary Markdown syntax in a name is accepted. Proposed in C7 #7. |
| 4 | Changed kit files are listed in the bundle but not copied; check against Decision record item 5 whether listing meets it | **Still present; decision question** | `kit-feedback.py` `build_bundle` at 325-326 lists changed kit files only; the docstring lines 17-18 says "the two-way kit-file list", and the loop writing file bodies at 328-358 covers only changed `repo` installed files. Decision record item 5 (`_docs/decisions/091-installed-file-map.md:12`) says the bundle holds "changed installed files plus changed kit files, with the local-marker lines stripped"; it does not explicitly say kit-file contents are copied. Whether listing meets item 5 needs the PM/human to decide (proposed in C7 #11). |
| 5 | QA did not run the reverse import against the real `vuln-triage/` kit copies; propose a read-only trial into `.scratch/` | **Out of audit (proposal)** | Not a script defect and not a code audit item; a read-only trial under `.scratch/` is a cheap follow-up, proposed in C7 #13. |

### Comment [6], 2026-11-04T07:04:08Z (#116 QA launch 2)

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | `KIT_DIR` is checked only on its last component; `KIT_DIR="lnk/kit"` with `lnk` a symlink reads outside the project; same gap as [4].4; treat once for every script taking `KIT_DIR` | **Still present** | Same evidence as [4].4: probe `check-symlink-parent` `rc=0`; `kit-check.py:115-117`, `kit-feedback.py:184`, and shell conf consumers inherit the gap. Proposed once in C7 #8. |
| 2 | `KIT_DIR="."` makes reverse import list every project file name as `added`; names only, no contents; say whether root=project should be refused | **Still present** | Probe `feedback-dot-kit-dir` returned `rc=0` and bundle additions `['added agent-kit.conf', 'added extra.txt']`; files are not copied, but every project file name is listed. Recommend refusing a kit root that is the project root itself (and documenting it) in C7 #11/#8. |
| 3 | A body line of three backticks closes the Markdown fence of the bundle early (markdown only, no privacy effect); same class as forged heading | **Still present** | `kit-feedback.py:351-358` appends raw `body_lines`/`body.splitlines()` inside a fixed ``` fence; a body line containing ``` closes it. No confidentiality leak, but rendering is wrong; proposed in C7 #7. |
| 4 | An unreadable kit subfolder gives exit 0 with an empty list (the `kit_files` gap already listed) | **Still present** | Same as [1].1c and [5].1; C4 demo covers the empty/partial tree and the false `missing` line. |
| 5 | Installed-file baseline in reverse import is the project's own kit copy; reference kit is used only for kit-file list; Decision record item 5 does not say which kit installed files are compared with; record should say which was intended | **Still present as ambiguity; intended reading stated here** | Code: `kit-feedback.py:312` calls `installed_report(project_kit, project)`, which uses `kit_map.scan_installed(project_kit, project)` (256-261; the project's `KIT_DIR` map and installed files); the reference kit supplies the trusted map/rules at 288-311 and the kit-file diff at 313. Decision record item 5 (`_docs/decisions/091-installed-file-map.md:12`) says `kit-check` reports drift against the kit copy and reverse import bundles changed installed files plus changed kit files, without naming which kit copy. Intended reading: installed files are compared against the project's own kit copy (the copy the project runs and `kit-check` checks), while the reference kit is trusted policy/map and the kit-file comparison basis. Confirm and record this explicitly; proposed in C7 #11. |

### Comment [7], 2026-11-04T10:24:36Z (#116 QA re-check)

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | `kit-feedback.py`'s error scrub rewrites path-like text after a space, so `A/.Git /x` shows as `A/.Git <path>`; cosmetic, no leak | **Still present** | `kit-feedback.py:137` `_ABS_PATH = re.compile(r"(?<![\w.~/>-])/[\w.@+~/-]+")` and `_scrub` 160-164 substitute `<path>` after a space; does not leak, but loses text. Proposed in C7 #11. |

### Comment [8], 2026-11-04T10:55:57Z (PM, #31 QA)

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | A directory at `MANIFEST.sha256.tmp` crashes the generator with a traceback; `write_text` and `os.replace` are outside the `try`; `IsADirectoryError` exits 1 instead of the usual "nothing written" exit 2; move write/replace inside `try` and clean up temp | **Still present** | `kit-manifest.py:131-132` are outside the `try` at 124-128; probe `manifest-tmpdir` returned `rc=1` with `IsADirectoryError` traceback and no cleanup. Proposed in C7 #2. |
| 2 | A FIFO at the kit's `MANIFEST.sha256` hangs `kit-check`; same root as [4].1; earlier `read_text` at old line 100 predates #114 | **Still present** | Probe `fifo-manifest` TIMEOUT; `kit-map.py:106` `read_utf8` reads bytes without a regular-file check; `kit-check.py:138` uses `kit_map.read_utf8`. Same root cause as [4].1; proposed in C7 #3. |
| related | A symlink named `*.pyc`, `__pycache__` or `MANIFEST.sha256` skipped before the symlink test in `kit_files` is a failed #31 criterion, not a filesystem-failure case, so it goes to its own follow-up and stays out of #141 | **Out of audit** | Out of scope as the comment says; at `8887aba` the symlink checks in `kit-manifest.py:83-96` run before the name skips (directory check at 85 before `__pycache__` at 87; file symlink check at 93-94 before `.pyc`/`MANIFEST` at 95). No #141 proposal. |

### Comment [9], 2026-11-20T07:37:57Z (#196 note)

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | `tests/test_kit_fs_errors.py` `OtherExceptionsTest.test_a_real_symlink_loop_in_resolve_is_a_map_error` (added by #114) fails on Python 3.13; `Path.resolve()` no longer raises on a symlink loop, so `kit-map`'s `MapError` is never raised; `make verify` red and `kit-map` may not report loop as a map error on 3.13; F-196-1; follow-up proposals should include the fix | **Still present at `8887aba`; owned by #311** | Test lines 214-219 still call `kit_map.fs((loop / "x").resolve)` without `strict=True`; #311 (opened for F-196-1) was closed 2026-12-24, after this HEAD, with its fix in tests; comment [13] confirms the kit scripts themselves refuse real loops. This record leaves the test fix to #311 and proposes the remaining 3.12 traceback fixes in C7 #4. |

### Comment [10], 2026-11-23T02:15:17Z (backlog review)

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | Keep the audit; #199 (03a) answered the process question with the patchwork guard, so process text is out of scope | **Out of audit** | No filesystem-failure item; process scope only. Record cites `_docs/planning/kit-1.11/backlog-review-2026-11-23.md` and proposes no process text. |

### Later comment [13], 2026-12-23T13:49:52Z (after the 2026-11-23 cutoff)

| Item | Item from the comment | Status at `8887aba` | Evidence / reason |
| --- | --- | --- | --- |
| 1 | F-196-1 is a test fault, not a kit fault; `Path.resolve()` raises on a loop on 3.12, on 3.13 only with `strict=True`; `kit-map`, `kit-compare` and `kit-check` refuse a real loop with their own checks, exit 2 and a one-line reason on both versions; test fix owned by #311 | **Out of audit (owned by #311); confirmed for kit scripts** | Test lines 214-219 still old at `8887aba`; `#311` is closed and owns the test fix. Probe `claims-loop` and `feedback-loop-*` are separate remaining tracebacks below. |
| 2 | Correct `kit_map.fs()` docstring: says `Path.resolve()` raises `OSError` on a loop after 3.12; true only for strict resolve | **Still present** | `kit-map.py:82-84` still says that; proposed in C7 #4. |
| 3 | Two tracebacks on Python 3.12: `kit-feedback.py` with a loop as either root, and `check-claims.py --kit` with a loop end in `RuntimeError` traceback and exit 1 | **Still present** | Probe (`python 3.12.16`): `feedback-loop-project` `rc=1`, `feedback-loop-reference` `rc=1`, `claims-loop` `rc=1`, all `RuntimeError: Symlink loop from ...`. Also reasoned code sites `doc-words.py:614` and `dup-report.py:56` call `Path.resolve()` without catching `RuntimeError`; proposed in C7 #4. |

### Overlap check for #85 and #87

- **#85** (closed, "Claude Code permission logger: refuse a symlinked log folder or log file
  (follow-up to #36 QA)") was a local fix in `log_permission.py` for a symlinked log path, while
  `permission-report.py` and `permission-logs-prune.py` already refused symlinks. It shares the same
  root-cause class as this audit: filesystem path validation done spot by spot in each script, so
  the next caller or path has to be fixed again. It is a prior spot fix in the class, not a
  duplicate of this audit; this record cites it as evidence for the shared-helper question (C6).
  Its own fix is now inside the audited `log_permission.py`, which currently catches all failures
  and always exits 0 (C3).
- **#87** (closed, "Kit scan: refuse Unicode line separators, bidi overrides and other invisible
  characters in kit file names (follow-up to #73 QA)") did **not** share the filesystem-failure
  root cause: it was a name-character validation bug, fixed centrally in `kit-manifest.py`'s
  `CONTROL`/`_RefusedName` used by the shared `kit_files` (and its follow-up is reflected at
  `kit-manifest.py:39-58,99-103`). It shares the broader theme of treating names as data, but not
  the unguarded-call/exit-code root cause of #141.
- Other overlap named in the issue body: #114 is the evidence source (its fixes stay there); #31
  and #7 consume `kit-check` output; #63 (closed) issue wrappers are in the audit set; #192 is
  merged install-guide work with no audit overlap; #311 (closed) owns the F-196-1 test fix.

## C6. Would one shared helper or one guard test end the spot-by-spot fixing?

### Answer

**Neither one alone ends spot-by-spot fixing; both are needed, plus targeted fixes for semantic
failures that raise no exception.** Using the `kit_map.fs()` pattern as the one shared helper is
the right foundation for Python: it catches `(OSError, RuntimeError, ValueError)` and turns each
into a typed error that can be printed as exit 2 with a one-line reason. Routing every Python
script and hook through it fixes the traceback/exit-1 class for calls that raise. But a helper alone
does not prevent a future raw call, does not cover the 13 shell scripts, and does not catch
conditions that are not exceptions: `os.walk` without `onerror` swallows an unreadable folder and
returns a partial result; a FIFO blocks in `read_bytes`/`read_text` instead of raising; strict
stdout raises `UnicodeEncodeError` in printing rather than filesystem code; `splitlines()`
silently makes a byte difference look unchanged; Markdown escaping and KIT_DIR path-component checks
are separate; and `verify_on_stop.py`/`log_permission.py` have hook-specific contracts (block exit
2 versus observe-only exit 0). One guard test alone would catch new raw calls only if it is
complete and enforced, but it does not fix the existing sites, silent skips, hangs, wrong exit
codes or shell behavior; and an AST guard alone cannot prove exit-code behavior.

The right combination is: (a) one shared filesystem-error helper (the `kit_map.fs()` pattern,
extracted or reused) across all Python scripts/hooks, with callers handling typed errors and exit
2; (b) one guard/test layer that covers every audited script and hook, keeps the static raw-call
check complete, exercises calls with injected errors (patched `PermissionError` or the call's own
error, never `chmod`), and asserts exit codes and no partial output; (c) targeted contract fixes
for the non-exception gaps (silent skip, FIFO/socket/device, byte-exactness, encoding, KIT_DIR,
Markdown, shell exit codes). This is why C7 separates the shared-helper work from the guard work
and the targeted fixes.

### Cost of one shared helper (the `kit_map.fs()` pattern)

- **Files touched:** roughly **20-22 of the 25 audited Python files** need call-site routing or
  import-load guards: `check-claims.py`, `check-format.py`, `decisions.py`, `doc-words.py`,
  `dup-report.py`, `findings.py`, `github_api.py`, `issue-hash.py`, `kit-baseline.py`, `kit-check.py`,
  `kit-compare.py`, `kit-feedback.py`, `kit-manifest.py`, `kit-map.py` (helper/docstring/FIFO),
  `next.py`, `permission-logs-prune.py`, `permission-report.py`, `permission_log_lib.py`,
  `route-findings.py`, `settings.py`, `sweep-due.py`, and `verify_on_stop.py`; `guard_git.py` and
  `issue_record.py` have no direct filesystem calls, and `log_permission.py` already catches its
  calls and must stay observe-only exit 0. If the helper is extracted to a new shared module rather
  than living in `kit-map.py`, add that module plus the kit docs that inventory scripts
  (`agent-kit/README.md`, `agent-kit/blueprints.md`, and any claims/doc changes `make test` checks).
  The **13 shell scripts** are not covered by a Python helper: `bootstrap-project.sh`,
  `check-staged.sh`, `check-tier.sh`, `install-hooks.sh`, `lib.sh`, `verify.sh` and the issue
  wrappers/helpers need separate exit-code and checked-command work (about 7-8 shell files change
  behavior; all 13 need contract review/headers).
- **Tests added:** an injected-error case for every call-site family and root (read/open, stat/
  is_file/is_dir/exists, resolve/loop, iterdir/glob/rglob, `os.walk` onerror/silent skip, write/
  replace/cleanup, import/sibling load), plus tests for the new shared helper and its error
  mapping; on the order of **dozens of new cases (roughly 50-100 test methods/subtests)** across the
  affected script test files, not counting shell tests. The existing `tests/test_kit_fs_errors.py`
  already has per-site classes for three scripts; extending that pattern to the rest is the bulk of
  the work.
- **Live effect:** `agent-kit/scripts/` and `agent-kit/claude-code/hooks/` run **live from the
  working tree**. Editing them changes `make verify` (tests, `check-claims.py`, `verify.sh` itself),
  the pre-commit checks (`agent-kit/scripts/check-staged.sh` via `.githooks/pre-commit`/installed
  hooks), and the Claude Code guards (`agent-kit/claude-code/hooks/guard_git.py`,
  `verify_on_stop.py`, `log_permission.py`) for the very change being made. A regression in the
  helper or a guard can block commits, alter agent tool calls or change the session's hook behavior;
  hook changes must preserve exit 0 observe-only and fail-closed guard semantics.

### Limits of the existing guard `tests/test_kit_fs_errors.py` (`NoRawFilesystemCallTest`)

- `FILES` at line 375 is only `("kit-map.py", "kit-check.py", "kit-compare.py")`; it does not read
  `kit-manifest.py` (the source of the raw calls and silent skip), the other 19 Python scripts, the
  3 hooks, or any shell script.
- `calls()` at 377-393 is a syntactic AST scan for direct `Call` nodes on named methods/functions.
  It cannot see calls inside a helper that is not routed, runtime behavior, `os.walk`'s
  `onerror` being omitted, FIFO blocking, stdout encoding, or exit codes.
- Its self-test `test_the_guard_sees_a_direct_call` at 402-407 re-implements the matcher on a
  hardcoded snippet (`tree = ast.parse("def f(p):\n return p.is_file()\n")`) instead of calling
  `self.calls()`, so a bug in `calls()` could make the main guard pass everything while the
  self-test still passes; it does not prove the guard fails.
- It has no injected-error behavioral tests for the uncovered scripts and no assertions on exit
  codes or partial output; those exist only for the three scripts in other test classes in the
  same file. `OtherExceptionsTest.test_a_real_symlink_loop_in_resolve_is_a_map_error` at 214-219 is
  also the stale Python 3.13 test owned by #311.

## C8 write boundary and demonstration limits

This record is the only tracked file added by this issue. No file under `agent-kit/` or `tests/`
changes. The two demonstration scripts and their outputs live under `.scratch/`
(`.scratch/c4-demo-141.py`, `.scratch/c4-demo-141-run/`, `.scratch/probe-141.py`,
`.scratch/probe-141-run2/`, plus working notes); they were run with `python3 -B` and
`sys.dont_write_bytecode = True`, and wrote only inside fresh folders under `.scratch/`. No `chmod`
was run anywhere. A demonstration that would write outside `.scratch/` (stdout on `/dev/full`) was
not run; the record reasons about it from code and CPython behavior instead, as C8 permits. Before
the record's commit, `git status --short` lists only the new record file as untracked; after its
commit, `git status --short` and `git diff --stat` show nothing, because the commit contains only
`_docs/records/2026-12-24-filesystem-failure-audit.md`.

## C7. Proposed follow-up issues (numbered, none filed; waiting for the human)

Each proposal is unfiled by this issue. Checked against `gh issue list --state open --json
number,title --limit 100` on 2026-12-24: none of the proposed titles below exists as an open issue
(the only related open issue is #141 itself, this audit).

1. **Make `kit-manifest.kit_files` refuse unreadable folders and unify its callers' errors**
   - **Goal:** Make `kit_files` raise on any unreadable folder/file (no `os.walk` silent skip), have `kit-check`, `kit-compare`, `kit-feedback` and `kit-baseline` catch and exit 2 with a one-line reason and no partial output/bundle, and correct the stale "every file call goes through `kit_map.fs()` / a crash never exits 1" docstrings.
   - **Proposed tier:** standard
   - **Expected paths:** `agent-kit/scripts/kit-manifest.py`, `agent-kit/scripts/kit-check.py`, `agent-kit/scripts/kit-compare.py`, `agent-kit/scripts/kit-feedback.py`, `agent-kit/scripts/kit-baseline.py`, `tests/test_kit_fs_errors.py`, `tests/test_kit_manifest.py`, `tests/test_kit_compare.py`, `tests/test_kit_feedback.py`
   - **Evidence:** C4; C3 entries for those scripts; comments [1].1a-1c, [2].1/2.3, [5].1/5.4, [6].4, [8].2.

2. **Return exit 2 when `kit-manifest.py` cannot write or replace the manifest and clean its temp file**
   - **Goal:** Move `temporary.write_text` and `os.replace` into the error-handling path so a directory/symlink/permission failure prints `kit-manifest: ...; nothing written` and exits 2, removes the temp file, and adds a mocked-write test.
   - **Proposed tier:** light
   - **Expected paths:** `agent-kit/scripts/kit-manifest.py`, `tests/test_kit_manifest.py`
   - **Evidence:** C3 `kit-manifest.py:131-132`; comment [8].1; probe `manifest-tmpdir` (`IsADirectoryError`, exit 1).

3. **Guard every script reader against FIFOs, sockets, devices and unbounded input**
   - **Goal:** Check that each path is a regular file before reading (or open non-blocking and fstat) and add or document size/count limits so a FIFO/device never hangs a script and large inputs are bounded.
   - **Proposed tier:** standard
   - **Expected paths:** `agent-kit/scripts/kit-map.py`, `agent-kit/scripts/kit-check.py`, `agent-kit/scripts/settings.py`, `agent-kit/scripts/github_api.py`, `agent-kit/scripts/permission-report.py`, `agent-kit/scripts/permission_log_lib.py`, `agent-kit/scripts/check-claims.py`, `agent-kit/scripts/doc-words.py`, `agent-kit/scripts/findings.py`, related tests
   - **Evidence:** C3 notes; comments [4].1, [4].6, [8].2; probes `fifo-conf`/`fifo-manifest` TIMEOUT, `socket-manifest` exit 2.

4. **Catch Python 3.12 symlink-loop `RuntimeError` in the remaining scripts and correct the `kit_map.fs()` docstring**
   - **Goal:** Wrap `Path.resolve()` loops in `kit-feedback.py`, `check-claims.py`, `doc-words.py` and `dup-report.py` (and any other resolve caller) as exit 2 one-line errors, and fix `kit-map.py:82-84` to say strict resolve raises `OSError` after 3.12; leave the #311 test fix to #311.
   - **Proposed tier:** standard
   - **Expected paths:** `agent-kit/scripts/kit-map.py`, `agent-kit/scripts/kit-feedback.py`, `agent-kit/scripts/check-claims.py`, `agent-kit/scripts/doc-words.py`, `agent-kit/scripts/dup-report.py`, tests for those scripts
   - **Evidence:** C3 entries; comment [13].2-13.3; comment [9]; probes `feedback-loop-project`, `feedback-loop-reference`, `claims-loop` (all `RuntimeError`, exit 1).

5. **Route all remaining Python scripts and hooks through one filesystem-error helper that exits 2**
   - **Goal:** Extract/reuse the `kit_map.fs()` pattern as one shared helper and route module loads, reads, stats, iterdir/glob/rglob, writes, cleanup and resolve through it in every audited Python script/hook, preserving explicit non-1 codes where documented.
   - **Proposed tier:** heavy
   - **Expected paths:** the ~20-22 Python scripts/hooks named in C3/C6; `agent-kit/scripts/kit-map.py` or a new shared helper module; kit inventory docs if a new file is added; affected tests
   - **Evidence:** C3; C6; comment [3].1 (import guard cost answer); comment [13].3.

6. **Extend the filesystem-call guard to every script and hook and make its self-test call the real matcher**
   - **Goal:** Cover all audited Python scripts/hooks (and add shell checks) in `NoRawFilesystemCallTest`, make the self-test run `self.calls()` on a snippet rather than reimplementing the matcher, and add injected-error behavioral tests (patched `PermissionError`/call error, never `chmod`) asserting exit 2 and no partial output.
   - **Proposed tier:** heavy
   - **Expected paths:** `tests/test_kit_fs_errors.py`, new/extended test files for audited scripts and hooks, `agent-kit/scripts/` and `agent-kit/claude-code/hooks/` only as needed for call sites
   - **Evidence:** C6; comments [1] "also", [2].2, [3].1.

7. **Escape or refuse file names and bodies rendered into `kit-feedback` and report Markdown**
   - **Goal:** Prevent forged Markdown headings and triple-backtick fence breakout when file names/body lines are written into bundles and reports (escape names/bodies or use an unbreakable fence), with tests for `## ...` names and ``` body lines.
   - **Proposed tier:** standard
   - **Expected paths:** `agent-kit/scripts/kit-feedback.py`, `agent-kit/scripts/kit-map.py` (`report_lines`), `agent-kit/scripts/kit-check.py`, `agent-kit/scripts/kit-compare.py`, related tests
   - **Evidence:** C3/C5; comments [5].3, [6].3.

8. **Validate every `KIT_DIR` path component and refuse the project root as `KIT_DIR`**
   - **Goal:** Check each component of `KIT_DIR` for symlinks (not only the last) and reject `KIT_DIR="."` or the project root consistently across Python and shell consumers, with tests.
   - **Proposed tier:** standard
   - **Expected paths:** `agent-kit/scripts/kit-check.py`, `agent-kit/scripts/kit-feedback.py`, `agent-kit/scripts/kit-compare.py`/`kit-baseline.py` (align existing per-component checks), `agent-kit/scripts/lib.sh` and shell `KIT_DIR` consumers (`check-tier.sh`, `scan-issue-body.sh`, etc.), tests
   - **Evidence:** C5 [4].4, [6].1, [6].2; probes `check-symlink-parent` exit 0 and `feedback-dot-kit-dir` bundle additions.

9. **Define the byte-exact contract for `kit-map.scan_text` and make path output safe under strict stdout**
   - **Goal:** Decide and document whether `unchanged` is byte-exact (and implement CRLF/BOM/no-final-newline handling accordingly), and make every path/line print safe under `PYTHONIOENCODING=ascii:strict` (exit 2 with a reason or safe encoding, no traceback or partial output).
   - **Proposed tier:** standard
   - **Expected paths:** `agent-kit/scripts/kit-map.py`, `kit-check.py`, `kit-compare.py`, `check-claims.py`, `doc-words.py`, `dup-report.py`, `permission-report.py`, related tests
   - **Evidence:** C3/C5; comments [1].2, [3].2, [4].2, [4].3, [4].5; probes `scan-text-bytes`, `compare-strict-ascii`, `check-strict-ascii`.

10. **Standardize shell-script filesystem/git failure exit codes and document their contracts**
    - **Goal:** Make the audited shell scripts check git/file commands, report operational failures as exit 2 with a one-line reason (not 0, not a misleading 1), reserve 1 for documented drift/FAIL/tier results, and add header contracts and tests.
    - **Proposed tier:** heavy
    - **Expected paths:** the 13 shell scripts in `agent-kit/scripts/` (especially `bootstrap-project.sh`, `check-staged.sh`, `check-tier.sh`, `install-hooks.sh`, `lib.sh`, `verify.sh`; contract review for `assert-clean.sh` and issue wrappers/helpers), shell tests
    - **Evidence:** C2 shell contract table; C3 shell entries; comment [3].3 (make rc 2 vs script contract).

11. **Fix `kit-feedback` bundle edge cases and settle the Decision-record baseline/copy questions**
    - **Goal:** Make same-second bundle folders unique or clearly refused, refuse `KIT_DIR="."`, narrow the over-broad `_scrub` path regex, and settle/document whether changed kit-file contents are copied and that installed files are compared with the project's own kit copy.
    - **Proposed tier:** standard
    - **Expected paths:** `agent-kit/scripts/kit-feedback.py`, `_docs/decisions/091-installed-file-map.md` (or its follow-up record), `agent-kit/procedures/kit-import.md`, tests
    - **Evidence:** C5 [5].2, [5].4, [5].5, [6].2, [6].5, [7]; probe `bundle-same-second`; `_docs/decisions/091-installed-file-map.md:12`.

12. **Document the make-target versus script exit-code contract**
    - **Goal:** State where the exit-code contract lives (per script, with `make` mapping any non-zero script status to 2) so callers are not surprised by `make kit-compare` returning 2 when the script documents 1 for differences.
    - **Proposed tier:** light
    - **Expected paths:** `agent-kit/README.md` or `agent-kit/procedures/verify.md`/make-target docs, whatever the owner chooses; no script behavior change
    - **Evidence:** comment [3].3; C2 per-script contracts.

13. **Run a read-only reverse-import trial against the real `vuln-triage/` kit copies under `.scratch/`**
    - **Goal:** Run the reverse-import comparison read-only against the real project kit copies into a fresh `.scratch/` folder and record the result, so the human can settle the two-copy question with a real diff.
    - **Proposed tier:** light
    - **Expected paths:** `.scratch/` only (read-only trail record; no code change)
    - **Evidence:** comment [5].5; `_docs/decisions/091-installed-file-map.md`, open question (option 3 chosen).
