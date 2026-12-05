# SPDX-License-Identifier: MIT
"""The title sign's red/green colour show, on the beat (v1.1)."""
import os
import sys
import types
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "..", "game"))
sys.path.insert(0, os.path.join(_HERE, "..", "tools"))

import fake_display  # noqa: E402
import title_view  # noqa: E402

_FONT = "fonts/luckiestguy-spaced45-24.bdf"
_DISPLAYIO = types.SimpleNamespace(Bitmap=fake_display.Bitmap)


class TestLetterInks(unittest.TestCase):
    def test_alternates_from_the_first(self):
        self.assertEqual(title_view.letter_inks("CHRIS", 1), [1, 2, 1, 2, 1])
        self.assertEqual(title_view.letter_inks("CRIT", 2), [2, 1, 2, 1])

    def test_a_space_takes_no_ink_and_keeps_the_rhythm(self):
        self.assertEqual(title_view.letter_inks("A B", 1), [1, 0, 2])


class TestWordBitmap(unittest.TestCase):
    def setUp(self):
        self.font = fake_display.BdfFont(_FONT)

    def _inks_by_letter(self, text, first):
        bitmap = title_view.word_bitmap(_DISPLAYIO, self.font, text, first)
        found, cursor = [], 0
        for ch in text:
            glyph = self.font.get_glyph(ord(ch))
            # the middle column of the letter's own advance
            x = cursor + glyph.shift_x // 2
            found.append({bitmap[x, y] for y in range(bitmap.height)} - {0})
            cursor += glyph.shift_x
        return bitmap, found

    def test_christmas_starts_red_and_alternates(self):
        bitmap, inks = self._inks_by_letter("CHRISTMAS", 1)
        self.assertEqual(inks, [{1}, {2}, {1}, {2}, {1}, {2}, {1}, {2}, {1}])
        self.assertEqual(bitmap.height, self.font.get_bounding_box()[1])

    def test_critters_starts_green(self):
        _, inks = self._inks_by_letter("CRITTERS", 2)
        self.assertEqual(inks[:3], [{2}, {1}, {2}])

    def test_same_width_as_the_label_it_replaces(self):
        bitmap = title_view.word_bitmap(_DISPLAYIO, self.font, "CHRISTMAS", 1)
        label = fake_display.Label(self.font, text="CHRISTMAS")
        self.assertEqual(bitmap.width, label.bounding_box[2])


class TestShow(unittest.TestCase):
    """The sign's colour show, in time with TAP TO START (v1.1). In bars of
    MEASURE beats (one beat = one blink): bar 1 red over green; bar 2 the words
    trade colours every beat, green over red first; bars 3-4 alternating
    letters that trade on each half-beat; round again."""

    R, G = title_view._RED, title_view._GREEN
    BLINK = title_view._BLINK_S

    def _view(self):
        view = title_view.TitleView.__new__(title_view.TitleView)
        view._critters = []
        view._tap = types.SimpleNamespace(hidden=False)
        view._snow = types.SimpleNamespace(update=lambda now: None)
        view._inks = [_CountingPalette(), _CountingPalette()]
        view._shown = view._start = None
        view._backdrop = types.SimpleNamespace(show_file=lambda name: True)
        view._view = types.SimpleNamespace(hidden=False)
        return view

    def _sign(self, view):
        return tuple((inks[1], inks[2]) for inks in view._inks)

    def _on_beat(self, view, t0, beat, off_beat=False):
        """The sign on musical beat `beat` (counting from 1, as Chris does)."""
        view.update(t0 + (2 * (beat - 1) + off_beat) * self.BLINK + 0.1)
        return self._sign(view)

    def test_sixteen_beats_then_round_again(self):
        R, G = self.R, self.G
        rg, gr = ((R, R), (G, G)), ((G, G), (R, R))
        letters, letters_off = ((R, G), (G, R)), ((G, R), (R, G))
        view = self._view()
        view.update(0.1)
        expected = {1: rg, 2: rg, 3: rg, 4: rg, 5: gr, 6: rg, 7: gr, 8: rg}
        for beat in range(9, 17):
            expected[beat] = letters
        expected[17] = rg  # bar 1 again
        for beat, sign in sorted(expected.items()):
            self.assertEqual(self._on_beat(view, 0, beat), sign, "beat %d" % beat)
            if beat <= 8 or beat == 17:  # one colour all beat long
                self.assertEqual(self._on_beat(view, 0, beat, True), sign, "beat %d off" % beat)
            else:  # the letters trade on the off half
                self.assertEqual(self._on_beat(view, 0, beat, True), letters_off,
                                 "beat %d off" % beat)

    def test_in_time_with_tap_to_start(self):
        view = self._view()
        self._on_beat(view, 0, 9)
        self.assertFalse(view._tap.hidden)  # TAP TO START on: CHRISTMAS's C red
        self._on_beat(view, 0, 9, True)
        self.assertTrue(view._tap.hidden)  # off: the letters have traded

    def test_starts_from_the_top_whenever_the_title_comes_up(self):
        view = self._view()
        t0 = 37.0 * self.BLINK  # an odd half-beat: TAP TO START off
        view.update(t0 + 0.1)
        self.assertEqual(self._sign(view), ((self.R, self.R), (self.G, self.G)))
        self.assertEqual(self._on_beat(view, t0, 5), ((self.G, self.G), (self.R, self.R)))
        view.show()
        view.update(t0 + 50 * self.BLINK + 0.1)
        self.assertEqual(self._sign(view), ((self.R, self.R), (self.G, self.G)))

    def test_writes_a_palette_only_when_its_word_changes(self):
        view = self._view()
        for i in range(int(2 * title_view.MEASURE * self.BLINK / 0.05)):  # all of bar 1
            view.update(0.05 * i)
        self.assertEqual([inks.writes for inks in view._inks], [2, 2])  # just the first
        self._on_beat(view, 0, 9)
        self._on_beat(view, 0, 9, True)
        self.assertEqual([inks.writes for inks in view._inks], [6, 6])


class _CountingPalette(dict):
    """A displayio.Palette that counts writes (each one redraws its word)."""

    writes = 0

    def __setitem__(self, index, color):
        self.writes += 1
        super().__setitem__(index, color)


if __name__ == "__main__":
    unittest.main()
