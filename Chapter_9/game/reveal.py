# SPDX-License-Identifier: MIT
"""A hiding critter, and the reveal when you find it -- cd-342.53.

Chris, 2026-11-29: hiding, a critter is small, peeking over its hiding spot;
tap it and it jumps out, shows as its big self, and jumps and dances. So it
hides at 1x (32px) behind its 64px spot, where it reads as hidden, and once
found stands at 2x on the floor BESIDE the spot -- not over it, where the two
ran together into one shape.

The reveal: up out of the spot, small; at the top it pops to 2x, centred where
the small one was, and arcs down beside the spot; there it hops on the spot,
turning each hop, and settles to wait for its lure. storyboard holds the
FOUND! burst back for LEAD_S, till it lands, and puts it up top (FOUND_AT),
so neither the jump nor the dance is under the star.

Pure placement (screen px, top-left), no display -- scene_view.py draws it,
tests/test_reveal.py checks it.
"""
import math

SMALL = 32  # px, a critter at 1x (critter_candidates.TILE)
BIG = 2 * SMALL

# Hiding, at 1x: centred over the spot, peeking PEEK_PX over its top at the
# top of each bob.
HIDE_X = 120 - SMALL // 2
PEEK_PX = 22
PEEK_BOB_PX = 6
PEEK_PERIOD = 2.4  # s for one peek up and back down

# Found, at 2x: right of the spot (scene_view's, x 88-152), its feet (art row
# 31, so 62-63 at 2x) on the floor level with the spot's foot (y 176). Clear
# of the held item (bottom left) and, even dancing, of the right edge marker
# (nav_view's, x 209-231).
WAIT = (136, 176 - 63)
# The FOUND! star's middle: up top, over the room name, clear of the jump.
FOUND_AT = (120, 66)

_UP_S = 0.35  # small, up and out of the spot
_APEX_CLEAR = 10  # px its feet clear the spot's top by, at the top
_ARC_S = 0.45  # big, arcing down to WAIT
_ARC_PX = 18
_DANCE_S = 1.5  # hops on the spot, turning each time
_HOPS = 3
_HOP_PX = 16
_SWAY_PX = 6
LEAD_S = _UP_S + _ARC_S  # the FOUND! burst comes as it lands
REVEAL_S = _UP_S + _ARC_S + _DANCE_S


def peek_y(spot_top, t):
    """Top of a hiding critter `t` s into the scene, over a spot whose art
    starts at `spot_top`."""
    rise = 0.5 - 0.5 * math.cos(2 * math.pi * t / PEEK_PERIOD)
    return spot_top - PEEK_PX + int(PEEK_BOB_PX * (1 - rise))


def reveal_at(spot_top, t):
    """Where the found critter is `t` s into its reveal: (x, y, small, facing
    right). `small`: still 1x, and behind the spot; else 2x, in front. The
    sprites face left, so facing right is a flip."""
    if t >= REVEAL_S:
        return WAIT[0], WAIT[1], False, False
    if t < _UP_S:
        u = t / _UP_S
        u = 1 - (1 - u) * (1 - u)  # slowing to the top
        y0 = peek_y(spot_top, 0)
        y1 = spot_top - _APEX_CLEAR - SMALL
        return HIDE_X, int(y0 + (y1 - y0) * u), True, False
    t -= _UP_S
    if t < _ARC_S:
        u = t / _ARC_S
        # Big, centred on where the small one topped out.
        x0 = HIDE_X + SMALL // 2 - BIG // 2
        y0 = spot_top - _APEX_CLEAR - SMALL // 2 - BIG // 2
        x1, y1 = WAIT
        x = x0 + (x1 - x0) * u
        y = y0 + (y1 - y0) * u * u - _ARC_PX * 4 * u * (1 - u)  # up a little, then down
        return int(x), int(y), False, x1 > x0
    t -= _ARC_S
    if t < _DANCE_S:
        u = _HOPS * t / _DANCE_S  # hops done so far
        x = WAIT[0] + _SWAY_PX * math.sin(math.pi * u)
        y = WAIT[1] - _HOP_PX * abs(math.sin(math.pi * u))
        return int(x), int(y), False, int(u) % 2 == 0
    return WAIT[0], WAIT[1], False, False  # (rounding: REVEAL_S itself)
