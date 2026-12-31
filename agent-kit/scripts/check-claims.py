#!/usr/bin/env python3
"""Claims check: fail when the kit's docs promise something the kit doesn't ship.

Doc: `procedures/writing-kit-docs.md`, Checks and grading

Run from the repo root as part of `make test`, or directly:
    python3 -B agent-kit/scripts/check-claims.py [--kit <kit folder>]

It reads every Markdown file under the kit folder (default: the folder above
this script), and the header comments of the scripts in its scripts/ folder,
and nothing outside it. For checks 1 to 3, only inline code spans and fenced
code blocks are read; prose is never a claim. Five checks:

1. Make targets. In code, the target of `make` is the first bare token after
   skipping VAR=value (including GNU Make's dotted special variables such as
   `.SHELLFLAGS=`), options starting with `-`, and the values of options
   that take one (-C, -f, -I, -o, -W and their long forms). A target with a
   placeholder (`<name>-start`) is skipped, as is `make` with no target. The
   known targets are those in templates/Makefile.mk, plus those in any kit
   `*.mk` file the same doc names. The repo's own Makefile is not a source.

2. Kit paths. An inline code span is checked as a path when it starts with a
   kit prefix (templates/, procedures/, scripts/, team/, githooks/,
   environments/, claude-code/, opencode/, agents/, hooks/, agent-kit/,
   _docs/agent-kit/). `agent-kit/<p>` and `_docs/agent-kit/<p>` resolve to the
   kit root; any other path resolves against the doc's folder first, then the
   kit root, and passes if either exists. A trailing `/` must be a directory.
   Spans with `<`, `>`, `*`, `$`, `~`, `...`, `=`, `://` or whitespace are
   skipped as placeholders, globs or commands. A span with `#` is checked only
   when the part before the first `#` ends in `.md` and the anchor is not empty:
   the file must exist and have a heading whose GitHub-style slug (lowercase,
   punctuation other than hyphens removed, spaces turned into hyphens) is the
   anchor; any other span with `#` is skipped. Bare filenames without
   a `/` (such as `settings.json`) are deliberately not checked: the same name
   can mean a kit file or a project file.

3. Blueprints coverage. Every installable path must be named in blueprints.md
   (in backticks or a table cell). Installable means every top-level entry of
   the kit except its own docs (README.md, blueprints.md, environments.md,
   install-and-upgrade.md, CHANGELOG.md, releasing.md, setup.md, process.md, customizing.md), plus every first-level directory with a file in it
   under templates/, scripts/, githooks/, claude-code/, opencode/,
   environments/, procedures/ and team/. A path is covered when blueprints.md
   names it, names a parent directory ending in `/`, or (for a directory)
   names a path inside it. So a directory row covers new files inside it,
   but a new module or first-level directory without a row fails.

4. Section references (#287). A reference is an inline code span naming a
   `.md` path, then a comma, one or more spaces and a section name, outside
   fenced code and outside double-backtick spans: `process.md`, Tiers. A line
   that ends with the path and its comma continues on the next line when that
   line goes on with the paragraph (not blank, a heading, or the start of a
   list item, table row or quote): the two are read as one reference,
   reported at the path's line (#298 C3). A name that starts
   with a letter runs to the first ( ) [ ] ; : . , | " or backtick; one that
   starts lower case is prose, not a reference, only when its first word is
   in PROSE_WORDS (connectives such as `and`, `with`, `then`) and its first two
   words do not begin a heading or bold label of the named file (compared
   without case): `the line rules` beside a heading `The line rule` is a
   reference, so it is resolved and refused (#298 C3). `step` is not a prose
   word: `file.md`, step <n> is a reference. A backticked
   name (`customizing.md`, `SETTING`) is a reference too, matched without
   its backticks, unless it holds a `.` or `/` or a placeholder mark, or a
   comma, `and` or `or` and another backticked name follow it (a list of
   names). A backticked name may also name one table row (#289, row
   references): a row outside fenced code whose first cell is exactly the
   name in backticks. It must match exactly one target in the file, row or
   section: none, or two (two rows, or a row and a heading), is refused with
   the file and line. A plain name never names a row. The path resolves as in check 2,
   except that a path starting `./` or `../` resolves against the doc's folder
   only, and any `.` or `..` segment (nested ones too) is folded; it must be a
   file inside the kit, and a relative path that lands outside the kit is
   skipped as a project file. The section
   must be one of the file's headings or bold run-in labels (a line, or a
   list item, that starts with **...**; a trailing . or : is dropped),
   compared without case, where a name `Fallback: the human pushes` also
   answers to its part before the colon, `Fallback`; or `Lifecycle step <n>` where the file's
   `## Lifecycle` has a numbered item n; or `step <n>` where a heading of the file
   called `Steps` has a numbered item n under it. Refused as well: a reference to the
   file it is written in (within a file, write the section alone), and an
   entry of a role file's Reads list (a team/ doc's `**Reads**` line and the
   list under it) that names a `.md` file without a section, or that holds
   no reference at all (a file name written without backticks). The Reads
   list is read whole or refused, naming the file and line: it runs from the
   label (blank lines may follow it) to the first blank line after an entry,
   or the end of the file, and any line in it that is not a one-line `- `
   entry is refused (a wrapped entry, a `*`, `+` or indented bullet, a line
   straight after the last entry with no blank line between), as are a label
   with no entry under it and a second `**Reads**` label. The label is a
   line that starts at column 1 with `**Reads**` (#289 C9): any other line
   of a team/ doc that holds `**Reads` (an indented label, a list-item label,
   `**Reads:**`, or prose quoting it that way) is refused with the file and
   line, and team/pm.md, team/software-engineer.md or team/qa-engineer.md
   with no label is refused with the file name. Skipped: spans
   with the placeholder marks of check 2, and project files that aren't in
   the kit: `AGENTS.md`, and paths under `_docs/` (other than
   `_docs/agent-kit/`) or starting with `.` (but not `./` or `../`). A name starting
   with a quote is prose, not a reference.

5. Doc lines (#287). A Doc: line is a line of the header comment of a
   scripts/ file (the leading `#` lines of a shell script; the leading `#`
   lines and module docstring of a Python script) that starts `Doc:` after
   any `#` and spaces. It must be exactly `Doc: `<file>.md`, <Section>`, a
   full match: one with no backticked file, or with text after the section
   (even a full stop), is refused with the script and line (#293). A line
   that mentions Doc: later in a sentence is not a Doc: line. Each must
   resolve as in check 4, and that section's prose, outside fenced code, must
   mention the script's file name or `make <target>` for a target whose recipe
   in a templates/*.mk file runs it: a name only inside a fenced block does not
   count, and is refused with the script and line (#298 C7).
   Each script in DOC_REQUIRED, every kit script that enforces a doc rule
   (#289), must have at least one Doc: line when present.

A section is its heading or bold label line through the line before the next
heading of the same or a higher level; a list-item label ends at the next
line indented no deeper than its item; a paragraph label ends at the next
label no deeper than it, or at a blank line followed by a plain paragraph no
deeper than it; `Lifecycle step <n>` and `step <n>` end at the next unindented line.

Prints `doc:line: claim` for each failure and exits 1, or prints one pass line.
A --kit path that is a symlink loop prints one `claims:` line to stderr and exits 2.
Standard library only.
"""
from __future__ import annotations

import argparse
import ast
import errno
import os
import re
import sys
from pathlib import Path

KIT_PREFIXES = (
    "templates/", "procedures/", "scripts/", "team/", "githooks/", "environments/",
    "claude-code/", "opencode/", "codebuddy/", "antigravity/", "agents/", "hooks/", "agent-kit/", "_docs/agent-kit/",
)
ROOT_PREFIXES = ("_docs/agent-kit/", "agent-kit/")
PATH_SKIP = ("<", ">", "*", "$", "~", "...", "=", "://")
MAKE_OPTS_WITH_VALUE = {
    "-C", "-f", "-I", "-o", "-W",
    "--directory", "--file", "--include", "--old-file", "--assume-old",
}
KIT_DOCS = {"README.md", "blueprints.md", "environments.md", "install-and-upgrade.md", "CHANGELOG.md",
            "releasing.md", "setup.md", "process.md", "customizing.md"}
MODULE_DIRS = ("templates", "scripts", "githooks", "claude-code", "opencode", "codebuddy", "antigravity",
               "environments", "procedures", "team")
IGNORED_NAMES = {"__pycache__"}
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING = re.compile(r"^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$")
INLINE = re.compile(r"(`+)(.+?)(?<!`)\1(?!`)")
OPERATORS = re.compile(r"&&|\|\||[;|()`]")
ASSIGNMENT = re.compile(r"^[A-Za-z_.][A-Za-z0-9_.]*=")
TARGET_LINE = re.compile(r"^([^\s:#=][^:#=]*?)\s*::?(?!=)")


def code_lines(text: str):
    """Yield (line number, code text, is_inline) for every code span and fenced line."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        match = FENCE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
            else:
                yield number, line, False
            continue
        if match:
            fence = match.group(1)
            continue
        for span in INLINE.finditer(line):
            yield number, span.group(2).strip(), True


def make_target(tokens):
    """Return the target of a make command given the tokens after `make`, or None."""
    rest = list(tokens)
    while rest:
        token = rest.pop(0)
        if ASSIGNMENT.match(token):
            continue
        if token.startswith("-"):
            if token in MAKE_OPTS_WITH_VALUE and rest:
                rest.pop(0)
            continue
        return token
    return None


def make_claims(code: str):
    """Yield every make target named in one line of code."""
    for segment in OPERATORS.split(code):
        tokens = segment.split()
        for index, token in enumerate(tokens):
            if token != "make":
                continue
            target = make_target(tokens[index + 1:])
            if target and not any(ch in target for ch in "<>*$[]{}\"'"):
                yield target
            break


def makefile_targets(path: Path):
    targets = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(("\t", " ", ".")):
            continue
        match = TARGET_LINE.match(line)
        if match:
            targets.update(t for t in match.group(1).split() if "<" not in t)
    return targets


def resolve(span: str, doc: Path, kit: Path):
    """Return the candidate paths for a kit path span. A span starting `./` or `../` is
    relative to the doc it is written in, so it resolves against the doc's folder only."""
    for prefix in ROOT_PREFIXES:
        if span.startswith(prefix):
            return [kit / span[len(prefix):]]
    if span.startswith(("./", "../")):
        return [doc.parent / span]
    return [doc.parent / span, kit / span]


def relative_path(path: str) -> bool:
    """True when the path has a `.` or `..` segment anywhere (`./x.md`, `../x.md`, `a/../x.md`)."""
    return any(part in (".", "..") for part in path.split("/"))


def kit_candidates(path: str, doc: Path, kit: Path):
    """The candidates of resolve(), with `.` and `..` segments folded, that lie inside the kit."""
    root = os.path.abspath(kit)
    found = []
    for candidate in resolve(path, doc, kit):
        folded = os.path.normpath(os.path.abspath(candidate))
        if folded == root or folded.startswith(root + os.sep):
            found.append(Path(folded))
    return found


def is_kit_path(span: str) -> bool:
    if not span.startswith(KIT_PREFIXES):
        return False
    if any(mark in span for mark in PATH_SKIP):
        return False
    if any(ch.isspace() for ch in span):
        return False
    if "#" in span:
        path, _, anchor = span.partition("#")
        return path.endswith(".md") and bool(anchor) and "#" not in anchor
    return True


def heading_slugs(text: str) -> set:
    """Return the GitHub-style anchor of every heading outside fenced code."""
    slugs, seen, fence = set(), {}, None
    for line in text.splitlines():
        match = FENCE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
            continue
        if match:
            fence = match.group(1)
            continue
        heading = HEADING.match(line)
        if not heading:
            continue
        slug = re.sub(r"[^\w\- ]", "", heading.group(1).lower()).replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        slugs.add(slug if count == 0 else f"{slug}-{count}")
    return slugs


def path_exists(candidate: Path, want_dir: bool) -> bool:
    return candidate.is_dir() if want_dir else candidate.exists()


REF = re.compile(r"`([^`\s]+\.md)`, ([A-Z][^`()\[\];:.,|\"\n]*)")
REF_ANY = re.compile(r"`([^`\s]+\.md)`,[ \t]+(`[^`\n]+`|[A-Za-z][^`()\[\];:.,|\"\n]*)")
# A prose line that ends with `file.md`, and nothing after it: the reference wraps onto the next line.
WRAP_END = re.compile(r"`([^`\s]+\.md)`,[ \t]*$")
# A line that starts a new block, so it never continues the paragraph above it.
NEW_BLOCK = re.compile(r"^\s*(?:[-*+] |\d+[.)] |\||>)")
LIST_GOES_ON = re.compile(r"\s*(?:,|and\b|or\b)\s*`")
# A name starting lower case is prose, not a section, when its first word is one of these.
PROSE_WORDS = frozenset((
    "a", "an", "and", "append-only", "as", "at", "but", "do", "each", "enforced", "for", "from", "if",
    "in", "including", "named", "not", "now", "on", "one", "or", "record", "run", "so", "that",
    "the", "then", "to", "when", "where", "which", "with", "written",
))
DOUBLE_SPAN = re.compile(r"``.*?``")
LABEL = re.compile(r"^( *)([-*+] +|\d+\. +)?\*\*([^*]+?)\*\*")
STEP = re.compile(r"^(\d+)\. ")
LIFECYCLE_REF = re.compile(r"^Lifecycle step (\d+)$")
PROJECT_FILES = ("AGENTS.md",)
# A header line that starts `Doc:` (after `#` and spaces, or in the docstring) is a Doc: line, and
# what follows must be exactly one space and `<file>.md`, <Section> (DOC_FORM, a full match).
DOC_LINE = re.compile(r"^\s*#*\s*Doc:(.*?)\s*$")
DOC_FORM = re.compile(" " + REF.pattern)
# Every kit script that enforces a doc rule (#289 C3's report): each must carry a Doc: line.
DOC_REQUIRED = ("assert-clean.sh", "check-claims.py", "check-commit-msg.sh", "check-format.py", "check-staged.sh",
                "check-tier.sh", "decisions.py", "doc-words.py", "findings.py", "issue-close.sh", "issue-comment.sh", "issue-create.sh",
                "kit-check.py", "pr-open.sh", "route-findings.py", "settings.py", "sweep-due.py", "verify.sh")


def fold(name: str) -> str:
    return " ".join(name.split()).casefold()


def prose_lines(text: str):
    """Yield (index, line) for every line outside fenced code, 0-based."""
    fence = None
    for index, line in enumerate(text.splitlines()):
        match = FENCE.match(line)
        if fence:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
            continue
        if match:
            fence = match.group(1)
            continue
        yield index, line


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def outline(text: str):
    """Return [(name, start, end)] for every heading, bold label and Lifecycle step; end is exclusive.

    The span rules are in the module docstring. A label inside fenced code is not a label.
    """
    lines = text.splitlines()
    prose = dict(prose_lines(text))
    marks = []  # (index, kind, level, name)
    lifecycle = steps = None
    for index in sorted(prose):
        line = prose[index]
        heading = HEADING.match(line)
        if heading:
            level = len(line.lstrip()) - len(line.lstrip().lstrip("#"))
            marks.append((index, "heading", level, heading.group(1)))
            lifecycle = index if heading.group(1).strip() == "Lifecycle" and level == 2 else None
            steps = index if heading.group(1).strip() == "Steps" else None
            continue
        label = LABEL.match(line)
        if label:
            kind = "item" if label.group(2) else "para"
            name = label.group(3).strip().rstrip(".:").strip()
            marks.append((index, kind, len(label.group(1)), name))
        if lifecycle is not None:
            step = STEP.match(line)
            if step:
                marks.append((index, "step", 0, "Lifecycle step " + step.group(1)))
        if steps is not None:
            step = STEP.match(line)
            if step:
                marks.append((index, "step", 0, "step " + step.group(1)))
    result = []
    for index, kind, level, name in marks:
        result.append((name, index, section_end(lines, prose, index, kind, level)))
    return result


def section_end(lines, prose, start, kind, level):
    total = len(lines)
    for index in range(start + 1, total):
        line = lines[index]
        if index not in prose:
            continue  # fenced code belongs to the section it sits in
        heading = HEADING.match(line)
        if heading:
            this = len(line.lstrip()) - len(line.lstrip().lstrip("#"))
            if kind != "heading" or this <= level:
                return index
            continue
        if not line.strip():
            continue
        depth = indent_of(line)
        if kind in ("item", "step") and depth <= level:
            return index
        if kind == "para":
            label = LABEL.match(line)
            if label and depth <= level:
                return index
            previous = lines[index - 1] if index > 0 else ""
            plain = not re.match(r"^ *([-*+] |\d+\. |\|)", line)
            if not previous.strip() and plain and depth <= level and not label:
                return index
    return total


def find_section(text: str, name: str):
    """Return (start, end) of the first section called name, or None."""
    want = fold(name)
    for found, start, end in outline(text):
        if want in (fold(found), fold(found.split(": ", 1)[0])):
            return start, end
    return None


def section_text(text: str, name: str):
    span = find_section(text, name)
    if span is None:
        return None
    return "\n".join(text.splitlines()[span[0]:span[1]])


def section_prose(text: str, name: str) -> str:
    """The section's lines outside fenced code (check 5 reads only these, #298 C7), or ''."""
    span = find_section(text, name)
    if span is None:
        return ""
    return "\n".join(line for index, line in prose_lines(text) if span[0] <= index < span[1])


def table_rows(text: str, name: str):
    """Return [(header index, row index)] for every table row outside fenced code whose first cell
    is exactly `name` in backticks; the header is the first line of the run of `|` lines above it."""
    prose = dict(prose_lines(text))
    want = f"`{name}`"
    found = []
    for index in sorted(prose):
        line = prose[index].strip()
        if not line.startswith("|") or line.strip("|").split("|")[0].strip() != want:
            continue
        head = index
        while head - 1 in prose and prose[head - 1].strip().startswith("|"):
            head -= 1
        found.append((head, index))
    return found


def target_ranges(text: str, name: str, code: bool = False):
    """Return (ranges, problem) for what a reference names in a file's text: ranges is a list of
    (start, end) line ranges, end exclusive, or None with the problem. A plain name is its first
    heading, bold label or Lifecycle step, the whole section. A backticked name (code=True) may
    also name one table row, `file.md`, `NAME` (#289, row references): the row and its table's
    header line. A backticked name must match exactly one target, row or section, in the file."""
    if not code:
        span = find_section(text, name)
        if span is None:
            return None, f"no heading, bold label or Lifecycle step called {name}"
        return [span], None
    want = fold(name)
    sections = [(start, end) for found, start, end in outline(text)
                if want in (fold(found), fold(found.split(": ", 1)[0]))]
    rows = table_rows(text, name)
    targets = len(sections) + len(rows)
    if targets == 0:
        return None, f"no heading, bold label, Lifecycle step or table row called {name}"
    if targets > 1:
        lines = sorted([start + 1 for start, _ in sections] + [row + 1 for _, row in rows])
        return None, (f"`{name}` matches {targets} targets (lines {', '.join(map(str, lines))}); a backticked "
                      f"name must match exactly one table row, heading or bold label")
    if rows:
        head, row = rows[0]
        return ([(head, head + 1), (row, row + 1)] if head != row else [(row, row + 1)]), None
    return sections, None


def project_file(path: str) -> bool:
    """A project file outside the kit: never resolved by check 4."""
    if path.rsplit("/", 1)[-1] in PROJECT_FILES and not path.startswith(ROOT_PREFIXES):
        return True
    if relative_path(path):
        return False  # relative (`./`, `../`, nested): resolved against the doc, skipped only outside the kit
    return path.startswith(".") or (path.startswith("_docs/") and not path.startswith("_docs/agent-kit/"))


def resolve_reference(path: str, section: str, doc: Path, kit: Path, code: bool = False):
    """Return (problem or None, target file or None) for one reference written in doc; code is
    True for a backticked name, which may name a table row (target_ranges)."""
    found = [c for c in kit_candidates(path, doc, kit) if c.is_file()]
    if not found:
        return f"reference `{path}`, {section}: no such kit file", None
    target = found[0]
    if target.resolve() == doc.resolve():
        return (f"reference `{path}`, {section} names the file it is written in; "
                f"within a file, write the section alone"), target
    _, problem = target_ranges(target.read_text(encoding="utf-8"), section, code)
    if problem:
        return f"reference `{path}`, {section}: {problem} in {path}", target
    return None, target


def references(line: str, doc: Path = None, kit: Path = None):
    """Yield (path, section) for every reference on one prose line. Given the doc the line is
    written in and the kit, a relative path that resolves outside the kit is skipped as a
    project file."""
    for path, section, _ in coded_references(line, doc, kit):
        yield path, section


def coded_references(line: str, doc: Path = None, kit: Path = None):
    """Yield (path, section, code) as references() does, where code is True for a backticked
    name (`file.md`, `NAME`), which may name a table row."""
    text = DOUBLE_SPAN.sub("", line)
    for match in REF_ANY.finditer(text):
        path, raw = match.group(1), match.group(2)
        if any(mark in path for mark in PATH_SKIP) or project_file(path):
            continue
        if doc is not None and kit is not None and relative_path(path) and not kit_candidates(path, doc, kit):
            continue  # relative, and outside the kit: a project file
        code = raw.startswith("`")
        if code:
            section = raw.strip("`").strip()
            if (LIST_GOES_ON.match(text, match.end()) or any(ch in section for ch in "./")
                    or any(mark in section for mark in PATH_SKIP)):
                continue  # a list of names or paths, not a section
        else:
            section = raw.strip()
            if (section[0].islower() and section.split()[0] in PROSE_WORDS
                    and not starts_a_section(path, section, doc, kit)):
                continue  # prose after a file name, not a section
        yield path, section, code


def starts_a_section(path: str, name: str, doc: Path = None, kit: Path = None) -> bool:
    """True when name's first two words are the first two words of a heading or bold label of the
    kit file path names (compared without case), as `the line rules` and a heading `The line rule`:
    a name led by a prose word that looks like a section is read as a reference, not skipped
    (F-287-11). Without the doc and the kit, or with no such kit file, it is False."""
    first = fold(name).split()[:2]
    if doc is None or kit is None or len(first) < 2:
        return False
    found = [c for c in kit_candidates(path, doc, kit) if c.is_file()]
    if not found:
        return False
    return any(fold(section).split()[:2] == first
               for section, _, _ in outline(found[0].read_text(encoding="utf-8")))


def text_references(text: str, doc: Path = None, kit: Path = None):
    """Yield (0-based line index, path, section, code) for every reference on the prose lines of
    text, as coded_references() reads each line, plus a reference wrapped over two lines: a line
    that ends with `file.md`, and the next line, when that line continues the paragraph (not
    blank, fenced, a heading or the start of a list item, table row or quote). A wrapped reference
    is reported at the line that holds its path."""
    prose = dict(prose_lines(text))
    for index in sorted(prose):
        line = prose[index]
        for path, section, code in coded_references(line, doc, kit):
            yield index, path, section, code
        tail = WRAP_END.search(DOUBLE_SPAN.sub("", line))
        after = prose.get(index + 1)
        if not tail or after is None or not after.strip() or HEADING.match(after) or NEW_BLOCK.match(after):
            continue
        for path, section, code in coded_references(f"`{tail.group(1)}`, {after.strip()}", doc, kit):
            if path == tail.group(1):
                yield index, path, section, code
            break


class ReadsError(ValueError):
    """A role file's Reads list that is not read whole: index is the 0-based line refused, or
    None when the refusal is of the whole file (a role file with no label)."""

    def __init__(self, index, message: str):
        self.index = index
        super().__init__(message)

    def at(self, label: str) -> str:
        """The refusal as `file:line: message` (or `file: message` for the whole file), the form
        check 4 and doc-words.py both print."""
        if self.index is None:
            return f"{label}: {self}"
        return f"{label}:{self.index + 1}: {self}"


ROLE_FILES = ("pm.md", "software-engineer.md", "qa-engineer.md")


def reads_list(lines, required: bool = False):
    """Return [(index, line)] of the Reads list's entries in a role file, or [] with no `**Reads**`
    label. The label is a line that starts at column 1 with `**Reads**`; any other line that holds
    `**Reads` (indented, a list item, `**Reads:**`) raises ReadsError with its line (#289 C9), and
    so does a file with no label when required (the three role files). The list runs from the
    label (blank lines may follow it) to the first blank line after an entry, or the end of the
    file, and every line in it must be a one-line `- ` entry. Raise ReadsError on the first line
    that is not (a wrapped line, a `*`, `+` or indented bullet, a line with no blank line after
    the last entry), on a label with no entry under it, and on a second `**Reads**` label, so no
    caller reads a shorter list than the file holds (D-293-1: refused, not read)."""
    labels = []
    for index, line in enumerate(lines):
        if line.startswith("**Reads**"):
            labels.append(index)
        elif "**Reads" in line:
            raise ReadsError(index, "a line holding `**Reads` that is not the Reads label; the label is a line "
                                    "that starts at column 1 with `**Reads**` (no indent, list marker or "
                                    "colon inside the bold): " + line.strip())
    if not labels:
        if required:
            raise ReadsError(None, "no Reads label: a role file opens with a line that starts at column 1 "
                                   "with `**Reads**`, then its Reads list")
        return []
    start, entries = labels[0], []
    for number in range(start + 1, len(lines)):
        line = lines[number]
        if not line.strip():
            if entries:
                break
            continue
        if not line.startswith("- "):
            raise ReadsError(number, "Reads list line is not a one-line `- ` entry (no wrapped lines, no `*`, "
                                     "`+` or indented bullets; a blank line ends the list): " + line.strip())
        entries.append((number, line))
    if not entries:
        raise ReadsError(start, "`**Reads**` label with no `- ` entry under it")
    if len(labels) > 1:
        raise ReadsError(labels[1], f"a second `**Reads**` label; a role file has one Reads list, "
                                    f"under the label at line {start + 1}")
    return entries


def check_references(kit: Path, failures: list, counts: dict):
    for doc in sorted(kit.rglob("*.md")):
        if any(part in IGNORED_NAMES for part in doc.parts):
            continue
        label = doc_label(doc, kit)
        text = doc.read_text(encoding="utf-8")
        for index, path, section, code in text_references(text, doc, kit):
            counts["references"] += 1
            problem, _ = resolve_reference(path, section, doc, kit, code)
            if problem:
                failures.append(f"{label}:{index + 1}: {problem}")
        if doc.parent.name != "team":
            continue
        try:
            entries = reads_list(text.splitlines(), required=doc.name in ROLE_FILES)
        except ReadsError as error:
            failures.append(error.at(label))
            continue
        for index, line in entries:
            named = {path for path, _ in references(line, doc, kit)}
            spans = [span.group(2).strip() for span in INLINE.finditer(line)]
            for code in spans:
                if code.endswith(".md") and code not in named:
                    failures.append(f"{label}:{index + 1}: Reads entry names `{code}` without a section; "
                                    f"write it as `{code}`, <Section>")
            if not named and not any(code.endswith(".md") for code in spans):
                failures.append(f"{label}:{index + 1}: Reads entry is not `<file>.md`, <Section>: {line.strip()}")


def header_lines(script: Path):
    """The header comment of a script as [(line number, line)]: its leading # lines, and for
    Python the module docstring's lines too."""
    lines = script.read_text(encoding="utf-8", errors="replace").splitlines()
    end = 0
    while end < len(lines) and (lines[end].startswith("#") or not lines[end].strip()):
        end += 1
    if script.suffix == ".py":
        try:
            body = ast.parse("\n".join(lines)).body
        except (SyntaxError, ValueError):
            body = []
        first = body[0] if body else None
        if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)):
            end = max(end, first.end_lineno or 0)
    return list(enumerate(lines[:end], 1))


def script_targets(kit: Path, name: str):
    """The make targets whose recipe in a kit templates/*.mk file runs scripts/<name>."""
    found = set()
    for makefile in sorted((kit / "templates").glob("*.mk")):
        target = None
        for line in makefile.read_text(encoding="utf-8").splitlines():
            if not line.startswith(("\t", " ", "#")) and line.strip():
                match = TARGET_LINE.match(line)
                target = match.group(1).split()[0] if match else None
            elif line.startswith("\t") and target and f"scripts/{name}" in line:
                found.add(target)
    return found


def check_doc_lines(kit: Path, failures: list, counts: dict):
    folder = kit / "scripts"
    if not folder.is_dir():
        return
    for script in sorted(folder.iterdir()):
        if not script.is_file() or script.suffix not in (".sh", ".py"):
            continue
        label = doc_label(script, kit)
        lines = [(n, DOC_LINE.match(line)) for n, line in header_lines(script)]
        docs = [(n, m.group(1)) for n, m in lines if m]
        if not docs and script.name in DOC_REQUIRED:
            failures.append(f"{label}: no `Doc:` line in its header comment naming the doc section it enforces")
        targets = script_targets(kit, script.name)
        for number, value in docs:
            counts["doc_lines"] += 1
            match = DOC_FORM.fullmatch(value)
            if not match:
                failures.append(f"{label}:{number}: `Doc:` line is not exactly Doc: `<file>.md`, <Section>, "
                                f"with nothing after the section: Doc:{value}")
                continue
            path, section = match.group(1), match.group(2).strip()
            problem, target = resolve_reference(path, section, script, kit)
            if problem:
                failures.append(f"{label}:{number}: Doc: {problem}")
                continue
            body = section_prose(target.read_text(encoding="utf-8"), section)
            if script.name not in body and not any(f"make {t}" in body for t in targets):
                named = " or ".join([script.name] + [f"make {t}" for t in sorted(targets)])
                failures.append(f"{label}:{number}: Doc: section {section} of {path} does not mention {named}")


def check_docs(kit: Path, failures: list, counts: dict):
    base_targets = makefile_targets(kit / "templates" / "Makefile.mk")
    for doc in sorted(kit.rglob("*.md")):
        if any(part in IGNORED_NAMES for part in doc.parts):
            continue
        counts["docs"] += 1
        label = doc_label(doc, kit)
        entries = list(code_lines(doc.read_text(encoding="utf-8")))
        targets = set(base_targets)
        for _, code, inline in entries:
            if inline and is_kit_path(code) and code.endswith(".mk"):
                for candidate in resolve(code, doc, kit):
                    if candidate.is_file():
                        targets |= makefile_targets(candidate)
                        break
        for number, code, inline in entries:
            for target in make_claims(code):
                counts["targets"] += 1
                if target not in targets:
                    failures.append(f"{label}:{number}: make target `{target}` is not in templates/Makefile.mk "
                                    f"or a .mk file this doc names (claim: `{code.strip()}`)")
            if inline and is_kit_path(code):
                counts["paths"] += 1
                path, _, anchor = code.partition("#")
                want_dir = path.endswith("/")
                found = [c for c in resolve(path, doc, kit) if path_exists(c, want_dir)]
                if not found:
                    kind = "directory" if want_dir else "path"
                    failures.append(f"{label}:{number}: kit {kind} `{code}` does not exist")
                elif anchor and anchor not in heading_slugs(found[0].read_text(encoding="utf-8")):
                    failures.append(f"{label}:{number}: kit path `{code}` has no heading with anchor `#{anchor}`")


def installable(kit: Path):
    """Return (relative path, is_dir) for every path blueprints.md must cover."""
    result = []
    for entry in sorted(kit.iterdir()):
        if entry.name in KIT_DOCS or entry.name in IGNORED_NAMES or entry.name.startswith("."):
            continue
        result.append((entry.name, entry.is_dir()))
    for module in MODULE_DIRS:
        folder = kit / module
        if not folder.is_dir():
            continue
        for sub in sorted(folder.iterdir()):
            if not sub.is_dir() or sub.name in IGNORED_NAMES or sub.name.startswith("."):
                continue
            if any(f.is_file() for f in sub.rglob("*")):
                result.append((f"{module}/{sub.name}", True))
    return result


def blueprint_names(blueprints: Path):
    names = set()
    text = blueprints.read_text(encoding="utf-8")
    candidates = [code for _, code, inline in code_lines(text) if inline]
    for line in text.splitlines():
        if line.lstrip().startswith("|"):
            candidates += [cell.strip() for cell in line.strip().strip("|").split("|")]
    for name in candidates:
        if not name or any(ch.isspace() for ch in name):
            continue
        if name.startswith("./"):
            name = name[2:]
        for prefix in ROOT_PREFIXES:
            if name.startswith(prefix):
                name = name[len(prefix):]
                break
        if name:
            names.add(name)
    return names


def covered(path: str, is_dir: bool, names) -> bool:
    for name in names:
        if name.rstrip("/") == path:
            return True
        if name.endswith("/") and path.startswith(name):
            return True
        if is_dir and name.startswith(path + "/"):
            return True
    return False


def check_coverage(kit: Path, failures: list, counts: dict):
    blueprints = kit / "blueprints.md"
    if not blueprints.is_file():
        failures.append(f"{doc_label(blueprints, kit)}: missing, so nothing is covered")
        return
    names = blueprint_names(blueprints)
    for path, is_dir in installable(kit):
        counts["installable"] += 1
        if not covered(path, is_dir, names):
            shown = path + "/" if is_dir else path
            failures.append(f"{doc_label(blueprints, kit)}: no row or path names installable `{shown}`")


def doc_label(doc: Path, kit: Path) -> str:
    try:
        return os.path.relpath(doc)
    except ValueError:
        return str(doc)


class ClaimsError(Exception):
    """A --kit input error: exit 2, one line, never a failed-claim list."""


def resolve_kit(raw: str) -> Path:
    """Return the --kit folder, or raise ClaimsError for a symlink loop."""
    try:
        kit = Path(raw).resolve()
    except RuntimeError as error:
        raise ClaimsError(" ".join(str(error).split())) from None
    try:
        kit.resolve(strict=True)
    except RuntimeError as error:
        raise ClaimsError(" ".join(str(error).split())) from None
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise ClaimsError(" ".join(str(error).split())) from None
    return kit


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check that the kit's docs only promise what it ships.")
    parser.add_argument("--kit", default=str(Path(__file__).resolve().parent.parent),
                        help="kit folder to check (default: the folder above this script)")
    args = parser.parse_args(argv)
    try:
        kit = resolve_kit(args.kit)
    except ClaimsError as error:
        print(f"claims: cannot resolve the kit folder: {error}", file=sys.stderr)
        return 2
    if not (kit / "templates" / "Makefile.mk").is_file():
        print(f"claims: FAIL. {kit} has no templates/Makefile.mk", file=sys.stderr)
        return 1
    failures: list = []
    counts = {"docs": 0, "targets": 0, "paths": 0, "installable": 0, "references": 0, "doc_lines": 0}
    check_docs(kit, failures, counts)
    check_coverage(kit, failures, counts)
    check_references(kit, failures, counts)
    check_doc_lines(kit, failures, counts)
    if failures:
        for failure in failures:
            print(failure)
        print(f"claims: FAIL ({len(failures)} unshipped claim(s))")
        return 1
    print(f"claims: OK ({counts['docs']} docs, {counts['targets']} make targets, "
          f"{counts['paths']} kit paths, {counts['installable']} installable paths covered, "
          f"{counts['references']} section references, {counts['doc_lines']} Doc: lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
