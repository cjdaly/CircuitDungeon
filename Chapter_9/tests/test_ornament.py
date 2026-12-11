# SPDX-License-Identifier: MIT
# Off-device tests for ornament.Snow's motion, with vectorio/displayio stubbed.
#
#   python3 Chapter_9/tests/test_ornament.py

import os
import sys
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "game"))

import ornament  # noqa: E402


class _Circle:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class TestSnow(unittest.TestCase):
    def setUp(self):
        vectorio = types.ModuleType("vectorio")
        vectorio.Circle = _Circle
        displayio = types.ModuleType("displayio")
        displayio.Palette = lambda n: {}
        patcher = mock.patch.dict(
            sys.modules, {"vectorio": vectorio, "displayio": displayio}
        )
        patcher.start()
        self.addCleanup(patcher.stop)

        self.flakes = []
        self.snow = ornament.Snow(self.flakes, 240, 240)
        for i, flake in enumerate(self.flakes):
            flake.y = 10 + i * 30  # distinct, known heights

    def _heights(self):
        return [flake.y for flake in self.flakes]

    def test_flakes_fall_at_snow_speed(self):
        start = self._heights()
        self.snow.update(0.0)
        self.snow.update(1.0 / 11)  # 22 px/s for 1/11 s = 2 px
        self.assertEqual(
            self._heights(), [int(y + ornament._SNOW_SPEED / 11) for y in start]
        )

    def test_flake_past_the_bottom_wraps_to_the_top(self):
        self.flakes[0].y = 240
        self.snow.update(0.0)
        self.snow.update(0.1)
        self.assertEqual(self.flakes[0].y, 0)

    def test_long_gap_does_not_collapse_flakes_into_one_row(self):
        # Snow only updates in ornament mode, so returning to that mode after
        # playing looks like a huge time step.
        self.snow.update(0.0)
        self.snow.update(60.0)
        heights = self._heights()
        self.assertEqual(len(set(heights)), len(heights), heights)

    def test_long_gap_moves_flakes_no_further_than_a_short_stall(self):
        start = self._heights()
        self.snow.update(0.0)
        self.snow.update(60.0)
        limit = ornament._SNOW_SPEED * ornament._SNOW_MAX_DT
        for before, after in zip(start, self._heights()):
            self.assertLessEqual(after - before, limit)
            self.assertGreaterEqual(after, before)


class TestOrnamentRandomness(unittest.TestCase):
    def test_positions_stay_inside_the_tree(self):
        apex_x, apex_y = ornament._APEX
        half_base = ornament._BASE_R[0] - apex_x
        height = ornament._BASE_R[1] - apex_y
        for _ in range(200):
            for x, y in ornament._scatter_positions():
                edge = (y - apex_y) * half_base / height
                self.assertLessEqual(abs(x - apex_x) + ornament._ORNAMENT_RADIUS, edge)
                self.assertLessEqual(y + ornament._ORNAMENT_RADIUS, ornament._BASE_R[1])

    def test_ornaments_never_overlap(self):
        touching2 = (2 * ornament._ORNAMENT_RADIUS) ** 2
        for _ in range(500):
            points = ornament._scatter_positions()
            for i, (x1, y1) in enumerate(points):
                for x2, y2 in points[i + 1:]:
                    self.assertGreater((x1 - x2) ** 2 + (y1 - y2) ** 2, touching2)

    def test_layouts_vary(self):
        layouts = {tuple(ornament._scatter_positions()) for _ in range(20)}
        self.assertGreater(len(layouts), 15)

    def test_next_color_always_changes_and_reaches_every_other_color(self):
        count = len(ornament._ORNAMENT_COLORS)
        for current in range(count):
            seen = {ornament._next_color_index(current) for _ in range(200)}
            self.assertEqual(seen, set(range(count)) - {current})


class TestStar(unittest.TestCase):
    def setUp(self):
        self.points = ornament._star_points((120, 58), 13, 5)

    def test_has_five_tips_and_five_notches(self):
        self.assertEqual(len(self.points), 10)
        self.assertEqual(len(set(self.points)), 10)

    def test_first_tip_points_straight_up(self):
        self.assertEqual(self.points[0], (120, 45))

    def test_is_left_right_symmetric(self):
        mirrored = {(240 - x, y) for x, y in self.points}
        self.assertEqual(mirrored, set(self.points))

    def test_tips_are_further_out_than_notches(self):
        def dist(p):
            return ((p[0] - 120) ** 2 + (p[1] - 58) ** 2) ** 0.5

        tips, notches = self.points[0::2], self.points[1::2]
        self.assertGreater(min(dist(p) for p in tips), max(dist(p) for p in notches))

    def test_stays_on_the_round_screen(self):
        for x, y in self.points:
            self.assertLess(((x - 120) ** 2 + (y - 120) ** 2) ** 0.5, 95)


if __name__ == "__main__":
    unittest.main()


class TestShow(unittest.TestCase):
    """The cycling scenes (cd-342.37), drawn with tools/fake_display's stand-ins."""

    def setUp(self):
        import tempfile

        tools = os.path.join(os.path.dirname(__file__), "..", "tools")
        sys.path.insert(0, tools)
        self.addCleanup(sys.path.remove, tools)
        patcher = mock.patch.dict(sys.modules)
        patcher.start()
        self.addCleanup(patcher.stop)
        cwd = os.getcwd()
        self.addCleanup(os.chdir, cwd)
        import art_set
        import fake_display

        fake_display.install()
        sys.modules.pop("backdrop", None)
        import backdrop

        self.backdrop_mod = backdrop
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = os.path.join(tmp.name, "rooms")
        art_set.compose("drawn", root)
        self.bd = backdrop.Backdrop(root)
        import displayio

        self.group = displayio.Group()
        self.show = ornament.Show(self.group, self.bd)

    def test_a_new_scene_on_each_entry(self):
        seen = []
        for _ in range(6):
            self.show.enter(0.0)
            seen.append(self.show.scene)
        self.assertEqual(seen, ["tree", "candy", "sleigh", "fireplace", "snowman", "tree"])

    def test_every_scene_has_its_backdrop_in_the_drawn_set(self):
        for _ in ornament.SCENES:
            self.show.enter(0.0)
            self.assertEqual(self.bd.loaded, ornament.file_name(self.show.scene))
            self.assertFalse(self.show._view.hidden)

    def test_snow_only_outdoors(self):
        snowy = {}
        for _ in ornament.SCENES:
            self.show.enter(0.0)
            snowy[self.show.scene] = not self.show._snow_group.hidden
        self.assertEqual(snowy, {"tree": True, "candy": False, "sleigh": True,
                                 "fireplace": False, "snowman": True})

    def _to(self, name):
        while self.show.scene != name:
            self.show.enter(0.0)
        return self.show._scenes[name]

    def test_the_fire_flickers_and_holds_while_handled(self):
        fire = self._to("fireplace")
        tips = set()
        for k in range(60):
            self.show.update(k * 0.05, True)
            tips.add(tuple(g.y for g, _next in fire._flames))
        self.assertGreater(len(tips), 5)
        for g, _next in fire._flames:
            self.assertIn(g.y - ornament._FLAME_BASE_Y, range(ornament._FLAME_JUMP + 1))
        self.show.update(3.1, False)
        held = [g.y for g, _next in fire._flames]
        embers = [(e.x, e.y) for e in fire._embers]
        self.assertEqual(fire._palettes[0][0], ornament._dim(ornament._FLAME_COLORS[0]))
        for k in range(10):
            self.show.update(3.2 + k * 0.1, False)
        self.assertEqual([g.y for g, _next in fire._flames], held)
        self.assertEqual([(e.x, e.y) for e in fire._embers], embers)
        self.show.update(5.0, True)
        self.assertEqual(fire._palettes[0][0], ornament._FLAME_COLORS[0])

    def test_embers_rise_and_start_again_in_the_fire(self):
        fire = self._to("fireplace")
        top = ornament._EMBER_TOP_Y
        for k in range(400):
            self.show.update(k * 0.05, True)
            for e in fire._embers:
                self.assertGreaterEqual(e.y, top - 2)
                self.assertLessEqual(e.y, ornament._FLAME_BASE_Y)

    def test_the_roof_lights_twinkle(self):
        snowman = self._to("snowman")
        before = [light.color_index for light in snowman._lights]
        self.show.update(ornament._COLOR_HOLD_MAX + 0.1, True)
        self.assertNotEqual([light.color_index for light in snowman._lights], before)

    def test_moves_on_after_its_lit_time(self):
        self.show.enter(0.0)
        self.show.update(ornament.CYCLE_S - 1, True)
        self.assertEqual(self.show.scene, "tree")
        self.show.update(ornament.CYCLE_S + 0.1, True)
        self.assertEqual(self.show.scene, "candy")

    def test_holds_while_handled(self):
        self.show.enter(0.0)
        self.show.update(ornament.CYCLE_S * 3, False)
        self.assertEqual(self.show.scene, "tree")

    def test_borrows_the_room_bitmap_and_the_room_gets_it_back(self):
        self.bd.show("Kitchen")
        self.show.enter(0.0)
        self.assertEqual(self.bd.loaded, "ornament_tree.bmp")
        self.bd.show("Kitchen")  # what nav.refresh_backdrop() does
        self.assertEqual(self.bd.loaded, "kitchen.bmp")
        self.assertFalse(self.bd.group.hidden)

    def test_dims_while_handled_and_brightens_again(self):
        self.show.enter(0.0)
        first = self.backdrop_mod.COLORS[1]
        self.show.update(1.0, False)
        self.assertEqual(self.show._view_palette[1],
                         self.backdrop_mod.scale_color(first, ornament._DIM))
        self.show.update(2.0, True)
        self.assertEqual(self.show._view_palette[1], first)

    def test_runs_without_any_art(self):
        bd = self.backdrop_mod.Backdrop("/no/such/art")
        import displayio

        show = ornament.Show(displayio.Group(), bd)
        for t in range(0, 200, 7):
            show.enter(float(t))
            show.update(t + 0.5, True)
        self.assertTrue(show._view.hidden)


class TestMotion(unittest.TestCase):
    def test_fire_inside_the_firebox(self):
        # ornament_fireplace's firebox: art x 33-87, y 61-103 -> screen 66-174, 122-206.
        for x, half, height in ornament._FLAMES:
            for px, py in ornament.flame_points(half, height):
                self.assertGreaterEqual(x + px, 66)
                self.assertLessEqual(x + px, 174)
                self.assertGreaterEqual(ornament._FLAME_BASE_Y + py, 122)
            self.assertLessEqual(ornament._FLAME_BASE_Y + ornament._FLAME_JUMP, 206)

    def test_a_flame_comes_to_a_point(self):
        points = ornament.flame_points(15, 52)
        self.assertEqual(min(y for _x, y in points), -52)
        self.assertEqual([x for x, y in points if y == -52], [0])
        self.assertEqual({y for x, y in points if abs(x) == 15}, {0})

    def test_roof_lights_on_the_round_screen(self):
        for x, y in ornament.SNOWMAN_EAVES:
            r = ornament._EAVE_RADIUS + 1
            self.assertLess(((x - 120) ** 2 + (y - 120) ** 2) ** 0.5 + r, 120)
        self.assertEqual(len(set(ornament.SNOWMAN_EAVES)), len(ornament.SNOWMAN_EAVES))

    def test_canes_stay_on_the_round_screen(self):
        for i in range(ornament._CANES):
            for k in range(50):
                x, y, frame = ornament.cane_place(i, k * 0.37)
                cx, cy = x + ornament.TILE, y + ornament.TILE  # the 32px sprite's centre
                self.assertLess(((cx - 120) ** 2 + (cy - 120) ** 2) ** 0.5 + ornament.TILE, 120)
                self.assertIn(frame, range(8))

    def test_canes_spin(self):
        frames = {ornament.cane_place(0, k * 0.1)[2] for k in range(40)}
        self.assertEqual(frames, set(range(8)))

    def test_sleigh_crosses_left_to_right_then_rests(self):
        xs = [ornament.sleigh_place(t * 0.5, 0.0) for t in range(int(ornament._FLY_S * 2))]
        self.assertTrue(all(p is not None for p in xs))
        self.assertEqual([p[0] for p in xs], sorted(p[0] for p in xs))
        self.assertLess(xs[0][0], 0)
        self.assertIsNone(ornament.sleigh_place(ornament._FLY_S + 0.5, 0.0))
