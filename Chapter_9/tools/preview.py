#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Render game screens to PNG on the desktop, for art review -- cd-342.25.

    /usr/bin/python3 Chapter_9/tools/preview.py [OUT_DIR] [--only NAME]

Builds the game's real NavView (fake_display.py stands in for displayio and
draws for real), walks it through a list of moments, and writes each as a PNG
at 2x, plus contact.png with them all side by side. The default OUT_DIR is
Chapter_9/preview/ (gitignored). Needs Pillow.

Scenes are set up through the same calls app.py makes, so what you see is what
the game would draw -- give or take a pixel on label placement.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_display  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.normpath(os.path.join(HERE, "..", "preview"))
ZOOM = 2


ORDER = ["cat", "dog", "robot", "squirrel", "reindeer"]


_FRAME_S = 0.05  # preview's frame step (the board's ticks are about this)


def _game(first):
    """A fresh world, roster and hunt, the way app.run() builds them."""
    import critters
    import hunt as hunt_mod
    import rooms

    world = rooms.make_world()
    roster = critters.make_roster(choice=lambda options: options[0])
    order = [first] + [species for species in ORDER if species != first]
    hunt = hunt_mod.Hunt(world, roster, order=order)
    return world, hunt


_ART_ROOTS = {}


def _art_root(name):
    """A room-art set composed into a temp folder, as deploy.sh would put it on a board."""
    if name not in _ART_ROOTS:
        import tempfile

        import art_set

        root = os.path.join(tempfile.mkdtemp(prefix="ch9-art-"), "rooms")
        art_set.compose(name, root)
        _ART_ROOTS[name] = root
    return _ART_ROOTS[name]


class Session:
    """Drives a NavView like app.py does, without touch or timing."""

    def __init__(self, first="cat", art="drawn"):
        import nav_view

        self.world, self.hunt = _game(first)
        self.nav = nav_view.NavView(240, 240, _art_root(art))
        self.now = 0.0
        self._refresh(self.hunt.start(), self.hunt.event)

    def _refresh(self, messages=(), event=None):
        self.nav.show_room(self.world.room.name, self.world.live_exits())
        self.nav.show_scene(self.hunt.scene(), self.now)
        news = self.hunt.news(list(messages))
        news.event = event  # what this moment shows, which may not be the hunt's last
        self.nav.tell(news, self.now)
        self.nav.update(self.now, None)  # the game's tick draws it straight away

    def arrive(self, room):
        """Teleport, playing whatever arriving there sets off (a finale cutscene)."""
        self.world.current = room
        messages = self.hunt.entered()
        self._refresh(messages, self.hunt.event)
        return self

    def skip(self):
        """Tap through every caption and cutscene beat that's up."""
        for _ in range(40):
            if not self.nav.overlay_up:
                break
            self.next_beat()
        return self

    def jump(self, room):
        """Teleport, for a quick look at a room (the gate still applies to moves)."""
        self.world.current = room
        self.hunt.entered()
        self._refresh()
        return self

    def go(self, *directions):
        for direction in directions:
            if not self.world.move(direction):
                raise ValueError("can't go {} from {}".format(direction, self.world.current))
            messages = self.hunt.entered()
        self._refresh(messages if self.hunt.event else (), self.hunt.event)
        return self

    def tap(self, show_messages=False):
        messages = self.hunt.tapped()
        if show_messages:
            self._refresh(messages, self.hunt.event)
        else:
            self._refresh()
        return messages

    def next_beat(self):
        """A tap while a caption or cutscene beat is up: on to the next (drawn,
        like in the game, by the update that follows)."""
        self.nav.tap_overlay(self.now)
        self.nav.update(self.now, None)
        return self

    def at(self, seconds, zone=None):
        """Let time pass (animations), a frame at a time as on the board -- the
        walk-ins' clock (walk.Steady) only moves a frame's worth per update --
        then render."""
        end = self.now + seconds
        while self.now < end:
            self.now = min(self.now + _FRAME_S, end)
            self.nav.update(self.now, zone)
        if not seconds:
            self.nav.update(self.now, zone)
        return fake_display.render(self.nav.group)


def scenes():
    """(name, image) for every moment worth looking at."""
    from rooms import DOWN, LEFT, RIGHT, UP

    # The gift tag before the title (cd-342.44), in two of its looks.
    import gift_tag

    for name in ("Test1", "Mary-Kate O'Neil"):
        yield "t0_tag_" + gift_tag.clean_name(name).split()[0].lower(), fake_display.render(
            gift_tag.GiftTag(name).group)

    # v1.1's colour show: bar 1 red over green, bar 2's first beat green over
    # red, then the alternating letters on and off the beat
    import title_view

    yield "t1_title", title_scene()
    yield "t2_title_swapped", title_scene(beat=title_view.MEASURE)
    yield "t3_title_letters", title_scene(beat=2 * title_view.MEASURE)
    yield "t4_title_letters_beat", title_scene(beat=2 * title_view.MEASURE, off_beat=True)

    # The opening escape, a beat at a time.
    s = Session()
    yield "e1_9pm", s.at(0.5)
    yield "e2_rattle", s.next_beat().at(0.25)
    yield "e3_closeup", s.next_beat().at(0.25)
    yield "e4_pop", s.next_beat().at(0.3)
    yield "e5_peek", s.next_beat().at(0.3)  # small, coming up inside the box
    yield "e5b_peek_out", s.at(0.15)  # ...its feet clear of the rim
    yield "e5c_peek_big", s.at(0.15)  # big, in front, hopping onto the box
    yield "e5d_peek_on_box", s.at(0.4)
    yield "e6_name", s.next_beat().at(0.4)
    s.next_beat()
    for i, t in enumerate((0.3, 0.6, 0.6, 0.4, 0.4, 0.35, 0.4, 0.3, 0.2)):  # cd-342.49's Z
        yield "e7_bolt_{}".format(i), s.at(t)
    yield "e8_escaped", s.next_beat().at(0.3)

    s = Session()
    s.next_beat()
    for _ in range(8):
        s.next_beat()
    yield "01_home_start", s.at(0.1)
    s.go(RIGHT, RIGHT, RIGHT)
    yield "02_cat_hiding", s.at(0.1)
    yield "03_cat_hiding_peek", s.at(0.45)
    s.tap()
    yield "04_cat_found", s.at(0.1)
    s.go(LEFT, LEFT, UP)
    yield "05_yarn", s.at(0.1)
    s.tap()
    yield "05a_yarn_flying", s.at(0.15)  # into your hand, in an arc (walk.toss)
    yield "05b_yarn_flying_more", s.at(0.25)
    yield "06_holding_yarn", s.at(0.4)
    s.go(DOWN, RIGHT, RIGHT)
    s.tap()
    yield "07_cat_follows", s.at(0.1)
    s.go(LEFT)
    yield "08_following_in_kitchen", s.at(0.3)
    for i, t in enumerate((0.3, 0.4, 0.5, 0.6, 0.6)):  # cd-342.50: in to the middle, then bouncing
        yield "08_follow_{}".format(i), s.at(t)
    s.tap(show_messages=True)  # "Chirpy is with you. Go home!": she dances clear of it
    yield "08a_follow_reminder", s.at(0.3)
    s.skip()
    s.go(LEFT, LEFT)
    for i, t in enumerate((0.3, 0.6, 0.6, 0.6, 0.6, 0.7)):  # cd-342.52: in, about, onto her box
        yield "08b_home_{}".format(i), s.at(t)
    for _ in range(3):
        s.next_beat()
    yield "08c_next_rattle", s.at(0.3)
    for _ in range(7):
        s.next_beat()
    yield "08d_dog_out", s.at(0.3)

    # MEDIUM (cd-342.48): each critter heard from the room next to its own.
    import episodes
    for species in ORDER:
        s = Session(species).skip()
        path = episodes.spine(s.world, s.hunt.episode)
        s.world.current = path[-2]
        s._refresh(s.hunt.entered())
        yield "08e_medium_{}".format(species), s.at(0.3)

    s = Session()
    s.go(RIGHT, RIGHT, RIGHT)
    s.tap(show_messages=True)
    s.at(0.1)  # the FOUND! burst
    yield "09_found_burst", s.at(0.1)
    yield "10_found_thought", s.at(1.0)

    # Every episode's critter hiding (small, at the top of a peek), and the
    # reveal when it's found (cd-342.53): out small, big beside its spot, its
    # dance -- under the beats the game plays (FOUND!, then its thought) -- and
    # waiting. Then every other episode's lure.
    for species in ORDER:
        s = Session(species).skip()
        episode = s.hunt.episode
        s.jump(episode.hide_room)
        yield "{}_hiding".format(species), s.at(1.2)
        s.tap(show_messages=True)
        for i, t in enumerate((0.15, 0.25, 0.2, 0.25, 0.3, 0.4, 0.5)):
            yield "{}_reveal_{}".format(species, i), s.at(t)
        yield "{}_found".format(species), s.at(1.5)
        if species == ORDER[0]:
            continue
        s.hunt._found = False  # back to "not found yet", to see the locked lure
        s.hunt._locked = episode.unlock is not None
        if not (episode.unlock and episode.unlock.blocked_exit):
            s.jump(episode.lure_room)
            yield "{}_lure_locked".format(species), s.at(0.1)
        s.hunt._locked = False
        s.jump(episode.lure_room)
        yield "{}_lure".format(species), s.at(0.1)
    s.jump("Odd Corner")
    yield "odd_corner", s.at(0.1)

    yield from finale_scenes()
    yield from postgame_scenes()


def title_scene(art="drawn", beat=0, off_beat=False):
    """CHRISTMAS CRITTERS, with the version under the presents as a cp10 board shows it
    (cd-342.55); the sign `beat` blinks after the title came up (from 0), on or
    off the beat (v1.1's colour show)."""
    import types

    import nav_view
    import title_view
    import version

    board = types.SimpleNamespace(name="circuitpython", version=(10, 3, 1))
    firmware, label = version.firmware, version.label
    version.firmware = lambda impl=board: firmware(impl)
    version.label = lambda impl=board: label(impl)
    try:
        world, hunt = _game("cat")
        nav = nav_view.NavView(240, 240, _art_root(art))
        cast = [(c.species, c.sprite) for c in hunt._critters.values()]
        view = title_view.TitleView(nav.backdrop, nav.sprite_sheets(), cast, 240, 240,
                                    device_id="ws-01")
    finally:
        version.firmware, version.label = firmware, label
    view.show()
    view.update(0.0)  # the title comes up
    view.update((2 * beat + off_beat) * title_view._BLINK_S + 0.2)
    return fake_display.render(view.group)


def postgame_scenes(art="drawn", prefix="p"):
    """After the ending (cd-342.54): presents to find, critters wandering through."""
    import random

    import critters
    import postgame
    from rooms import LEFT, RIGHT, UP

    s = Session(art=art)
    s.hunt._rng = random.Random(7)
    for critter in s.hunt._critters.values():
        critter.state, critter.location = critters.RETURNED, critters.HOME
    s.world.current = "Living Room"
    s.hunt._quiet()
    s._refresh(s.hunt._begin_postgame(), None)
    yield prefix + "01_keep_exploring", s.at(0.3)
    room = sorted(s.hunt.presents.hidden)[0]
    yield prefix + "02_present_" + room.replace(" ", "_").lower(), s.skip().jump(room).at(0.3)
    s.tap(show_messages=True)
    yield prefix + "03_opening", s.at(0.15)
    yield prefix + "04_yum", s.at(0.6)
    yield prefix + "05_scoreboard", s.next_beat().at(0.3)  # cd-342.59: the treat's on it now
    yield prefix + "05b_opened", s.skip().at(0.3)
    s.jump("Living Room")
    s.tap(show_messages=True)
    yield prefix + "06_scoreboard_at_tree", s.at(0.3)
    # Back at the tree after wandering (cd-342.74): one or two out, the rest
    # hopping box to box.
    s.skip()
    s.go(RIGHT, LEFT)
    for name, t in (("in", 0.3), ("hop", 0.8), ("later", 2.6), ("more", 3.0)):
        yield "{}07_home_life_{}".format(prefix, name), s.at(t)
    # A critter wandering through, forced (it's a 1 in 6 roll).
    s.skip()
    room = next(r for r in ("Kitchen", "Hallway", "Basement")
                if r not in s.hunt.presents.hidden)
    s.world.current = room
    s.hunt.entered()
    squirrel = s.hunt._critters["squirrel"]
    s.hunt._cameo = (squirrel.sprite, LEFT, UP if room == "Kitchen" else RIGHT)
    s._refresh([postgame.looking_for("squirrel", squirrel.name, s.hunt._rng)], None)
    for name, t in (("in", 0.5), ("about", 1.5), ("leaving", 3.3), ("gone", 2.0)):
        yield "{}08_cameo_{}".format(prefix, name), s.at(t)


def finale_scenes():
    """The finale (cd-342.6): every critter home, then the burst."""
    from rooms import LEFT
    s = Session()
    for critter in s.hunt._critters.values():
        critter.escape("Yard")
        critter.try_retrieve("Yard", (critter.preferred_item,))
    s.hunt._next = len(s.hunt._order)
    s.world.current = "Living Room"
    s.hunt._quiet()
    s._refresh(s.hunt._start_next_episode(lead=0), s.hunt.event)
    yield "f01_all_home", s.at(0.5)
    yield "f02_burst", s.next_beat().at(0.45)
    yield "f03_chaos", s.next_beat().at(0.6)
    yield "f04_chaos_glitch", s.next_beat().at(0.9)
    yield "f05_running_flat", s.next_beat().at(0.3)
    yield "f06_parade_home", s.skip().at(0.3)
    yield "f07_parade_kitchen", s.jump("Kitchen").at(0.3)
    s.go(LEFT)  # Dining Room: they come in behind you, by its right edge (cd-342.52)
    for i, t in enumerate((0.3, 0.4, 0.5, 0.8)):
        yield "f07_parade_in_{}".format(i), s.at(t)
    s.arrive("Odd Corner")
    yield "f08_odd_corner", s.at(0.3)
    yield "f09_tower1", s.next_beat().at(0.1)
    for n in range(2, 6):
        s.next_beat()
    yield "f10_tower5", s.at(0.5)
    yield "f11_grab", s.next_beat().at(0.8)
    yield "f12_got_them", s.next_beat().at(0.3)
    yield "f12a_stow", s.next_beat().at(0.25)  # the batteries on their way to your hand
    yield "f12b_unstack", s.next_beat().at(0.9)  # the tower coming down, top first
    yield "f12c_unstack_more", s.at(0.6)
    yield "f12d_everyone_home", s.at(1.5)
    yield "f13_carrying", s.skip().at(0.3)
    s.arrive("Living Room")
    yield "f14_hop", s.at(1.3)
    yield "f15_hop_done", s.at(1.9)
    yield "f16_charged", s.next_beat().at(0.3)
    s.next_beat()
    yield "f17_liftoff", s.next_beat().at(1.0)
    yield "f18_liftoff_lap", s.at(0.9)
    yield "f19_cookies", s.next_beat().next_beat().at(0.3)
    yield "f20_end", s.skip().at(0.3)


def main(argv):
    out = DEFAULT_OUT
    only = None
    args = list(argv)
    if "--only" in args:
        i = args.index("--only")
        only = args[i + 1]
        del args[i:i + 2]
    if args:
        out = os.path.abspath(args[0])
    fake_display.install()
    os.makedirs(out, exist_ok=True)
    from PIL import Image, ImageDraw

    shots = [(name, image) for name, image in scenes() if only is None or only in name]
    for name, image in shots:
        image.resize((240 * ZOOM, 240 * ZOOM), Image.NEAREST).save(os.path.join(out, name + ".png"))
    columns = 4
    rows = (len(shots) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * 250, rows * 266), (24, 24, 28))
    draw = ImageDraw.Draw(sheet)
    for i, (name, image) in enumerate(shots):
        x, y = (i % columns) * 250 + 5, (i // columns) * 266 + 5
        sheet.paste(image, (x, y))
        draw.text((x, y + 243), name, fill=(200, 200, 200))
    sheet.save(os.path.join(out, "contact.png"))
    print("wrote {} screens to {}".format(len(shots), out))


if __name__ == "__main__":
    main(sys.argv[1:])
