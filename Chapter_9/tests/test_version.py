# SPDX-License-Identifier: MIT
# Off-device tests for game/version.py (cd-342.55).
#
#   python3 Chapter_9/tests/test_version.py

import os
import re
import sys
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "game"))

import version  # noqa: E402


def board(major, minor=0, micro=0):
    return types.SimpleNamespace(name="circuitpython", version=(major, minor, micro))


class TestVersion(unittest.TestCase):
    def test_version_looks_like_one(self):
        self.assertRegex(version.VERSION, r"^\d+\.\d+$")

    def test_title_says_which_circuitpython(self):
        self.assertEqual(version.label(board(10, 3, 1)), "v{}, cp10".format(version.VERSION))
        self.assertEqual(version.label(board(11)), "v{}, cp11".format(version.VERSION))

    def test_off_the_board_just_the_version(self):
        self.assertEqual(version.label(sys.implementation), "v" + version.VERSION)

    def test_fits_under_the_presents(self):
        # terminalio.FONT is 6 px a character; right-aligned at x 207, it must
        # start right of the panel's middle so it stays off TAP TO START's left.
        self.assertLessEqual(6 * len(version.label(board(11))), 207 - 120)
        self.assertTrue(re.match(r"^v[\d.]+, cp\d+$", version.label(board(10))))


if __name__ == "__main__":
    unittest.main()
