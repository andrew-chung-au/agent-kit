"""Tests for `make test-one T=tests/test_<name>.py` in this repo's Makefile (issue #293, C8).

The target runs one test file with `make test`'s interpreter flags and discovery (so a file that
imports a neighbour, as test_claims_anchors.py does, runs as in `make test`), and refuses a bad T
before running anything. The passing cases run other files, never this one, so the target does not
recurse and this file needs no skip guard (the weakened-test gate refuses skip markers in an added
test file). Each passing case checks that the run held exactly that file's tests.
"""
from __future__ import annotations

import os
import re
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def tests_in(rel):
    """How many tests `make test`'s discovery finds in the one file `rel` (tests/test_<name>.py)."""
    found = unittest.defaultTestLoader.discover(str(REPO / "tests"), pattern=Path(rel).name)
    return found.countTestCases()


class TestOneTargetTest(unittest.TestCase):
    def make(self, *args):
        # A stray T or make variable from an outer `make` must not reach this make.
        env = {k: v for k, v in os.environ.items() if k not in ("T", "MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
        return subprocess.run(["make", "-s", "-C", str(REPO), "test-one", *args], capture_output=True,
                              text=True, timeout=120, env=env)

    def assert_ran_only(self, rel):
        done = self.make(f"T={rel}")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        n = tests_in(rel)
        self.assertGreater(n, 0)
        self.assertRegex(done.stderr, r"Ran %d tests? in [\d.]+s\n\nOK" % n)

    def test_it_runs_one_file(self):
        self.assert_ran_only("tests/test_pull_request_template.py")

    def test_a_file_that_imports_a_neighbour_runs_as_in_make_test(self):
        self.assert_ran_only("tests/test_claims_anchors.py")

    def test_it_uses_the_flags_of_make_test(self):
        text = (REPO / "Makefile").read_text(encoding="utf-8")
        recipe = re.search(r"^test-one:.*\n((?:\t.*\n)+)", text, re.MULTILINE)
        self.assertIsNotNone(recipe)
        self.assertIn('\t@python3 -B -m unittest discover tests -p "$${T#tests/}"\n', recipe.group(1))
        self.assertIn("\t@python3 -B -m unittest discover tests\n", text)

    def test_a_bad_t_is_refused_before_anything_runs(self):
        for args in ((), ("T=",), ("T=tests/x.txt",), ("T=../tests/test_claims.py",),
                     ("T=tests/test_claims.py;true",), ("T=tests/test_$x.py",), ("T=tests/test_$$x.py",),
                     ("T=tests/test claims.py",), ("T=tests/test_claims.py ",), ("T=tests/test_nope.py",),
                     ("T=tests/test_*.py",), ("T=tests/../tests/test_claims.py",), ("T=tests/sub/test_x.py",),
                     ("T=agent-kit/scripts/test_x.py",), ("T=tests/claims.py",), ("T=tests/test_claims.pyc",),
                     ("T=/tests/test_claims.py",), ("T=tests/test_claims.py tests/test_kit_docs.py",)):
            with self.subTest(args=args):
                done = self.make(*args)
                self.assertNotEqual(done.returncode, 0, done.stdout + done.stderr)
                self.assertIn("Usage: make test-one T=tests/test_<name>.py", done.stderr)
                self.assertNotIn("Ran ", done.stdout + done.stderr)


if __name__ == "__main__":
    unittest.main()
