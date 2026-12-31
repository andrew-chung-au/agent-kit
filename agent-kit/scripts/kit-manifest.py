#!/usr/bin/env python3
"""Write the kit's hash manifest, MANIFEST.sha256, into a kit folder.

A release step (see the release procedure, #9), not a make target:
    python3 -B agent-kit/scripts/kit-manifest.py <kit folder> <version>

The manifest records what a pristine kit of that version contains, so a project can
later tell with `make kit-check` whether its copy is pristine or a derivative.

Format (byte-identical for the same tree):
    # kit-version: <version>
    <sha256>  <mode>  <path>
one line per kit file, sorted by path; two spaces between fields; mode 755 if the owner
executable bit is set, else 644; path relative to the kit folder, with "/".

A kit file is a regular file anywhere under the kit folder, except MANIFEST.sha256 at
its top, any __pycache__ folder and any *.pyc file. Other modes and timestamps are not
recorded. A symlink (or any other non-regular entry) anywhere in the folder is an error,
never followed or hashed, and so is a name holding a control or invisible character (ASCII
control and DEL, C1 controls, any Unicode format character such as a bidi override or a
zero-width space, and the line and paragraph separators U+2028 and U+2029); then no file
is written. Ordinary non-ASCII names (accented letters, CJK) are accepted. The version must be a plain version (^[0-9]+(\\.[0-9]+)*$).

A manifest detects drift, not tampering: anyone who can change a kit file can change
the manifest too. Exit 0 written, 2 refused (with a one-line reason): a failed write or
replace exits 2 with nothing written and leaves an existing MANIFEST.sha256 as it was;
a failed run removes its own MANIFEST.sha256.tmp and says `temporary file left` if it
cannot; a leftover MANIFEST.sha256.tmp found before the run is refused and left alone.
Standard library only.
"""
from __future__ import annotations

import hashlib
import os
import re
import stat
import sys
import unicodedata
from pathlib import Path

MANIFEST = "MANIFEST.sha256"
PLAIN_VERSION = re.compile(r"[0-9]+(\.[0-9]+)*")
REFUSED_CATEGORIES = ("Cf", "Cs", "Zl", "Zp")  # format (bidi, zero-width, BOM), lone surrogate (a byte that is not UTF-8), line and paragraph separators


class _RefusedName:
    """Finds the first character a kit file name may not hold; `.search` works like a regex's.

    Refused: ASCII control and DEL, C1 controls U+0080 to U+009F, and every character whose
    Unicode category is Cf, Cs (the lone surrogate `os.scandir` returns for a byte that is not valid UTF-8), Zl or Zp. The one place this set is defined: kit_files, kit-check
    and kit-compare all use it, so a name cannot change how a list or message is read.
    """

    @staticmethod
    def refuses(char: str) -> bool:
        return ord(char) < 0x20 or 0x7F <= ord(char) <= 0x9F or unicodedata.category(char) in REFUSED_CATEGORIES

    def search(self, text: str):
        return next((char for char in text if self.refuses(char)), None)


CONTROL = _RefusedName()


class KitError(Exception):
    """A tree or input the scripts refuse; the message is the one-line reason."""


def file_record(path: Path):
    """(sha256 hex, mode) of one regular file."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    mode = "755" if os.lstat(path).st_mode & stat.S_IXUSR else "644"
    return digest.hexdigest(), mode


def one_line(error: BaseException) -> str:
    """One line of error text: the OS reason if there is one, with whitespace collapsed."""
    return " ".join((getattr(error, "strerror", None) or str(error) or type(error).__name__).split())


def _scan_folder(kit: Path, folder: Path, found: dict) -> None:
    pending = [folder]
    while pending:
        folder = pending.pop()
        try:
            with os.scandir(folder) as entries:
                dirs, files = [], []
                for entry in entries:
                    (dirs if entry.is_dir(follow_symlinks=False) else files).append(entry.name)
        except OSError as error:
            rel = folder.relative_to(kit).as_posix()
            raise KitError(f"cannot list kit folder {rel!r}: {one_line(error)}") from None
        for name in sorted(dirs):
            # A symlink is refused whatever its name, before any name is skipped.
            path = folder / name
            if path.is_symlink():
                raise KitError(f"symlink in the kit folder: {path.relative_to(kit).as_posix()}")
        children = [name for name in sorted(dirs) if name != "__pycache__"]
        for name in sorted(files):
            path = folder / name
            rel = path.relative_to(kit).as_posix()
            mode = os.lstat(path).st_mode
            if stat.S_ISLNK(mode):
                raise KitError(f"symlink in the kit folder: {rel}")
            if name.endswith(".pyc") or rel == MANIFEST:
                continue
            if not stat.S_ISREG(mode):
                raise KitError(f"not a regular file in the kit folder: {rel}")
            if any(unicodedata.category(char) == "Cs" for char in rel):
                raise KitError(f"a kit file name is not valid UTF-8: {rel!r}")
            if CONTROL.search(rel):
                raise KitError("a kit file name holds a control character or an invisible or "
                               f"direction-changing one: {rel!r}")
            found[rel] = file_record(path)
        pending.extend(folder / name for name in reversed(children))


def kit_files(kit: Path) -> dict:
    """{relative path: (sha256, mode)} for every kit file.

    Raises KitError on a symlink, another non-regular entry, a refused name, or any
    filesystem error; it never returns a partial tree.
    """
    try:
        if kit.is_symlink() or not kit.is_dir():
            raise KitError(f"kit folder {kit} is missing, not a folder or a symlink")
        found: dict = {}
        _scan_folder(kit, kit, found)
        return found
    except KitError:
        raise
    except OSError as error:
        raise KitError(f"cannot read the kit folder {kit!r}: {one_line(error)}") from None


def render(version: str, files: dict) -> str:
    lines = [f"# kit-version: {version}"]
    lines += [f"{digest}  {mode}  {rel}" for rel, (digest, mode) in sorted(files.items())]
    return "\n".join(lines) + "\n"


def _failed(reason: str, temporary: Path) -> int:
    if os.path.lexists(temporary):
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            print(f"kit-manifest: {reason}; nothing written; temporary file left", file=sys.stderr)
            return 2
    print(f"kit-manifest: {reason}; nothing written", file=sys.stderr)
    return 2


def main(argv=None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("Usage: kit-manifest.py <kit folder> <version>", file=sys.stderr)
        return 2
    kit, version = Path(args[0]), args[1]
    if not PLAIN_VERSION.fullmatch(version):
        print(f"kit-manifest: version must be a plain version such as 1.9, not {version!r}; nothing written",
              file=sys.stderr)
        return 2
    target = kit / MANIFEST
    temporary = kit / (MANIFEST + ".tmp")
    if os.path.lexists(temporary):
        print(f"kit-manifest: {temporary.name} already exists; nothing written", file=sys.stderr)
        return 2
    try:
        text = render(version, kit_files(kit))
    except KitError as error:
        print(f"kit-manifest: {error}; nothing written", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"kit-manifest: {one_line(error)}; nothing written", file=sys.stderr)
        return 2
    try:
        temporary.write_text(text, encoding="utf-8", newline="\n")
    except OSError as error:
        return _failed(f"cannot write {temporary.name}: {one_line(error)}", temporary)
    try:
        os.replace(temporary, target)
    except OSError as error:
        return _failed(f"cannot replace {target.name}: {one_line(error)}", temporary)
    print(f"kit-manifest: wrote {target} ({text.count(chr(10)) - 1} files, version {version})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
