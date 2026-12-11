# SPDX-License-Identifier: MIT
"""The Living Room after the ending: the critters at home -- cd-342.74.

Chris's playtest 2026-12-10: coming back to the tree in the post-game, the
critters only bounced on their boxes. Now one or two are out looking for
treats (their boxes stand empty), and the rest hop from box to box; wait long
enough and one hops out by a side door, or one comes back in.

Nobody bumps into anybody:

- one move at a time: a hop starts only once the last one has landed, so
  there's never more than one critter in the air;
- a hop lands only on a free box, and goes high enough to clear the heads of
  any critters sitting on the boxes it passes over (tests check);
- leaving, it's the critter nearest that door, so nobody's in its way out;
  coming in, it lands on a free box with nobody between it and the door.

Life(...).at(t) says where everyone is, `t` s after you walked in; t only
goes forward. Its picks come from its own little generator, seeded by the
hunt (Hunt picks the seed and who's out with the game's rng), so the view
needs no random module. Positions are the critter sprite's top-left (32px,
1x), as home_view draws its sitters.

Pure logic, so it runs under desktop Python (tests/test_home_life.py). Only
the post-game imports it (finale_view, when the Living Room is shown).
"""
import math

from rooms import LEFT, RIGHT

HOP_S = 0.55  # one hop, box to box
HOP_EVERY = 1.1  # ...and the next one starts this long after the last began
DOOR_S = 0.9  # a hop out of the room, or in
DOOR_GAP_S = 0.8  # still a moment after someone leaves or comes in
DOORS_EVERY = 12  # every this many moves, one leaves or one comes back (~14 s)
FIRST_S = 0.8  # the first hop, after you walk in
_ARC_PX = 32  # a hop's height over its line, and more for every box it passes
_ARC_PER_BOX_PX = 18  # (just clearing the heads there: tests check)
_REACH = 2  # a hop goes at most this many boxes along: higher ones near the room name
_DOOR_ARC_PX = 26
_DOOR_Y = 150  # a hop in or out is off the panel's edge at this height
_SIZE = 32
_WIDTH = 240
_BOB_PX = 3  # sitting on a box, bouncing
_BOB_S = 0.5

HOP = "hop"
OUT = "out"
IN = "in"


def hop_at(start, end, u, arc):
    """(x, y) of a hop from `start` to `end`, `u` (0..1) of the way: up in an
    arc, and across slow at first and last, so it's up off its box before it
    moves over the next one (the boxes are only a critter apart)."""
    u = min(max(u, 0.0), 1.0)
    across = u * u * (3 - 2 * u)
    return (int(start[0] + (end[0] - start[0]) * across),
            int(start[1] + (end[1] - start[1]) * u - arc * math.sin(math.pi * u)))


def arc_for(a, b):
    """How high a hop from box a to box b goes: over nobody to the next box,
    higher the more boxes it passes."""
    return _ARC_PX + _ARC_PER_BOX_PX * (abs(a - b) - 1)


class Life:
    def __init__(self, perches, homes, away, doors, seed):
        """`perches`: each box's sitting spot (top-left), in slot order.
        `homes`: each critter's own box (slot index). `away`: the critters
        (indices into homes) out looking for treats. `doors`: the room's exits
        to come and go by (rooms.LEFT / RIGHT; others are ignored). `seed`:
        an int, for the picks."""
        self._perches = tuple(perches)
        self._doors = tuple(d for d in doors if d in (LEFT, RIGHT))
        self._seed = (seed & 0x7FFFFFFF) or 1
        n = len(homes)
        self.on = [None if i in away else homes[i] for i in range(n)]  # box, None = out
        self.right = [False] * n  # facing (the sprites face left)
        self.move = None  # (kind, who, from, to, start, seconds, arc)
        self.move_to = None  # ...the box it lands on (None: out of the room)
        self._next = FIRST_S
        self._count = 0
        self._last = None  # who hopped last: someone else next, if there's anyone

    def _pick(self, k):
        self._seed = (self._seed * 1103515245 + 12345) & 0x7FFFFFFF
        return (self._seed >> 8) % k

    def _free(self):
        taken = set(box for box in self.on if box is not None)
        return [box for box in range(len(self._perches)) if box not in taken]

    def at(self, t):
        """((x, y, heading right, in the air) or None if out, ...) at `t`."""
        move = self.move
        if move is not None and t >= move[4] + move[5]:
            self._land()
        while self.move is None and t >= self._next:
            self._plan(self._next)
            if self.move is not None and t >= self.move[4] + self.move[5]:
                self._land()
        return tuple(self._where(i, t) for i in range(len(self.on)))

    def _where(self, i, t):
        move = self.move
        if move is not None and move[1] == i:
            kind, _who, a, b, start, seconds, arc = move
            x, y = hop_at(a, b, (t - start) / seconds, arc)
            return x, y, self.right[i], True
        box = self.on[i]
        if box is None:
            return None
        x, y = self._perches[box]
        lift = int(_BOB_PX * abs(math.sin(math.pi * (t + 0.37 * i) / _BOB_S)))
        return x, y - lift, self.right[i], False

    def _land(self):
        kind, who, _a, _b, _start, _seconds, _arc = self.move
        self.on[who] = self.move_to if kind != OUT else None
        self.move = None

    def _plan(self, now):
        """The next move, starting `now` (or nothing, and try again later)."""
        self._count += 1
        if self._doors and self._count % DOORS_EVERY == 0 and self._door(now):
            return
        home = [i for i, box in enumerate(self.on) if box is not None]
        free = self._free()
        if not home or not free:
            self._next = now + HOP_EVERY
            return
        who = [i for i in home if i != self._last] or home
        i = who[self._pick(len(who))]
        near = [b for b in free if abs(b - self.on[i]) <= _REACH]
        if not near:  # nowhere it can reach: someone else's go
            self._next = now + HOP_EVERY
            return
        to = near[self._pick(len(near))]
        start, end = self._perches[self.on[i]], self._perches[to]
        self.right[i] = end[0] > start[0]
        self._go(HOP, i, start, end, to, now, HOP_S, arc_for(self.on[i], to))
        self._next = now + HOP_EVERY

    def _go(self, kind, who, start, end, to, now, seconds, arc):
        self.move = (kind, who, start, end, now, seconds, arc)
        self.move_to = to
        self._last = who
        self.on[who] = None  # in the air: its box (if any) is free while it's up

    def _door(self, now):
        """One out, or one back in: keeps one or two out. False if nobody can."""
        out = [i for i, box in enumerate(self.on) if box is None]
        home = [i for i, box in enumerate(self.on) if box is not None]
        door = self._doors[self._pick(len(self._doors))]
        leaving = len(out) < 2 and len(home) > 1  # one out: another goes; two: one's back
        if leaving:
            # The one nearest the door, so nobody's in its way.
            i = min(home, key=lambda j: self.on[j] if door == LEFT else -self.on[j])
            start = self._perches[self.on[i]]
            self.right[i] = door == RIGHT
            self._go(OUT, i, start, self._outside(door), None, now, DOOR_S, _DOOR_ARC_PX)
        elif out:
            # Onto a free box with nobody between it and the door.
            taken = [box for box in self.on if box is not None]
            free = [b for b in self._free()
                    if (door == LEFT and all(b < o for o in taken))
                    or (door == RIGHT and all(b > o for o in taken))]
            if not free:
                return False
            back = [j for j in out if j != self._last] or out  # not the one who just left
            i = back[self._pick(len(back))]
            to = free[self._pick(len(free))]
            self.right[i] = door == LEFT
            self._go(IN, i, self._outside(door), self._perches[to], to, now, DOOR_S,
                     _DOOR_ARC_PX)
        else:
            return False
        self._next = now + DOOR_S + DOOR_GAP_S
        return True

    def _outside(self, door):
        return (-_SIZE if door == LEFT else _WIDTH), _DOOR_Y
