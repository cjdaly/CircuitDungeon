# Christmas Critters — visual style (DRAFT)

Living doc, started 2026-10-16 from Chris's direction: a **comic-book**
style, driven by the device itself — a tiny (240px) round screen — and a
**first-person** view with **no hero sprite**. Everything here is a
proposal to react to; decisions get marked **DECIDED** as they land.

## 1. The screen is one comic panel

- **The circle is the panel.** Every screen is a single panel; the bezel is
  its border. Draw a thick black "ink" ring just inside the visible edge —
  it reads as a panel border and also hides the round-panel clipping margin
  (`Chapter_8/doc/HARDWARE.md`).
- **Cuts, not camera moves.** Comics jump between shots; they don't pan.
  That suits displayio, whose `Group.scale` is integer-only: there's no
  smooth zoom, but a hard cut from 1x to 3x is exactly a comic "smash cut".
- **Three shot sizes** (all built from the same 16x16 / 32x32 art):
  - *Wide* — a room's establishing panel (1x–2x art).
  - *Close-up* — one subject filling the middle (2x–3x): a rattling box, a
    hiding spot, a found critter.
  - *Extreme close-up* — a critter's face/upper body at 4x+ for the big
    beats (escape, found, home).
- **Pulse** = emphasis: bump a subject's scale n -> n+1 -> n for a beat or
  two (the "strobe larger/smaller" idea). Use sparingly so it stays loud.
- **Iris transitions** between rooms — a black circle closing to a point
  and reopening is the old-cartoon iris wipe, and it's native to a round
  screen. (Cheap: one 1-bit 240x240 overlay bitmap, 7.2KB, with the outside
  of a shrinking circle filled row by row.)

## 2. First person, no hero

- The player *is* the viewer. Presence is implied by what you can touch:
  edge exits (already built, `nav_view.py`) and tap targets in a panel
  (search a bush, tap a box, pick up an item).
- Narration addresses the player directly ("You hear scratching under the
  porch..."). Critters talk *to* the player in speech balloons.
- The 32x32 "hero" scale from the original sketch goes away; 32x32 is now
  the critter scale only.

## 3. Comic vocabulary, ranked for a tiny screen

**Built 2026-11-02 (`cd-342.9`):** the kit is `game/comic.py` (drawing),
`beats.py` (timed beats, tap to advance) and `comic_shapes.py` (outlines,
emanata). `overlay_demo.py` shows everything. Halftone isn't built.

Best value first — the top ones are tiny, read instantly, and need no text.

| Element | Use | Cost |
|---|---|---|
| **Emanata** — wiggle lines, `!`, `?`, hearts, `zzz`, sweat drop, dust puff, speed lines | something is shaking / alarmed / hiding / happy / fleeing | one small glyph sheet (8x8 and 16x16 tiles) |
| **SFX burst** — jagged starburst + one shouted word | RATTLE! POP! ZOOM! SQUEAK! FOUND! | `vectorio.Polygon` + a label |
| **Caption box** — yellow rectangle, black border | narration, room story, clues | rect + label |
| **Speech balloon** (with tail) | a critter talks | rounded rect/ellipse + tail polygon + label |
| **Thought bubble** (cloud + little circles) | critter wants its item — show the *item icon*, no words | a few `vectorio.Circle`s + one 16x16 icon |
| **Room title** | first entry to a room | label |
| **Halftone (Ben-Day) dots** background | the "printed comic" texture | one dither tile — **try on device first**, may just be noise at this size |

**Fonts** (both all-caps, both confirmed on hardware in `cd-bp3.11/.12`):
- **Luckiest Guy** — room titles and SFX words (big, upright, shouty).
- **Bangers** — captions, speech, narration (condensed, so more fits).
  This finally gives Bangers its job (the missing half of `cd-bp3.13`).

**Text budget.** Measured from the on-device picks (`*-spaced45-24.bdf`,
24px + 45 units letter-spacing, `cd-bp3.11/.12`): Bangers caps average
~11px/char, Luckiest Guy ~15px. The panel is ~220px wide at the middle but
only ~170–180px in a band 80px above or below centre, so:
- Bangers: ~14 chars per line in a top/bottom band, max **2 lines**.
- Luckiest Guy: ~13 chars across the middle, ~11 in a band, **1 line**
  (titles/SFX only).
- One idea per balloon/caption. Longer story = a *sequence* of captions,
  each tap-to-advance, auto-dismissing after ~2s + a little per char.
- Bangers: `SPARKY ESCAPED!` = 152px (one line, just fits a band);
  `SPARKY LOVES TO SWIM!` = 214px, so it needs two lines.
  Luckiest Guy: `KIDS' BEDROOM` = 171px, the longest room name, so it
  barely fits a band.

**Colour.** Comic printing = flat colours + black ink. Stay in DawnLike's
DB16 palette (the critters already use it) with black outlines. Rooms get a
colour key by zone: indoor warm (reds/browns/lamp yellow), outdoor cold
(night blue, snow white), underground dark (near-black with glowing eyes).
Nearest-neighbour (`nn`) expansion keeps the 2px black outlines crisp and
inky; `epx` softens them. **DECIDED 2026-10-17: `nn`.**

## 4. The escape — storyboard

**Built 2026-11-06 (`cd-342.10`, `cd-342.27`):** `escape.py` (the beats) and
`home_view.py` (the Living Room and each shot): wide tree at 2x with five
presents in their critters' colours (`scene_art.BOX_COLORS`), rattle → 4x
close-up pulse with `!` → `POP!` lid flies → eyes over the rim → the critter
at 3x with its name → it bolts from the tipped box toward its first step, with
`ZOOM!` and speed lines. Close-ups hide the room name and edge markers. The
box doesn't tip mid-shot (it's simply tipped in the bolt), and there's no dust
puff yet.

**Bolt reworked 2026-11-24 (`cd-342.49`, Chris: "almost too fast to see"):**
the bolt is a show, about 3 s instead of 0.9 s. The critter runs a Z around the
room (`escape._ROUTES`, one per exit), starting *away* from its exit so a box on
that side still gets a walkabout. Speed varies: it eases into each corner,
stops to look back, then `ZOOM!` appears and it speeds up all the way out
through the exit's edge. Speed lines trail it while it runs.

**On the ground, 2026-11-25 (`cd-342.51`, Chris: the Z "looks like flying",
and flying is the reindeer's moment in the finale):** critters keep their feet
on the floor. The bolt hops out of the box onto the rug, hops to the far side
of the room and back, stops to look back, then dashes out the side; the way
up (into the back of the house) is a dash behind the tree. A critter following
you home walks on the floor (feet at y 186: every room's floor or ground is
above that), coming in by the side you came through, or forward from the back
wall when you came in by the top.

**Homecoming and the finale, 2026-11-25 (`cd-342.52`):** a critter you bring
home comes in by the way you came, hops back and forth on the rug, and hops up
onto its box: the bolt played backwards (`escape.home_at`). In the finale only
the reindeer leaves the ground (its lap): the burst lands everyone on the
floor, the chaos is hopping back and forth across the rug, and the parade
comes into each room behind you one by one, then wanders and hops about on the
floor (`finale.chaos_place`, `finale.parade_at`). `HUP!` sits left of the tower
(`Beat.burst_at`).

Each beat is a panel. Taps skip ahead; otherwise it plays through
(~8–10s total).

1. **Wide: the tree.** Tree, lights, presents underneath (reuse the
   ornament-mode tree). Calm. One box starts to **rock** (x-jitter of a
   couple of px, alternating) with **wiggle lines** either side.
   Small SFX: `RATTLE!`
2. **Cut to close-up** on that box (3x). It **pulses** bigger/smaller. A `!`
   pops above it.
3. **`POP!`** burst — the lid flies up and off the top of the panel. Two
   eyes peek over the rim (critter sprite layered *between* the box's back
   and front, so the box front hides its lower half).
4. **Extreme close-up** of the critter (animated 2-frame idle), name as a
   title: `SPARKY!`
5. **It bolts.** The box **tips over** (a pre-rotated frame made at build
   time), the critter dashes for an edge with **speed lines** and a
   **dust puff**: `ZOOM!`
6. **Caption:** `SPARKY ESCAPED!` — then a second caption, the **clue**:
   `SPARKY LOVES TO SWIM!`
7. **Back to the wide shot.** That box now sits tipped over, lid off,
   empty — a persistent "who's missing" display with no HUD.

## 5. Clues

> **Superseded 2026-10-17.** Chris widened this. Clues go wherever they
> make sense, as text by default or as an image when there's a fitting one.
> They're paired with per-critter map gating. See `EPISODES.md` §4. The
> split below survives only as one pattern among several.

### Original proposal: the clue split

Two kinds of clue, so the two-part fetch has two little mysteries:

- **Where it went** — given at escape time, as a *habit*:
  `SPARKY LOVES TO SWIM!` -> Pond. (`LOVES THE DARK` -> Cave,
  `LIKES TO CLIMB` -> Tree House...)
- **What lures it back** — revealed when you *find* it, as a **thought
  bubble with the item's icon** (no text). Then you go fetch the item.

This answers CRITTERS.md open question 3 with option (a), and makes the
escape caption do real work instead of just announcing.

## 6. Rooms as splash panels

The original sketch had rooms as 16x16 tile floorplans. In first person
that becomes a **tableau**: each room is one composed panel of 1–3 *iconic*
objects that say what the room is, drawn big (16x16/32x32 art at 2x–3x),
over the room's colour key — not a map you walk around in.

- Living Room: tree, presents, fireplace, cookies + milk.
- Kitchen: fridge, oven, cookie jar. Pond: frozen water, reeds, a log.
  Cave: dark, dripping, two glowing eyes. (Etc. — per-room list to come.)
- **Room name stays on screen**, as a comic *location caption* ("THE
  KITCHEN" in a small box), not a flash. Ch8 hardware testing already
  found that a transient toast is a poor answer to "what room am I in"
  (`cd-45v.3`, `cd-zw2.5`). That's why `nav_view.RoomLabel` is persistent
  today, at y=100, which is dead centre. The change here is only *where*
  it sits: centre is now where the art goes, so the label moves into a
  top caption box. Check on the device that it still reads, and that it
  doesn't collide with the UP edge marker.
- **Built 2026-11-06 (`cd-342.26`):** the room name is a persistent Bangers
  label at the top (y=50), and the middle shows what's in the room to tap
  (`scene_view.py`, art in `scene_art.py`, 16x16 drawn at 4x like the critters):
  each critter peeks over its hiding spot (potted plant, snowy bush, cardboard
  box, leaf pile, chimney) while the spot rustles; found, it stands in front
  (since `cd-342.53`: it hides small, at 1x, and found it jumps out, pops to
  2x, lands beside the spot and dances -- `reveal.py`);
  lures bob in their rooms; the item in hand sits bottom left, a critter
  following you home hops bottom right. No room backdrops yet — the black ink
  outlines are lost on the dark background until they land.
- **Backdrops built 2026-11-07 (`cd-342.35`):** every room, the Living Room
  included, has a 120x120 DB16 backdrop shown at 2x
  (`tools/build_backdrops.py` -> `art_sets/drawn/rooms/*.bmp`; other
  versions of the art are other sets, see `art_sets/README.md`; drawn by
  `game/backdrop.py` into one shared 7.2 KB RAM bitmap). Static art goes in
  the backdrop (the Living Room's tree too); what changes with the game
  (hiding spots, lures, presents, the escape) is drawn on top. Keep the middle
  (art x ~44-76, y ~46-88) quiet for those, and mind the round panel's
  corners. The room name is a yellow caption box.
- **Sprites at 32x32, 2x (`cd-342.38`, 2026-11-08):** props and critters
  now come from each art set's `objects.bmp` / `critters.bmp`, 32x32 tiles
  shown at 2x -- the room art's pixel size, where the old 16x16 props at 4x
  were twice as chunky. `drawn` keeps today's look (doubled), with a new
  32x32 ball of yarn; `sdxl-repaint` has model-redrawn critters and props
  (`art_sets/README.md`).
- **First visit:** iris in, then 1–2 captions of story/flavour. **Revisits:**
  iris in, location caption only.
- **A hiding critter** is never fully visible: a tail sticking out from
  behind the log, eyes glowing in the dark, a bush that rustles (no wiggle
  lines: Chris couldn't tell what they meant, `cd-342.53`). Tap it -> the
  critter jumps out and pops big -> `FOUND!` burst -> thought bubble.
- **Home again:** back under the tree, the critter hops in, the lid drops,
  a bow appears: `SPARKY'S HOME!`

## 7. What the extra animals are for

**DECIDED 2026-10-17:** the 39 look-test animals were culled to 15
(`CRITTERS.md` *Cull*). Five species escape: dog, cat, squirrel, reindeer,
robot. Each playthrough uses a random sprite from that species' variants.
The **birds and the owl are wild**. They're ambience where they help fill
out a scene (owl in the Tree House, birds in the Yard), and they make
"tap the thing that's moving" a real search rather than a giveaway.
Keeping them is nearly free: the sheet is read with `OnDiskBitmap`, so it
lives in flash (38KB of 16MB) and costs almost no RAM.

## 8. Technical notes

- **Layers** (displayio `Group`s, bottom to top): scene -> actors ->
  emanata -> balloons/captions/SFX -> iris -> nav edge markers.
- Integer `Group.scale` for shot sizes and pulses; no runtime rotation —
  tipped/rocked frames are made at build time by the tools script.
- Comic overlays should be one reusable module (caption, balloon, thought,
  burst, emanata) with a small "sequence player" that runs a list of timed
  beats with tap-to-skip — the escape, found, and home scenes are then
  just data.
- RAM to watch: each text label allocates its own bitmap; reuse a few
  labels rather than creating one per caption. This is the Ch7 lesson from
  `cd-yl4` (Label churn -> MemoryError) and `critter_demo.py` already
  avoids relabelling for the same reason.

## 9. Constraints from what's already built

- **Touch zones.** The round panel is split radially (`edge_gesture`):
  a **centre disk** (`CENTER_RADIUS` = 60px) for in-panel taps, and the
  ring outside it cut into four wedges along the diagonals — tap a wedge
  to go that way. Swipes drag the world from anywhere. (Was 45px bands
  along the square frame's edges until 2026-11-06; on round glass they
  were thin slivers and edge taps kept missing.) So:
  - *Tap targets* (a bush to search, a box, an item) must sit inside the
    centre disk (120px across).
  - *Captions* in a top/bottom band sit inside an edge zone. While any
    caption or balloon is up, **a tap anywhere advances or dismisses it,
    and navigation is suspended** until the overlay clears. Otherwise
    tapping a bottom caption would walk you out of the room.
- **Edge-exit markers** (`nav_view`, colour-coded, confirmed on device)
  stay. They're the "which exits are live" answer from the original
  design. They and the location caption must share the top of the panel.
- **Actor placement**: critters stand in the middle of the panel, where a
  tap lands on them (`scene_view`), and one that dances clear of a popup
  stays on the round panel at both ends of its sway
  (`clearance.dance_spot`). The art is 32px tiles shown at 2x on scaled
  `Group`s.
- **Not yet on hardware:** the Ch9 entry point (`cd-342.1`/`.2`) and the
  critter walk mode (`cd-342.3`) have only been run off-device. Run them
  on ws-1 before stacking the comic layer on top, so we don't debug both
  at once.

## 9a. Watch habits (Chris, 2026-11-02)

Most people getting one of these own an Apple Watch, and the hardware is very
like one, so follow what a watch owner expects where we can (`cd-342.22`):
- **Swipes drag the world, from anywhere:** swipe left to go right. Tapping an
  edge moves too.
- **A tap dismisses** a caption.
- **Picking it up wakes it**, close to raising your wrist.

## 10. Where this lands in beads

| Bead | Relation to this doc |
|---|---|
| `cd-342.9` (new) | Comic overlay kit, sec 3/8, plus the nav-suspend rule in sec 9 |
| `cd-bp3.13` | Font port + RoomLabel font swap. **First step** of `cd-342.9` (blocks it) |
| `cd-342.10` (new) | Escape storyboard, sec 4. Needs `cd-342.9` + roster (`cd-342.3`); *triggered* by `cd-342.4` |
| `cd-342.11` (new) | Iris + location caption + first-visit story, sec 1/6. Changes `nav_view`'s label placement (`cd-342.2`) |
| `cd-342.3` | Roster: drop list from the look-test, `nn`/`epx`, clue text per critter (sec 5) |
| `cd-342.4` | Escape *trigger*, tap-to-find hidden critters, thought-bubble reveal, inventory (sec 5/6) |
| `cd-342.5` | Re-scoped: no hero sprite; tableau rooms + zone colours; extras as ambient wildlife (sec 6/7) |
| `cd-342.6` | Ending can reuse the overlay kit and the "home again" beat (sec 6); end game = whole map unlocked (`EPISODES.md` §6) |
| `cd-342.12` (new) | Per-critter episodes + map gating, `EPISODES.md`; closed exits show as blocked, with a reason on bump |
| `cd-342.13` (new) | Clue system, `EPISODES.md` §4 (supersedes sec 5 here) |
| `cd-342.8` | Its idle "critters stirring" idea = the rattling box from sec 4 beat 1 |
| `cd-342.7` | Playtest adds: caption legibility on the panel, overlay RAM (`gc.mem_free`) |
| `cd-zw2.2`, `cd-zw2.5`, `cd-45v.1/.3` (closed) | Source of the constraints in sec 9; nothing reopened |
