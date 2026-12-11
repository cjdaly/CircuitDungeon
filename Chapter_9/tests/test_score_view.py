# SPDX-License-Identifier: MIT
# Off-device tests for the post-game's scoreboard (cd-342.59): game/score_view.py,
# drawn with tools/fake_display's stand-ins.
#
#   python3 Chapter_9/tests/test_score_view.py

import math
import os
import sys
import unittest
from unittest import mock

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "game"))


class TestScoreboard(unittest.TestCase):
    def setUp(self):
        tools = os.path.join(_HERE, "..", "tools")
        sys.path.insert(0, tools)
        self.addCleanup(sys.path.remove, tools)
        patcher = mock.patch.dict(sys.modules)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(os.chdir, os.getcwd())
        import fake_display

        fake_display.install()
        sys.modules.pop("score_view", None)
        import displayio
        import score_view

        self.sv = score_view
        self.parent = displayio.Group()
        self.board = score_view.Scoreboard(self.parent)
        sheet = displayio.Bitmap(96, 32, 2)
        self.icons = [(sheet, displayio.Palette(2), tile, 32) for tile in range(3)]

    def score(self, *counts, new=None):
        return tuple((icon, count, i == new) for i, (icon, count) in
                     enumerate(zip(self.icons, counts)))

    def test_the_digits(self):
        blank = len(self.sv._DIGITS)
        self.assertEqual(self.sv.digits_of(0), [0, blank, blank])
        self.assertEqual(self.sv.digits_of(42), [4, 2, blank])
        self.assertEqual(self.sv.digits_of(12345), [9, 9, 9])

    def test_hidden_till_shown_and_on_the_round_panel(self):
        self.assertTrue(self.board.group.hidden)
        for counts in ((0, 0, 0), (3, 1, 0), (99, 99, 99), (999, 999, 999)):
            with self.subTest(counts=counts):
                x0, y0, x1, y1 = self.board.show(self.score(*counts))
                self.assertFalse(self.board.group.hidden)
                self.assertEqual(self.sv.panel_rect(counts), (x0, y0, x1, y1))
                for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                    self.assertLessEqual(math.hypot(x - 120, y - 120), 120)

    def test_each_count_beside_its_picture_the_new_one_red(self):
        self.board.show(self.score(3, 12, 0, new=1))
        icons, numbers = self.board._icons, self.board._numbers
        self.assertEqual([grid[0] for grid in icons], [0, 1, 2])
        blank = len(self.sv._DIGITS)
        self.assertEqual([[n[0][j] for j in range(3)] for n in numbers],
                         [[3, blank, blank], [1, 2, blank], [0, blank, blank]])
        for icon, number in zip(icons, numbers):
            self.assertEqual(number.x, icon.x + 32 + self.sv._ICON_GAP)
        self.assertEqual({icon.x for icon in icons}, {icons[0].x})  # a row each
        self.assertLess(icons[0].y, icons[1].y)
        self.assertLess(icons[1].y, icons[2].y)
        self.assertIs(numbers[1][0].pixel_shader, self.board._red)
        self.assertIs(numbers[0][0].pixel_shader, self.board._ink)

    def test_six_treats_are_two_columns_of_three(self):
        # v1.2: six treats; the first three keep the left column.
        import displayio

        sheet = displayio.Bitmap(192, 32, 2)
        self.icons = [(sheet, displayio.Palette(2), tile, 32) for tile in range(6)]
        self.board.show(self.score(3, 12, 0, 5, 1, 0, new=4))
        icons, numbers = self.board._icons, self.board._numbers
        self.assertEqual([grid[0] for grid in icons], list(range(6)))
        left, right = icons[:3], icons[3:]
        self.assertEqual({i.x for i in left}, {left[0].x})
        self.assertEqual({i.x for i in right}, {right[0].x})
        self.assertGreater(right[0].x, numbers[1].x + 2 * 6 * self.sv._DIGIT_SCALE)
        self.assertEqual([i.y for i in left], [i.y for i in right])
        self.assertIs(numbers[4][0].pixel_shader, self.board._red)

    def test_six_treats_fit_the_round_panel(self):
        # Up to 99 of each, which is plenty: 3-digit counts in both columns
        # would clip the corners.
        import displayio

        sheet = displayio.Bitmap(192, 32, 2)
        self.icons = [(sheet, displayio.Palette(2), tile, 32) for tile in range(6)]
        for counts in ((0,) * 6, (99,) * 6, (150, 99, 99, 9, 9, 9)):
            with self.subTest(counts=counts):
                x0, y0, x1, y1 = self.board.show(self.score(*counts))
                for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
                    self.assertLessEqual(math.hypot(x - 120, y - 120), 120)
                self.assertGreater(y0, 50)  # clear of the room name (nav_view, y 50)


class TestOnTheStage(unittest.TestCase):
    def test_a_score_beat_lasts_a_few_seconds(self):
        from beats import SCORE_S, Beat

        self.assertEqual(Beat(score=((None, 1, True),)).duration, SCORE_S)


if __name__ == "__main__":
    unittest.main()
