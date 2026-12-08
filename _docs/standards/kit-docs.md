# Standard: kit docs follow the writing standard

- **Rule:** a change to a kit doc follows `agent-kit/procedures/writing-kit-docs.md`
- **Why:** on #281 the closing rules lived only in the scripts and the orchestrator's memory, so the slips showed only at `make issue-close`
- **When it applies:** every issue that changes a file under `agent-kit/` ending in `.md`
- **Check:** `make test`, and a reading of the Engineer's checklist answers (`read agent-kit/procedures/writing-kit-docs.md`)
- **Added by:** #287
