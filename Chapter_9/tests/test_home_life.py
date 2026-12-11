# SPDX-License-Identifier: MIT
# Off-device tests for game/home_life.py: the critters at home in the
# post-game -- cd-342.74 (Chris's playtest 2026-12-10).
#
#   python3 Chapter_9/tests/test_home_life.py

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "game"))

import home_life  # noqa: E402
from rooms import LEFT, RIGHT, UP  # noqa: E402

# home_view's: each present's top-left, and a sitter this far up from it.
SLOTS = ((40, 168), (72, 160), (104, 172), (136, 160), (168, 168))
_ON_BOX = 24
PERCHES = tuple((x, y - _ON_BOX) for x, y in SLOTS)
_FRAME_S = 0.05
_INSET = 4  # the sprites' clear edge: touching there isn't bumping


def _life(away=(1,), doors=(RIGHT, LEFT, UP), seed=7):
    return home_life.Life(PERCHES, homes=(0, 1, 2, 3, 4), away=away, doors=doors, seed=seed)


def _overlap(a, b):
    ax, ay = a[0] + _INSET, a[1] + _INSET
    bx, by = b[0] + _INSET, b[1] + _INSET
    size = 32 - 2 * _INSET
    return ax < bx + size and bx < ax + size and ay < by + size and by < ay + size


def _run(life, seconds):
    frames = []
    for k in range(int(seconds / _FRAME_S)):
        frames.append(life.at(k * _FRAME_S))
    return frames


class TestNobodyBumps(unittest.TestCase):
    def test_one_in_the_air_at_a_time(self):
        for seed in (1, 7, 99):
            for frame in _run(_life(seed=seed), 600):
                self.assertLessEqual(sum(1 for p in frame if p and p[3]), 1)

    def test_nobody_overlaps_anybody(self):
        for seed in (1, 7, 99, 12345):
            for k, frame in enumerate(_run(_life(seed=seed), 600)):
                here = [p for p in frame if p]
                for i in range(len(here)):
                    for j in range(i + 1, len(here)):
                        with self.subTest(seed=seed, t=k * _FRAME_S):
                            self.assertFalse(_overlap(here[i], here[j]),
                                             "{} and {}".format(here[i], here[j]))

    def test_never_two_on_a_box(self):
        life = _life()
        for k in range(12000):
            life.at(k * _FRAME_S)
            boxes = [box for box in life.on if box is not None]
            self.assertEqual(len(boxes), len(set(boxes)))


class TestComingAndGoing(unittest.TestCase):
    def test_one_or_two_out_and_they_change(self):
        for seed in (1, 7, 99):
            outs, seen_out = set(), set()
            for frame in _run(_life(seed=seed), 600):
                missing = [i for i, p in enumerate(frame) if p is None]
                if not any(p and p[3] for p in frame):  # nobody on the move
                    outs.add(len(missing))
                seen_out.update(missing)
            with self.subTest(seed=seed):
                self.assertLessEqual(outs, {1, 2})
                self.assertGreater(len(seen_out), 2)  # different ones go out over time

    def test_someone_comes_or_goes_within_half_a_minute(self):
        frames = _run(_life(), 30)
        first = tuple(p is None for p in frames[0])
        self.assertTrue(any(tuple(p is None for p in f) != first for f in frames))

    def test_they_stay_under_the_room_name(self):
        for seed in (1, 7, 99):
            for frame in _run(_life(seed=seed), 600):
                for p in frame:
                    if p is not None:  # its band ends about y 64 (nav_view, room_banner)
                        self.assertGreaterEqual(p[1], 72)

    def test_no_side_doors_nobody_comes_or_goes(self):
        frames = _run(_life(doors=(UP,)), 120)
        self.assertTrue(all(f[1] is None for f in frames))  # still out
        self.assertTrue(all(f[0] is not None for f in frames))

    def test_they_hop_about_when_you_wait(self):
        frames = _run(_life(), 10)
        boxes = set()
        for f in frames:
            for p in f:
                if p and not p[3]:
                    boxes.add(p[0])
        self.assertGreater(len(boxes), 4)  # on more boxes than they started on

    def test_on_their_own_boxes_as_you_walk_in(self):
        first = _life(away=(1, 3)).at(0.0)
        self.assertIsNone(first[1])
        self.assertIsNone(first[3])
        for i in (0, 2, 4):
            x, y, _right, flying = first[i]
            self.assertEqual(x, PERCHES[i][0])
            self.assertFalse(flying)

    def test_the_same_seed_plays_the_same(self):
        self.assertEqual(_run(_life(seed=5), 60), _run(_life(seed=5), 60))
        self.assertNotEqual(_run(_life(seed=5), 60), _run(_life(seed=6), 60))


if __name__ == "__main__":
    unittest.main()
