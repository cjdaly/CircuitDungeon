# SPDX-License-Identifier: MIT
"""Critter walking motion: waypoint patrol + facing + hop bob -- cd-342.3.

The candidate art is 2-frame and side-on only, so "walking" is built from
three cheap things layered together (see doc/CRITTERS.md, *Showing movement*):

  1. **Position** slides between waypoints at a constant speed (Patrol).
  2. **Facing** is a mirror: the sprites are drawn facing left, so heading
     right sets flip_x (displayio.TileGrid.flip_x). Facing sticks through
     vertical legs and pauses -- a critter that walks down the screen keeps
     the side it was last heading, as top-down games with side-view sprites do.
  3. **Step cadence + bob**: the caller flips the 2 animation frames faster
     while moving than at rest, and bob() lifts the sprite a pixel or two in
     time with the steps so it hops instead of gliding.

Pure logic, no displayio/board imports -- runs under plain desktop Python
(see tests/test_walk.py). Used by critter_demo.py's walk mode now; meant to
be reused when critters really move around rooms. come_in() is a follower
walking in behind you (scene_view, cd-342.50); go_out() is the post-game's
wandering critter leaving again (cd-342.54). Steady is the clock all the
walk-ins run on (cd-342.57). toss() is a thing flying into your hand, bottom
left: a lure you tap, or the batteries off the tower (2026-12-10).
"""
import math

from rooms import DOWN, LEFT, RIGHT, UP

DEFAULT_SPEED = 40.0  # px / second
DEFAULT_PAUSE = 0.6  # seconds standing still at each waypoint
_MAX_DT = 0.25  # clamp a long gap between updates so a hiccup doesn't teleport
STEADY_STEP = 0.1  # s: the most a Steady clock moves on in one frame


class Steady:
    """A clock for a walk-in: it keeps up with `now`, but moves on at most
    STEADY_STEP a frame. Walking into a room is the slowest frame there is
    (the room's art loads, a caption is drawn), and on the board it can take
    most of a second: on the real clock a critter coming in would be across
    the room before it was ever seen (Chris's playtest, 2026-12-02: Chirpy
    coming home showed up bottom left, not in by the right). On this one the
    slow frame only holds the walk back.

    start(now) at the scene change; tick(now) -> seconds since, every frame."""

    def __init__(self):
        self.t = 0.0
        self._last = 0.0

    def start(self, now):
        self.t = 0.0
        self._last = now

    def tick(self, now):
        step = now - self._last
        if step > 0:
            self.t += step if step < STEADY_STEP else STEADY_STEP
        self._last = now
        return self.t


class Patrol:
    """Loops through `waypoints` ((x, y) top-left positions) forever.

    .update(now) -> (x, y, moving, facing_right); x, y are ints. The first
    call places the walker on waypoint 0 and starts toward waypoint 1.
    """

    def __init__(self, waypoints, speed=DEFAULT_SPEED, pause=DEFAULT_PAUSE):
        if len(waypoints) < 2:
            raise ValueError("a patrol needs at least 2 waypoints")
        self._wps = [(float(x), float(y)) for x, y in waypoints]
        self._speed = speed
        self._pause = pause
        self._x, self._y = self._wps[0]
        self._target = 1
        self._last = None
        self._pause_until = 0.0
        self.facing_right = False  # sprites are drawn facing left

    def update(self, now):
        if self._last is None:
            self._last = now
            return int(self._x), int(self._y), False, self.facing_right
        dt = min(now - self._last, _MAX_DT)
        self._last = now

        moving = False
        if now >= self._pause_until:
            tx, ty = self._wps[self._target]
            dx, dy = tx - self._x, ty - self._y
            dist = math.sqrt(dx * dx + dy * dy)
            step = self._speed * dt
            if dx > 0:
                self.facing_right = True
            elif dx < 0:
                self.facing_right = False
            if dist <= step:
                self._x, self._y = tx, ty
                self._target = (self._target + 1) % len(self._wps)
                self._pause_until = now + self._pause
            else:
                self._x += dx / dist * step
                self._y += dy / dist * step
                moving = True
        return int(round(self._x)), int(round(self._y)), moving, self.facing_right


def come_in(edge, home, t, seconds, size=64, width=240, back=None):
    """Where a critter coming in by `edge` (rooms.LEFT, ...) is, `t` s after
    the room appeared, on its way to `home` (its top-left): from just off the
    panel at that edge, slowing as it arrives, there at `seconds`. `back`, if
    given, is the top y to come in from by UP instead -- the back of the room,
    where the floor meets the wall, so it walks forward rather than dropping
    in from the sky (cd-342.51). Returns (x, y, moving)."""
    hx, hy = home
    sx, sy = hx, hy  # no allocation per frame: this runs every tick
    if edge == LEFT:
        sx = -size
    elif edge == RIGHT:
        sx = width
    elif edge == UP:
        sy = -size if back is None else back
    elif edge == DOWN:
        sy = width
    u = min(max(t / seconds, 0.0), 1.0)
    u = 1 - (1 - u) * (1 - u)
    return int(sx + (hx - sx) * u), int(sy + (hy - sy) * u), t < seconds


def go_out(edge, start, t, seconds, size=64, width=240, back=None):
    """come_in() backwards: from `start` (top-left) out by `edge`, speeding up
    as it goes, gone at `seconds`. By UP with `back` given, it walks to the
    back of the room, where the floor meets the wall, and is gone there.
    Returns (x, y, gone)."""
    sx, sy = start
    ex, ey = sx, sy
    if edge == LEFT:
        ex = -size
    elif edge == RIGHT:
        ex = width
    elif edge == UP:
        ey = -size if back is None else back
    elif edge == DOWN:
        ey = width
    u = min(max(t / seconds, 0.0), 1.0)
    u = u * u
    return int(sx + (ex - sx) * u), int(sy + (ey - sy) * u), t >= seconds


TOSS_S, TOSS_ARC_PX = 0.6, 24  # into your hand: how long, how high over a line


def toss(start, end, u, arc=TOSS_ARC_PX):
    """Where a thing thrown from `start` to `end` ((x, y) centres) is, `u`
    (0..1) of the way: easing off and in, up in an arc over the line."""
    u = min(max(u, 0.0), 1.0)
    e = u * u * (3 - 2 * u)
    return (int(start[0] + (end[0] - start[0]) * e),
            int(start[1] + (end[1] - start[1]) * e - arc * math.sin(math.pi * u)))


def bob(now, step_period, px):
    """Pixels to lift a walking sprite: 0..px, one hop per animation step."""
    return int(round(px * abs(math.sin(math.pi * now / step_period))))
