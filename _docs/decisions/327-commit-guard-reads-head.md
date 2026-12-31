# Decision: the commit guard reads `agent-kit.conf` and the project folders from HEAD and refuses a hand-set `GIT_DIR`, and the merge-driver race is stated as a limit

Issue #327 (Heavy). The human approved this record with the issue body (the `approved` label, groom-first path, PM record at 4e63428, seen 2026-12-30), copied here from the issue body.

- **Decision:** both guard checks read `agent-kit.conf` and find the project folder from HEAD, and both hooks refuse a hand-set `GIT_DIR` with no work tree. The merge-driver race (F-258-28) is stated as a limit in `agent-kit/blueprints.md` (recommended; the human confirms at approval).
- **Reason:** HEAD is a commit the human already reviewed, so the agent can't change it with an unstaged edit; the same read closes F-258-10 and needs no new hook. The race needs write access to `.git/config`, which `blueprints.md` already counts as bypassing the guard, and it must win a race.
- **Alternatives:**
  - A check of the finished commit that compares it with what the hooks approved: sees the race, but is a further hook with its own tests, and it runs after the commit exists.
  - Read the file from the index: the agent can stage any `agent-kit.conf`.
  - Read the file from `origin/<default branch>`: not present in every clone, and stale on a long branch.
- **Trade-offs:**
  - A change of PROTECTED itself is judged by the old list, so a commit that adds a new protected pattern protects only the commits after it (the file is protected today, so changing it already needs approval).
  - The race stays open, as it was in bf7f62e.
- **Evidence:** #258, F-258-10, F-258-21, F-258-28, F-258-22 (comments 8135294849 and 8154216420); the issue https://github.com/andrew-chung-au/agent-kit/issues/327.

Implementation (the Engineer's choices the record leaves open): `load_guard_conf` in `agent-kit/scripts/lib.sh` is the guard-only loader (`load_conf` is unchanged); with no HEAD, or no `agent-kit.conf` for the folder in HEAD, it calls `load_conf`. Both hooks look for a project folder with `git ls-tree HEAD`, accept only a regular file, and read `KIT_DIR` from the blob. A hand-set `GIT_DIR` is `GIT_DIR` set, no `GIT_WORK_TREE`, no `core.worktree`, and no `.git` entry in the folder the hook runs in. `pre-commit` refuses it whatever `HUMAN_APPROVED` says; `commit-msg` refuses it through `stop`, so the approval it already honours still skips it, and `pre-commit` has refused by then. Hook versions: `pre-commit` 6 to 8 (8 in fix round 2: `has_conf` looks each folder up in HEAD with no cache, F-327-7), `commit-msg` 3 to 4. `pre-merge-commit` needs no change, because it calls `pre-commit`. Cap raises (`procedures/writing-kit-docs.md`, Writing limits; F-327-8): `CHANGELOG.md` 12400 to 12700 and `blueprints.md` 4000 to 4100, because the new changelog entry adds 221 words and the stated merge-driver limit adds 33, which pass the old caps, and each cap is the file's size rounded up to the next 100.
