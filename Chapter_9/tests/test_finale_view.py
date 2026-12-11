# SPDX-License-Identifier: MIT
# Off-device tests for game/finale_view.py, drawn with tools/fake_display's
# stand-ins: the parade moves without jumping -- walking into a room, up the
# tower, and down again with the batteries in your hand (Chris's playtest
# 2026-12-10: they'd flashed from the tower straight onto the floor). And
# scene_view's toss, which flies the batteries -- and any lure you take --
# into your hand, bottom left.
#
#   python3 Chapter_9/tests/test_finale_view.py

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "game"))

_FRAME_S = 0.05  # the board's ticks are about this
# The most a critter moves in one frame: a hop up the tower is the fastest
# thing in it (about 18 px a frame); a jump from one spot to another is 70+.
_MOST_PX = 24


class TestNoJumps(unittest.TestCase):
    def setUp(self):
        import tempfile

        tools = os.path.join(os.path.dirname(__file__), "..", "tools")
        sys.path.insert(0, tools)
        self.addCleanup(sys.path.remove, tools)
        patcher = mock.patch.dict(sys.modules)
        patcher.start()
        self.addCleanup(patcher.stop)
        import art_set
        import fake_display

        fake_display.install()
        # Every game module afresh, on these fakes: another test's stubs may
        # be in the ones already loaded (patch.dict puts them all back after).
        game = os.path.realpath(os.path.join(os.path.dirname(__file__), "..", "game"))
        for name, module in list(sys.modules.items()):
            path = getattr(module, "__file__", None) or ""
            if path and os.path.realpath(os.path.dirname(path)) == game:
                del sys.modules[name]
        import critters
        import finale
        import scene_view
        import story

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = os.path.join(tmp.name, "rooms")
        art_set.compose("drawn", root)
        self.finale, self.story = finale, story
        self.view = scene_view.SceneView(root)
        roster = critters.make_roster(choice=lambda options: options[0])
        self.parade = tuple((c.species, c.sprite) for c in roster.all())[:finale.MAX_TOWER]
        self.now = 0.0
        self.worst = {}

    def _grids(self):
        return self.view._finale._grids

    def _run(self, seconds, shot="none"):
        """Let `seconds` pass a frame at a time, noting the biggest move."""
        before = [(g.x, g.y) if not g.hidden else None for g in self._grids()]
        end = self.now + seconds
        while self.now < end - 1e-9:
            self.now += _FRAME_S
            self.view.update(self.now)
            after = [(g.x, g.y) if not g.hidden else None for g in self._grids()]
            for i, (a, b) in enumerate(zip(before, after)):
                if a is not None and b is not None:
                    moved = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
                    if moved > self.worst.get(shot, (0,))[0]:
                        self.worst[shot] = (moved, i, a, b)
            before = after

    def _play(self, beats):
        for beat in beats:
            self.view.shot(beat.shot, self.now)
            self._run(beat.duration, beat.shot)

    def _show(self, came_by):
        from story import Scene

        self.view.show(Scene(parade=self.parade, follower_from=came_by, held="batteries"),
                       self.now)

    def _assert_smooth(self):
        for shot, (moved, i, a, b) in self.worst.items():
            with self.subTest(shot=shot):
                self.assertLessEqual(moved, _MOST_PX,
                                     "critter {} {} -> {} in a frame".format(i, a, b))

    def test_walking_in_runs_straight_on_into_milling_about(self):
        from rooms import LEFT, RIGHT, UP

        for came_by in (RIGHT, LEFT, UP):
            self._show(came_by)
            self._run(4.0, came_by)
        self._assert_smooth()

    def test_up_the_tower_and_down_again_without_a_jump(self):
        finale = self.finale
        from rooms import RIGHT

        self._show(RIGHT)  # into the Odd Corner, behind you
        n = len(self.parade)
        from beats import Beat

        self._play([Beat(shot=finale.tower_shot(0), duration=3.0)])  # "Everybody up!"
        self._play(finale.tower(n))
        self._play(finale.unstack(n))
        self.view.shot(None, self.now)  # "Now, everyone home!"
        self._run(3.0)
        self._assert_smooth()
        self.assertIn(finale.UNSTACK, self.worst)  # they did move, coming down

    def test_the_batteries_end_up_in_your_hand(self):
        finale = self.finale
        from rooms import RIGHT

        self._show(RIGHT)
        n = len(self.parade)
        self._play(finale.tower(n))
        stow, down = finale.unstack(n)
        view = self.view
        view.shot(stow.shot, self.now)
        self._run(0.2)
        self.assertTrue(view._finale._batteries.hidden)  # out of its paws...
        self.assertFalse(view._toss_layer.hidden)  # ...and flying, like any item you take
        self.assertTrue(view._held_layer.hidden)
        self._run(stow.duration - 0.2)
        self.assertTrue(view._toss_layer.hidden)
        self.assertFalse(view._held_layer.hidden)  # in your hand
        view.shot(down.shot, self.now)
        view.update(self.now)
        self.assertTrue(view._finale._batteries.hidden)
        self.assertFalse(view._held_layer.hidden)  # ...the tower coming down

    def test_a_lure_you_take_flies_into_your_hand(self):
        from story import Scene

        import walk

        view = self.view
        view.show(Scene(lure="ball of yarn"), self.now)
        self._run(0.3)
        view.show(Scene(held="ball of yarn"), self.now)  # tapped: took it
        layer = view._toss_layer
        self.assertFalse(layer.hidden)
        self.assertTrue(view._held_layer.hidden)  # not in your hand yet
        self.assertEqual(layer.scale, 2)  # as big as it was, to start with
        path = []
        while not layer.hidden:
            path.append((layer.x + 16 * layer.scale, layer.y + 16 * layer.scale))
            self._run(_FRAME_S)
        self.assertFalse(view._held_layer.hidden)  # landed
        self.assertAlmostEqual(len(path) * _FRAME_S, walk.TOSS_S, delta=2 * _FRAME_S)
        # Up in an arc on the way down to the bottom left.
        self.assertLess(min(y for _x, y in path), path[0][1])
        self.assertLess(path[-1][0], path[0][0])
        self.assertGreater(path[-1][1], path[0][1])

    def test_moving_on_mid_flight_puts_it_straight_in_your_hand(self):
        from story import Scene

        view = self.view
        view.show(Scene(lure="ball of yarn"), self.now)
        view.show(Scene(held="ball of yarn"), self.now)
        self._run(0.1)
        view.show(Scene(held="ball of yarn"), self.now)  # the next room
        self.assertTrue(view._toss_layer.hidden)
        self.assertFalse(view._held_layer.hidden)

    def _record_writes(self):
        """Every hidden / flip_x write to the critter grids, (grid, name, value)."""
        writes = []
        for grid in self._grids():
            base = type(grid)

            class Recording(base):
                def __setattr__(self, name, value, _base=base):
                    if name in ("hidden", "flip_x"):
                        writes.append((id(self), name, value))
                    _base.__setattr__(self, name, value)

            grid.__class__ = Recording
        return writes

    def _assert_steady(self, seconds):
        """Frame by frame: a critter drawn before and after a frame was never
        hidden in it, nor turned and turned back (the board's flicker,
        Chris's playtest 2026-12-10)."""
        writes = self._record_writes()
        for _ in range(int(seconds / _FRAME_S)):
            del writes[:]
            self.now += _FRAME_S
            self.view.update(self.now)
            for grid in self._grids():
                mine = [(name, value) for g, name, value in writes if g == id(grid)]
                if not grid.hidden:
                    self.assertNotIn(("hidden", True), mine)
                self.assertLessEqual(sum(1 for name, _ in mine if name == "flip_x"), 1)

    def test_the_parade_does_not_flicker(self):
        from rooms import RIGHT

        self._show(RIGHT)
        self._assert_steady(5.0)

    def test_the_critters_at_home_do_not_flicker(self):
        from story import Scene

        crew = self.parade
        life = (crew, (crew[1][0],), 7, ("left", "right", "up"))
        boxes = tuple((species, self.story.BOX_HOME, sprite) for species, sprite in crew)
        self.view.show(Scene(boxes=boxes, home_life=life), self.now)
        self._assert_steady(20.0)
        shown = sum(1 for grid in self._grids() if not grid.hidden)
        self.assertIn(shown, (3, 4))  # one or two out
        sitters = self.view._home._sitters
        self.assertTrue(all(sitter.group.hidden for sitter in sitters))  # these are them now

    def test_the_escape_does_not_flicker(self):
        """Chris's playtest 2026-12-11: ZOOM! flickered, sometimes. Through every
        shot of the escape, nothing that shows before and after a frame is
        hidden in it (home_view)."""
        import escape
        from rooms import DOWN, LEFT, RIGHT, UP
        from story import BOX_CLOSED, BOX_HOME, Escape, Scene

        home = self.view._home
        nodes = [g.group for g in home._boxes + home._sitters]
        nodes += [g.group for g in (home._runner, home._speed, home._close_critter,
                                    home._close_box, home._lid, home._big) + home._wiggles]
        nodes += [home._title, home._close, home._wide]
        writes = []
        for node in nodes:
            base = type(node)

            class Recording(base):
                def __setattr__(self, name, value, _base=base):
                    if name == "hidden":
                        writes.append((id(self), value))
                    _base.__setattr__(self, name, value)

            node.__class__ = Recording
        crew = self.parade
        for way in (UP, LEFT, RIGHT, DOWN):
            species, sprite = crew[2]
            boxes = tuple((s, BOX_CLOSED if s == species else BOX_HOME, p) for s, p in crew)
            self.view.show(Scene(boxes=boxes), self.now)
            self.view.set_escape(Escape(species, sprite, "Pip", way))
            for beat in escape.cutscene():
                self.view.shot(beat.shot, self.now)
                for _ in range(int(beat.duration / _FRAME_S)):
                    shown = [not node.hidden for node in nodes]
                    del writes[:]
                    self.now += _FRAME_S
                    self.view.update(self.now)
                    for node, was in zip(nodes, shown):
                        if was and not node.hidden:
                            with self.subTest(way=way, shot=beat.shot):
                                self.assertNotIn((id(node), True), writes)

    def test_a_tap_after_does_not_send_them_back_to_their_spots(self):
        from rooms import RIGHT

        self._show(RIGHT)
        self._run(4.0)
        before = [(g.x, g.y) for g in self._grids()]
        self._show(None)  # a tap shows the same room again
        self.view.update(self.now)
        self.assertEqual([(g.x, g.y) for g in self._grids()], before)


if __name__ == "__main__":
    unittest.main()
