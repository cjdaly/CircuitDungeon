# SPDX-License-Identifier: MIT
"""The title screen: CHRISTMAS CRITTERS, this playthrough's critters hopping
on their presents, until a tap starts the game -- cd-342.34.

It's the interactive screen until the first tap (app.py), so it blanks, goes
to deep idle and drops into the ornament scenes exactly like the game screen
does: no new way to stay lit on battery.

The backdrop is the art set's title.bmp (art_sets/README.md), shown in the
room screen's shared bitmap like the ornament scenes, so show() (re)loads it.
The presents and critters come from the same sprite sheets as the game
(SceneView.sheets()), each present in its own critter's colours: they're the
boxes under the tree the critters are about to escape from.

The sign's colours play a little show in time with TAP TO START's blink (Chris,
2026-12-05, v1.1). One blink is a beat, MEASURE beats a bar, 4 bars round:
bar 1, CHRISTMAS red over CRITTERS green; bar 2, the words trade colours on
every beat, green over red first; bars 3-4, every letter alternating red and
green, trading places on each half of the blink; then round again, from the
top each time the title comes up. Each word is drawn once into its own small bitmap, its
letters alternating between ink 1 and ink 2 of the word's own palette, so a
look is just four palette colours: nothing is redrawn and no text labels kept.

Small, in the board's own font, under the presents: on the right the game's
version and which CircuitPython it runs, 'v1.0, cp10' (version.py, cd-342.55);
on the left, mirroring it, the board's DEVICE_ID, 'ws-07' (settings.toml), so a
board says which one it is.
"""
import math

FILE = "title.bmp"

_SIGN_Y = (62, 94)  # the two title lines' centres
_SIGN_PAD_X, _SIGN_PAD_Y = 10, 6
_SIGN_BORDER = 3
_SIGN_FILL = 0xDAD45E  # DB16 yellow, the room captions' box
_INK = 0x140C1C
_RED = 0xD04648
_GREEN = 0x346524
_BOX_Y = 162  # presents' top
_BOX_X0, _BOX_STEP = 28, 36  # five 32px presents across
_ON_BOX = 26  # a critter's top sits this far above its box's top
_HOP_PX = 16
_HOP_S = 0.9  # one hop
_HOP_LAG = 0.18  # s between neighbours: a wave along the row
_FRAME_S = 0.25
_TAP_Y = 214
_BLINK_S = 0.6
# 'v1.0, cp10' right-aligned on the snow between the presents (bottom y 194)
# and TAP TO START, in ink like it, its right end inside the round panel.
# (Chris picked this over the houses' walls and roofs, 2026-12-01.)
_VERSION_AT = (207, 199)
# The device id mirrors it: left-aligned, its left end as far in from the
# left edge as the version's right end is from the right (Chris, 2026-12-04).
_DEVICE_AT = (240 - _VERSION_AT[0], _VERSION_AT[1])


def hop_height(i, now):
    """How high critter i is off its box (px) at `now`: a wave of hops."""
    return int(_HOP_PX * abs(math.sin(math.pi * (now - i * _HOP_LAG) / _HOP_S)))


MEASURE = 4  # beats (TAP TO START blinks, on + off) to a bar
_RED_OVER_GREEN = ((_RED, _RED), (_GREEN, _GREEN))
_GREEN_OVER_RED = ((_GREEN, _GREEN), (_RED, _RED))


def sign_inks(beat, off_beat):
    """The sign's colours on `beat` since the title came up (counting from 0)
    and which half of the blink it is: ((CHRISTMAS ink 1, ink 2), (CRITTERS
    ink 1, ink 2)), ink 1 being every other letter from the first."""
    beat %= 4 * MEASURE
    if beat < MEASURE:  # bar 1: as the title always was
        return _RED_OVER_GREEN
    if beat < 2 * MEASURE:  # bar 2: the words trade colours every beat
        return _GREEN_OVER_RED if beat % 2 == 0 else _RED_OVER_GREEN
    a, b = (_GREEN, _RED) if off_beat else (_RED, _GREEN)  # bars 3-4: the letters
    return (a, b), (b, a)  # CHRISTMAS starts red, CRITTERS green


def letter_inks(text, first):
    """Which ink (1 or 2) each letter of `text` gets, alternating from `first`;
    a space takes none (0) and doesn't break the alternation."""
    inks, ink = [], first
    for ch in text:
        if ch == " ":
            inks.append(0)
            continue
        inks.append(ink)
        ink = 3 - ink
    return inks


def word_bitmap(displayio, font, text, first):
    """`text` in `font`, set as bitmap_label sets it, into a new Bitmap whose
    letters alternate between values 1 and 2 (letter_inks) on a 0 background."""
    _, box_h, _, box_dy = font.get_bounding_box()
    baseline = box_h + box_dy
    glyphs = [font.get_glyph(ord(ch)) for ch in text]
    width = sum(g.shift_x for g in glyphs if g is not None)
    bitmap = displayio.Bitmap(width, box_h, 3)
    cursor = 0
    for glyph, ink in zip(glyphs, letter_inks(text, first)):
        if glyph is None:
            continue
        top = baseline - glyph.dy - glyph.height
        source = glyph.bitmap
        for gy in range(glyph.height):
            y = top + gy
            if 0 <= y < box_h:
                for gx in range(glyph.width):
                    x = cursor + glyph.dx + gx
                    if 0 <= x < width and source[gx, gy]:
                        bitmap[x, y] = ink
        cursor += glyph.shift_x
    return bitmap


def _small_label(Label, text, anchor_x, at):
    """A line under the presents ('v1.0, cp10', 'ws-07'): the built-in font, in
    ink, no background. anchor_x 1.0 puts its right end at `at`, 0.0 its left."""
    import terminalio

    return Label(terminalio.FONT, text=text, color=_INK, anchor_point=(anchor_x, 0.5),
                 anchored_position=at)


class TitleView:
    """Owns `.group`. show() when it comes up; update(now) every frame."""

    def __init__(self, backdrop, sheets, cast, width=240, height=240, device_id=None):
        """`backdrop`: the shared backdrop.Backdrop. `sheets`: SceneView.sheets().
        `cast`: (species, sprite id) for each critter, in present order.
        `device_id`: settings.toml's DEVICE_ID ('ws-07'), shown bottom left; None
        shows nothing there."""
        import displayio
        import vectorio
        from adafruit_display_text.bitmap_label import Label

        import comic_fonts
        import ornament
        from home_view import box_palette, first_frame

        self.group = displayio.Group()
        self._backdrop = backdrop
        bg = displayio.Palette(1)
        bg[0] = 0x101018
        self.group.append(vectorio.Rectangle(pixel_shader=bg, width=width, height=height,
                                             x=0, y=0))
        self._view = backdrop.view()
        self.group.append(self._view)
        self._snow = ornament.Snow(self.group, width, height)

        objects, objects_palette, critters, critter_palette, tile_of = sheets
        self._critters = []
        for i, (species, sprite) in enumerate(cast):
            x = _BOX_X0 + i * _BOX_STEP
            box = displayio.TileGrid(objects, pixel_shader=box_palette(objects_palette, species),
                                     width=1, height=1, tile_width=32, tile_height=32,
                                     default_tile=tile_of["present"], x=x, y=_BOX_Y)
            critter = displayio.TileGrid(critters, pixel_shader=critter_palette, width=1,
                                         height=1, tile_width=32, tile_height=32,
                                         default_tile=first_frame(sprite), x=x,
                                         y=_BOX_Y - _ON_BOX)
            self.group.append(critter)  # behind its box: it stands in it
            self.group.append(box)
            self._critters.append((critter, first_frame(sprite)))

        # The sign: two lines on a yellow comic caption box with an ink border,
        # each word's letters alternating ink 1 / ink 2 of its own palette.
        font = comic_fonts.title()
        self._inks = []  # CHRISTMAS's palette, CRITTERS's
        self._shown = None  # the sign_inks() now on screen
        self._start = None  # the beat the title came up on
        lines, sizes = [], []
        for text, y in (("CHRISTMAS", _SIGN_Y[0]), ("CRITTERS", _SIGN_Y[1])):
            inks = displayio.Palette(3)
            inks.make_transparent(0)
            self._inks.append(inks)
            bitmap = word_bitmap(displayio, font, text, 1)
            sizes.append((bitmap.width, bitmap.height))
            lines.append(displayio.TileGrid(bitmap, pixel_shader=inks,
                                            x=width // 2 - bitmap.width // 2,
                                            y=y - bitmap.height // 2))
        w = max(sw for sw, _ in sizes) + 2 * _SIGN_PAD_X
        h = _SIGN_Y[1] - _SIGN_Y[0] + sizes[0][1] + 2 * _SIGN_PAD_Y
        top = (_SIGN_Y[0] + _SIGN_Y[1]) // 2 - h // 2
        ink, fill = displayio.Palette(1), displayio.Palette(1)
        ink[0], fill[0] = _INK, _SIGN_FILL
        b = _SIGN_BORDER
        self.group.append(vectorio.Rectangle(pixel_shader=ink, width=w + 2 * b, height=h + 2 * b,
                                             x=width // 2 - w // 2 - b, y=top - b))
        self.group.append(vectorio.Rectangle(pixel_shader=fill, width=w, height=h,
                                             x=width // 2 - w // 2, y=top))
        for line in lines:
            self.group.append(line)
        self._tap = Label(comic_fonts.caption(), text="TAP TO START", color=_INK,
                          anchor_point=(0.5, 0.5), anchored_position=(width // 2, _TAP_Y))
        self.group.append(self._tap)
        import version

        self.group.append(_small_label(Label, version.label(), 1.0, _VERSION_AT))
        if device_id:
            self.group.append(_small_label(Label, device_id, 0.0, _DEVICE_AT))

    def show(self):
        """Put the title art in the shared bitmap (after another screen used it)."""
        self._view.hidden = not self._backdrop.show_file(FILE)
        self._start = None  # the colour show starts over

    def update(self, now):
        for i, (critter, frame) in enumerate(self._critters):
            critter.y = _BOX_Y - _ON_BOX - hop_height(i, now)
            critter[0] = frame + int(now / _FRAME_S) % 2
        beat = int(now / _BLINK_S)
        off_beat = beat % 2 == 1
        self._tap.hidden = off_beat
        if self._start is None:
            self._start = beat - beat % 2  # a whole blink: TAP TO START's on half
        shown = sign_inks((beat - self._start) // 2, off_beat)
        if shown != self._shown:  # a palette write redraws its word: only on a change
            for word, (inks, colors) in enumerate(zip(self._inks, shown)):
                if self._shown is None or self._shown[word] != colors:
                    inks[1], inks[2] = colors
            self._shown = shown
        self._snow.update(now)
