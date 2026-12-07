# Chapter 10 — game design notes

A working sketch for a multi-player game on the Chapter 10 hardware, started
2026-12-07. Nothing here is built or measured yet. For the hardware itself see
[BOARDS.md](BOARDS.md). This work is tracked in beads as `cd-qmo.2` (label `ch10`); the cases
and tilt input as `cd-qmo.3`, `cd-qmo.4` and `cd-qmo.5`.

## The idea

- **The host ("dungeon master")** is a Raspberry Pi with the
  [Raspberry Pi Touch Display 2, 10.1"](https://www.adafruit.com/product/6514)
  (1200×1920 IPS, 5-point capacitive touch, DSI ribbon, power from the GPIO
  header). It shows the **whole world map**. The display needs a Pi with a DSI
  port, so not the Pi Zero line. A Pi 5 also has Wi-Fi and BLE and can be the
  hotspot.
- **The players** each hold one of the ESP32-S3 boards. A board shows **a window
  onto the map**: the part of the world around its player.
- **Each player has a color.** It is shown around the edge of their board's screen
  and on the Pi's map, at the spot their window covers. See [Player colors](#player-colors).
- **Two ways to move:** the touch screen, or **tipping the board's case** toward
  the direction to go. See [Cases and tilt input](#cases-and-tilt-input).

## Send game state, not pixels

The boards draw their own screens. The Pi never sends pixels. It sends tile ids,
and each board draws them from **a tileset of its own** with a displayio
`TileGrid`.

**A board doesn't keep the whole map. It keeps only the part near its player.**
Memory isn't what forces this: at 2 bytes per tile, even a 1000×1000 map is
2 MB, which fits in a board's 8 MB of PSRAM. These are the reasons:

- **The Pi has full control.** A board can only show what the Pi has sent it, so
  fog of war, secret rooms and traps nobody has found stay hidden because they
  are never sent.
- **The map can change.** The Pi can edit the world during a game, for example by
  dragging walls on the 10" touch screen, without keeping a full copy in step on
  every board.
- **The boards stay simple.** They don't need the map generator, only the tileset
  and the code that draws tiles.
- **The map can be any size**, bigger than the boards could hold.

### Step 1: the visible window as a 2D array of tile ids

The simplest version. Every update sends the board the tile ids its player can see.

| board | window (16 px tiles) | tiles | bytes at 1 / 2 / 4 B per tile |
|---|---|---|---|
| LCD-2.1 / 2.1B (round, 480×480) | ~30×30 | 900 | 900 / 1800 / 3600 |
| AMOLED-1.75 (round, 466×466) | ~29×29 | 841 | 841 / 1682 / 3364 |
| LCD-2 (240×320) | 15×20 | 300 | 300 / 600 / 1200 |
| LCD-1.69 (240×280) | 15×17 | 255 | 255 / 510 / 1020 |
| LCD-1.47 (172×320) | ~11×20 | 220 | 220 / 440 / 880 |

Each player's window is different, so each board gets its own update, and
broadcast doesn't help. Every step resends tiles the board already has. That is
fine for a turn-based game and for getting the Pi, the boards and the transport
working together. It gets wasteful for real-time play.

### Step 2: chunks with a cache, plus entity lists

- **Chunks.** The map is cut into fixed square chunks. Each chunk message carries
  its chunk x and y, a **version number**, and its tile ids. See
  [Chunk sizes](#chunk-sizes) for how big a chunk can be.
- **The board's chunk cache.** A board keeps the chunks around its player. It asks
  for the next ones before the player reaches them, so walking never waits on
  the radio. A 30×30 window touches at most 3×3 chunks of 15×15. Moving within
  cached chunks costs no traffic.
- **Changes.** When the Pi changes a tile, it increments that chunk's version and
  sends the new chunk only to the boards that have it cached. A later
  optimisation could send a one-tile patch (x, y, id) instead.
- **Entity lists.** Things that move or change often travel separately from the
  terrain: players, monsters, items, and doors opening or closing. Each entry is
  a few bytes (id, x, y, sprite), and the board draws it as a sprite on top of
  the tiles. Terrain then changes rarely and stays cached. The first version can
  broadcast every entity to every board; sending each board only what its player
  can see comes later.
- **On the board:** a `TileGrid` a little bigger than the screen. When the player
  moves, it scrolls and the new row or column is filled from the chunk cache.

A step 1 "window" message is just a chunk with an unusual size and position, so
one message format can serve both steps.

## Tile ids: 1, 2 or 4 bytes

1 byte allows only 256 kinds of tile, which may not be enough for a big world.

| id size | kinds of tile | notes |
|---|---|---|
| 1 byte | 256 | the smallest messages; one tileset image |
| 2 bytes | 65,536 | enough for a large hand-made and procedural world |
| 4 bytes | ~4 billion | more than any tileset needs as a plain number; worth it only if the id is **split into fields**, e.g. 2 bytes of tile + 1 byte of variant or flags (walkable, lit, animated) + 1 byte of state |

Ways to get bigger ids without bigger messages:

- **A palette in each chunk.** A chunk lists the global tile ids it uses (2 or
  4 bytes each), and its grid holds **1-byte local indexes** into that list. A
  dungeon chunk rarely uses more than a dozen kinds of tile. With 16 or fewer,
  the indexes can be 4 bits each, half a byte.
- **Run-length encoding.** Rows of wall and floor compress well.

### The board side of big ids

A board can't load 65,536 tile images at start-up: 16×16 tiles at 8 bits per
pixel are 256 bytes each, so 65,536 would be 16 MB. Instead, the board keeps a
**local tile atlas** of the tiles in use now, and maps global ids to atlas slots,
loading tile images as the chunks that use them arrive. Open questions:

- Where tile images come from: the board's own CIRCUITPY drive or microSD card
  (16 MB flash on every S3 board), or sent by the Pi the first time they're
  needed.
- How many tiles one `TileGrid` tileset can index in CircuitPython 11 (check on
  the board).

### Chunk sizes

A chunk header is about 7 bytes: message type, chunk x, chunk y, version. That
leaves about 243 bytes for tiles in a 250-byte ESP-NOW message. Over Wi-Fi UDP,
about 1,400 bytes per packet is safe.

| id size | biggest square chunk in one ESP-NOW message | one UDP packet |
|---|---|---|
| 1 byte | 15×15 (225 B) | 32×32 (1,024 B) |
| 2 bytes | 11×11 (242 B), or 10×10 (200 B) with room to spare | 16×16 (512 B) or 24×24 (1,152 B) |
| 4 bytes | 7×7 (196 B) | 16×16 (1,024 B) |
| palette + 1-byte indexes | 15×15 minus the palette, e.g. 12×12 + 20 ids of 4 B (224 B) | 32×32 + palette |

16×16 chunks fit one UDP packet at every id size, which is one argument for
Wi-Fi. ESP-NOW needs smaller chunks or a palette.

## Player colors

Each player (each board) has a color. **The colors themselves don't matter, and
can be configured. What matters is that they are consistent:** if player 1 is
red on the Pi's map, player 1's board has a red ring. The ring on the board and
the outline on the Pi's map are always the same color.

To make that hold by design, **the Pi owns the colors.** A board never picks its
own color. It uses the one the Pi sends it, so the two can't disagree.

**On the board:** a colored ring around the edge of the screen.

- Round boards (LCD-2.1, AMOLED-1.75): a circular ring.
- Rectangular boards: a rectangle, following the rounded corners of the LCD-1.69.
- The ring is a few pixels wide and is drawn over the edge of the map, so the
  window keeps its size.

**On the Pi's map:** an outline in the player's color around the exact part of
the map that board is showing.

- Its **shape matches the board**: a circle for a round board, and a rectangle
  for a rectangular one, with the board's own proportions in tiles. On the Pi you
  can see at a glance which window belongs to the round 2.1 and which to the
  narrow 1.47.
- It moves with the player. Where windows overlap, two players are close together.
- The player's own sprite on the Pi's map can use the same color.

**Configuring colors:**

- The colors are a setting in the Pi's config: a default list for players 1–5
  that can be changed.
- The Pi sends a board its color in the welcome message when it joins, and
  again if the color is changed during a game. The board redraws its ring at
  once.
- Still to decide: whether colors go by player number (whoever joins first is
  player 1) or are fixed per board (by MAC address), so a given board always has
  the same color.
- Good defaults: easy to tell apart on the IPS panels and on the AMOLED, and
  different from the main colors of the tile art so the outlines stand out.
- Some players can't tell certain colors apart, especially red from green. The
  outline on the Pi can also carry the **player number** in a corner, and the
  shape (circle or rectangle) helps too.

## Cases and tilt input

The cases are OpenSCAD models rendered to STL on `arc-1`, as in Chapter 9
([`../../Chapter_9/cad`](../../Chapter_9/cad)), in a new `Chapter_10/cad/`
folder. Board dimensions come from Waveshare's drawings first, then calipers
once the boards arrive.

### The boards: rocker cases (`cd-qmo.4`)

A board lies **face up on the table**, and the player **presses an edge down to
move that way**: press the right edge, move right. A case resting flat on the
table can't tip, because the table holds it up. So each case is built like a
**wobble board**:

- **A base smaller than the top, with a lip overhanging all round.** The lip is
  where the player presses.
- **A flat centre with a bevelled or domed rim.** The flat centre keeps it level
  when nobody touches it. The rim lets it rock, and where the bevel starts sets
  how far it tips before it stops: roughly 10–15°, to tune.
- **It settles back level by itself** if its weight is low, for example the
  battery at the bottom of the case.
- **One shared rocker design and a shell for each board.** The round boards
  (AMOLED-1.75, LCD-2.1 / 2.1B) can tip in any direction, like a joystick. The
  rectangular ones (LCD-2, LCD-1.69) use 4 or 8 directions.
- **Each shell needs** openings for USB-C, the PWR / BOOT buttons and microSD,
  room for the battery ([BOARDS.md](BOARDS.md), `cd-qmo.1`), and the speaker
  and mics on the AMOLED.
- **A test print of the rocker part alone comes first**, to tune how easily it
  tips, the rim angle and the stop, before the full cases.

**The LCD-1.47 has no motion sensor**, so a rocker case does nothing for it. It
uses touch only, unless it gets a sensor added.

### Reading the tilt (`cd-qmo.5`)

Lying face up, the QMI8658's accelerometer reads gravity straight down, and
tipping the case shifts gravity toward one side. Chapter 8 and 9 already have
the driver (`Chapter_8/vendor/qmi8658c.py`) and the tilt maths
(`Chapter_9/game/imu.py`). New for this game:

- **Level calibration at game start**, because tables aren't level.
- **Separate trigger and release angles**, for example trigger at about 8° and
  release at about 4°, so a board near the threshold doesn't flicker between
  moving and stopped.
- **Repeat while held**, so holding a tip keeps the player walking.
- **A mapping for each board from sensor axes to screen directions**, since
  each board mounts the sensor differently.
- **Ignore tilt while the screen is touched.** Pressing the screen off-centre
  rocks the case too.

This can start on the bench by tilting a board by hand. The final angles need
the real cases.

### The Pi: a table case (`cd-qmo.3`)

The 10" display lies **face up** as the shared map, with the Pi mounted on its
back. The case is basically **feet or a frame tall enough to clear the Pi and
its cooler**, with air under the Pi and side access to its USB-C power and
ports. The display is 248.9 × 165.1 × 12.7 mm. With walls, that is at or over
the edge of a 256 mm print bed, so the case is likely a frame printed in parts,
or corner feet, rather than one tray.

## Transport

The [BOARDS.md](BOARDS.md#bluetooth-and-wi-fi-in-circuitpython-esp32-s3)
section lists what CircuitPython offers. For this game:

- **Wi-Fi, with the Pi as hotspot, using UDP or MQTT.** Python on the Pi is
  standard, a laptop can watch the traffic, and chunks of 16×16 fit one packet
  at any id size. **Start here.**
- **ESP-NOW.** Lowest latency, built-in broadcast (good for entity lists) and no
  network to join, but 250-byte messages and no resends: the game numbers its
  messages and asks again for anything lost. A Pi can't send ESP-NOW from its own
  Wi-Fi chip, so it needs **an ESP32 bridge** on USB serial. The unused ESP32-C5
  board could be that bridge, if CircuitPython has `espnow` on the C5 (to check).
  ESP-NOW and Wi-Fi can run together on a board if they use the same channel.
- **Bluetooth LE.** The worst fit: one Pi connected to five boards at once is the
  fiddliest setup. Better kept for a phone as a controller.

## Still to decide or measure

- Turn-based or real-time. This decides whether step 1 is enough.
- Tile size (16 px assumed above) and whether all boards use the same one.
- The id size: 2 bytes, 4 bytes split into fields, or a palette per chunk.
- Where each board's tile images come from.
- Player colors by player number or by board, and the 5 default colors.
- The printer's bed size, which decides how the Pi's case is split.
- The tip angle, the rim shape and the trigger and release angles, from the
  rocker test print.
- Time per update for each transport, Pi to five boards (a test bead to file).
- The Pi side: pygame at 1200×1920, portrait or landscape, and how the whole map
  scales to fit when it's bigger than the screen.
