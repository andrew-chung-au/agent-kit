#!/usr/bin/env python3
"""Word counts of the kit's docs: the delta since a commit, and what a role's launch loads.

Doc: `procedures/writing-kit-docs.md`, Measured
Doc: `procedures/writing-kit-docs.md`, Writing limits

Run through the make target, from the project folder:
    make doc-words BASE=<commit>
    make doc-words ROLE=<pm|engineer|qa>
or directly:
    python3 -B _docs/agent-kit/scripts/doc-words.py [--kit <kit folder>] [--base <commit>] [--role <role>]

A word is what `wc -w` counts: a run of characters between whitespace.

- BASE: for each `.md` file under the kit folder that changed since BASE (tracked
  changes, staged or not, and new untracked files git does not ignore), the words at
  BASE, the words now and the delta, then a total line. A file missing on one side
  counts 0 there. A BASE that is not a commit exits 2 with a message.
- ROLE (pm, engineer or qa): what a launch of that role loads. That is its role file
  (team/pm.md, team/software-engineer.md, team/qa-engineer.md), then each section its
  Reads list names, then each section those sections link to, one level, as
  `file.md`, Section references (check 4 of check-claims.py; a link to a section
  by name alone, within a file, is not followed). A linked section counts its own words,
  from its heading or bold label to the next of the same or a higher level (the span
  rules of check-claims.py), not its whole file. A row reference, `file.md`, `NAME`
  (#289 C6, the method of procedures/writing-kit-docs.md, Measured), counts only the
  table row whose first cell is `NAME` and its table's header line; a link to a heading
  or bold label still counts that whole section. A unit already inside another counted
  one (the role file, a larger section, or a section holding a linked row) is not counted
  again, and two row links into one table count its header line once, with the first
  (F-289-4). A Reads entry that does not resolve exits 2 (a row name matching no target,
  or two, included), and so does a Reads list that check 4 refuses (a line that is not a
  one-line `- ` entry, a label with no entry, a second `**Reads**` label, a line holding
  `**Reads` that is not the column-1 label, a role file with no label): it prints check
  4's `file:line` (or `file`) message and no partial load. `AGENTS.md` in the
  current folder, which every session loads, is shown on its own line and left out of
  the total. An unknown ROLE exits 2.

The same module holds the checks `tests/test_kit_docs.py` runs in `make test`
(procedures/writing-kit-docs.md, Checks and grading):
- check_caps: every file in the standard's cap table is within its cap;
- check_cap_rows: every `.md` file under the kit (outside __pycache__ and dot folders)
  has a row in the cap table (#289 C4);
- check_register: the duplication register's rows are well formed and resolve, and each
  row's two sections are separate. A cell is one whole reference (#298 C4): the section is
  everything after `file.md`, (commas and colons included), and `file.md`, (opening) names
  the file's text above its first heading, bold label or Lifecycle step; a missing file, a
  file with no text there, or a missing section is refused with the register line. A row
  naming one section twice, or one section and a section inside it (in any spelling of the
  path), is refused with its line;
- check_repeats: no sentence of 12 or more words, normalised as dup-report.py
  normalises it (its MARKS, SPACE and SPLIT, then sentences()), appears twice in one
  role's load set (the units the ROLE measure counts, so a row reference narrows it to the
  row and header), whether in two units or twice in one. Text is read per prose block
  outside fenced code: a paragraph or a list item with its hard-wrapped lines joined, so
  a wrapped copy still matches and a heading never runs into the sentence under it. A
  repeat passes only when it is exactly a registered pair: a register row with the
  reason `reminder` lists that role, and the role's load set holds the sentence twice,
  once inside each of the row's two sections and outside the other. A third copy
  anywhere, or a second copy inside one of the sections, is refused.
- check_caps also refuses, with its line number, every line of the cap table (from the
  `| File | Cap |` header, indented or without outer bars, to the next blank line) that
  is neither the rule line nor | `<file>.md` | <cap> | (spaces around the cells are
  allowed), so a cap row is never skipped without a message: an indented row, or one
  without its outer bars, is refused. The standard must hold exactly one such header:
  none, or a second one, is refused. Outside the table, a line with a `|` that names a
  `.md` file, or that has a cell naming a cap (a reworded header such as
  `| File | Word cap |`), is refused with its line number, so only a row inside the
  one recognised table sets a cap. Bars are read as CommonMark and GFM render them
  (#293): a `|` inside inline code is not a bar, but an escaped backtick (\\`) opens no
  code span, a `|` after an escaped backslash (\\\\|) is a real bar, and in a GFM table
  (a header line, its delimiter row and the lines after them up to a blank line or
  another block) a `|` splits cells even inside inline code.

It reads files and runs only `git rev-parse`, `git diff --name-only`, `git ls-files`,
`git cat-file` and `git show`; it writes nothing and uses no network. Exit 0 when it
printed its report, 2 for bad usage or input. Standard library only.
"""
from __future__ import annotations

import argparse
import errno
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLES = {"pm": "team/pm.md", "engineer": "team/software-engineer.md", "qa": "team/qa-engineer.md"}
READERS = ("pm", "engineer", "qa", "orchestrator", "human")
STANDARD = "procedures/writing-kit-docs.md"
REGISTER = "procedures/duplication-register.md"
CAP_ROW = re.compile(r"^\|\s*`([^`]+\.md)`\s*\|\s*(\d+)\s*\|\s*$")
CAP_HEAD = re.compile(r"^\s*\|?\s*File\s*\|\s*Cap\s*\|?\s*$")
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-+:?\s*\|\s*:?-+:?\s*\|?\s*$")
MD_NAME = re.compile(r"[\w.-]\.md\b")
CAP_WORD = re.compile(r"\bcap\b", re.IGNORECASE)
REASON = re.compile(r"^(across paths|reminder): \S")
# A register cell is one whole reference: `file.md`, then the section, which may hold commas and
# colons, or OPENING for the file's text above its first section (#298 C4).
REGISTER_CELL = re.compile(r"`([^`\s]+\.md)`, (\S.*)")
OPENING = "(opening)"
BLOCK_START = re.compile(r"^\s*(?:[-*+] |\d+\. )")
PREVIEW = 80


def _module(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, HERE / filename)
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    return module


claims = _module("check_claims_for_doc_words", "check-claims.py")
dup = _module("dup_report_for_doc_words", "dup-report.py")


class UsageError(Exception):
    pass


def resolve_kit(raw: str) -> Path:
    """Return the --kit folder, or raise UsageError for a symlink loop."""
    try:
        kit = Path(raw).resolve()
    except RuntimeError as error:
        raise UsageError("cannot resolve the kit folder: " + " ".join(str(error).split()))
    try:
        kit.resolve(strict=True)
    except RuntimeError as error:
        raise UsageError("cannot resolve the kit folder: " + " ".join(str(error).split()))
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise UsageError("cannot resolve the kit folder: " + " ".join(str(error).split()))
    return kit


def words(text: str) -> int:
    return len(text.split())


class Unit:
    """One loaded piece: a whole file, a section of one (lines start..end, end exclusive), or a
    table row with its table's header line (ranges holds each (start, end) line range)."""

    def __init__(self, path: Path, start: int, end: int, label: str, how: str, ranges: list = None):
        self.path, self.label, self.how = path, label, how
        self.ranges = sorted(ranges) if ranges else [(start, end)]
        self.start, self.end = self.ranges[0][0], self.ranges[-1][1]

    def has(self, index: int) -> bool:
        return any(start <= index < end for start, end in self.ranges)

    def text(self) -> str:
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return "\n".join(line for start, end in self.ranges for line in lines[start:end])

    def words(self) -> int:
        return words(self.text())

    def blocks(self) -> list:
        """The unit's prose blocks as (first line index, text), outside fenced code: a paragraph or
        a list item, with its hard-wrapped lines joined; a heading, a table row and a blank line
        each end a block, so a heading never runs into the sentence under it."""
        text = self.path.read_text(encoding="utf-8")
        blocks, current, first = [], [], None
        for index, line in claims.prose_lines(text):
            if not self.has(index):
                continue
            starts = (not line.strip() or claims.HEADING.match(line) or line.lstrip().startswith("|")
                      or BLOCK_START.match(line))
            if starts and current:
                blocks.append((first, " ".join(current)))
                current = []
            if line.strip():
                if not current:
                    first = index
                current.append(line.strip())
                if claims.HEADING.match(line) or line.lstrip().startswith("|"):
                    blocks.append((first, " ".join(current)))
                    current = []
        if current:
            blocks.append((first, " ".join(current)))
        return blocks

    def located(self) -> list:
        """Every sentence of 12 or more words as (sentence, line index of its block), one entry
        per occurrence, normalised by dup-report.py."""
        found = []
        for first, block in self.blocks():
            flat = dup.SPACE.sub(" ", dup.MARKS.sub(" ", block))
            for piece in dup.SPLIT.split(flat):
                found.extend((sentence, first) for sentence in dup.sentences(piece))
        return found

    def occurrences(self) -> list:
        """Every sentence of 12 or more words, one entry per occurrence."""
        return [sentence for sentence, _ in self.located()]

    def holds(self, path: Path, index: int) -> bool:
        """True when line index of path lies inside this unit."""
        return self.path.resolve() == path.resolve() and self.has(index)

    def within(self, other: "Unit") -> bool:
        """True when every line range of this unit lies inside one of other's."""
        return self.path.resolve() == other.path.resolve() and all(
            any(o_start <= start and end <= o_end for o_start, o_end in other.ranges)
            for start, end in self.ranges)

    def drop_held(self, earlier: list) -> bool:
        """Remove each line range that lies inside a range of a unit in earlier (F-289-4: two row
        links into one table hold the same header line, counted with the first only). Return True
        when a range is left."""
        self.ranges = [(start, end) for start, end in self.ranges
                       if not any(Unit(self.path, start, end, "", "").within(other) for other in earlier)]
        if self.ranges:
            self.start, self.end = self.ranges[0][0], self.ranges[-1][1]
        return bool(self.ranges)

    def overlaps(self, other: "Unit") -> bool:
        """True when the two units share a line: the same section, one inside the other, or crossing."""
        return self.path.resolve() == other.path.resolve() and any(
            start < o_end and o_start < end for start, end in self.ranges for o_start, o_end in other.ranges)


def section_unit(path: str, section: str, doc: Path, kit: Path, how: str, code: bool = False) -> Unit:
    """The unit a reference names: a section, or for a backticked name (code) that names a table
    row, the row and its table's header line (check-claims.py's target_ranges)."""
    problem, target = claims.resolve_reference(path, section, doc, kit, code)
    if problem:
        raise UsageError(problem)
    ranges, _ = claims.target_ranges(target.read_text(encoding="utf-8"), section, code)
    shown = f"`{section}`" if code else section
    return Unit(target, 0, 0, f"`{path}`, {shown}", how, ranges)


def load_units(kit: Path, role: str) -> list:
    """The role file, its Reads sections and the sections they link to, with nesting removed."""
    if role not in ROLES:
        raise UsageError(f"ROLE must be one of {', '.join(ROLES)}, not {role!r}")
    role_file = kit / ROLES[role]
    if not role_file.is_file():
        raise UsageError(f"no role file {ROLES[role]} in {kit}")
    lines = role_file.read_text(encoding="utf-8").splitlines()
    units = [Unit(role_file, 0, len(lines), ROLES[role], "role file")]
    listed = []
    try:
        entries = claims.reads_list(lines, required=True)
    except claims.ReadsError as error:
        raise UsageError(error.at(claims.doc_label(role_file, kit)))
    for _, line in entries:
        for path, section, code in claims.coded_references(line, role_file, kit):
            listed.append(section_unit(path, section, role_file, kit, "Reads", code))
    linked = []
    for unit in listed:
        text = unit.path.read_text(encoding="utf-8")
        for index, path, section, code in claims.text_references(text, unit.path, kit):
            if not unit.has(index):
                continue
            try:
                linked.append(section_unit(path, section, unit.path, kit, f"linked from {unit.label}", code))
            except UsageError:
                continue  # check-claims.py reports a broken link; the measure skips it
    kept = []
    for unit in units + listed + linked:
        if any(unit.within(other) for other in kept):
            continue
        kept = [other for other in kept if not other.within(unit)] + [unit]
    order = units + listed + linked
    counted = []
    for unit in sorted(kept, key=order.index):
        if unit.drop_held(counted):
            counted.append(unit)
    return counted


def role_report(kit: Path, role: str, project: Path) -> list:
    units = load_units(kit, role)
    out = [f"doc-words: what a {role} launch loads, counted by section "
           "(a linked section counts its own words, not its whole file)"]
    total = 0
    for unit in units:
        count = unit.words()
        total += count
        out.append(f"{count:6d}  {unit.label} ({unit.how})")
    out.append(f"{total:6d}  total")
    agents = project / "AGENTS.md"
    if agents.is_file():
        out.append(f"{words(agents.read_text(encoding='utf-8')):6d}  AGENTS.md "
                   "(every session loads it; not in the total)")
    return out


def git(args, cwd: Path) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise UsageError(f"git could not run: {error}")


def delta_report(kit: Path, base: str, cwd: Path) -> list:
    if not base or base.startswith("-"):
        raise UsageError(f"BASE {base!r} is not a commit")
    if git(["rev-parse", "--verify", "--quiet", base + "^{commit}"], cwd).returncode != 0:
        raise UsageError(f"BASE {base!r} is not a commit in this repository")
    top = git(["rev-parse", "--show-toplevel"], cwd)
    if top.returncode != 0:
        raise UsageError("not inside a git repository")
    root = Path(top.stdout.strip()).resolve()
    try:
        kit_rel = kit.resolve().relative_to(root).as_posix()
    except ValueError:
        raise UsageError(f"the kit folder {kit} is not inside the repository {root}")
    changed = git(["diff", "--name-only", "--no-renames", base, "--", kit_rel], root)
    untracked = git(["ls-files", "--others", "--exclude-standard", "--", kit_rel], root)
    if changed.returncode != 0 or untracked.returncode != 0:
        raise UsageError("git could not list the changed files")
    names = sorted({n for n in (changed.stdout + untracked.stdout).splitlines() if n.endswith(".md")})
    out = [f"doc-words: words per changed kit doc since {base} (before -> after, delta)"]
    total_before = total_after = 0
    for name in names:
        shown = git(["show", f"{base}:{name}"], root)
        before = words(shown.stdout) if shown.returncode == 0 else 0
        path = root / name
        after = words(path.read_text(encoding="utf-8")) if path.is_file() else 0
        total_before += before
        total_after += after
        out.append(f"{name}: {before} -> {after} ({after - before:+d})")
    out.append(f"total: {total_before} -> {total_after} ({total_after - total_before:+d}) "
               f"in {len(names)} file(s)")
    return out


def code_spans(line: str) -> dict:
    """Map the start of each inline code span on a line to its end (exclusive), as CommonMark reads
    them: outside a span a backslash escapes the next character, so `\\`` is a literal backtick
    that opens nothing and `\\\\` a literal backslash; a backtick run opens a span that closes at
    the next run of the same length, inside which a backslash is literal; a run with no closing
    run is literal backticks."""
    spans, index = {}, 0
    while index < len(line):
        if line[index] == "\\":
            index += 2
            continue
        if line[index] != "`":
            index += 1
            continue
        run_end = index
        while run_end < len(line) and line[run_end] == "`":
            run_end += 1
        run, scan, close = run_end - index, run_end, None
        while scan < len(line) and close is None:
            if line[scan] != "`":
                scan += 1
                continue
            other = scan
            while other < len(line) and line[other] == "`":
                other += 1
            if other - scan == run:
                close = other
            scan = other
        if close is None:
            index = run_end
            continue
        spans[index] = close
        index = close
    return spans


def table_cells(line: str, table: bool = False) -> list:
    """Split a line into Markdown table cells at each `|` that is not backslash-escaped (an odd
    number of backslashes before it; `\\\\|` is a literal backslash and a real bar) and, unless
    table is True, not inside an inline code span (code_spans). Inside a GFM table (table=True) a
    `|` splits cells even within a code span, as GFM splits rows before it reads inline code. A
    line with no such `|` is one cell: it is not shaped like a table line."""
    spans = {} if table else code_spans(line)
    cells, start, index = [], 0, 0
    while index < len(line):
        if index in spans:
            index = spans[index]
            continue
        if line[index] == "\\":
            index += 2
            continue
        if line[index] == "|":
            cells.append(line[start:index])
            start = index + 1
        index += 1
    return cells + [line[start:]]


def row_cells(line: str) -> list:
    """The cells of a GFM table row, without the empty cells outside a leading or trailing `|`."""
    text = line.strip()
    cells = table_cells(text, table=True)
    if text.startswith("|"):
        cells = cells[1:]
    if len(cells) > 1 and cells[-1] == "":
        cells = cells[:-1]
    return cells


def gfm_table_lines(lines: list) -> set:
    """The 0-based indexes of the lines GFM reads as a table: a header line with a `|` (outside
    escapes, code spans or not), the delimiter row under it (a `|` and cells of only hyphens with
    optional colons) with the same number of cells, and each line after them up to a blank line or
    the start of another block (a heading, a code fence, a `>` quote or a list item)."""
    found, index = set(), 0
    while index + 1 < len(lines):
        head, rule = lines[index], lines[index + 1]
        rule_cells = row_cells(rule) if "|" in rule else []
        if (rule_cells and all(re.fullmatch(r"\s*:?-+:?\s*", cell) for cell in rule_cells)
                and len(table_cells(head, table=True)) > 1 and len(row_cells(head)) == len(rule_cells)):
            found.update((index, index + 1))
            index += 2
            while index < len(lines) and not table_ends(lines[index]):
                found.add(index)
                index += 1
            continue
        index += 1
    return found


def table_ends(line: str) -> bool:
    return (not line.strip() or bool(claims.HEADING.match(line)) or bool(claims.FENCE.match(line))
            or line.lstrip().startswith(">") or bool(BLOCK_START.match(line)))


def check_caps(kit: Path) -> list:
    """Return one problem per file of the cap table that is missing or over its cap, and one per
    line of the table, from its `| File | Cap |` header (indented or without outer bars too) to
    the next blank line, that is neither the rule line nor a row | `<file>.md` | <cap> |.
    Also one problem when the standard has no such header, one per header after the first, and
    one per line outside the table that is shaped like a table line (a real `|`, as table_cells
    reads it; in a GFM table, gfm_table_lines, a `|` inside inline code counts too) and names a
    `.md` file or has a cell naming a cap, so only rows inside the one recognised table set a cap.
    Prose with a `|` only inside inline code, not in a GFM table, is not a table line and passes."""
    standard = kit / STANDARD
    if not standard.is_file():
        return [f"{STANDARD}: missing, so no cap table"]
    problems, rows, in_table, header = [], 0, False, None
    lines = standard.read_text(encoding="utf-8").splitlines()
    gfm = gfm_table_lines(lines)
    for number, line in enumerate(lines, 1):
        if CAP_HEAD.match(line):
            if header is None:
                header = number
            else:
                problems.append(f"{STANDARD}:{number}: a second cap table header; the standard has one "
                                f"cap table, under the `| File | Cap |` header at line {header}")
            in_table = True
            continue
        if not line.strip():
            in_table = False
        if not in_table:
            cells = table_cells(line, table=number - 1 in gfm)
            if len(cells) > 1 and MD_NAME.search(line):
                problems.append(f"{STANDARD}:{number}: a table row naming a .md file outside the cap table "
                                f"(rows go under the `| File | Cap |` header, before the next blank line): "
                                f"{line.strip()}")
            elif len(cells) > 1 and any(CAP_WORD.search(cell) for cell in cells):
                problems.append(f"{STANDARD}:{number}: a table header naming a cap that is not exactly "
                                f"`| File | Cap |`: {line.strip()}")
            continue
        match = CAP_ROW.match(line)
        if not match:
            if not TABLE_RULE.match(line):
                problems.append(f"{STANDARD}:{number}: malformed cap table row, not | `<file>.md` | <cap> |: "
                                f"{line.strip()}")
            continue
        rows += 1
        path, cap = kit / match.group(1), int(match.group(2))
        if not path.is_file():
            problems.append(f"{STANDARD}:{number}: cap table names `{match.group(1)}`, which does not exist")
        elif words(path.read_text(encoding="utf-8")) > cap:
            count = words(path.read_text(encoding="utf-8"))
            problems.append(f"{match.group(1)}: {count} words, over its cap of {cap} ({STANDARD}:{number})")
    if header is None:
        problems.append(f"{STANDARD}: no cap table header: no line is `| File | Cap |`")
    if not rows:
        problems.append(f"{STANDARD}: no cap table rows (| `<file>.md` | <cap> |)")
    return problems


def check_cap_rows(kit: Path) -> list:
    """Return one problem per `.md` file under the kit (outside __pycache__ and dot folders) that has
    no row in the standard's cap table (#289 C4: every kit doc has a cap)."""
    standard = kit / STANDARD
    if not standard.is_file():
        return [f"{STANDARD}: missing, so no cap table"]
    named = {m.group(1) for m in map(CAP_ROW.match, standard.read_text(encoding="utf-8").splitlines()) if m}
    problems = []
    for doc in sorted(kit.rglob("*.md")):
        rel = doc.relative_to(kit)
        if any(part == "__pycache__" or part.startswith(".") for part in rel.parts):
            continue
        if rel.as_posix() not in named:
            problems.append(f"{rel.as_posix()}: no row in the cap table ({STANDARD}, Writing limits); add one "
                            f"at its size rounded up to the next 100 words")
    return problems


def register_unit(path: str, section: str, register: Path, kit: Path, column: str) -> Unit:
    """The unit one register cell names (#298 C4): the whole cell is one reference, so the section is
    everything after `file.md`, (commas and colons included), resolved as check 4 resolves a
    section; OPENING names the file's text above its first section (heading, bold label or
    Lifecycle step). Raise UsageError for a missing file, a file with no text above its first
    section, or a missing section."""
    if section != OPENING:
        return section_unit(path, section, register, kit, column)
    found = [c for c in claims.kit_candidates(path, register, kit) if c.is_file()]
    if not found:
        raise UsageError(f"reference `{path}`, {OPENING}: no such kit file")
    text = found[0].read_text(encoding="utf-8")
    sections = claims.outline(text)
    first = min(start for _, start, _ in sections) if sections else len(text.splitlines())
    if not any(line.strip() for line in text.splitlines()[:first]):
        raise UsageError(f"reference `{path}`, {OPENING}: no text above the first section of {path}")
    return Unit(found[0], 0, first, f"`{path}`, {OPENING}", column)


def register_rows(kit: Path):
    """Return (rows, problems): rows as dicts with the two units, readers and reason."""
    register = kit / REGISTER
    if not register.is_file():
        return [], [f"{REGISTER}: missing"]
    rows, problems = [], []
    lines = register.read_text(encoding="utf-8").splitlines()
    table = [(n, line) for n, line in enumerate(lines, 1) if line.startswith("|")]
    if not table or [c.strip() for c in table[0][1].strip().strip("|").split("|")] != [
            "Source", "Repeated at", "Readers", "Reason"]:
        return [], [f"{REGISTER}: the table must have the columns Source, Repeated at, Readers, Reason"]
    for number, line in table[2:]:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        where = f"{REGISTER}:{number}"
        if len(cells) != 4 or not all(cells):
            problems.append(f"{where}: a row needs four filled columns: Source, Repeated at, Readers, Reason")
            continue
        units = []
        for column, cell in zip(("Source", "Repeated at"), cells[:2]):
            match = REGISTER_CELL.fullmatch(cell)
            if not match:
                problems.append(f"{where}: {column} must be `<file>.md`, <Section> or `<file>.md`, {OPENING}, "
                                f"not {cell}")
                continue
            try:
                units.append(register_unit(match.group(1), match.group(2).strip(), register, kit, column))
            except UsageError as error:
                problems.append(f"{where}: {column}: {error}")
        readers = [r.strip() for r in cells[2].split(",")]
        unknown = [r for r in readers if r not in READERS]
        if unknown:
            problems.append(f"{where}: unknown reader(s) {', '.join(unknown)}; use {', '.join(READERS)}")
        if not REASON.match(cells[3]):
            problems.append(f"{where}: Reason must start `across paths: ` or `reminder: `, not {cells[3]}")
        if len(units) == 2 and units[0].overlaps(units[1]):
            problems.append(f"{where}: Source and Repeated at are the same section, or one lies inside the "
                            f"other ({units[0].label} and {units[1].label}); a pair needs two separate sections")
            continue
        if len(units) == 2 and not unknown:
            rows.append({"units": units, "readers": readers, "reason": cells[3].split(":", 1)[0]})
    return rows, problems


def check_register(kit: Path) -> list:
    return register_rows(kit)[1]


def registered_pair(row: dict, role: str, places: list) -> bool:
    """True when places, the (unit, line index) of every copy of one sentence in the role's load
    set, are exactly the row's pair: a `reminder` row for that role, two copies, one inside each
    of its two sections and outside the other. A third copy, or a second copy inside one section,
    is not the pair, even when the row names one section twice or one inside the other."""
    if row["reason"] != "reminder" or role not in row["readers"] or len(places) != 2:
        return False
    (one, first), (two, second) = places
    a, b = row["units"]

    def only(inside: Unit, outside: Unit, unit: Unit, index: int) -> bool:
        return inside.holds(unit.path, index) and not outside.holds(unit.path, index)

    return ((only(a, b, one, first) and only(b, a, two, second))
            or (only(b, a, one, first) and only(a, b, two, second)))


def check_repeats(kit: Path) -> list:
    """Return one problem per sentence repeated within one role's load set and not registered."""
    rows, problems = register_rows(kit)
    if problems:
        return problems
    found = []
    for role, rel in ROLES.items():
        if not (kit / rel).is_file():
            continue
        try:
            units = load_units(kit, role)
        except UsageError as error:
            found.append(f"{role}: {error}")
            continue
        where = {}
        for unit in units:
            for sentence, index in unit.located():
                where.setdefault(sentence, []).append((unit, index))
        for sentence, places in sorted(where.items()):
            if len(places) < 2:
                continue
            if any(registered_pair(row, role, places) for row in rows):
                continue
            preview = sentence if len(sentence) <= PREVIEW else sentence[:PREVIEW] + "..."
            labels = [u.label for u, _ in places]
            shown = " and ".join(labels) if len(set(labels)) > 1 else f"{labels[0]}, {len(labels)} times"
            found.append(f"{role}: repeated in {shown}: {preview}")
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Word counts of the kit's docs.")
    parser.add_argument("--kit", default=str(HERE.parent), help="kit folder (default: the folder above this script)")
    parser.add_argument("--base", default="", help="commit to compare against")
    parser.add_argument("--role", default="", help="pm, engineer or qa")
    try:
        args = parser.parse_args(argv)
    except SystemExit:
        return 2
    if not args.base and not args.role:
        print("doc-words: give BASE=<commit> or ROLE=<pm|engineer|qa>", file=sys.stderr)
        return 2
    out = []
    try:
        kit = resolve_kit(args.kit)
        if args.role:
            out += role_report(kit, args.role, Path.cwd())
        if args.base:
            out += delta_report(kit, args.base, Path.cwd())
    except UsageError as error:
        print(f"doc-words: {error}", file=sys.stderr)
        return 2
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
