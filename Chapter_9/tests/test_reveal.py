# SPDX-License-Identifier: MIT
"""reveal.py: a hiding critter is small; found, it jumps out big beside its spot -- cd-342.53."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game"))

import clearance  # noqa: E402
import reveal  # noqa: E402

_SPOT = (88, 112, 152, 176)  # scene_view's spot: 64x64 at (88, 112)
_SPOT_TOP = 130  # where a spot's art starts (backdrop.tile_tops), a typical one
_TAP_DISK = (120, 120, 60)  # edge_gesture's centre disk


def _times(step=0.02):
    t = 0.0
    while t < reveal.REVEAL_S + 0.5:
        yield t
        t += step


class TestHiding(unittest.TestCase):
    def test_it_peeks_over_the_spot_small_and_in_the_tap_disk(self):
        for t in (0.0, 0.6, 1.2, 1.8):
            y = reveal.peek_y(_SPOT_TOP, t)
            self.assertLess(y, _SPOT_TOP)  # its head shows over the spot
            self.assertGreater(y + reveal.SMALL, _SPOT_TOP)  # the rest is behind it
            cx, cy, r = _TAP_DISK
            head = (reveal.HIDE_X + reveal.SMALL // 2, y + 8)
            self.assertLess((head[0] - cx) ** 2 + (head[1] - cy) ** 2, r * r)


class TestReveal(unittest.TestCase):
    def test_it_starts_where_it_was_peeking(self):
        x, y, small, _right = reveal.reveal_at(_SPOT_TOP, 0.0)
        self.assertTrue(small)
        self.assertEqual((x, y), (reveal.HIDE_X, reveal.peek_y(_SPOT_TOP, 0)))

    def test_small_while_behind_the_spot_then_big_in_front(self):
        sizes = [reveal.reveal_at(_SPOT_TOP, t)[2] for t in _times()]
        self.assertTrue(sizes[0])
        self.assertFalse(sizes[-1])
        flips = sum(1 for a, b in zip(sizes, sizes[1:]) if a != b)
        self.assertEqual(flips, 1)  # pops big once, and stays big

    def test_it_pops_big_clear_of_the_spot_where_the_small_one_topped_out(self):
        before = after = None
        for t in _times(0.005):
            x, y, small, _right = reveal.reveal_at(_SPOT_TOP, t)
            if small:
                before = (x, y)
            elif after is None:
                after = (x, y)
        self.assertLessEqual(before[1] + reveal.SMALL, _SPOT_TOP)  # out of the spot
        centre_small = (before[0] + reveal.SMALL // 2, before[1] + reveal.SMALL // 2)
        centre_big = (after[0] + reveal.BIG // 2, after[1] + reveal.BIG // 2)
        self.assertLess(abs(centre_small[0] - centre_big[0]), 8)
        self.assertLess(abs(centre_small[1] - centre_big[1]), 8)

    def test_it_ends_up_waiting_beside_the_spot_not_on_it(self):
        x, y, small, right = reveal.reveal_at(_SPOT_TOP, reveal.REVEAL_S)
        self.assertEqual((x, y, small, right), reveal.WAIT + (False, False))
        waiting = (x, y, x + reveal.BIG, y + reveal.BIG)
        self.assertLess(clearance.overlap(waiting, _SPOT), reveal.BIG * reveal.BIG // 4)

    def test_it_dances_turning_each_hop(self):
        facing = [reveal.reveal_at(_SPOT_TOP, t)[3] for t in _times()
                  if reveal.LEAD_S <= t < reveal.REVEAL_S]
        turns = sum(1 for a, b in zip(facing, facing[1:]) if a != b)
        self.assertGreaterEqual(turns, 2)

    def test_it_stays_on_the_panel_and_off_the_right_marker(self):
        for t in _times():
            x, y, small, _right = reveal.reveal_at(_SPOT_TOP, t)
            size = reveal.SMALL if small else reveal.BIG
            self.assertGreaterEqual(x, 0)
            self.assertLessEqual(x + size, 240 - 22 - 9)  # nav_view's marker, left edge
            self.assertGreaterEqual(y, 0)
            self.assertLessEqual(y + size, 240)

    def test_the_found_burst_waits_for_the_landing_and_is_up_top(self):
        _x, y, small, _right = reveal.reveal_at(_SPOT_TOP, reveal.LEAD_S)
        self.assertFalse(small)
        self.assertGreaterEqual(y, reveal.WAIT[1] - 20)  # down (or hopping) by WAIT
        self.assertLess(reveal.FOUND_AT[1], reveal.WAIT[1] - 30)


if __name__ == "__main__":
    unittest.main()
