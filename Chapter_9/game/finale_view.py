# SPDX-License-Identifier: MIT
"""Draws the finale -- cd-342.6, finale.py, doc/EPISODES.md sec 6.

Out of the shots (finale.py) it draws:

  burst     every critter springs up out of its box, landing on the floor
  chaos     ...and hops back and forth across the rug, glitching (flickering out)
  tower<n>  in the Odd Corner, n critters stacked under the shelf, the newest
            hopping up from where it was milling about with the rest; the
            batteries still up on the shelf
  grab      the top one takes the batteries
  top       ...and holds them up
  stow      ...and they fly down into your hand, bottom left: scene_view
            throws them (its toss, the same as any item you pick up), from
            GRAB_AT, so here they're gone
  unstack   the tower comes down, the top one first, each hopping off to its
            spot and milling about there: the parade again, run on with no
            jump into the captions after (Chris's playtest 2026-12-10)
  hop       home: each critter, in turn, hops from the parade onto its box
  liftoff   the reindeer flies a figure 8 round the tree, twice, then back
            onto its box (cd-342.58)

and, with no shot, the parade: every loose critter on the floor, coming in
behind you by the edge you came through, hopping, then wandering and hopping
about, in whatever room you're in (cd-342.52); each starts milling from right
where it got to, going the way it was, so nothing jumps (2026-12-10). ("all_home", everyone on
their boxes before the burst, is just the presents: SceneView draws it.)

And after it all, in the post-game: back in the Living Room, the critters at
home hopping from box to box, one or two out looking for treats, now and then
one coming or going (home_life.py, cd-342.74). The sitters on the boxes are
hidden meanwhile: these grids are the critters then.

The critters are 1x (32px), like the one following you home in the hunt, and
come from scene_view's sheets; the presents are home_view's, whose sitters
this hides while their critter is in the air. Everything is built once.
"""
import math

import displayio

import critter_candidates
import finale
import scene_art
from finale import chaos_place, flight_place, parade_at, parade_place
from home_view import SLOTS, first_frame
from walk import Steady, bob, come_in
from rooms import LEFT, RIGHT

_ON_BOX = 24  # home_view's: a critter at home sits this far up from its box's top
_FRAME_S = 0.2

# The parade comes in one after another, by the edge you came through; by the
# top, forward from the back wall (feet at 162), not out of the sky.
_COME_IN_S, _COME_IN_GAP_S = 1.0, 0.18
_BACK_Y = 162 - 31
_STEP_S, _STEP_PX = 0.2, 3  # a hop each step on the way in

# The tower in the Odd Corner, under the shelf (scene_view's _SHELF_*).
_TOWER_X, _TOWER_Y = 104, 150  # the bottom critter's top-left
_TOWER_STEP = 22  # each one stands this far up the one below
_HOP_ARC_PX = 24  # how high over a straight line a hop on or off the tower goes
_SHELF_X, _SHELF_Y = 138, 68  # the batteries, up on it
_GRAB_X, _GRAB_Y = 116, 66  # ...and in the top critter's paws
GRAB_AT = (_GRAB_X, _GRAB_Y)  # (top-left, 1x): where STOW throws them from
_GRAB_S = 0.5

# The burst: up out of its box, landing on the floor for the chaos (finale.py).
_BURST_S = 0.8
_GLITCH_EVERY, _GLITCH_S = 1.7, 0.15  # each flickers out now and then: running flat

# Home: each critter hops onto its box in turn; then the reindeer's flight
# (finale.flight_place), easing off its box and back onto it.
_HOP_EVERY, _HOP_S, _HOP_PX = 0.55, 0.45, 36
_EASE_S = 0.5


def tower_place(k):
    """Top-left of the k-th critter up the tower (0 at the bottom)."""
    return _TOWER_X, _TOWER_Y - k * _TOWER_STEP


def _hop(sx, sy, ex, ey, u):
    """A hop from (sx, sy) to (ex, ey), `u` of the way (0..1): over in a line,
    up in an arc."""
    u = min(max(u, 0.0), 1.0)
    return (int(sx + (ex - sx) * u),
            int(sy + (ey - sy) * u - _HOP_ARC_PX * math.sin(math.pi * u)))


def _ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


class FinaleView:
    """Owns `.group`. show(parade) on any scene change; shot(name, now); update(now)."""

    def __init__(self, objects, objects_palette, tile_of, critters, critter_palette, home):
        self.group = displayio.Group()
        self._home = home
        tile = critter_candidates.TILE
        self._grids = []
        for _ in range(finale.MAX_TOWER):
            grid = displayio.TileGrid(critters, pixel_shader=critter_palette, width=1, height=1,
                                      tile_width=tile, tile_height=tile)
            grid.hidden = True
            self.group.append(grid)
            self._grids.append(grid)
        self._batteries = displayio.TileGrid(objects, pixel_shader=objects_palette, width=1,
                                             height=1, tile_width=scene_art.TILE,
                                             tile_height=scene_art.TILE,
                                             default_tile=tile_of["batteries"])
        self._batteries.hidden = True
        self.group.append(self._batteries)
        self._parade = ()
        self._frames = ()
        self._walking = False
        self._came_by = None  # the edge the parade is coming in by
        self._clock = Steady()  # the parade's time in (cd-342.57)
        self._shot = None
        self._shot_at = 0.0
        self._placed = [False] * len(self._grids)  # drawn this frame (update)
        self._batteries_up = False
        self._from_tower = False  # the parade's coming down off the tower (UNSTACK)
        self._life_spec = None  # story.Scene.home_life being played
        self._life = None  # ...as a home_life.Life
        self._life_frames = ()
        self._life_clock = Steady()
        self._climb_from = None  # (x, y): where the one hopping up the tower set off

    def show(self, parade, came_by=None, now=0.0, life=None):
        """The critters following you (story.Scene.parade), or None, and the
        edge they're coming in by (Scene.follower_from). The last parade is
        kept: the ending's shots play after they're all home. `life`:
        Scene.home_life, or None; the same one again (a tap) plays on."""
        if life is not self._life_spec:
            self._life_spec = life
            self._life = self._live(life) if life else None
            self._life_clock.start(now)
        parade = tuple(parade)[:len(self._grids)] if parade else ()
        if (came_by is None and self._walking and parade == self._parade
                and self._shot is None):
            return  # the same room, shown again (a tap): they mill on, no jump
        self._walking = bool(parade)
        self._came_by = came_by
        self._from_tower = False
        self._clock.start(now)
        if parade:
            self._parade = parade
            self._frames = tuple(first_frame(sprite) for _, sprite in self._parade)

    def _live(self, life):
        """A home_life.Life for Scene.home_life. Loaded only now: the story
        never needs it (~RAM)."""
        import home_life

        crew, away, seed, doors = life
        crew = crew[:len(self._grids)]
        self._life_frames = tuple(first_frame(sprite) for _species, sprite in crew)
        species = [s for s, _sprite in crew]
        perches = [(x, y - _ON_BOX) for x, y in SLOTS[:len(crew)]]
        return home_life.Life(perches, tuple(range(len(crew))),
                              tuple(species.index(s) for s in away if s in species),
                              doors, seed)

    def _draw_life(self, now):
        t = self._life_clock.tick(now)
        sit = int(t / (_FRAME_S * 3)) % 2  # home_view's slow idle on a box, near enough
        for i, where in enumerate(self._life.at(t)):
            self._home.sitter_visible(i, False)  # these are the critters now
            if where is not None:
                x, y, right, flying = where
                hop = int(t / _FRAME_S) % 2
                self._place(i, x, y, self._life_frames[i] + (hop if flying else sit), right)

    def shot(self, name, now):
        """Start drawing a finale shot; None goes back to just the parade."""
        if name is not None and name.startswith(finale.TOWER) and name != self._shot:
            # Who's hopping up now sets off from where it's milling.
            k = int(name[len(finale.TOWER):]) - 1
            if 0 <= k < len(self._frames):
                x, y, _right, _still = self._parade_pos(k, self._clock.t)
                self._climb_from = (x, y)
        if name == finale.UNSTACK:
            self._from_tower = True  # the parade from here on, starting on the tower
            self._came_by = None
            self._clock.start(now)
        self._shot = name
        self._shot_at = now

    def update(self, now):
        t = now - self._shot_at
        shot = self._shot
        # Nothing is hidden and shown again in one frame: the display refreshes
        # in the background, and catching that (or a facing flipped back and
        # forth) flickered the critters (Chris's playtest 2026-12-10) -- and
        # showing a grid redraws all of it. Each frame says what's drawn, and
        # only what isn't goes, after.
        placed = self._placed
        for i in range(len(placed)):
            placed[i] = False
        self._batteries_up = False
        self._draw(shot, t, now)
        for i, grid in enumerate(self._grids):
            if not placed[i] and not grid.hidden:
                grid.hidden = True
        if self._batteries.hidden == self._batteries_up:
            self._batteries.hidden = not self._batteries_up

    def _draw(self, shot, t, now):
        step = int(now / _FRAME_S) % 2
        if shot is None or shot == finale.ALL_HOME:
            if shot is None and self._walking:
                self._draw_parade(now, step)
            elif shot is None and self._life is not None:
                self._draw_life(now)
        elif shot == finale.BURST:
            self._draw_burst(t, step)
        elif shot == finale.CHAOS:
            self._draw_chaos(t + _BURST_S, step)
        elif shot == finale.UNSTACK:
            self._draw_parade(now, step)
        elif shot.startswith(finale.TOWER) or shot in (finale.GRAB, finale.TOP, finale.STOW):
            self._draw_tower(shot, t, now, step)
        elif shot == finale.HOP:
            self._draw_hop(t, step)
        elif shot == finale.LIFTOFF:
            self._draw_lap(t, step)

    # ------------------------------------------------------------------ #

    def _place(self, i, x, y, frame, right=False):
        """Draw critter i this frame, setting only what's changed."""
        grid = self._grids[i]
        self._placed[i] = True
        if grid.x != x:
            grid.x = x
        if grid.y != y:
            grid.y = y
        if grid[0] != frame:
            grid[0] = frame
        if grid.flip_x != right:
            grid.flip_x = right  # the sprites face left
        if grid.hidden:
            grid.hidden = False

    def _home_spot(self, species):
        """Where this critter sits on its box, or None if it has no box showing."""
        slot = self._home.slot_of(species)
        if slot is None:
            return None, None
        x, y = SLOTS[slot]
        return slot, (x, y - _ON_BOX)

    def _parade_pos(self, i, t):
        """Where the i-th of the parade is, `t` s on the parade's clock:
        (x, y top-left, heading right, standing still on the tower)."""
        if self._from_tower:  # coming down off the tower, the top one first
            landed = finale.unstack_landed(i, len(self._frames))
            if t < landed - finale.HOP_S:
                x, y = tower_place(i)
                return x, y, False, True
            if t < landed:
                (sx, sy), (ex, ey) = tower_place(i), parade_place(i)
                x, y = _hop(sx, sy, ex, ey, (t - landed + finale.HOP_S) / finale.HOP_S)
                return x, y, ex > sx, False
            return parade_at(i, t - landed, 1 if parade_place(i)[0] >= _TOWER_X else -1) + (False,)
        if self._came_by is None:
            return parade_at(i, t) + (False,)
        late = t - i * _COME_IN_GAP_S  # one after another
        if late < _COME_IN_S:
            home = parade_place(i)
            x, y, _moving = come_in(self._came_by, home, late, _COME_IN_S,
                                    size=critter_candidates.TILE, back=_BACK_Y)
            return x, y - bob(late, _STEP_S, _STEP_PX), x < home[0], False
        # ...then on the way it was going, so it doesn't turn on the spot.
        way = -1 if self._came_by == RIGHT else 1 if self._came_by == LEFT else (1 - i % 2 * 2)
        return parade_at(i, late - _COME_IN_S, way) + (False,)

    def _draw_parade(self, now, step):
        t = self._clock.tick(now)
        for i, frame in enumerate(self._frames):
            x, y, right, still = self._parade_pos(i, t)
            self._place(i, x, y, frame + (0 if still else step), right)

    def _draw_burst(self, t, step):
        u = _ease(t / _BURST_S)
        for i, (species, _) in enumerate(self._parade):
            _slot, spot = self._home_spot(species)
            sx, sy = spot if spot else parade_place(i)
            cx, cy, right = chaos_place(i, 0.0)
            arc = int(40 * math.sin(math.pi * u))  # up out of the box first
            self._place(i, int(sx + (cx - sx) * u), int(sy + (cy - sy) * u) - arc,
                        self._frames[i] + step, right)

    def _draw_chaos(self, t, step):
        for i, frame in enumerate(self._frames):
            x, y, right = chaos_place(i, t)
            self._place(i, x, y, frame + step, right)
            if (t + 0.61 * i) % _GLITCH_EVERY < _GLITCH_S:
                self._grids[i].hidden = True  # flickers out: running flat

    def _draw_tower(self, shot, t, now, step):
        climbing = shot.startswith(finale.TOWER)
        if climbing:
            stacked = min(int(shot[len(finale.TOWER):]), len(self._frames))
        else:
            stacked = len(self._frames)
        clock = self._clock.tick(now)  # the ones still waiting mill on meanwhile
        for i, frame in enumerate(self._frames):
            if i >= stacked:
                x, y, right, _still = self._parade_pos(i, clock)
                self._place(i, x, y, frame + step, right)
                continue
            x, y = tower_place(i)
            if i == stacked - 1 and climbing and t < finale.HOP_S and self._climb_from:
                sx, sy = self._climb_from  # hopping up from where it was
                x, y = _hop(sx, sy, x, y, t / finale.HOP_S)
                self._place(i, x, y, frame + step, x > sx)
                continue
            self._place(i, x, y, frame + (step if i == stacked - 1 else 0))
        if shot == finale.STOW:
            return  # on their way to your hand: scene_view's toss
        self._batteries_up = True
        if shot == finale.GRAB:
            u = _ease(t / _GRAB_S)
        else:
            u = 1.0 if shot == finale.TOP else 0.0
        self._batteries.x = int(_SHELF_X + (_GRAB_X - _SHELF_X) * u)
        self._batteries.y = int(_SHELF_Y + (_GRAB_Y - _SHELF_Y) * u)

    def _draw_hop(self, t, step):
        for i, (species, _) in enumerate(self._parade):
            slot, spot = self._home_spot(species)
            if slot is None:
                continue
            u = (t - i * _HOP_EVERY) / _HOP_S
            landed = u >= 1.0
            self._home.sitter_visible(slot, landed)
            if landed:
                continue
            sx, sy = parade_place(i)
            u = max(u, 0.0)
            x = int(sx + (spot[0] - sx) * u)
            y = int(sy + (spot[1] - sy) * u - _HOP_PX * math.sin(math.pi * u))
            self._place(i, x, y, self._frames[i] + step, spot[0] > sx)

    def _draw_lap(self, t, step):
        for i, (species, _) in enumerate(self._parade):
            if species != "reindeer":
                continue
            slot, spot = self._home_spot(species)
            if slot is None:
                return
            flying = t < finale.FLIGHT_S
            self._home.sitter_visible(slot, not flying)
            if not flying:
                return
            x, y, right = flight_place(t)
            # Ease off the box and back onto it at either end of the flight.
            near = min(t / _EASE_S, (finale.FLIGHT_S - t) / _EASE_S, 1.0)
            x = int(spot[0] + (x - spot[0]) * near)
            y = int(spot[1] + (y - spot[1]) * near)
            self._place(i, x, y, self._frames[i] + int(t / 0.1) % 2, right)
            return
