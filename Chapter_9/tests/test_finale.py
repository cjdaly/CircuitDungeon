# SPDX-License-Identifier: MIT
# Off-device tests for game/finale.py: the finale's beats and where the
# critters are while they're loose -- cd-342.6, cd-342.52.
#
#   python3 Chapter_9/tests/test_finale.py

import math
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "game"))

import comic_shapes  # noqa: E402
import finale  # noqa: E402

_FLOOR = 162  # every room's floor or ground starts at or above this (cd-342.51)
_HOP_MAX = 20


def _feet(y):
    return y + 31


class TestOnTheGround(unittest.TestCase):
    """cd-342.52: hopping on the floor, never flying -- that's the reindeer's lap."""

    def test_the_chaos_stays_on_the_floor_but_for_hops(self):
        for i in range(finale.MAX_TOWER):
            for k in range(200):
                x, y, _right = finale.chaos_place(i, k * 0.05)
                with self.subTest(i=i, t=k * 0.05):
                    self.assertGreaterEqual(_feet(y), _FLOOR + 20 - _HOP_MAX)
                    self.assertLessEqual(_feet(y), 212)
                    self.assertTrue(0 <= x + 16 <= 240)

    def test_the_chaos_goes_back_and_forth_hopping(self):
        xs = [finale.chaos_place(0, k * 0.05)[0] for k in range(100)]
        self.assertGreater(max(xs) - min(xs), 120)
        feet = [_feet(finale.chaos_place(0, k * 0.02)[1]) for k in range(100)]
        self.assertGreater(max(feet) - min(feet), 8)  # hops

    def test_the_parade_stands_on_the_floor_clear_of_the_item_in_hand(self):
        for i in range(finale.MAX_TOWER):
            x, y = finale.parade_place(i)
            with self.subTest(i=i):
                self.assertGreaterEqual(_feet(y), 186)
                self.assertGreaterEqual(x, 88)  # the held item is bottom left, to x 84
                self.assertLess(math.hypot(x + 16 - 120, y + 16 - 120), 104)

    def test_the_parade_wanders_and_hops(self):
        for i in range(finale.MAX_TOWER):
            path = [finale.parade_at(i, k * 0.05) for k in range(120)]
            xs = [p[0] for p in path]
            feet = [_feet(p[1]) for p in path]
            home = _feet(finale.parade_place(i)[1])
            with self.subTest(i=i):
                self.assertGreater(max(xs) - min(xs), 20)
                self.assertGreaterEqual(min(xs), 88)
                self.assertEqual(max(feet), home)  # back down on the floor between hops
                self.assertGreater(home - min(feet), 4)
                self.assertLessEqual(home - min(feet), 10)


class TestFlight(unittest.TestCase):
    """cd-342.58: the reindeer flies a figure 8 round the tree, twice."""

    def path(self):
        steps = 400
        return [finale.flight_place(finale.FLIGHT_S * k / steps) for k in range(steps + 1)]

    def test_twice_round_an_8(self):
        self.assertEqual(finale.EIGHTS, 2)
        crossings = [k / 2 * finale.EIGHT_S for k in range(2 * finale.EIGHTS + 1)]
        for t in crossings:  # through the middle every half 8
            self.assertEqual(finale.flight_place(t)[:2], finale.EIGHT_AT)
        cx, cy = finale.EIGHT_AT
        for n in range(finale.EIGHTS):
            start = n * finale.EIGHT_S
            right = finale.flight_place(start + finale.EIGHT_S / 4)
            left = finale.flight_place(start + 3 * finale.EIGHT_S / 4)
            self.assertGreater(right[0], cx + 60)  # a loop out each side of the tree
            self.assertLess(left[0], cx - 60)
            self.assertEqual(right[1], cy)
            # Up into the right loop, up into the left: the two loops turn opposite ways.
            self.assertLess(finale.flight_place(start + 0.2)[1], cy)
            self.assertLess(finale.flight_place(start + finale.EIGHT_S / 2 + 0.2)[1], cy)

    def test_faces_the_way_it_flies(self):
        path = self.path()
        for (x0, _y0, _r), (x1, _y1, right) in zip(path, path[1:]):
            if abs(x1 - x0) > 1:
                self.assertEqual(right, x1 > x0)

    def test_stays_on_the_round_panel_and_below_the_room_name(self):
        for x, y, _right in self.path():
            self.assertGreaterEqual(y, 60)
            for px, py in ((x, y), (x + 32, y), (x, y + 32), (x + 32, y + 32)):
                self.assertLessEqual(math.hypot(px - 120, py - 120), 120)

    def test_the_beat_holds_for_the_whole_flight(self):
        (beat,) = finale.liftoff()
        self.assertGreater(beat.duration, finale.FLIGHT_S)


class TestHup(unittest.TestCase):
    def test_hup_is_beside_the_tower_not_over_it(self):
        sys.path.insert(0, os.path.dirname(__file__))
        import test_hunt  # the title font's real widths
        width = test_hunt._px("HUP!", test_hunt._TITLE)
        hups = [b for b in finale.tower(3) if b.burst]
        self.assertEqual(len(hups), 3)
        for beat in hups:
            x, y = beat.burst_at
            self.assertLess(x + width // 2, 104)  # the word clears the tower (x 104 on)
            rx, ry = comic_shapes.burst_radii(width)
            points = comic_shapes.burst_points(x, y, rx, ry, grow=3)
            self.assertLessEqual(max(px for px, _py in points), 104 + 16)  # spike tips only
            self.assertTrue(all(math.hypot(px - 120, py - 120) <= 120 for px, py in points))


class TestDownOffTheTower(unittest.TestCase):
    """Chris's playtest 2026-12-10: the batteries go in your hand and the tower
    comes down a critter at a time, rather than flashing onto the floor."""

    def test_the_wander_starts_right_on_the_spot(self):
        for i in range(finale.MAX_TOWER):
            for way in (1, -1):
                x, y, _right = finale.parade_at(i, 0.0, way)
                with self.subTest(i=i, way=way):
                    self.assertEqual((x, y), finale.parade_place(i))

    def test_the_wander_goes_on_the_way_it_was_going(self):
        for i in range(finale.MAX_TOWER):
            spot = finale.parade_place(i)[0]
            right = finale.parade_at(i, 0.1, 1)
            left = finale.parade_at(i, 0.1, -1)
            with self.subTest(i=i):
                self.assertGreater(right[0], spot)
                self.assertTrue(right[2])
                self.assertLess(left[0], spot)
                self.assertFalse(left[2])

    def test_the_top_one_comes_down_first(self):
        n = finale.MAX_TOWER
        landed = [finale.unstack_landed(i, n) for i in range(n)]
        self.assertEqual(landed, sorted(landed, reverse=True))
        self.assertAlmostEqual(landed[-1], finale.HOP_S)  # the top one: straight off

    def test_the_unstack_lasts_till_the_bottom_one_is_down(self):
        for n in (1, 3, finale.MAX_TOWER):
            stow, down = finale.unstack(n)
            with self.subTest(n=n):
                self.assertEqual(stow.shot, finale.STOW)
                self.assertGreaterEqual(stow.duration, finale.STOW_S)
                self.assertEqual(down.shot, finale.UNSTACK)
                self.assertGreater(down.duration, finale.unstack_landed(0, n))


if __name__ == "__main__":
    unittest.main()
