# CircuitDungeon - Chapter 9 - Christmas Critters

A Christmas tree ornament with a little game inside. It's built on the
[Waveshare RP2350-Touch-LCD-1.28](https://www.waveshare.com/rp2350-touch-lcd-1.28.htm),
a round 240x240 touch screen with a motion sensor, in a 3D-printed backplate
with a battery and a hanger loop. Twelve were made as Christmas 2026 gifts, `ws-01`
to `ws-12`, each one with its owner's name on a gift tag when it starts up.

<p>
<img src="pics/tree-ornament-scene.jpg" width="49%"
     alt="An ornament on a small lit Christmas tree, showing its ornament scene: a Christmas tree in the snow">
<img src="pics/title-screen-with-hanger.jpg" width="49%"
     alt="The title screen, CHRISTMAS CRITTERS, with the hanger loop above">
</p>

On the tree, resting in its ornament scene; and the title screen up close.

## The game

It's Christmas Eve, and you're the last one up. Under the tree are five
presents, each holding a robot pet, and their batteries are running low. Low
batteries make robots twitchy, so they keep breaking out of their boxes. Get
them all back before morning.

Each pet escapes in turn and leaves a clue. You move from room to room by
tapping an edge of the screen or swiping, find where it's hiding, find the
thing it wants, and lead it home to the tree. After the fifth pet comes the
finale, and after that the whole house opens up for a present hunt. Leave it
alone and it turns into an ornament scene; leave it still for a few minutes and
the screen goes dark to save the battery, until someone picks it up.

How to play, charge and look after one: **[the user guide](doc/USER-GUIDE.md)**.
The whole story, start to finish: [`doc/STORY.md`](doc/STORY.md).

## Building one

![Everything for one ornament](pics/parts-kit.jpg)

A Waveshare board, an Adafruit 350 mAh battery spliced to a PicoBlade cable, a
printed backplate, two printed push-rods for the BOOT and RESET buttons, and a
loop of wire. Then one command puts the game on it. Step by step, with photos:
**[the assembly guide](doc/ASSEMBLY.md)**.

![Backplates in six colors of PLA](pics/backplate-colors.jpg)

## How it's built

- **CircuitPython 11.0.0** on the board (the first two gifts went out on
  11.0.0-beta.0), chosen for battery life: its
  light sleep, run at 18 MHz, about halves the current of CircuitPython 10's
  idle, so an ornament lasts about 65 hours on its 350 mAh battery instead of
  about 32 (`cd-342.30`, `cd-342.43`). It wakes on motion from the board's
  accelerometer. Everything a gift unit gets is in
  [`tools/golden.json`](tools/golden.json), and
  [`tools/provision.py`](tools/provision.py) sets up a board from it in one go.
- **The game** is plain Python modules in [`game/`](game/), drawn with
  `displayio` and kept inside the board's tight RAM and stack limits:
  [`doc/ARCHITECTURE.md`](doc/ARCHITECTURE.md) explains the budgets and how the
  code fits together.
- **Art** comes in two sets ([`art_sets/`](art_sets/)): `drawn`, drawn in code,
  and `sdxl-repaint`, repainted from it by a local image model. Each board
  carries one. Both stay clear of anyone else's characters or brands.
- **Tested on the desktop:** about 530 tests run the game logic and the whole
  game loop against stand-ins for the display, touch and motion hardware, and
  [`tools/preview.py`](tools/preview.py) renders its screens to PNGs
  ([`preview/`](preview/)) without a board.
- It builds on [Chapter 8](../Chapter_8), which proved out the same board:
  touch navigation, room banners, the room graph, sprite scales and ornament
  mode. Work is tracked in beads under `cd-342`.

| doc | what |
|---|---|
| [`doc/USER-GUIDE.md`](doc/USER-GUIDE.md) | for whoever gets an ornament |
| [`doc/ASSEMBLY.md`](doc/ASSEMBLY.md) | building one |
| [`doc/DEPLOY.md`](doc/DEPLOY.md) | putting the game on a board from a Mac or Windows, updating one, review switches, serial output |
| [`doc/ARCHITECTURE.md`](doc/ARCHITECTURE.md) | how the code fits together; the board's limits |
| [`doc/STORY.md`](doc/STORY.md), [`doc/EPISODES.md`](doc/EPISODES.md) | the story, the episodes, map gating and clues |
| [`doc/STYLE.md`](doc/STYLE.md), [`doc/CRITTERS.md`](doc/CRITTERS.md) | the look; the cast and their art |
| [`cad/README.md`](cad/README.md) | the backplate and button extenders |
| [`art_sets/README.md`](art_sets/README.md) | the two art sets |

## Layout

```
game/      what goes on the board (tools/deploy.py copies it); mostly plain
           Python modules, testable off the board
art_sets/  the room art, one set per board (drawn, sdxl-repaint)
cad/       backplate and button extenders: OpenSCAD sources, STLs, Bambu project
doc/       the guides and design docs above
pics/      build and game photos (1200 px, metadata stripped)
preview/   desktop renders of the game's screens (tools/preview.py)
tests/     off-the-board tests: /usr/bin/python3 -m unittest discover -s Chapter_9/tests
tools/     deploy.py (Mac, Windows, Linux), provision.py + golden.json, preview.py,
           drain_report.py,
           the art builders
units/     each gift board's hardware fingerprint, written by provision.py
```

## Credits

Candidate critter art is derived from **DawnLike** by DragonDePlatino
(CC-BY 4.0, <https://opengameart.org/content/dawnlike-16x16-universal-rogue-like-tileset-v181>),
which is built on the **DawnBringer** 16-colour palette -- credit to both.
The unmodified source lives in `../sourceArt/DawnLike/`. Anything shipped
from these candidates keeps this attribution. That includes the 32x32
critters in the `sdxl-repaint` art set (`art_sets/`), which a local image
model redrew using these sprites as its reference for shape and colour.

The comic fonts are **Luckiest Guy** (Apache 2.0) for titles and room names and
**Bangers** (SIL OFL) for captions, as subset bitmap fonts with their licenses
in [`game/fonts/`](game/fonts/).

## Out on the trees

<p>
<img src="pics/birch-title-screen.jpg" width="49%"
     alt="The ornament hanging on a birch trunk wrapped in colored lights, showing the title screen: CHRISTMAS CRITTERS, TAP TO START">
<img src="pics/birch-ornament-scene-park.jpg" width="49%"
     alt="The same birch at night from further back, the ornament showing its Christmas tree scene, with a big wooden candy cane beside it">
</p>
<p>
<img src="pics/fir-ornament-scene-with-baubles.jpg" width="49%"
     alt="An ornament glowing among the baubles and white lights of a Christmas tree">
<img src="pics/fir-ornament-scene-closeup.jpg" width="49%"
     alt="Closer in on the same tree: the ornament scene, a lit tree in the snow under a full moon">
</p>

On a birch in the park, and among the baubles on a Christmas tree.
