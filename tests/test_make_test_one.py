"""Tests for `make test-one T=tests/test_<name>.py` in this repo's Makefile (issue #293, C8).

The target runs one test file with `make test`'s interpreter flags and discovery (so a file that
imports a neighbour, as test_claims_anchors.py does, runs as in `make test`), and refuses a bad T
before running anything. The passing case runs this very file through the target; the inner run sees
TEST_ONE_INNER and skips the make tests, so it does not recurse.
"""
from __future__ import annotations

import os
import re
import subprocess
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
THIS = "tests/" + Path(__file__).name
INNER = "TEST_ONE_INNER"


class InnerRunTest(unittest.TestCase):
    """What the target runs in the passing case."""

    def test_this_file_is_importable_by_path(self):
        self.assertTrue((REPO / THIS).is_file())


@unittest.skipIf(os.environ.get(INNER), "inner run of this file through make test-one")
class TestOneTargetTest(unittest.TestCase):
    def make(self, *args):
        # A stray T or make variable from an outer `make` must not reach this make.
        env = {k: v for k, v in os.environ.items() if k not in ("T", "MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
        env[INNER] = "1"
        return subprocess.run(["make", "-s", "-C", str(REPO), "test-one", *args], capture_output=True,
                              text=True, timeout=120, env=env)

    def test_it_runs_one_file(self):
        done = self.make(f"T={THIS}")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        # This file's one inner test runs; the four make tests skip in the inner run.
        self.assertRegex(done.stderr, r"Ran 5 tests in [\d.]+s\n\nOK \(skipped=4\)")

    def test_a_file_that_imports_a_neighbour_runs_as_in_make_test(self):
        done = self.make("T=tests/test_claims_anchors.py")
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertRegex(done.stderr, r"Ran [1-9]\d* tests? in [\d.]+s\n\nOK")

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
