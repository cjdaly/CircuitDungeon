# SPDX-License-Identifier: MIT
# Off-device tests for the post-game (cd-342.54): game/postgame.py and how
# game/hunt.py runs it.
#
#   python3 Chapter_9/tests/test_postgame.py

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "game"))

import critters  # noqa: E402
import hunt  # noqa: E402
import postgame  # noqa: E402
import rooms  # noqa: E402
import scene_art  # noqa: E402
import storyboard  # noqa: E402
from critters import HOME  # noqa: E402
from story import OPENED  # noqa: E402

NEAR = {"Living Room", "Dining Room", "Entryway", "Hallway",
        "Sewing Nook", "Kitchen", "Bedroom", "Front Porch", "Back Door"}


def first_choice(options):
    return options[0]


class Rolls:
    """A stand-in rng: random() gives `rolls` in turn, choice() the first."""

    def __init__(self, *rolls):
        self.rolls = list(rolls)

    def random(self):
        return self.rolls.pop(0) if self.rolls else 0.0

    def choice(self, options):
        return options[0]


def fits_one_caption(case, text):
    lines = storyboard.wrap(text)
    case.assertLessEqual(len(lines), 2, lines)
    for line in lines:
        case.assertLessEqual(len(line), 15, line)
        case.assertLessEqual(storyboard.text_px(line), storyboard.CAPTION_PX, line)
    for ch in text.upper():
        case.assertIn(ch, storyboard._CAPTION_GLYPHS, text)


class TestRooms(unittest.TestCase):
    def test_presents_stay_away_from_the_tree(self):
        far = postgame.far_rooms(rooms.make_world(), HOME)
        self.assertEqual(len(far), 15)
        self.assertFalse(NEAR & set(far))

    def test_the_rooms_no_episode_opens_are_in(self):
        far = postgame.far_rooms(rooms.make_world(), HOME)
        for room in ("Laundry Room", "Pond", "Cave"):
            self.assertIn(room, far)


class TestPresents(unittest.TestCase):
    def setUp(self):
        self.far = postgame.far_rooms(rooms.make_world(), HOME)
        self.presents = postgame.Presents(self.far, random.Random(1), scene_art.BOX_COLORS)

    def test_three_in_three_rooms(self):
        self.presents.fill()
        self.assertEqual(len(self.presents.hidden), postgame.PRESENTS)
        for room, wrapping in self.presents.hidden.items():
            self.assertIn(room, self.far)
            self.assertIn(wrapping, scene_art.BOX_COLORS)

    def test_opening_one_hides_another_somewhere_else(self):
        for _ in range(200):
            self.presents.fill()
            room = sorted(self.presents.hidden)[0]
            wrapping, treat = self.presents.open(room)
            self.assertIn(treat, scene_art.NAMES)
            self.assertNotIn(room, self.presents.hidden)
            self.assertEqual(len(self.presents.hidden), postgame.PRESENTS)
        self.assertEqual(self.presents.total, 200)
        self.assertEqual(sum(self.presents.counts.values()), 200)
        # Every treat turns up, candy canes most.
        counts = self.presents.counts
        self.assertEqual(set(counts), {name for name, _w in postgame.TREATS})
        self.assertEqual(max(counts, key=counts.get), "candy cane")

    def test_nothing_to_open_in_an_empty_room(self):
        self.presents.fill()
        empty = next(r for r in self.far if r not in self.presents.hidden)
        self.assertIsNone(self.presents.open(empty))
        self.assertEqual(self.presents.total, 0)


class TestWords(unittest.TestCase):
    def test_a_present_says_what_was_in_it_not_the_total(self):
        # cd-342.59: "3 candy canes!" read as finding three; the count's the scoreboard's.
        self.assertEqual(postgame.treat_text("candy cane"), "A candy cane!")
        self.assertEqual(postgame.treat_text("gingerbread man"), "A gingerbread man!")

    def test_the_scoreboard_has_every_treat(self):
        self.assertEqual(postgame.score({"snowman cookie": 1, "candy cane": 3}, "candy cane"),
                         (("candy cane", 3, True), ("snowman cookie", 1, False),
                          ("gingerbread man", 0, False), ("peppermint", 0, False),
                          ("mug of cocoa", 0, False), ("jingle bell", 0, False)))

    def test_every_treat_has_a_picture_and_fits_the_scoreboard(self):
        # v1.2: six treats, two columns of score_view.ROWS.
        for name, weight in postgame.TREATS:
            self.assertIn(name, scene_art.NAMES)
            self.assertGreater(weight, 0)
        self.assertLessEqual(len(postgame.TREATS), 6)  # 2 columns x score_view.ROWS (3)
        self.assertFalse(any(new for _n, _c, new in postgame.score({"candy cane": 1})))

    def test_every_line_fits_one_caption(self):
        texts = [postgame.KEEP_EXPLORING, "No treats yet!"]
        for name, _weight in postgame.TREATS:
            texts.append(postgame.treat_text(name))
        for species, _lure, _habit, sprites in critters.CAST:
            for _sprite, name in sprites:
                things = postgame.LOOKING_FOR[species] + (postgame.PRESENTS_THING,)
                for thing in things:
                    texts.append("{} looks for {}!".format(name, thing))
        for text in texts:
            with self.subTest(text=text):
                fits_one_caption(self, text)

    def test_every_critter_looks_for_several_things(self):
        for species, _lure, _habit, _sprites in critters.CAST:
            self.assertGreaterEqual(len(postgame.LOOKING_FOR[species]), 4, species)

    def test_acorn_never_looks_for_acorns(self):
        rng = random.Random(4)
        seen = {postgame.looking_for("squirrel", "Acorn", rng) for _ in range(300)}
        self.assertNotIn("Acorn looks for acorns!", seen)
        self.assertIn("Acorn looks for walnuts!", seen)
        self.assertIn("Acorn looks for presents!", seen)
        nutmeg = {postgame.looking_for("squirrel", "Nutmeg", rng) for _ in range(300)}
        self.assertIn("Nutmeg looks for acorns!", nutmeg)


class TestCameo(unittest.TestCase):
    def setUp(self):
        self.world = rooms.make_world()
        self.cast = critters.make_roster(choice=first_choice).all()

    def pick(self, room, came_by=None, last=None, roll=0.0):
        return postgame.pick_cameo(self.world, room, came_by, self.cast, last,
                                   Rolls(roll), HOME)

    def test_about_one_room_in_six(self):
        self.assertIsNotNone(self.pick("Kitchen", roll=0.1))
        self.assertIsNone(self.pick("Kitchen", roll=0.2))

    def test_never_at_the_tree_or_in_a_dead_end(self):
        self.assertIsNone(self.pick(HOME))
        for room in ("Sewing Nook", "Pond", "Cave", "Laundry Room", "Roof"):
            self.assertIsNone(self.pick(room), room)

    def test_out_by_another_way_than_in(self):
        rng = random.Random(2)
        for room in self.world.all_rooms():
            if len(room.exits) < 2 or room.name == HOME:
                continue
            for _ in range(20):
                pick = postgame.pick_cameo(self.world, room.name, None, self.cast, None,
                                           _Always(rng), HOME)
                _critter, way_in, way_out = pick
                self.assertIn(way_in, room.exits)
                self.assertIn(way_out, room.exits)
                self.assertNotEqual(way_in, way_out)

    def test_not_in_by_the_way_you_came(self):
        _critter, way_in, _out = self.pick("Kitchen", came_by=rooms.LEFT)
        self.assertNotEqual(way_in, rooms.LEFT)

    def test_not_the_same_critter_twice_running(self):
        first, _in, _out = self.pick("Kitchen")
        again, _in, _out = self.pick("Kitchen", last=first)
        self.assertIsNot(first, again)


class _Always:
    """A real rng whose random() always says yes to a cameo."""

    def __init__(self, rng):
        self._rng = rng

    def random(self):
        return 0.0

    def choice(self, options):
        return self._rng.choice(options)


class TestHuntPostgame(unittest.TestCase):
    def setUp(self):
        self.world = rooms.make_world()
        self.rng = random.Random(5)
        self.hunt = hunt.Hunt(self.world, critters.make_roster(choice=first_choice),
                              rng=self.rng)
        self.hunt.skip_to_postgame()
        self.opening = self.hunt.start()

    def go_to(self, room):
        self.world.current = room
        return self.hunt.entered()

    def test_it_starts_by_saying_keep_exploring(self):
        self.assertEqual(self.opening, [postgame.KEEP_EXPLORING])
        self.assertEqual(self.hunt.stage, hunt.POSTGAME)
        self.assertIsNone(self.world.gate)  # the whole house
        self.assertEqual(len(self.hunt.presents.hidden), postgame.PRESENTS)
        boxes = self.hunt.scene().boxes
        self.assertEqual({state for _, state, _ in boxes}, {hunt.BOX_HOME})

    def test_open_a_present_for_a_treat(self):
        room = sorted(self.hunt.presents.hidden)[0]
        self.go_to(room)
        wrapping = self.hunt.presents.hidden[room]
        scene = self.hunt.scene()
        self.assertEqual((scene.present, scene.treat, scene.visitor), (wrapping, None, None))
        messages = self.hunt.tapped()
        self.assertEqual(self.hunt.event, OPENED)
        treat = self.hunt.scene().treat
        self.assertEqual(messages, [postgame.treat_text(treat)])
        news = self.hunt.news(messages)
        self.assertEqual(news.score, postgame.score(self.hunt.presents.counts, treat))
        self.assertIn((treat, 1, True), news.score)
        self.assertEqual(self.hunt.scene().present, wrapping)  # open now, still here
        self.assertEqual(self.hunt.tapped(), [postgame.KEEP_EXPLORING])  # nothing more
        self.assertIsNone(self.hunt.news([]).score)
        self.go_to("Kitchen")
        self.assertIsNone(self.hunt.scene().treat)

    def test_the_scoreboard_follows_the_treat(self):
        room = sorted(self.hunt.presents.hidden)[0]
        self.go_to(room)
        beats = storyboard.beats(self.hunt.news(self.hunt.tapped()))
        self.assertEqual(len(beats), 2)
        self.assertIsNone(beats[0].score)
        self.assertEqual(len(beats[1].score), len(postgame.TREATS))
        self.assertIsNone(beats[1].caption)
        self.assertEqual(beats[1].duration, 3.0)

    def test_the_tree_tells_your_haul(self):
        self.go_to(HOME)
        self.assertEqual(self.hunt.tapped(), ["No treats yet!", postgame.KEEP_EXPLORING])
        self.assertIsNone(self.hunt.news([]).score)
        for _ in range(3):
            room = sorted(self.hunt.presents.hidden)[0]
            self.go_to(room)
            self.hunt.tapped()
        self.go_to(HOME)
        messages = self.hunt.tapped()
        self.assertEqual(messages, [])  # just the scoreboard
        score = self.hunt.news(messages).score
        self.assertEqual(score, postgame.score(self.hunt.presents.counts))
        self.assertEqual(sum(count for _n, count, _new in score), 3)

    def test_an_empty_room_says_keep_exploring(self):
        empty = next(r for r in ("Kitchen", "Attic", "Garage")
                     if r not in self.hunt.presents.hidden)
        self.go_to(empty)
        self.assertEqual(self.hunt.tapped(), [postgame.KEEP_EXPLORING])

    def test_critters_wander_through_now_and_then_never_by_a_present(self):
        seen = 0
        for _ in range(600):
            room = self.rng.choice([r.name for r in self.world.all_rooms()])
            messages = self.go_to(room)
            visitor = self.hunt.scene().visitor
            if room in self.hunt.presents.hidden or room == HOME:
                self.assertIsNone(visitor)
            if visitor is None:
                self.assertEqual(messages, [])
                continue
            seen += 1
            sprite, way_in, way_out = visitor
            self.assertNotEqual(way_in, way_out)
            self.assertRegex(messages[0], r"^\w+ looks for [\w ]+!$")
            self.hunt.tapped()  # a tap doesn't send it round again
            self.assertIs(self.hunt.scene().visitor, visitor)
        self.assertGreater(seen, 30)  # about 1 in 6 of the rooms that can
        self.assertLess(seen, 150)

    def test_opened_shouts_yum(self):
        room = sorted(self.hunt.presents.hidden)[0]
        self.go_to(room)
        messages = self.hunt.tapped()
        beats = storyboard.beats(self.hunt.news(messages))
        self.assertEqual(beats[0].burst, "Yum!")
        self.assertEqual(beats[0].caption, "\n".join(storyboard.wrap(messages[0])))


class TestFromTheEnding(unittest.TestCase):
    def test_the_ending_leads_into_it(self):
        world = rooms.make_world()
        game = hunt.Hunt(world, critters.make_roster(choice=first_choice), player="Sam",
                         rng=random.Random(3))
        game.skip_to_finale()
        game.start()
        world.current = "Odd Corner"
        game.entered()
        world.current = HOME
        messages = game.entered()
        self.assertEqual(messages[-3:], ["Merry Christmas,", "Sam!", postgame.KEEP_EXPLORING])
        self.assertEqual(game.stage, hunt.POSTGAME)
        self.assertNotIn(HOME, game.presents.hidden)


if __name__ == "__main__":
    unittest.main()
