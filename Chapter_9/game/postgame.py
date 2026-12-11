# SPDX-License-Identifier: MIT
"""After the finale: presents hidden round the house, and critters about -- cd-342.54.

Chris's playtest (2026-12-01): once everyone's home, the game keeps going until
reset. The whole house is open, and a few presents (PRESENTS at once) wait in
rooms well away from the tree (FAR moves or more from it; never in the Living
Room or the rooms next to it). Tap one and it opens: a treat (TREATS), counted.
Opening one hides another somewhere else. Presents make no sound: you find them
by walking. The count is a scoreboard (score(), score_view.py, cd-342.59): up
after each present, and when you tap the tree.

Now and then (CAMEO_CHANCE) walking into a room with no present in it, one of
the critters comes in by one exit, hops about, and leaves by another, looking
for something it would want (LOOKING_FOR). Not at the tree, where they're all
sitting on their boxes, and not in a dead end, which has no other way out.

Plain data and picks, no displayio: hunt.Hunt runs it, tests/test_postgame.py
checks it. `rng` is anything with random() and choice() (the random module).
"""

PRESENTS = 3  # hidden at once
FAR = 3  # moves from the tree, at least
CAMEO_CHANCE = 1 / 6
PRESENTS_TOO = 1 / 6  # of cameos: looking for presents, like you

# (scene_art name, weight): what's in a present, in scoreboard order.
TREATS = (
    ("candy cane", 6),
    ("snowman cookie", 3),
    ("gingerbread man", 2),
    ("peppermint", 4),  # v1.2: three more, a second scoreboard column
    ("mug of cocoa", 2),
    ("jingle bell", 1),  # the rare one
)

# What each critter looks for, as "<name> looks for <thing>!" -- one caption,
# so "for <thing>!" fits a line (tests check). A thing with the critter's own
# name in it (Acorn and acorns) is skipped for that critter.
LOOKING_FOR = {
    "dog": ("a ball", "a stick", "fresh snow", "crumbs", "a sock"),
    "cat": ("yarn", "a cozy box", "a warm lap", "a sunbeam", "tinsel"),
    "squirrel": ("acorns", "walnuts", "pine cones", "seeds"),
    "reindeer": ("carrots", "the sleigh", "the roof", "a runway", "moss"),
    "robot": ("an oil can", "batteries", "an outlet", "bolts", "a magnet"),
}
PRESENTS_THING = "presents"

KEEP_EXPLORING = "Keep exploring! Find presents!"


def far_rooms(world, home, far=FAR):
    """Rooms at least `far` moves from `home`, in a fixed order."""
    dist = {home: 0}
    frontier = [home]
    while frontier:
        room = frontier.pop(0)
        for dest in world.get(room).exits.values():
            if dest not in dist:
                dist[dest] = dist[room] + 1
                frontier.append(dest)
    return sorted(name for name, d in dist.items() if d >= far)


def pick_treat(rng):
    roll = rng.random() * sum(weight for _name, weight in TREATS)
    for name, weight in TREATS:
        roll -= weight
        if roll < 0:
            return name
    return TREATS[0][0]


def treat_text(name):
    """What was in the present: 'A candy cane!' -- the one, not the total
    (Chris's playtest 2026-12-02: "3 candy canes!" read as finding three)."""
    return "A {}!".format(name)


def score(counts, new=""):
    """The scoreboard: ((treat, how many, just got one), ...) in TREATS order,
    every treat, none yet or not. `new` is the treat just got, "" for none."""
    return tuple((name, counts.get(name, 0), name == new) for name, _weight in TREATS)


def looking_for(species, name, rng):
    """'Nutmeg looks for acorns!'"""
    if rng.random() < PRESENTS_TOO:
        thing = PRESENTS_THING
    else:
        things = [t for t in LOOKING_FOR.get(species, ()) if name.lower() not in t]
        thing = rng.choice(things) if things else PRESENTS_THING
    return "{} looks for {}!".format(name, thing)


class Presents:
    """Where the presents are, and what's been opened."""

    def __init__(self, rooms, rng, colours):
        """`rooms`: where a present may go; `colours`: the wrappings (a
        scene_art.BOX_COLORS key each)."""
        self._rooms = list(rooms)
        self._rng = rng
        self._colours = tuple(colours)
        self.hidden = {}  # room -> its wrapping
        self.counts = {}  # treat -> how many
        self.total = 0

    def fill(self, avoid=None):
        """Hide presents until there are PRESENTS, never in `avoid` (a room name)."""
        while len(self.hidden) < PRESENTS:
            free = [r for r in self._rooms if r not in self.hidden and r != avoid]
            if not free:
                return
            self.hidden[self._rng.choice(free)] = self._rng.choice(self._colours)

    def open(self, room):
        """Open the present in `room`: (wrapping, treat), and hide another
        elsewhere. None if there's no present here."""
        wrapping = self.hidden.pop(room, None)
        if wrapping is None:
            return None
        treat = pick_treat(self._rng)
        self.counts[treat] = self.counts.get(treat, 0) + 1
        self.total += 1
        self.fill(avoid=room)
        return wrapping, treat


def pick_cameo(world, room, came_by, critters, last, rng, home):
    """A critter wandering through `room`, or None: (critter, in edge, out edge).
    `came_by` is the edge the player came in by: the critter comes in by
    another, if there is one. `last` is the last one seen, not picked again."""
    if room == home or rng.random() >= CAMEO_CHANCE:
        return None
    exits = list(world.get(room).exits)
    if len(exits) < 2:
        return None
    ins = [d for d in exits if d != came_by] or exits
    way_in = rng.choice(ins)
    way_out = rng.choice([d for d in exits if d != way_in])
    who = [c for c in critters if c is not last] or list(critters)
    return rng.choice(who), way_in, way_out
