# SPDX-License-Identifier: MIT
"""The Living Room's presents and the escape cutscene -- cd-342.27, cd-342.10.

A critter you've just brought home comes in by the way you came, hops about
the rug and up onto its box (come_home, escape.home_at -- cd-342.52).

The wide shot is drawn at 2x (doc/STYLE.md sec 1, "Wide"): a present for every
critter under the tree, each in its own colours. The tree itself is part of the
room's backdrop (living_room.bmp, tools/build_backdrops.py), like
every room's static art; this view draws only what changes with the game. A present tells
you who's where with no HUD -- closed with a bow, its critter hasn't got out
yet; tipped over and empty, it's out now; its critter sitting on top, it's home.

The escape (STYLE.md sec 4) is a run of comic beats whose `shot` this view
draws, while the comic kit draws their words on top:

  calm     the wide shot, with the escaping critter's box still shut
  rattle   ...that box rocking, wiggle lines either side (RATTLE!)
  closeup  cut in to the box at 4x, pulsing (!)
  pop      its lid flies off (POP!)
  peek     two eyes come up over the rim
  name     the critter big, and its name
  bolt     back to the wide shot: it hops out of the tipped box and back and
           forth across the floor, stops to look back, then dashes off the way
           it went (behind the tree, for the way up), speed lines behind it
           (escape.bolt_at, cd-342.49/51)

The close-up shots cover the room with a plain backdrop; nav_view hides the
edge markers and room name under them (escape.CLOSE_SHOTS). Everything is built once
and reused; the critter sprites share scene_view's OnDiskBitmap.
"""
import displayio
import vectorio
from adafruit_display_text.bitmap_label import Label

import comic
import comic_fonts
import critter_candidates
import scene_art
import story
from escape import (BOLT, CALM, CLOSE_SHOTS, CLOSEUP, DASH, GONE, NAME, PAUSE, PEEK, POP,
                    RATTLE, RUN_S, bolt_at, home_at, peek_at)
from walk import Steady

_BACKDROP = 0x101018  # nav_view's background, so a cut reads as the same panel
_TITLE_COLOR = 0xDAD45E
_TITLE_Y = 196  # the critter's name, under its close-up
_ZOOM_Y = 92  # ZOOM! during the bolt, over the tree

# Wide shot, screen px. (The tree, in the backdrop, is at (80, 62), 80x104.)
_WIDE = 1  # objects.bmp's 32px presents at 1x: 32px, as the 16px ones were at 2x
# Each present's top-left, in CAST order, in an arc in front of the tree.
SLOTS = ((40, 168), (72, 160), (104, 172), (136, 160), (168, 168))
_ON_BOX = 24  # a critter at home sits this far up from its box's top
_ROCK_STEP_S = 0.09
_ROCK_PX = 2

# Close-ups, screen px: the box at 2x (64px), the critter at 2x.
_CLOSE = 2
_PULSE_HOP_PX = 4  # the shut box jumps a little, on the beat
_BOX_X, _BOX_Y = 88, 100
_PULSE_STEP_S = 0.2
# The peek's placement: escape.peek_at (small behind the box, then big in front).
_LID_FLY_S = 0.5
_LID_RISE_PX = 200
_LID_DRIFT_PX = 30
_NAME_SCALE = 3  # the critter big: 96px
_NAME_X, _NAME_Y = 72, 64
_FRAME_S = 0.3

_SPEED_GAP_PX = 34  # speed lines this far behind it


def first_frame(sprite):
    for i, candidate in enumerate(critter_candidates.CANDIDATES):
        if candidate[0] == sprite:
            return 2 * i
    raise ValueError("no such critter sprite: {}".format(sprite))


def _solid(color):
    palette = displayio.Palette(1)
    palette[0] = color
    return palette


def box_palette(base, species):
    """scene_art's palette with this critter's present colours swapped in."""
    palette = displayio.Palette(len(scene_art.COLORS))
    for i in range(len(scene_art.COLORS)):
        palette[i] = base[i]
    for index, color in zip(scene_art.BOX_INDEXES, scene_art.BOX_COLORS[species]):
        palette[index] = color
    palette.make_transparent(0)
    return palette


_GLYPHS = ("speed", "wiggle")  # the comic glyphs the escape uses (comic.glyph_sheet)


class _Grid:
    """One tile of a sheet in its own scaled Group, so it can be moved and swapped.

    Only what changes is set, and a frame's drawing never hides a thing to
    show it again: the display refreshes in the background, so catching that
    flickered the escape's ZOOM! and runner (Chris's playtest 2026-12-11).
    _draw_shot marks its grids undrawn (.drawn), places what it draws, then
    hides the rest (_hide_undrawn)."""

    def __init__(self, parent, sheet, palette, tile, scale):
        self.group = displayio.Group(scale=scale)
        self.grid = displayio.TileGrid(
            sheet, pixel_shader=palette, width=1, height=1, tile_width=tile, tile_height=tile)
        self.group.append(self.grid)
        self.group.hidden = True
        parent.append(self.group)
        self.drawn = False

    def place(self, x, y, tile=None):
        group = self.group
        if group.x != x:
            group.x = x
        if group.y != y:
            group.y = y
        if tile is not None and self.grid[0] != tile:
            self.grid[0] = tile
        if group.hidden:
            group.hidden = False
        self.drawn = True

    def hide(self):
        if not self.group.hidden:
            self.group.hidden = True


def _show(node, shown):
    """Show or hide a group or label, writing only on a change."""
    if node.hidden == shown:
        node.hidden = not shown


def _scale(group, scale):
    """Set a group's scale, only on a change (it redraws the lot)."""
    if group.scale != scale:
        group.scale = scale


def _hide_undrawn(grids):
    for grid in grids:
        if not grid.drawn:
            grid.hide()


class HomeView:
    """Owns `.group`. show(boxes) for the room; shot(name, now) during the escape."""

    def __init__(self, art_sheet, art_palette, tile_of, critters, critter_palette):
        self.group = displayio.Group()
        self._tile_of = tile_of
        self._species_slot = {}
        tile = critter_candidates.TILE

        # The wide shot.
        self._wide = displayio.Group()
        self.group.append(self._wide)
        self._boxes = []
        self._sitters = []
        species_order = tuple(scene_art.BOX_COLORS)
        self._palettes = {
            species: box_palette(art_palette, species) for species in species_order
        }
        for _ in SLOTS:
            self._boxes.append(_Grid(self._wide, art_sheet, art_palette, scene_art.TILE, _WIDE))
        for _ in SLOTS:
            self._sitters.append(_Grid(self._wide, critters, critter_palette, tile, 1))
        self._runner = _Grid(self._wide, critters, critter_palette, tile, 1)
        glyphs, glyph_palette = comic.glyph_sheet(_GLYPHS)
        self._speed = self._emanata(glyphs, glyph_palette, "speed")
        self._wiggles = (self._emanata(glyphs, glyph_palette, "wiggle"),
                         self._emanata(glyphs, glyph_palette, "wiggle"))

        # The close-ups, over a plain backdrop.
        self._close = displayio.Group()
        self._close.hidden = True
        self.group.append(self._close)
        self._close.append(vectorio.Rectangle(
            pixel_shader=_solid(_BACKDROP), width=240, height=240, x=0, y=0))
        self._close_critter = _Grid(self._close, critters, critter_palette, tile, 1)  # peeking
        self._close_box = _Grid(self._close, art_sheet, art_palette, scene_art.TILE, _CLOSE)
        self._lid = _Grid(self._close, art_sheet, art_palette, scene_art.TILE, _CLOSE)
        self._big = _Grid(self._close, critters, critter_palette, tile, _NAME_SCALE)
        self._title = Label(comic_fonts.title(), text="", color=_TITLE_COLOR,
                            anchor_point=(0.5, 0.5), anchored_position=(120, _TITLE_Y))
        self.group.append(self._title)

        self._shown = ()
        self._normal_tile = []
        self._sitter_frame = [0] * len(SLOTS)
        self._escape = None
        self._shot = None
        self._shot_at = 0.0
        self._homecoming = None  # (species, edge): hopping home (come_home)
        self._home_clock = Steady()  # its time in, on the walk-ins' clock (cd-342.57)

    def _emanata(self, sheet, palette, name):
        """One of _GLYPHS, at 2x, from the shared sheet."""
        grid = _Grid(self._wide, sheet, palette, 16, 2)
        grid.grid[0] = _GLYPHS.index(name)
        return grid

    # ------------------------------------------------------------------ #

    def show(self, boxes):
        """The presents, as story.Scene.boxes; None hides the whole room."""

        self.group.hidden = boxes is None
        if boxes is None:
            self._homecoming = None
        self._shown = boxes or ()
        self._normal_tile = []
        self._species_slot = {}
        for i, (species, state, sprite) in enumerate(self._shown):
            self._species_slot[species] = i
            box, sitter = self._boxes[i], self._sitters[i]
            if box.grid.pixel_shader is not self._palettes[species]:
                box.grid.pixel_shader = self._palettes[species]
            x, y = SLOTS[i]
            art = "present tipped" if state == story.BOX_EMPTY else "present"
            self._normal_tile.append(self._tile_of[art])
            box.place(x, y, self._normal_tile[i])
            if state == story.BOX_HOME:
                self._sitter_frame[i] = first_frame(sprite)
                sitter.place(x, y - _ON_BOX, self._sitter_frame[i])
            else:
                sitter.hide()
        self._draw_shot(0.0)

    def palette(self, species):
        """scene_art's palette in this critter's wrapping (the post-game's presents)."""
        return self._palettes[species]

    def slot_of(self, species):
        """Which present is this critter's (an index into SLOTS), or None."""
        return self._species_slot.get(species)

    def sitter_visible(self, slot, visible):
        """Show or hide the critter sitting on a present (the finale's hops)."""
        group = self._sitters[slot].group
        if group.hidden == visible:  # only on a change: no flicker (finale_view.update)
            group.hidden = not visible

    def come_home(self, species, edge, now):
        """The critter you just brought home comes in by `edge`, hops about the
        rug and up onto its box (escape.home_at, cd-342.52)."""
        self._homecoming = (species, edge)
        self._home_clock.start(now)

    def set_escape(self, escape):
        """The critter the next escape cutscene is about (a story.Escape)."""
        self._escape = escape

    def shot(self, name, now):
        """Start drawing an escape shot; None goes back to the plain room."""
        self._shot = name
        self._shot_at = now
        # The shot's words, here and not in the per-frame drawing below: a
        # label is the deepest thing drawn (doc/ARCHITECTURE.md sec 1).
        self._set_title(*self._title_for(name))
        self._draw_shot(0.0)

    def _title_for(self, shot):
        """(text, y) of the words over a shot: ZOOM! as it bolts, its name."""
        if not self._shown or self._escape is None:
            return "", _TITLE_Y
        if shot == BOLT and self._escape_slot() is not None:
            return "ZOOM!", _ZOOM_Y
        if shot == NAME:
            return self._escape.name.upper() + "!", _TITLE_Y
        return "", _TITLE_Y

    def update(self, now):
        if self.group.hidden:
            return
        t = now - self._shot_at
        step = int(now / (_FRAME_S * 2)) % 2  # a slow idle, critters at home
        for i, sitter in enumerate(self._sitters):
            frame = self._sitter_frame[i] + step
            if not sitter.group.hidden and sitter.grid[0] != frame:
                sitter.grid[0] = frame
        if self._homecoming is not None:
            self._draw_homecoming(now)
        if self._shot is not None:
            self._draw_shot(t)

    # ------------------------------------------------------------------ #

    def _draw_homecoming(self, now):
        species, edge = self._homecoming
        slot = self._species_slot.get(species)
        if slot is None:
            self._homecoming = None
            return
        x, y = SLOTS[slot]
        sitter = self._sitters[slot]
        t = self._home_clock.tick(now)
        rx, ry, ux, _uy, leg = home_at((x, y - _ON_BOX), edge, t)
        if t >= RUN_S:  # sitting on its box
            self._homecoming = None
            sitter.grid.flip_x = False
            sitter.place(x, y - _ON_BOX, self._sitter_frame[slot])
        elif leg == GONE:  # still behind the tree
            sitter.hide()
        else:
            sitter.place(rx, ry, self._sitter_frame[slot] + int(t / 0.1) % 2)
            sitter.grid.flip_x = ux > 0  # the sprites face left

    def _set_title(self, text, y=_TITLE_Y):
        """Change the title only when it changes: each new text rebuilds its bitmap."""
        if self._title.text != text:
            self._title.anchored_position = (120, y)
            self._title.text = text

    def _escape_slot(self):
        if self._escape is None:
            return None
        return self._species_slot.get(self._escape.species)

    def _draw_shot(self, t):
        if not self._shown:
            return
        shot = self._shot
        slot = self._escape_slot()
        close = shot in CLOSE_SHOTS and self._escape is not None
        _show(self._close, close)
        _show(self._wide, not close)
        extras = (self._runner, self._speed) + self._wiggles
        for grid in extras:
            grid.drawn = False
        title = True  # the shot's words (shot() set them), but for ZOOM! till it dashes
        if slot is not None:
            x, y = SLOTS[slot]
            box = self._boxes[slot]
            if shot in (CALM, RATTLE):
                tile = self._tile_of["present"]
            elif shot == BOLT:
                tile = self._tile_of["present tipped"]
            else:
                tile = self._normal_tile[slot]
            bx = x
            if shot == RATTLE:
                bx = x + (_ROCK_PX if int(t / _ROCK_STEP_S) % 2 else -_ROCK_PX)
                self._wiggles[0].place(x - 30, y)
                self._wiggles[1].place(x + 30, y)
            box.place(bx, y, tile)
            if shot == BOLT:
                title = self._draw_bolt(t, x, y)
        _hide_undrawn(extras)
        _show(self._title, title)
        if close:
            self._draw_close(shot, t)

    def _draw_bolt(self, t, x, y):
        """The critter bolting; returns whether ZOOM! shows (as it takes off)."""
        rx, ry, ux, uy, leg = bolt_at((x, y - 8), self._escape.direction, t)
        if leg == GONE:  # off the panel, or behind the tree
            return False
        stride = int(t / 0.1) % 2 if leg != PAUSE else 0
        runner = self._runner
        runner.place(rx, ry, first_frame(self._escape.sprite) + stride)
        if runner.grid.flip_x != (ux > 0):
            runner.grid.flip_x = ux > 0  # the sprites face left
        if leg == DASH:
            self._speed.place(int(rx - ux * _SPEED_GAP_PX), int(ry - uy * _SPEED_GAP_PX))
        return leg == DASH

    def _draw_close(self, shot, t):
        escape = self._escape
        palette = self._palettes[escape.species]
        frame = first_frame(escape.sprite)
        box, lid, critter, big = self._close_box, self._lid, self._close_critter, self._big
        if box.grid.pixel_shader is not palette:  # setting it redraws the lot
            box.grid.pixel_shader = palette
            lid.grid.pixel_shader = palette
        for grid in (box, lid, critter, big):
            grid.drawn = False
        self._draw_close_parts(shot, t, frame, box, lid, critter, big)
        _hide_undrawn((box, lid, critter, big))

    def _draw_close_parts(self, shot, t, frame, box, lid, critter, big):
        if shot == CLOSEUP:
            if box.group.scale != _CLOSE:
                box.group.scale = _CLOSE
            hop = _PULSE_HOP_PX if int(t / _PULSE_STEP_S) % 2 else 0
            half = scene_art.TILE * _CLOSE // 2
            box.place(120 - half, _BOX_Y + 32 - half - hop, self._tile_of["present"])
        elif shot in (POP, PEEK):
            if box.group.scale != _CLOSE:
                box.group.scale = _CLOSE
            box.place(_BOX_X, _BOX_Y, self._tile_of["present open"])
            if shot == POP:
                fly = min(t / _LID_FLY_S, 1.0)
                lid.place(_BOX_X + int(_LID_DRIFT_PX * fly), _BOX_Y - int(_LID_RISE_PX * fly),
                          self._tile_of["lid"])
            else:
                # Small and behind the box (built before it), then its big
                # self in front (`big`, at 2x here), hopping onto the box.
                x, y, small = peek_at(t)
                step = frame + int(t / _FRAME_S) % 2
                if small:
                    critter.place(x, y, step)
                else:
                    _scale(big.group, _CLOSE)
                    big.place(x, y, step)
        elif shot == NAME:
            _scale(big.group, _NAME_SCALE)
            big.place(_NAME_X, _NAME_Y, frame + int(t / _FRAME_S) % 2)
