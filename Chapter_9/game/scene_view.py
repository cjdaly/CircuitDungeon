# SPDX-License-Identifier: MIT
"""Draws what's in the room to see and tap -- cd-342.26.

hunt.Hunt.scene() says what the current room holds (story.Scene); SceneView draws
it, in the middle of the panel where a tap lands on it (edge_gesture's centre
disk):

- a hiding critter, small, peeks over its hiding spot, bobbing up and down,
  while the spot rustles -- you see something and want to tap it (no wiggle
  lines either side since cd-342.53: Chris couldn't tell what they meant)
- found, it jumps out, shows as its big self, dances, and waits beside the
  spot for its lure (reveal.py, cd-342.53)
- a lure (or what hides it: a snowman, a dark room) sits in its room, bobbing
- the item in hand shows bottom left; picked up, it flies there in an arc
  from where it was (walk.toss) -- a lure you tap, or the finale's batteries
  off the tower (Chris's playtest 2026-12-10)
- a critter following you home walks in behind you, by the edge you came in
  through, to the middle of the room, and hops about there till you move on
  (cd-342.50)
- in the finale, the whole parade of critters trailing round the bottom, and
  the finale's cutscene shots (finale_view.py)
- after it (cd-342.54): a present on the floor in the middle of the room, which
  opens with its treat rising out; and now and then a critter wandering
  through, in by one edge, hopping about, out by another

Everything is built once and shown/hidden or moved, never re-created, so a room
change allocates nothing (the cd-yl4 Label-churn lesson). The pictures come
from the deployed art set (art_sets/README.md): objects.bmp (props, 32x32
tiles in scene_art.NAMES order) and critters.bmp, both OnDiskBitmaps, so they
stay in flash; both are shown at 2x, the room art's pixel size (cd-342.38).
tools/preview.py renders this on the desktop for art review.
"""

import math

import displayio

import backdrop
import clearance
import critter_candidates
import finale
import reveal
import scene_art
from finale_view import GRAB_AT, FinaleView
from home_view import HomeView
from story import BOX_HOME, HIDING, SHELF
from walk import TOSS_S, Steady, bob, come_in, go_out, toss

OBJECTS = scene_art.OBJECTS
CRITTERS = scene_art.CRITTERS
_LEGACY_CRITTERS = "/art/critters_nn.bmp"  # before art sets carried critters
_ART_SCALE = 2  # objects.bmp's 32px tiles -> 64px, the critters' pixel size
_CRITTER_SCALE = 2  # the 32px nn sheet -> 64px
_ART_PX = scene_art.TILE * _ART_SCALE  # 64

# The middle object (spot or lure): 64x64, centred a little low, so a peeking
# critter's head still sits inside the tap disk (centre 120, radius 60). Where
# the critter hiding behind it, and found beside it, go: reveal.py.
_MIDDLE_X = 120 - _ART_PX // 2  # 88
_SPOT_Y = 112
_LURE_Y = 92
_RUSTLE_EVERY = 2.4  # s; the spot shakes for _RUSTLE_S of each
_RUSTLE_S = 0.5
_RUSTLE_STEP_S = 0.08
_LURE_BOB_PX = 3
_LURE_BOB_PERIOD = 1.6
# A lure up on the Odd Corner's high shelf (story.SHELF): 1x and still, its
# bottom row standing on the shelf (backdrop y 49, so 98 on screen), just
# under the room caption and above a standing critter's head.
_SHELF_X, _SHELF_Y, _SHELF_SCALE = 138, 68, 1

_IDLE_FRAME_S = 0.5  # critter frame flip at rest
_HOP_FRAME_S = 0.2  # ...and while hopping along behind you

# The item in hand, bottom left.
_HELD_SCALE = 1
_HELD_X, _HELD_Y = 46, 158
_HELD_BACK = 0x241C2C
_HELD_BACK_RADIUS = 22
_HELD_MIDDLE = (_HELD_X + scene_art.TILE // 2, _HELD_Y + scene_art.TILE // 2)
# A critter following you home, at 1x: on the floor in the middle of the room
# (cd-342.51). Its feet (art row 31) at y 186 stand on every room's ground: the
# indoor floors start at y 162 (build_backdrops.FLOOR_Y 78, at 2x), the outdoor
# ground higher still. In by the top, it walks forward from where the floor
# meets the wall (feet at 162) rather than dropping out of the sky.
_FOLLOW_SIZE = critter_candidates.TILE
_FOLLOW_X = 120 - _FOLLOW_SIZE // 2
_FOLLOW_Y = 186 - 31
_FOLLOW_BACK_Y = 162 - 31
_FOLLOW_HOP_PX = 3  # each step on the way in
_COME_IN_S = 1.2  # from the edge to the middle
_WANDER_PX = 18  # then side to side about the middle (clear of the held item)...
_WANDER_PERIOD = 2.4
_WANDER_HOP_PX = 7  # ...in bounces

# The post-game (cd-342.54): a present stands on the floor where a hiding spot
# would; opened, its treat rises out of it (from behind its front) and bobs.
_PRESENT_Y = _SPOT_Y
_TREAT_FROM_Y, _TREAT_Y = _PRESENT_Y + 16, _PRESENT_Y - 36
_TREAT_RISE_S = 0.45
_TREAT_BOB_PX = 3
# A critter wandering through: in, about the middle, out again (then gone).
_VISIT_IN_S = 1.2
_VISIT_STAY_S = 3.2
_VISIT_OUT_S = 1.4
# ...and a caption keeps off both more than off the room's other things.
_POSTGAME_WEIGHT = 3

# A critter out in the open dances clear of a caption or thought bubble rather
# than sit under it (cd-342.46): side to side, a hop on each step.
_DANCE_SWING_PX = clearance.DANCE_SWING
_DANCE_PERIOD = 1.2  # s for one sway there and back
_DANCE_HOP_PX = 4


def _palette():
    palette = displayio.Palette(len(scene_art.COLORS))
    for i, color in enumerate(scene_art.COLORS):
        palette[i] = color
    palette.make_transparent(0)
    return palette


def _open(path, fallback=None):
    """An OnDiskBitmap, or `fallback`'s, or None if neither is there."""
    for p in (path, fallback):
        if p is None:
            continue
        try:
            return displayio.OnDiskBitmap(p)
        except OSError:
            pass
    return None


def _art_grid(sheet, palette):
    return displayio.TileGrid(
        sheet, pixel_shader=palette, width=1, height=1,
        tile_width=scene_art.TILE, tile_height=scene_art.TILE,
    )


def _critter_grid(sheet, palette):
    tile = critter_candidates.TILE
    return displayio.TileGrid(
        sheet, pixel_shader=palette, width=1, height=1, tile_width=tile, tile_height=tile,
    )


def _first_frame(sprite):
    """The critter sheet's frame 0 for a sprite id; frame 1 is the next tile."""
    for i, candidate in enumerate(critter_candidates.CANDIDATES):
        if candidate[0] == sprite:
            return 2 * i
    raise ValueError("no such critter sprite: {}".format(sprite))


class SceneView:
    """Owns `.group`; call show(scene) on any change, and update(now) every frame."""

    def __init__(self, art_root="/art/rooms"):
        import vectorio

        self.group = displayio.Group()
        self._palette = _palette()
        self._tile_of = {name: i for i, name in enumerate(scene_art.NAMES)}
        self._sheet = _open(art_root + "/" + OBJECTS)
        if self._sheet is None:  # no art deployed: the props just don't show
            self._sheet = displayio.Bitmap(scene_art.TILE * len(scene_art.NAMES), scene_art.TILE, 2)
        spots = [self._tile_of[spot] for spot in scene_art.HIDING_SPOTS.values()]
        tops = backdrop.tile_tops(art_root + "/" + OBJECTS, scene_art.TILE, spots)
        self._spot_tops = {name: tops.get(self._tile_of[name], 0)
                           for name in scene_art.HIDING_SPOTS.values()}

        critters = _open(art_root + "/" + CRITTERS, _LEGACY_CRITTERS)
        if critters is None:
            tile = critter_candidates.TILE
            critters = displayio.Bitmap(tile * critter_candidates.TILES_WIDE, tile * 3, 2)
            critter_palette = _palette()
        else:
            critter_palette = critters.pixel_shader
            critter_palette.make_transparent(0)
        self._critter_sheet, self._critter_palette = critters, critter_palette

        # Back to front: a peeking critter (small), its spot, the lure, a found
        # critter (big).
        self._behind = displayio.Group()
        self._spot_layer = displayio.Group(scale=_ART_SCALE, x=_MIDDLE_X, y=_SPOT_Y)
        self._spot = _art_grid(self._sheet, self._palette)
        self._spot_layer.append(self._spot)
        self._lure_layer = displayio.Group(scale=_ART_SCALE, x=_MIDDLE_X, y=_LURE_Y)
        self._lure = _art_grid(self._sheet, self._palette)
        self._lure_layer.append(self._lure)
        self._front = displayio.Group(scale=_CRITTER_SCALE)
        self._critter = _critter_grid(critters, critter_palette)

        self._held_layer = displayio.Group()
        back = displayio.Palette(1)
        back[0] = _HELD_BACK
        half = scene_art.TILE * _HELD_SCALE // 2
        self._held_layer.append(vectorio.Circle(
            pixel_shader=back, radius=_HELD_BACK_RADIUS, x=_HELD_X + half, y=_HELD_Y + half))
        held_icon = displayio.Group(scale=_HELD_SCALE, x=_HELD_X, y=_HELD_Y)
        self._held = _art_grid(self._sheet, self._palette)
        held_icon.append(self._held)
        self._held_layer.append(held_icon)
        # An item flying into your hand: drawn 2x for the first half of the
        # way if it was big (a lure), 1x after, like the item in hand.
        self._toss_layer = displayio.Group()
        self._tossed = _art_grid(self._sheet, self._palette)
        self._toss_layer.append(self._tossed)

        self._follow_layer = displayio.Group(x=_FOLLOW_X, y=_FOLLOW_Y)
        self._follower = _critter_grid(critters, critter_palette)
        self._follow_layer.append(self._follower)

        # The post-game: the treat behind its present, and a critter passing through.
        self._treat_layer = displayio.Group(scale=_ART_SCALE, x=_MIDDLE_X, y=_TREAT_Y)
        self._treat = _art_grid(self._sheet, self._palette)
        self._treat_layer.append(self._treat)
        self._present_layer = displayio.Group(scale=_ART_SCALE, x=_MIDDLE_X, y=_PRESENT_Y)
        self._present = _art_grid(self._sheet, self._palette)
        self._present_layer.append(self._present)
        self._visit_layer = displayio.Group(x=_FOLLOW_X, y=_FOLLOW_Y)
        self._visitor = _critter_grid(critters, critter_palette)
        self._visit_layer.append(self._visitor)

        self._home = HomeView(self._sheet, self._palette, self._tile_of, critters,
                              critter_palette)
        self.group.append(self._home.group)
        # The post-game's go last: nothing else is in a room by then.
        for layer in (self._behind, self._spot_layer, self._lure_layer,
                      self._front, self._held_layer, self._follow_layer,
                      self._treat_layer, self._present_layer, self._visit_layer,
                      self._toss_layer):
            layer.hidden = True
            self.group.append(layer)
        self._finale = FinaleView(self._sheet, self._palette, self._tile_of, critters,
                                  critter_palette, self._home)
        self.group.append(self._finale.group)
        self._boxes = None  # the scene's presents, to put back after a finale shot
        self._finale_shot = False

        self._pose = None
        self._held_shown = False
        self._held_item = None
        self._shot = None  # the cutscene shot on, if any
        self._lure_shown = None  # the lure in the middle of the room, to see it picked up
        self._toss_from = None  # (x, y) middle, scale: where the item in flight set off
        self._toss_at = 0.0
        self._lure_high = False
        self._critter_frame = 0
        self._follower_frame = 0
        self._follow_from = None  # the edge a follower is walking in by
        self._follow_clock = Steady()  # its time in, on the walk-ins' clock (cd-342.57)
        self._spot_top = 0
        self._revealing = False  # found just now: jumping out (reveal.reveal_at)
        self._shown_at = 0.0
        self._covers = None  # popup rects to keep out from under (avoid())
        self._dance = []  # (layer, (x, y) top-left it dances around)
        self._dance_at = 0.0
        self._treat_shown = None  # the treat rising out of its present, and since when
        self._pocketed = False  # ...taken: off the scene, onto the scoreboard (cd-342.59)
        self._treat_at = 0.0
        self._visit = None  # story.Scene.visitor being walked, and since when
        self._visit_clock = Steady()
        self._visitor_frame = 0

    def show(self, scene, now=0.0):
        """Show a story.Scene: call it whenever the room or what's in it changes."""
        self._shown_at = now
        self._boxes = scene.boxes
        self._home.show(scene.boxes)
        if scene.homecoming is not None:
            self._home.come_home(scene.homecoming[0], scene.homecoming[1], now)
        self._finale.show(scene.parade, scene.follower_from, now, scene.home_life)
        self._spot_layer.hidden = scene.spot is None
        if scene.spot is not None:
            self._spot[0] = self._tile_of[scene.spot]
            self._spot_top = _SPOT_Y + self._spot_tops.get(scene.spot, 0) * _ART_SCALE

        pose = scene.pose if scene.critter is not None else None
        self._revealing = self._pose == HIDING and pose is not None and pose != HIDING
        self._pose = pose
        for layer in (self._behind, self._front):
            if len(layer):
                layer.pop()
            layer.hidden = True
        if pose is not None:
            self._critter_frame = _first_frame(scene.critter)
            self._hold_critter(self._behind if pose == HIDING or self._revealing
                               else self._front)
            self._behind.x = reveal.HIDE_X
            self._front.x, self._front.y = reveal.WAIT

        picked = (scene.held is not None and not self._held_shown
                  and scene.held == self._lure_shown and not self._lure_high)
        if picked:  # just took the lure: it flies from where it was bobbing
            self._throw(scene.held, (_MIDDLE_X + _ART_PX // 2,
                                     self._lure_layer.y + _ART_PX // 2), _ART_SCALE, now)
        else:
            self._toss_from = None  # anything else: an item in flight is in hand now
            self._toss_layer.hidden = True
        self._lure_shown = scene.lure
        self._lure_layer.hidden = scene.lure is None
        if scene.lure is not None:
            self._lure[0] = self._tile_of[scene.lure]
        self._lure_high = scene.lure_at == SHELF
        layer = self._lure_layer
        if self._lure_high:
            layer.scale, layer.x, layer.y = _SHELF_SCALE, _SHELF_X, _SHELF_Y
        else:
            layer.scale, layer.x = _ART_SCALE, _MIDDLE_X

        self._held_shown = scene.held is not None
        self._held_item = scene.held
        if scene.held is not None:
            self._held[0] = self._tile_of[scene.held]
        self._show_held()

        self._follow_layer.hidden = scene.follower is None
        if scene.follower is not None:
            self._follower_frame = _first_frame(scene.follower)
        self._follow_from = scene.follower_from
        self._follow_clock.start(now)
        self._critter.flip_x = self._follower.flip_x = False
        self._show_postgame(scene, now)
        self._plan_dance()
        self.update(now)

    def _throw(self, name, middle, scale, now):
        """`name` flies into your hand from `middle` (screen x, y), drawn at
        `scale` there: walk.toss, the same for a lure and the batteries."""
        self._tossed[0] = self._tile_of[name]
        self._toss_from = (middle, scale)
        self._toss_at = now
        self._toss_layer.hidden = False
        self._fly(now)

    def _fly(self, now):
        (start, scale) = self._toss_from
        u = (now - self._toss_at) / TOSS_S
        if u >= 1.0:  # in your hand
            self._toss_from = None
            self._toss_layer.hidden = True
            self._show_held()
            return
        x, y = toss(start, _HELD_MIDDLE, u)
        scale = scale if u < 0.5 else _HELD_SCALE  # big things shrink to fit on the way
        half = scene_art.TILE * scale // 2
        layer = self._toss_layer
        layer.scale, layer.x, layer.y = scale, x - half, y - half

    def _show_held(self):
        """The item in hand shows bottom left: not while it's still flying
        there, nor under a finale shot (they draw their own batteries) but the
        tower coming down, by when they're in your hand."""
        finale_hides = self._finale_shot and self._shot not in (finale.STOW, finale.UNSTACK)
        self._held_layer.hidden = (not self._held_shown or self._toss_from is not None
                                   or finale_hides)

    def _show_postgame(self, scene, now):
        """The present here, its treat, and who's wandering through (cd-342.54)."""
        self._present_layer.hidden = scene.present is None
        if scene.present is not None:
            palette = self._home.palette(scene.present)
            if self._present.pixel_shader is not palette:
                self._present.pixel_shader = palette
            self._present[0] = self._tile_of["present open" if scene.treat else "present"]
        if scene.treat != self._treat_shown:  # a present opened just now (or a new room)
            self._treat_shown, self._treat_at = scene.treat, now
            self._pocketed = False
            if scene.treat is not None:
                self._treat[0] = self._tile_of[scene.treat]
                self._treat_layer.y = _TREAT_FROM_Y
        self._treat_layer.hidden = scene.treat is None or self._pocketed
        if scene.visitor is not self._visit:  # the same one again: it walks on
            self._visit = scene.visitor
            self._visit_clock.start(now)
            self._visit_layer.hidden = scene.visitor is None
            if scene.visitor is not None:
                self._visitor_frame = _first_frame(scene.visitor[0])
                self._wander_through(0.0)

    def pocket_treat(self):
        """The scoreboard's up: the treat you just got leaves the scene, and
        stays gone however often the scene's shown again, till another opens."""
        self._pocketed = True
        self._treat_layer.hidden = True

    def _rise_treat(self, now):
        t = now - self._treat_at
        if t < _TREAT_RISE_S:
            u = t / _TREAT_RISE_S
            u = 1 - (1 - u) * (1 - u)
            self._treat_layer.y = int(_TREAT_FROM_Y + (_TREAT_Y - _TREAT_FROM_Y) * u)
        else:
            self._treat_layer.y = _TREAT_Y - bob(t, _LURE_BOB_PERIOD, _TREAT_BOB_PX)

    def _wander_through(self, t):
        """The visitor, `t` s after the room appeared: in by one edge, bouncing
        about the middle, out by another, then gone."""
        layer, sprite = self._visit_layer, self._visitor
        _sprite_id, way_in, way_out = self._visit
        sprite[0] = self._visitor_frame + int(t / _HOP_FRAME_S) % 2
        home = (_FOLLOW_X, _FOLLOW_Y)
        if t < _VISIT_IN_S:
            x, y, _moving = come_in(way_in, home, t, _VISIT_IN_S,
                                    size=_FOLLOW_SIZE, back=_FOLLOW_BACK_Y)
            layer.x, layer.y = x, y - bob(t, _HOP_FRAME_S, _FOLLOW_HOP_PX)
            sprite.flip_x = x < _FOLLOW_X  # the sprites face left
            return
        t -= _VISIT_IN_S
        u = 2 * math.pi * t / _WANDER_PERIOD
        if t < _VISIT_STAY_S:
            layer.x = _FOLLOW_X + int(_WANDER_PX * math.sin(u))
            layer.y = _FOLLOW_Y - bob(t, _WANDER_PERIOD / 4, _WANDER_HOP_PX)
            sprite.flip_x = math.cos(u) > 0
            return
        # Out from where its wander left it (worked out, not remembered: a
        # caption being drawn can swallow the frame it got there).
        start = (_FOLLOW_X + int(_WANDER_PX * math.sin(2 * math.pi * _VISIT_STAY_S
                                                       / _WANDER_PERIOD)), _FOLLOW_Y)
        x, y, gone = go_out(way_out, start, t - _VISIT_STAY_S, _VISIT_OUT_S,
                            size=_FOLLOW_SIZE, back=_FOLLOW_BACK_Y)
        layer.hidden = gone
        layer.x, layer.y = x, y - bob(t, _HOP_FRAME_S, _FOLLOW_HOP_PX)
        if x != start[0]:
            sprite.flip_x = x > start[0]

    def _dancers(self):
        """(layer, (x, y, size)): each critter out in the open and showing, at
        its usual top-left, and how big it's drawn."""
        out = []
        if self._pose is not None and self._pose != HIDING:
            out.append((self._front, reveal.WAIT + (reveal.BIG,)))
        if not self._follow_layer.hidden:
            out.append((self._follow_layer, (_FOLLOW_X, _FOLLOW_Y, _FOLLOW_SIZE)))
        return out

    def dancer_rects(self):
        """(x, y, size) of each critter out in the open, at home, for comic.Stage."""
        return [home for _layer, home in self._dancers()]

    def keep_clear(self):
        """Screen rects of what's drawn that a caption should keep off -- all of
        it but the critters out in the open, who dance clear instead. The
        post-game's treat and visitor move, so they count where they'll be: the
        treat risen out of its present, the visitor anywhere on its wander."""
        skip = [layer for layer, _home in self._dancers()]
        skip += [self._treat_layer, self._visit_layer, self._toss_layer]
        rects = clearance.things_in(self.group, skip=skip)
        if self._toss_from is not None:  # where it's landing, as the item in hand
            r = _HELD_BACK_RADIUS
            rects.append(((_HELD_MIDDLE[0] - r, _HELD_MIDDLE[1] - r,
                           _HELD_MIDDLE[0] + r, _HELD_MIDDLE[1] + r), _POSTGAME_WEIGHT))
        if not self._treat_layer.hidden:
            rects.append(((_MIDDLE_X, _TREAT_Y, _MIDDLE_X + _ART_PX, _TREAT_Y + _ART_PX),
                          _POSTGAME_WEIGHT))
        if not self._visit_layer.hidden:
            rects.append(((_FOLLOW_X - _WANDER_PX, _FOLLOW_Y - _WANDER_HOP_PX,
                           _FOLLOW_X + _FOLLOW_SIZE + _WANDER_PX, _FOLLOW_Y + _FOLLOW_SIZE),
                          _POSTGAME_WEIGHT))
        return rects

    def avoid(self, covers, now):
        """Popups are up over `covers` (rects), or none (None): a critter out in
        the open under one dances clear of it until they're gone."""
        self._covers = list(covers) if covers else None
        self._dance_at = now
        self._plan_dance()

    def _plan_dance(self):
        """Where each dancer goes while popups are up (clearance.plan_dance)."""
        dancers = self._dancers()
        if not self._covers:
            self._dance = []
            for layer, (x, y, _size) in dancers:
                layer.x, layer.y = x, y
                if len(layer):  # (a revealing critter isn't in its layer yet)
                    layer[0].flip_x = False
            return
        spots, _stuck = clearance.plan_dance([home for _layer, home in dancers], self._covers)
        self._dance = [(layer, spot) for (layer, _home), spot in zip(dancers, spots)
                       if spot is not None]

    def _hold_critter(self, layer):
        """Put the critter in `layer` (behind the spot, or in front of it)."""
        for other in (self._behind, self._front):
            if other is not layer and len(other):
                other.pop()
                other.hidden = True
        if not len(layer):
            layer.append(self._critter)
        layer.hidden = False

    def _reveal(self, t):
        """Found just now: out of the spot small, then big beside it, dancing."""
        if t >= reveal.REVEAL_S:
            self._revealing = False
            self._hold_critter(self._front)
            self._plan_dance()  # home, or clear of a popup that came up meanwhile
            return
        x, y, small, right = reveal.reveal_at(self._spot_top, t)
        layer = self._behind if small else self._front
        self._hold_critter(layer)
        layer.x, layer.y = x, y
        self._critter.flip_x = right

    def _follow(self, t):
        """The follower walks in by the edge you came through, then bounces
        about the middle; a popup over it sends it dancing instead (update)."""
        layer = self._follow_layer
        if self._follow_from is not None and t < _COME_IN_S:
            x, y, _moving = come_in(self._follow_from, (_FOLLOW_X, _FOLLOW_Y), t, _COME_IN_S,
                                    size=_FOLLOW_SIZE, back=_FOLLOW_BACK_Y)
            layer.x, layer.y = x, y - bob(t, _HOP_FRAME_S, _FOLLOW_HOP_PX)
            self._follower.flip_x = x < _FOLLOW_X  # the sprites face left (and stay so)
            return
        if any(dancer is layer for dancer, _spot in self._dance):
            return
        u = 2 * math.pi * t / _WANDER_PERIOD
        layer.x = _FOLLOW_X + int(_WANDER_PX * math.sin(u))
        layer.y = _FOLLOW_Y - bob(t, _WANDER_PERIOD / 4, _WANDER_HOP_PX)
        self._follower.flip_x = math.cos(u) > 0

    def sheets(self):
        """(objects, its palette, critters, its palette, tile index by name), to share."""
        return (self._sheet, self._palette, self._critter_sheet, self._critter_palette,
                self._tile_of)

    def icon(self, name):
        """(sheet, palette, tile, tile px) of one picture, for comic thought bubbles."""
        return self._sheet, self._palette, self._tile_of[name], scene_art.TILE

    def set_escape(self, escape):
        """The critter the next escape cutscene is about (a story.Escape)."""
        self._home.set_escape(escape)

    def shot(self, name, now):
        """Draw one cutscene shot (home_view's escape shots or finale.SHOTS), or None."""
        in_finale = name in finale.SHOTS
        self._home.shot(None if in_finale else name, now)
        self._finale.shot(name if in_finale else None, now)
        if name == finale.ALL_HOME and self._boxes:  # the calm before the burst
            self._home.show(tuple((species, BOX_HOME, sprite)
                                  for species, _state, sprite in self._boxes))
        elif in_finale or self._finale_shot:
            self._home.show(self._boxes)  # as the scene has them (and every sitter back)
        self._finale_shot = in_finale
        if name == finale.STOW and self._shot != finale.STOW and self._held_shown:
            half = scene_art.TILE // 2  # out of the top critter's paws, into your hand
            self._throw(self._held_item, (GRAB_AT[0] + half, GRAB_AT[1] + half), 1, now)
        self._shot = name
        self._show_held()

    def update(self, now):
        self._home.update(now)
        self._finale.update(now)
        t = now - self._shown_at
        if self._pose is not None:
            self._critter[0] = self._critter_frame + int(t / _IDLE_FRAME_S) % 2
            if self._revealing:
                self._reveal(t)
            if self._pose == HIDING:
                self._behind.y = reveal.peek_y(self._spot_top, t)
                rustling = (t % _RUSTLE_EVERY) < _RUSTLE_S
                jiggle = (1 if int(t / _RUSTLE_STEP_S) % 2 else -1) if rustling else 0
                self._spot_layer.x = _MIDDLE_X + jiggle
            else:
                self._spot_layer.x = _MIDDLE_X
        else:
            self._spot_layer.x = _MIDDLE_X
        if not self._lure_layer.hidden and not self._lure_high:
            self._lure_layer.y = _LURE_Y - bob(t, _LURE_BOB_PERIOD, _LURE_BOB_PX)
        if not self._follow_layer.hidden:
            self._follower[0] = self._follower_frame + int(t / _HOP_FRAME_S) % 2
            self._follow(self._follow_clock.tick(now))
        if not self._treat_layer.hidden:
            self._rise_treat(now)
        if not self._visit_layer.hidden:
            self._wander_through(self._visit_clock.tick(now))
        if self._toss_from is not None:
            self._fly(now)
        for layer, (x, y) in self._dance:
            if self._revealing and layer is self._front:
                continue  # it dances its own way first
            u = 2 * math.pi * (now - self._dance_at) / _DANCE_PERIOD
            layer.x = x + int(_DANCE_SWING_PX * math.sin(u))
            layer.y = y - int(_DANCE_HOP_PX * abs(math.sin(2 * u)))
            layer[0].flip_x = math.cos(u) > 0  # the sprites face left
