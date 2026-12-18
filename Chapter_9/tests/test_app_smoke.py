# SPDX-License-Identifier: MIT
# Off-device smoke test for game/app.py's main loop -- cd-342.2.
#
#   python3 Chapter_9/tests/test_app_smoke.py
#
# app.run() takes its hardware as arguments, and the displayio-family
# modules it draws with are stubbed here with just enough surface to be
# constructed and poked. This catches wiring bugs (wrong attribute, wrong
# call shape, mode/blanker/gesture interplay) that otherwise only show up as
# a black screen on the board. It does NOT check what anything looks like --
# rendering is still desk-checked / on-device.

import gc
import os
import sys
import types
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "game"))

_STUBBED = ("displayio", "vectorio", "bitmaptools", "adafruit_display_text",
            "adafruit_display_text.bitmap_label",
            "adafruit_bitmap_font", "adafruit_bitmap_font.bitmap_font", "terminalio")
_GAME_MODULES = ("app", "title_view", "gift_tag", "backdrop", "nav_view", "room_banner", "comic", "comic_fonts", "ornament",
                 "scene_view")
_GAME_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game")
_saved = {}
_labels = []


class _Group(list):
    def __init__(self, x=0, y=0, scale=1):
        super().__init__()
        self.x, self.y, self.scale, self.hidden = x, y, scale, False


class _Bitmap:
    def __init__(self, width=0, height=0, *a, **k):
        self.width, self.height = width, height

    def __setitem__(self, position, value):
        pass

    def __getitem__(self, position):
        return 1


class _Palette(dict):
    def __init__(self, n=1):
        super().__init__()

    def make_transparent(self, index):
        pass


class _OnDiskBitmap(_Bitmap):
    def __init__(self, path):
        if not os.path.exists(os.path.join(_GAME_DIR, path.lstrip("/"))):
            raise OSError("no bitmap file: " + path)
        self.pixel_shader = _Palette()


class _TileGrid:
    def __init__(self, *a, pixel_shader=None, width=1, height=1, tile_width=16,
                 tile_height=16, x=0, y=0, **k):
        self.x, self.y, self.hidden = x, y, False
        self.pixel_shader = pixel_shader
        self.width, self.height = width, height
        self.tile_width, self.tile_height = tile_width, tile_height
        self.flip_x = self.flip_y = False
        self._tile = 0

    def __setitem__(self, position, tile):
        self._tile = tile

    def __getitem__(self, position):  # as displayio's: the views read before they write
        return self._tile


class _Shape:
    def __init__(self, **kw):
        self.__dict__.update(kw)


class _Glyph:
    width, height, dx, dy, shift_x = 10, 18, 0, 0, 12

    def __init__(self):
        self.bitmap = _Bitmap(self.width, self.height, 2)


class _Font:
    def __init__(self, path):
        if not os.path.exists(os.path.join(_GAME_DIR, path)):  # relative, as on the device
            raise OSError("no font file: " + path)

    def get_bounding_box(self):
        return (23, 21, -1, -2)

    def get_glyph(self, code):
        return _Glyph()

    def load_glyphs(self, glyphs):
        pass


class _Label:
    def __init__(self, font, **kw):
        self.text = ""
        self.hidden = False  # as displayio's
        self.__dict__.update(kw)
        _labels.append(self)

    @property
    def bounding_box(self):
        return (0, 0, 10 * len(self.text), 24)


def setUpModule():
    if not hasattr(gc, "mem_free"):  # CircuitPython-only
        gc.mem_free = lambda: 0
    for name in _STUBBED + _GAME_MODULES:
        _saved[name] = sys.modules.pop(name, None)
    displayio = types.ModuleType("displayio")
    displayio.Group, displayio.Bitmap = _Group, _Bitmap
    displayio.Palette, displayio.TileGrid = _Palette, _TileGrid
    displayio.OnDiskBitmap = _OnDiskBitmap
    vectorio = types.ModuleType("vectorio")
    vectorio.Circle = vectorio.Rectangle = vectorio.Polygon = _Shape
    font_pkg = types.ModuleType("adafruit_bitmap_font")
    font_mod = types.ModuleType("adafruit_bitmap_font.bitmap_font")
    font_mod.load_font = _Font
    font_pkg.bitmap_font = font_mod
    bitmaptools = types.ModuleType("bitmaptools")
    bitmaptools.fill_region = lambda *a: None
    pkg = types.ModuleType("adafruit_display_text")
    bl = types.ModuleType("adafruit_display_text.bitmap_label")
    bl.Label = _Label
    pkg.bitmap_label = bl
    terminalio = types.ModuleType("terminalio")
    terminalio.FONT = object()  # the board's built-in font: the title's version line
    sys.modules.update({
        "terminalio": terminalio,
        "displayio": displayio, "vectorio": vectorio, "bitmaptools": bitmaptools,
        "adafruit_display_text": pkg, "adafruit_display_text.bitmap_label": bl,
        "adafruit_bitmap_font": font_pkg, "adafruit_bitmap_font.bitmap_font": font_mod,
    })


def tearDownModule():
    if getattr(gc.mem_free, "__name__", "") == "<lambda>":
        del gc.mem_free
    for name, mod in _saved.items():
        if mod is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = mod


class _Display:
    root_group = None

    def refresh(self, **_):
        self.__dict__.setdefault("refreshed", []).append(self.root_group)
        return True


class _Backlight:
    value = True


class _WatchedBacklight:
    """Starts off, as main.py leaves it; notes what had been drawn when it came on."""

    def __init__(self, display):
        self._display, self._value, self.lit_after = display, False, None

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, on):
        if on and self.lit_after is None:
            self.lit_after = list(getattr(self._display, "refreshed", []))
        self._value = on


class _Clock:
    def __init__(self):
        self.t = 100.0
        self.on_tick = None

    def now(self):
        return self.t

    def sleep(self, dt):
        self.t += dt
        if self.on_tick:
            self.on_tick()


class _Touch:
    """Scripted touch: `windows` = [(t0, t1, fn(t_into_window) -> (x, y))]."""

    def __init__(self, clock, windows):
        self._clock, self._windows = clock, windows

    def poll(self, now):
        rel = now - 100.0
        for t0, t1, fn in self._windows:
            if t0 <= rel < t1:
                return fn(rel - t0)
        return None


class _Imu:
    def __init__(self, jerk=0.0):
        self.jerk = jerk

    def sample(self, now):
        return {"jerk": self.jerk}


def _at(x, y):
    return lambda dt: (x, y)


def _swipe_right_from(x, y):
    return lambda dt: (int(x + dt * 100), y)


def _swipe_left_from(x, y):
    return lambda dt: (int(x - dt * 100), y)


_LEFT_EDGE, _RIGHT_EDGE = _at(10, 120), _at(230, 120)
_TOP_EDGE, _BOTTOM_EDGE = _at(120, 10), _at(120, 230)
_CENTER = _at(120, 120)


class _Run:
    """Runs app.run() for `seconds` of fake time and records what's on screen."""

    def __init__(self, windows=(), jerk=0.0, seconds=5.0, imu=None, bus_recovery=None,
                 title=False, watch_backlight=False):
        _labels.clear()
        import app  # after stubs are in place

        self.clock = _Clock()
        self.display = _Display()
        self.backlight = (_WatchedBacklight(self.display) if watch_backlight
                          else _Backlight())
        self.imu = imu if imu is not None else _Imu(jerk)
        self.groups = []  # root_group at the end of each tick

        def on_tick():
            self.groups.append(self.display.root_group)

        self.clock.on_tick = on_tick
        app.run(
            self.display, self.backlight, _Touch(self.clock, windows), self.imu,
            240, 240, max_ticks=int(seconds / 0.05),
            clock=self.clock.now, sleep=self.clock.sleep, bus_recovery=bus_recovery,
            title=title,
        )
        self.nav_group = self.groups[0]

    def visible_labels(self, group=None):
        """The labels actually showing: nothing inside a hidden group counts."""
        found = []
        for item in self.nav_group if group is None else group:
            if isinstance(item, _Group):
                if not item.hidden:
                    found.extend(self.visible_labels(item))
            elif isinstance(item, _Label) and item.text and not getattr(item, "hidden", False):
                found.append(item)
        return found

    def room(self):
        return [lb for lb in _labels if lb.anchored_position == (120, 50)][0].text

    def message(self):
        """The caption's text as one line, with wrapping undone. A caption can sit
        in any of comic's bands (cd-342.46): anything but the room name and a burst."""
        lines = [lb.text for lb in self.visible_labels()
                 if 40 <= lb.anchored_position[1] <= 198
                 and lb.anchored_position not in ((120, 50), (120, 120))]
        return " ".join(lines)

    def burst(self, at=(120, 120)):
        """A burst's word, at the middle of the panel unless `at` says (Beat.burst_at)."""
        words = [lb.text for lb in self.visible_labels() if lb.anchored_position == at]
        return words[0] if words else None

    def holding(self):
        """Whether the held-item icon is showing (scene_view's 6th layer, after home)."""
        layers = self.nav_group[2][0]  # the scene: SceneView's group
        return not layers[5].hidden

    def scene_x(self):
        return self.nav_group[2].x


class _Power:
    """Records deep-idle transitions; the IMU is quiet except from `move_at` for
    `move_for` fake seconds (forever by default), when it's tipped and jiggling."""

    can_doze = False

    def __init__(self, clock, move_at, move_for=1e9):
        self.clock, self.move_at, self.move_for = clock, move_at, move_for
        self.events = []

    def sleep(self):
        self.events.append(("sleep", self.clock.t))

    def wake(self):
        self.events.append(("wake", self.clock.t))

    def moving(self, now):
        return 0 <= now - 100.0 - self.move_at < self.move_for

    def sample(self, now):
        if self.moving(now):
            return {"jerk": 5.0, "accel": (5.0, 0.0, -9.8)}
        return {"jerk": 0.0, "accel": (0.0, 0.0, -9.8)}

    def reset(self):
        pass


class _DozingPower(_Power):
    """Light sleep: each doze passes fake time, ending early once it's moved."""

    can_doze = True

    def doze(self, seconds):
        self.events.append(("doze", self.clock.t))
        start = self.clock.t - 100.0
        if start >= self.move_at:
            return True
        self.clock.t += min(seconds, self.move_at - start)
        return self.clock.t - 100.0 >= self.move_at


class TestDeepIdle(unittest.TestCase):
    """Set down untouched: ornament at ~30s, dark at ~5min, deep idle 10s later."""

    def _run(self, seconds, move_at=1e9, power_class=None, move_for=1e9, title=False):
        import app

        clock = _Clock()
        display, backlight = _Display(), _Backlight()
        power = (power_class or _Power)(clock, move_at, move_for)
        self.lit = []  # (fake seconds, backlight on) each tick
        clock.on_tick = lambda: self.lit.append((clock.t - 100.0, backlight.value))
        app.run(
            display, backlight, _Touch(clock, ()), power, 240, 240,
            max_ticks=int(seconds / 0.05), clock=clock.now, sleep=clock.sleep, power=power,
            title=title,
        )
        return power, display, backlight

    def _dark_again_after(self, wake_at):
        return next(t for t, on in self.lit if t > wake_at and not on) - wake_at

    def test_still_and_dark_goes_to_deep_idle(self):
        power, display, backlight = self._run(400.0)
        self.assertEqual([e for e, _ in power.events], ["sleep"])
        self.assertFalse(backlight.value)
        self.assertFalse(display.auto_refresh)

    def test_motion_wakes_it_with_the_light_on(self):
        power, display, backlight = self._run(1200.0, move_at=500.0)
        self.assertEqual([e for e, _ in power.events][:2], ["sleep", "wake"])
        wake_at = power.events[1][1] - 100.0
        self.assertLess(wake_at - 500.0, 0.5)  # within a couple of slow ticks
        self.assertTrue(backlight.value)

    def test_a_bump_does_not_wake_it(self):
        power, display, backlight = self._run(1000.0, move_at=500.0, move_for=0.3)
        self.assertEqual([e for e, _ in power.events], ["sleep"])
        self.assertFalse(backlight.value)

    def test_a_wake_nobody_follows_up_goes_dark_after_a_glance(self):
        power, display, backlight = self._run(1000.0, move_at=500.0, move_for=1.0)
        wake_at = power.events[1][1] - 100.0
        dark_after = self._dark_again_after(wake_at)
        self.assertGreater(dark_after, 60.0)
        self.assertLess(dark_after, 70.0)  # 60 s from going still, not the usual 300

    def test_a_real_pickup_gets_the_usual_timeout(self):
        power, display, backlight = self._run(1400.0, move_at=500.0, move_for=10.0)
        wake_at = power.events[1][1] - 100.0
        self.assertGreater(self._dark_again_after(wake_at), 300.0)

    def test_the_title_screen_goes_dark_and_to_deep_idle_too(self):
        # cd-342.34: the title must not be a new way to stay lit on battery.
        power, display, backlight = self._run(400.0, title=True)
        self.assertEqual([e for e, _ in power.events], ["sleep"])
        self.assertFalse(backlight.value)

    def test_light_sleep_dozes_until_motion(self):
        power, display, backlight = self._run(1200.0, move_at=700.0, power_class=_DozingPower)
        kinds = [e for e, _ in power.events]
        self.assertEqual(kinds[0], "sleep")
        self.assertIn("doze", kinds)
        self.assertIn("wake", kinds)
        wake_at = [t for e, t in power.events if e == "wake"][0] - 100.0
        self.assertAlmostEqual(wake_at, 700.0, delta=0.5)
        self.assertTrue(backlight.value)


class _StalledImu:
    """Times out on every read until `healthy` is set."""

    healthy = False
    reads = 0

    def sample(self, now):
        self.reads += 1
        if not self.healthy:
            raise OSError(116, "ETIMEDOUT")
        return {"jerk": 0.0}


class _Recovery:
    def __init__(self, imu=None):
        self.imu = imu  # healed by rebuild, if given
        self.calls = 0

    def rebuild(self):
        self.calls += 1
        if self.imu is not None:
            self.imu.healthy = True
        return "ok"


class TestBusRecoveryWiring(unittest.TestCase):
    def test_imu_timeout_triggers_one_rebuild_when_it_helps(self):
        imu = _StalledImu()
        recovery = _Recovery(imu)
        _Run(imu=imu, bus_recovery=recovery, seconds=3.0)
        self.assertEqual(recovery.calls, 1)
        self.assertGreater(imu.reads, 10)

    def test_rebuilds_are_rate_limited_when_they_do_not_help(self):
        recovery = _Recovery()
        _Run(imu=_StalledImu(), bus_recovery=recovery, seconds=10.0)
        self.assertIn(recovery.calls, (2, 3))

    def test_healthy_imu_never_rebuilds(self):
        recovery = _Recovery()
        _Run(bus_recovery=recovery, seconds=3.0)
        self.assertEqual(recovery.calls, 0)

    def test_stalled_imu_without_recovery_keeps_running(self):
        imu = _StalledImu()
        _Run(imu=imu, seconds=1.0)
        self.assertEqual(imu.reads, 20)


_OPENING_S = 19.0  # the opening captions and escape cutscene have run by now
_CUTSCENE_BEATS = 6
_TAP_SPACING = 10.0  # likewise any overlay a tap brought up, unless a test wants it


def _taps(*touches, start=_OPENING_S, spacing=_TAP_SPACING):
    """Scripted short taps, spaced so each overlay clears by itself first."""
    return [
        (start + i * spacing, start + i * spacing + 0.2, touch)
        for i, touch in enumerate(touches)
    ]


def _after_taps(count, wait=1.0):
    """Run this long to end `wait` seconds after the last of `count` _taps()."""
    return _OPENING_S + (count - 1) * _TAP_SPACING + wait


class TestEpisodeOne(unittest.TestCase):
    # She has to be found first, since that opens the door to the yarn.
    TO_YARN = (_RIGHT_EDGE, _RIGHT_EDGE, _RIGHT_EDGE, _CENTER, _LEFT_EDGE, _LEFT_EDGE, _TOP_EDGE)
    YARN_TO_CAT = (_BOTTOM_EDGE, _RIGHT_EDGE, _RIGHT_EDGE)
    CAT_TO_TREE = (_LEFT_EDGE, _LEFT_EDGE, _LEFT_EDGE)

    def test_opening_announces_the_escape(self):
        r = _Run(seconds=1.0)
        self.assertEqual(r.message(), "9 PM")
        r = _Run(seconds=3.0)
        self.assertEqual(r.burst(), "RATTLE!")  # the cutscene, after the hour
        r = _Run(seconds=13.0)
        self.assertEqual(r.message(), "CHIRPY ESCAPED!")

    def test_closed_exit_shows_its_reason_and_does_not_move(self):
        r = _Run(windows=_taps(_LEFT_EDGE), seconds=_after_taps(1))
        self.assertEqual(r.room(), "LIVING ROOM")
        self.assertEqual(r.message(), "BRR! TOO COLD OUT THERE")

    def test_center_tap_takes_the_yarn(self):
        r = _Run(windows=_taps(*self.TO_YARN, _CENTER), seconds=_after_taps(len(self.TO_YARN) + 1))
        self.assertEqual(r.room(), "SEWING NOOK")
        self.assertEqual(r.message(), "GOT THE BALL OF YARN!")
        self.assertTrue(r.holding())

    def test_edge_tap_in_the_yarn_room_does_not_take_it(self):
        r = _Run(windows=_taps(*self.TO_YARN, _LEFT_EDGE), seconds=_after_taps(len(self.TO_YARN) + 1))
        self.assertFalse(r.holding())

    def test_a_swipe_from_the_center_does_not_count_as_a_tap(self):
        at = _OPENING_S + len(self.TO_YARN) * _TAP_SPACING
        touches = _taps(*self.TO_YARN) + [(at, at + 0.4, _swipe_right_from(90, 120))]
        r = _Run(windows=touches, seconds=at + 1.0)
        self.assertFalse(r.holding())

    def test_cat_without_yarn_says_what_it_wants(self):
        r = _Run(
            windows=_taps(_RIGHT_EDGE, _RIGHT_EDGE, _RIGHT_EDGE, _CENTER),
            seconds=_after_taps(4, wait=0.5 + 0.8),  # after reveal.LEAD_S: it jumps out first
        )
        import reveal

        self.assertEqual(r.room(), "SUN PORCH")
        self.assertEqual(r.burst(at=reveal.FOUND_AT), "FOUND!")

    def test_messages_play_in_sequence(self):
        r = _Run(
            windows=_taps(_RIGHT_EDGE, _RIGHT_EDGE, _RIGHT_EDGE, _CENTER),
            seconds=_after_taps(4, wait=4.0),
        )
        self.assertEqual(r.message(), "CHIRPY WANTS THE YARN")

    def test_the_yarn_door_is_stuck_until_she_is_found(self):
        r = _Run(windows=_taps(_RIGHT_EDGE, _TOP_EDGE), seconds=_after_taps(2))
        self.assertEqual(r.room(), "DINING ROOM")
        self.assertEqual(r.message(), "THE DOOR'S STUCK")

    def test_full_episode_from_escape_to_home(self):
        touches = _taps(
            *self.TO_YARN, _CENTER, *self.YARN_TO_CAT, _CENTER, *self.CAT_TO_TREE
        )
        r = _Run(windows=touches, seconds=_after_taps(len(touches)))
        self.assertEqual(r.room(), "LIVING ROOM")
        self.assertFalse(r.holding())
        self.assertEqual(r.message(), "CHIRPY CURLS UP ON THE RUG")

        r = _Run(windows=touches, seconds=_after_taps(len(touches), wait=4.0))
        self.assertEqual(r.message(), "10 PM")  # the next pet is already out


class TestOverlays(unittest.TestCase):
    def test_a_caption_times_out_by_itself(self):
        r = _Run(seconds=_OPENING_S)
        self.assertEqual(r.message(), "")

    def test_an_edge_tap_during_the_escape_advances_instead_of_moving(self):
        # "9 PM" is part of the cutscene (the box shut under it): no skipping it.
        r = _Run(windows=[(0.5, 0.7, _RIGHT_EDGE)], seconds=1.5)
        self.assertEqual(r.room(), "LIVING ROOM")
        self.assertEqual(r.burst(), "RATTLE!")  # on into the escape cutscene

    def test_an_edge_tap_goes_through_an_ordinary_caption(self):
        # cd-342.24: a third of playtest gestures were eaten by captions.
        to_odd_corner = (_RIGHT_EDGE, _RIGHT_EDGE, _TOP_EDGE)
        at = _OPENING_S + (len(to_odd_corner) - 1) * _TAP_SPACING + 0.5  # "Batteries!" is up
        r = _Run(windows=_taps(*to_odd_corner) + [(at, at + 0.2, _BOTTOM_EDGE)],
                 seconds=at + 1.0)
        self.assertEqual(r.room(), "KITCHEN")

    def test_a_corner_tap_also_advances(self):
        r = _Run(windows=[(0.5, 0.7, _at(5, 5))], seconds=1.5)
        self.assertEqual(r.burst(), "RATTLE!")

    def test_a_center_tap_during_a_caption_only_advances(self):
        to_odd_corner = (_RIGHT_EDGE, _RIGHT_EDGE, _TOP_EDGE)
        at = _OPENING_S + (len(to_odd_corner) - 1) * _TAP_SPACING + 0.5  # "Batteries!" is up
        r = _Run(windows=_taps(*to_odd_corner) + [(at, at + 0.2, _CENTER)], seconds=at + 1.0)
        self.assertEqual(r.room(), "ODD CORNER")
        # Dismissed (MEDIUM's hot/cold line may follow it), and no "So close!" from a real tap.
        self.assertNotIn("BATTERIES", r.message())
        self.assertNotIn("SO CLOSE", r.message())

    def test_moving_works_as_soon_as_the_last_caption_is_tapped_away(self):
        beats = 3 + _CUTSCENE_BEATS  # 9 PM, the cutscene, escaped, the clue
        windows = [(0.5 + 0.5 * i, 0.6 + 0.5 * i, _CENTER) for i in range(beats)]
        at = 0.5 + 0.5 * beats
        r = _Run(windows=windows + [(at, at + 0.1, _RIGHT_EDGE)], seconds=at + 0.5)
        self.assertEqual(r.room(), "DINING ROOM")

    def test_the_cutscene_cuts_in_without_the_room_name_or_markers(self):
        r = _Run(seconds=4.5)  # 9 PM (2.25s), RATTLE! (1.6s), then the close-up
        chrome = r.nav_group[2][1]
        self.assertTrue(chrome.hidden)
        r = _Run(seconds=_OPENING_S)
        self.assertFalse(r.nav_group[2][1].hidden)


class TestAppSmoke(unittest.TestCase):
    def test_starts_in_living_room_interactive(self):
        r = _Run(seconds=1.0)
        self.assertEqual(r.room(), "LIVING ROOM")
        self.assertIs(r.display.root_group, r.nav_group)

    def test_tap_on_right_edge_moves_to_dining_room(self):
        r = _Run(windows=_taps(_RIGHT_EDGE), seconds=_after_taps(1))
        self.assertEqual(r.room(), "DINING ROOM")

    def test_swipe_from_left_edge_moves_when_that_exit_is_open(self):
        back = _OPENING_S + _TAP_SPACING
        r = _Run(
            windows=_taps(_RIGHT_EDGE) + [(back, back + 0.4, _swipe_right_from(10, 120))],
            seconds=back + 1.0,
        )
        self.assertEqual(r.room(), "LIVING ROOM")

    def test_swipe_left_from_the_center_goes_right_like_a_watch(self):
        at = _OPENING_S
        r = _Run(windows=[(at, at + 0.4, _swipe_left_from(150, 120))], seconds=at + 1.0)
        self.assertEqual(r.room(), "DINING ROOM")

    def test_a_swipe_toward_a_closed_exit_shows_its_reason(self):
        at = _OPENING_S
        r = _Run(windows=[(at, at + 0.4, _swipe_right_from(100, 120))], seconds=at + 1.0)
        self.assertEqual(r.room(), "LIVING ROOM")
        self.assertEqual(r.message(), "BRR! TOO COLD OUT THERE")

    def test_an_edge_with_no_exit_bonks_and_shakes(self):
        # Living Room has no DOWN exit (UP is the Hallway, cd-342.12).
        at = _OPENING_S
        r = _Run(windows=[(at, at + 0.2, _at(120, 230))], seconds=at + 0.45)
        self.assertEqual(r.room(), "LIVING ROOM")
        self.assertEqual(r.burst(), "BONK!")
        self.assertNotEqual(r.scene_x(), 0)

    def test_the_bonk_clears_and_the_scene_settles(self):
        at = _OPENING_S
        r = _Run(windows=[(at, at + 0.2, _at(120, 230))], seconds=at + 2.0)
        self.assertIsNone(r.burst())
        self.assertEqual(r.scene_x(), 0)

    def test_a_long_message_runs_on_into_a_second_caption(self):
        import nav_view
        import story

        nav = nav_view.NavView(240, 240)
        nav.tell(story.News(["one two three four five six seven eight"]), 0.0)  # three lines
        nav.update(0.0, None)
        self.assertTrue(nav.overlay_up)
        nav.tap_overlay(0.1)
        nav.update(0.1, None)
        self.assertTrue(nav.overlay_up)  # the text didn't fit in one caption
        nav.tap_overlay(0.2)
        nav.update(0.2, None)
        self.assertFalse(nav.overlay_up)

    def test_the_overlay_demos_beats_all_draw(self):
        import comic
        import overlay_demo

        stage = comic.Stage(240, 240, shake_target=_Group())
        for beat in overlay_demo.beats((_Bitmap(), _Palette(), 0, 16)):
            self.assertLessEqual(len(beat.emanata), comic.MAX_EMANATA)
            stage.show(beat, 0.0)
            stage.update(0.1)
        stage.clear()

    # The opening's captions and cutscene hold the idle clock off (modes, busy):
    # it runs out about 49 s in, 30 s after they're done.

    def test_idle_and_still_goes_to_ornament(self):
        r = _Run(seconds=50.0)
        self.assertIsNot(r.display.root_group, r.nav_group)
        self.assertTrue(r.backlight.value)

    def test_idle_but_handled_stays_interactive(self):
        r = _Run(jerk=10.0, seconds=50.0)
        self.assertIs(r.display.root_group, r.nav_group)

    def test_touch_wakes_ornament_and_is_swallowed(self):
        # Ornament by ~49s; then a right-edge tap that would move a room
        # if it weren't swallowed as the wake-up touch.
        r = _Run(windows=[(55.0, 55.2, _RIGHT_EDGE)], seconds=60.0)
        self.assertIs(r.display.root_group, r.nav_group)
        self.assertEqual(r.room(), "LIVING ROOM")

    def test_navigation_works_again_after_waking_from_ornament(self):
        r = _Run(
            windows=[
                (55.0, 55.2, _RIGHT_EDGE),  # wakes, swallowed
                (57.0, 57.2, _RIGHT_EDGE),  # real move
            ],
            seconds=60.0,
        )
        self.assertEqual(r.room(), "DINING ROOM")

    def test_interactive_blanks_when_handled_but_untouched(self):
        r = _Run(jerk=10.0, seconds=125.0)
        self.assertFalse(r.backlight.value)


def _title_mark():
    """The title's version line ('v1.2' off the board): always showing, unlike
    TAP TO START, and the sign's words are bitmaps, not labels."""
    import version

    return version.label()


class TestTitle(unittest.TestCase):
    """The title screen: up at start, until a tap starts the game (cd-342.34)."""

    def _texts(self, group):
        found = []
        for item in group:
            if isinstance(item, _Group):
                if not item.hidden:
                    found.extend(self._texts(item))
            elif isinstance(item, _Label) and item.text and not getattr(item, "hidden", False):
                found.append(item.text)
        return found

    def test_starts_on_the_title_not_the_game(self):
        run = _Run(seconds=3.0, title=True)
        first = run.groups[0]
        self.assertIn(_title_mark(), self._texts(first))
        self.assertIs(run.groups[-1], first)  # still the title: nobody tapped

    def test_a_tap_starts_the_game(self):
        run = _Run(windows=[(2.0, 2.1, _CENTER)], seconds=4.0, title=True)
        title, last = run.groups[0], run.groups[-1]
        self.assertIsNot(last, title)
        self.assertNotIn(_title_mark(), self._texts(last))
        run.nav_group = last
        self.assertEqual(run.room(), "LIVING ROOM")

    def test_the_device_id_sits_bottom_left_mirroring_the_version(self):
        # Chris, 2026-12-04: DEVICE_ID under the presents on the left, the
        # version on the right, same font and colour.
        saved = os.environ.get("DEVICE_ID")
        os.environ["DEVICE_ID"] = "ws-07"
        try:
            run = _Run(seconds=1.0, title=True)
        finally:
            if saved is None:
                os.environ.pop("DEVICE_ID", None)
            else:
                os.environ["DEVICE_ID"] = saved
        labels = {lb.text: lb for lb in run.visible_labels(run.groups[0])}
        device = labels["ws-07"]
        version = [lb for text, lb in labels.items() if text.startswith("v")][0]
        self.assertEqual(device.anchor_point, (0.0, 0.5))
        self.assertEqual(version.anchor_point, (1.0, 0.5))
        self.assertEqual(device.anchored_position[1], version.anchored_position[1])
        self.assertEqual(device.anchored_position[0], 240 - version.anchored_position[0])
        self.assertEqual(device.color, version.color)

    def test_no_device_id_no_label(self):
        saved = os.environ.pop("DEVICE_ID", None)
        try:
            run = _Run(seconds=1.0, title=True)
        finally:
            if saved is not None:
                os.environ["DEVICE_ID"] = saved
        self.assertFalse([lb for lb in run.visible_labels(run.groups[0])
                          if lb.text.startswith("ws-")])

    def test_the_touch_that_wakes_a_dark_title_does_not_start_the_game(self):
        # dark after the interactive timeout; a touch then only lights it.
        run = _Run(windows=[(125.0, 125.1, _CENTER)], seconds=128.0, title=True)
        self.assertIs(run.groups[-1], run.groups[0])


class TestGiftTag(unittest.TestCase):
    """FOR <PLAYER>, FROM CHRIS before the title (cd-342.44)."""

    def setUp(self):
        self._saved_player = os.environ.get("PLAYER")
        os.environ["PLAYER"] = "Test1"

    def tearDown(self):
        if self._saved_player is None:
            os.environ.pop("PLAYER", None)
        else:
            os.environ["PLAYER"] = self._saved_player

    _texts = TestTitle._texts

    def test_the_tag_comes_first_then_the_title_on_its_own(self):
        run = _Run(seconds=12.0, title=True)
        first, last = run.groups[0], run.groups[-1]
        self.assertIn("TEST1", self._texts(first))
        self.assertIn("FROM CHRIS", self._texts(first))
        self.assertIn(_title_mark(), self._texts(last))
        shown = sum(1 for group in run.groups if group is first) * 0.05
        self.assertAlmostEqual(shown, 10.0, delta=0.2)

    def test_settings_can_change_how_long_the_tag_stays(self):
        os.environ["TAG_SECONDS"] = "4"
        try:
            run = _Run(seconds=6.0, title=True)
        finally:
            del os.environ["TAG_SECONDS"]
        shown = sum(1 for group in run.groups if group is run.groups[0]) * 0.05
        self.assertAlmostEqual(shown, 4.0, delta=0.2)

    def test_a_tap_skips_the_tag_but_does_not_start_the_game(self):
        run = _Run(windows=[(1.0, 1.1, _CENTER)], seconds=2.0, title=True)
        last = run.groups[-1]
        self.assertIsNot(last, run.groups[0])
        self.assertIn(_title_mark(), self._texts(last))

    def test_a_second_tap_starts_the_game(self):
        run = _Run(windows=[(1.0, 1.1, _CENTER), (2.0, 2.1, _CENTER)], seconds=3.0, title=True)
        self.assertNotIn(_title_mark(), self._texts(run.groups[-1]))
        self.assertNotIn("TEST1", self._texts(run.groups[-1]))

    def test_no_player_no_tag(self):
        os.environ.pop("PLAYER", None)
        run = _Run(seconds=1.0, title=True)
        self.assertIn(_title_mark(), self._texts(run.groups[0]))

    def test_the_light_comes_on_only_once_the_tag_is_drawn(self):
        # A reset leaves the old picture in the panel: it must never be lit.
        run = _Run(seconds=1.0, title=True, watch_backlight=True)
        drawn = run.backlight.lit_after
        self.assertTrue(drawn, "backlight on before anything was drawn")
        self.assertIn("TEST1", self._texts(drawn[-1]))

    def test_without_a_tag_the_light_waits_for_the_title(self):
        os.environ.pop("PLAYER", None)
        run = _Run(seconds=1.0, title=True, watch_backlight=True)
        drawn = run.backlight.lit_after
        self.assertTrue(drawn, "backlight on before anything was drawn")
        self.assertIn(_title_mark(), self._texts(drawn[-1]))


if __name__ == "__main__":
    unittest.main()
