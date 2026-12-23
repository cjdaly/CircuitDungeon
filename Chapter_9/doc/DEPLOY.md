# Chapter 9 — Deploying to the Waveshare RP2350-Touch-LCD-1.28

How to get `Chapter_9/game/` onto the board and run it, from a Mac, Windows or
Linux. **Updating an ornament from a Windows PC?** Go straight to
[Updating a board from Windows](#updating-a-board-from-windows).

## Where things are on each computer

The docs and scripts here were written on a Mac. The same things elsewhere:

| | Mac | Windows | Linux (Raspberry Pi) |
|---|---|---|---|
| the board's drive | `/Volumes/CIRCUITPY` | a drive letter, such as `D:\` (named CIRCUITPY in File Explorer). The drive *is* the board: there's no `D:\CIRCUITPY` folder | `/media/<you>/CIRCUITPY`, mounted by the desktop. Without a desktop, mount it yourself (below) |
| the board in its bootloader | `/Volumes/RP2350` | another drive letter, named RP2350 | a drive named RP2350, mounted the same way |
| the board's serial port | `/dev/cu.usbmodem...` | `COM3`, `COM5`, ... | `/dev/ttyACM0`; `/dev/serial/by-id/...RP2350...` keeps its name across resets |
| Python | `python3` | `py` (or `python`) | `python3` |
| paths in commands | `Chapter_9/tools/deploy.py` | `Chapter_9\tools\deploy.py` | as on a Mac |

**Linux without a desktop** (a Pi over SSH, tried on arc-1 2026-12-23): nothing
mounts the board, and `udisksctl mount` is refused over SSH. Find the drive with
`lsblk -o NAME,LABEL`, then mount it so your user can write to it:
`sudo mkdir -p /media/$USER/CIRCUITPY && sudo mount -o uid=$(id -u),gid=$(id -g) /dev/sda1 /media/$USER/CIRCUITPY`.
`deploy.py` then finds it there. Unmount it (`sudo umount ...`) before resetting
the board. Reading the serial port needs your user in the `dialout` group.

The scripts in `tools/` that a deploy needs are plain Python with nothing to
install: `deploy.py`, `art_set.py`, `drives.py`. They find the board's drive
themselves on either computer. `deploy.sh` (Mac, Linux) and `deploy.cmd`
(Windows) just run `deploy.py`.

## One-time setup

A gift unit has all of this already. It's set up once, by
`tools/provision.py` (`doc/ASSEMBLY.md` §7), from `tools/golden.json`:

- **CircuitPython** 11.0.0 (the UF2 link is in `golden.json`).
- **Libraries** in the board's `lib/`, from the 10.x bundle named in
  `golden.json` (the 10.x bundle works on 11): `adafruit_bitmap_font`,
  `adafruit_display_text`, `adafruit_register` (folders) and
  `adafruit_cst8xx.mpy`, `adafruit_gc9a01a.mpy`, `adafruit_ticks.mpy`. Plus the
  motion sensor's driver, `Chapter_8/vendor/qmi8658c.py`, which isn't in the
  bundle.
- **`settings.toml`** on the board: `DEVICE_ID`, `PLAYER`, the battery, and
  the settings in `golden.json`.

By hand on a bare board (provisioning is the easy way): Chapter 8's
[`doc/DEPLOY.md`](../../Chapter_8/doc/DEPLOY.md) steps 1–4 cover the same
ground, with the libraries above instead of its list.

## Deploy

Plug the board in as usual (not holding BOOT). Its drive appears. Then, from the
top of the repo:

```
python3 Chapter_9/tools/deploy.py               # Mac/Linux: finds the board's drive
py Chapter_9\tools\deploy.py                    # Windows: the same
py Chapter_9\tools\deploy.py D:\                # name the drive yourself
python3 Chapter_9/tools/deploy.py --art-set sdxl-repaint   # change the room art
python3 Chapter_9/tools/deploy.py --demo critter_demo      # a look-test instead of the game
python3 Chapter_9/tools/deploy.py --mpy        # modules precompiled (needs mpy-cross, see below)
python3 Chapter_9/tools/deploy.py --no-eject   # Mac: leave the drive mounted
```

`Chapter_9/tools/deploy.sh` with the same options still works on a Mac.

Then **press RESET** on the board to run the new code. `game/boot.py` turns
auto-reload off, so the board doesn't restart halfway through the copy. That's
why it needs the reset. On a Mac the script ejects the drive first, because macOS
holds writes back. On Windows, wait a few seconds after it finishes, then press
RESET.

What a deploy does:

- **Copies the game:** the contents of `game/` go to the drive's root. A file
  that's already the same isn't rewritten.
- **Deletes what isn't in `game/`:** an old game module, a demo's `main.py`, a
  `code.py`. The board ends up with exactly this game.
- **Never touches the board's own files:** `lib/`, `settings.toml` (so
  `DEVICE_ID` and `PLAYER` survive), `boot_out.txt`, `sd/`, and hidden or system
  files.
- **Room art:** one set from `Chapter_9/art_sets/`, as `/art/rooms/` (see
  `art_sets/README.md`). By default it's the set the board already has (its
  `art/rooms/SET.txt`), or `drawn` on a new board, so a deploy doesn't change a
  board's look unless you ask with `--art-set`.
- **Checks its work:** it reads the files back and stops with a list of any
  that don't match.
- **Warns about libraries:** it says so if anything's missing from `lib/`, but
  doesn't install it.
- **Adds one setting:** if the line is missing from `settings.toml`, it adds
  `CIRCUITPY_PYSTACK_SIZE = 4096`. That's a bigger Python stack, as a backstop
  for the game's deepest drawing calls (`cd-342.47.5`, `doc/ARCHITECTURE.md`
  §5). It costs about 2.5 KB of RAM and takes effect on the next reset. A line
  already there, at any value, is left alone.

`--demo NAME` copies `game/NAME.py` over the board's `main.py` so a look-test
runs instead of the game: `--demo critter_demo` is the animated critter browser,
and `--demo overlay_demo` shows every comic overlay in turn. The repo's
`main.py` is untouched, and a plain deploy puts the game back. To go back to a
Chapter 8 demo, run `Chapter_8/tools/deploy.sh` (Mac only).

`--mpy` puts the game modules on the board as `.mpy`, compiled by `mpy-cross`
for the board's CircuitPython (set `MPY_CROSS`, or `downloads/mpy-cross/`,
gitignored; Adafruit's build from their download server). It refuses a version
mismatch. Measured on ws-10 (2026-11-08, `cd-342.38`) it saves **no RAM** once
the game is running, since the board keeps the bytecode in RAM either way, so
plain `.py` stays the default.

## Updating a board from Windows

For an ornament that's already set up and running an older version of the game
(its title screen shows the version bottom right, such as `v1.0, cp11`). This
puts the newest version on it and keeps its name, settings and room art.

**You need:** a Windows 10 or 11 PC with [Python 3](https://www.python.org/downloads/)
(3.8 or later; nothing else to install) and [git](https://git-scm.com/download/win),
and a USB-C cable that carries data (some charging cables don't).

1. **Get the code.** In a Command Prompt or PowerShell window:

   ```
   git clone https://github.com/cjdaly/CircuitDungeon.git
   cd CircuitDungeon
   ```

   Already cloned? `cd` into it and run `git pull` instead.

2. **Plug in the ornament** (not holding any button). A drive named
   **CIRCUITPY** appears in File Explorer, with a letter such as `D:`.
   Plug in only this one board.

3. **Check what's on it** (optional): open `boot_out.txt` on the drive. The first
   line says which CircuitPython it runs, such as
   `Adafruit CircuitPython 11.0.0-beta.0 on 2026-11-24`. `settings.toml` (open it
   with Notepad) has its `DEVICE_ID` and `PLAYER`. Close Notepad without changing
   anything.

4. **Update CircuitPython** if step 3 shows anything older than 11.0.0 (an
   11.0.0 *beta*, or 10.x). **Do this for a beta board**: 11.0.0 is the
   finished release that replaced it (`tools/golden.json`), and a test board
   left on the beta started crashing into safe mode on every start, with a
   dark screen, until it was updated (ws-2, 2026-12-23). Updating keeps every
   file on the drive.
   1. Download the UF2 file: its link is the `"url"` under `"firmware"` in
      `Chapter_9\tools\golden.json`.
   2. Put the board in its bootloader: **hold BOOT** (the blue button on the
      back), **press and let go of RESET** (red), then let go of BOOT. The
      CIRCUITPY drive goes away and a drive named **RP2350** appears. No
      buttons? Over serial (below), press Ctrl-C, then Enter to get the `>>>`
      prompt, and type
      `import microcontroller; microcontroller.on_next_reset(microcontroller.RunMode.UF2); microcontroller.reset()`.
      That works in safe mode too.
   3. Copy the `.uf2` file onto the RP2350 drive (drag it in File Explorer).
      The board restarts by itself when the copy finishes; CIRCUITPY comes back,
      perhaps with a different letter. `boot_out.txt` now says 11.0.0. If
      Windows says the copy didn't finish, that's the board restarting: check
      `boot_out.txt`. (On Linux, run `sync` after the copy, so the whole file
      is written before the board restarts.)

5. **Deploy the game:**

   ```
   py Chapter_9\tools\deploy.py
   ```

   (No `py`? Use `python` instead. Or run `Chapter_9\tools\deploy.cmd`, which
   picks whichever you have.) It finds the CIRCUITPY drive and starts with a line
   naming the board, such as `deploy: board ws-07: Adafruit CircuitPython 11.0.0 on
   ...`. It ends with `checked: the board's game files and art match the repo`
   and `done`. If it can't find the drive, name it: `py Chapter_9\tools\deploy.py D:\`.

6. **Wait a few seconds, then press RESET** (red). The ornament shows its
   gift tag, then the title with the new version bottom right (`v1.3, cp11`).

If something goes wrong:

- **"no CIRCUITPY drive found":** the board isn't plugged in, the cable only
  charges, or the board is in its bootloader (an RP2350 drive): press RESET.
- **"several CIRCUITPY drives":** unplug the other boards, or name the drive.
- **"isn't a CircuitPython drive":** the name given isn't the board's drive.
  Use the drive letter itself, `D:\`, not a folder on it.
- **A WARNING about missing libraries:** the board was never fully set up (see
  [One-time setup](#one-time-setup)). Ask Chris.
- **The screen stays dark, even after RESET or a charge:** the board may be in
  **safe mode**, which doesn't run the game. Its serial output (below) says
  `safe mode` and the reason; press Enter there if it shows nothing. ws-2, on
  the 11.0.0 beta, did this on every start (`HARD_FAULT`, 2026-12-23), and
  updating to 11.0.0 (step 4) fixed it. Plugging it into a charger doesn't
  restart a board that has a battery: press RESET.

**Helping with an AI assistant?** Point it at this section. The short version:
on Windows use `deploy.py` (not `deploy.sh`, which is a bash wrapper for Macs);
the drive is a letter like `D:\`, not `/Volumes/CIRCUITPY`; nothing needs
installing; and nothing on the board needs editing by hand.

## What you should see

1. Boot → the **Living Room**: the tree with five presents under it, one per
   critter. After the `9 PM` caption, Chirpy's escape plays (tap to skip ahead):
   her red box rattles, a close-up, `POP!`, eyes over the rim, `CHIRPY!`, and
   she bolts out of the tipped box toward the Dining Room. Then `CHIRPY ESCAPED!`
   and her clue. Green pulsing dots on the edges open this episode (right →
   Dining Room, up → Hallway), dim dots on the rest. A box tipped over is a
   critter that's out; a critter sitting on its box is home.
2. **Tap toward an edge** (anywhere outside the middle 120px circle: the ring is
   split into four slices along the diagonals), or **swipe anywhere**, to move. A
   swipe drags the world, like on a watch: swipe left to go right. Touching a dot's zone snaps it gold (live exit) or red (blocked). A closed
   exit shows a reason in a caption (left: "brr! too cold out there"); no exit at
   all gets a `BONK!` burst and a shake. **While a caption or burst is up, a tap
   anywhere only moves it along**: it never walks you out of the room.
3. **Play episode 1 by tapping the things in the middle of the screen.** The room
   name is at the top:
   - Right three times → Sun Porch: Chirpy, small, peeks over a potted plant,
     which rustles. Tap her: she jumps out, pops to full size, lands beside the
     plant and dances under a `FOUND!` up top, then a thought bubble of the yarn
     she wants, and the stuck door up from the Dining Room creaks open.
   - Left twice → Dining Room, up → Sewing Nook: the yarn bobs in the middle. Tap
     it, and its icon moves to the bottom left: you're holding it.
   - Down, right, right → Sun Porch: tap Chirpy again (hearts), and she hops
     along in the bottom right as you go.
   - Back left three times to the tree, where she curls up on the rug. The next
     critter escapes straight away; the dog, robot and squirrel come in a random
     order, then the reindeer. After that the whole map opens (the real finale is
     `cd-342.6`).
4. **Leave it alone, set down or hung, for ~30s** → the ornament scene
   (tree, star, snow). **Touch it** → back to the game, where you left off; that
   first touch only wakes it, it doesn't also move you.
5. Ornament still for 5 min, or handled but untouched in the game for 2 min →
   backlight off; touch wakes it.

To check how screens look without deploying, `/usr/bin/python3
Chapter_9/tools/preview.py` renders them to `Chapter_9/preview/*.png` (`contact.png`
shows them all), using the game's real view code (`cd-342.25`).

## Serial output

The board prints what it's doing over USB serial. To read it:

- **Mac:** `screen /dev/tty.usbmodem*`, and to quit, `Ctrl-A` then `k`.
- **Linux:** `python3 -m serial.tools.miniterm /dev/serial/by-id/*RP2350* 115200`
  (needs `pip install pyserial`, or `apt install python3-serial`), or
  `screen` the same port.
- **Windows:** install pyserial once (`py -m pip install pyserial`), find the
  board's port with `py -m serial.tools.list_ports` (a `COM` number), then run
  `py -m serial.tools.miniterm COM5 115200` with that number. To quit, press
  `Ctrl-]`. PuTTY or Thonny work too.

`Ctrl-C` stops the game and gives a `>>>` prompt; `Ctrl-D` restarts it.

It prints `Ch9 ready -- v1.3 on 11.0.0  start: ... player=... free=N` at
boot, `moved <dir> -> <room>` on each move, `tap in <room>: [...]` on each
center tap, and a stats line every 10s: longest stalls in ms, IMU errors, touch
connects/drops. `bus rebuild` lines mean the touch chip locked the I2C bus and
the game recovered (`cd-342.16`); idle hitches of 0.5–2.5s are that. Timeouts
live in `game/modes.py` (`DEFAULT_IDLE_TIMEOUT`) and `game/app.py`
(`_INTERACTIVE_BLANK_TIMEOUT`, `_ORNAMENT_BLANK_TIMEOUT`) — all first guesses
awaiting on-device feel-testing (`cd-342.7`).

## Naming a board

To end the game with `MERRY CHRISTMAS,` then the player's name, add this to the
board's `settings.toml`, which deploys otherwise leave alone:

```
PLAYER = "Sam"
```

Use letters, digits and `! ' , . ?` only, since the comic fonts have nothing else.
Anything else draws as a gap. Without it, the game says `MERRY CHRISTMAS!`.

The name also goes on a gift tag shown before the title (`game/gift_tag.py`,
`cd-342.44`): `FOR <PLAYER>, FROM CHRIS` on wrapping paper, for 10 s or
until a tap. Set `TAG_SECONDS = "5"` in `settings.toml` to change how long. Reset a board to see whose it is. There are 10 looks (paper, ribbon
and tag colours), and every reset moves on to the next one. The counter is the
last byte of the board's nvm, just past the drain log's records. Each board
starts the cycle at its own `DEVICE_ID` number, so boards reset side by side
differ. Serial prints `tag up 2.5s, turn N (paper)` at start-up. The tag turns a
hyphen into a space and drops any other character the fonts lack. Without
`PLAYER`, there's no tag.

**Recipients stay out of git.** Keep the list of who gets which board in
`Chapter_9/units/recipients.local.json`. `*.local.json` is gitignored, so the
file never reaches the public repo. Don't put the names in beads either, since
its history can be pushed.

## Clue difficulty

How much the room clues help (`cd-342.40`). Add this to `settings.toml` and reset:

```
DIFFICULTY = "medium"
```

| value | on entering a room |
|---|---|
| `easy` | the clue says which edge to tap: `PAW PRINTS! TAP THE BOTTOM EDGE` |
| `medium` *(default)* | only in a room next to the critter's: you hear it, one word (`WOOF!`) in a balloon by the way in. Tap the middle to listen again. Lures make no sound |
| `hard` | nothing: find your own way |

Every level keeps the story lines: the critter's habit after it escapes (`LOVES
THE SNOW!`), why a way is shut, what a lure room says, and what a found critter wants. Leaving the key out,
or a value that isn't one of these, means `medium`. The start-up line shows
`clues=medium`.

## Review mode: every room open

Each episode opens only part of the house (`doc/EPISODES.md`), so some rooms
can't be reached for most of the game. To walk round every room, for example to
look at an art set, add this to the board's `settings.toml` and reset:

```
OPEN_ALL_ROOMS = "1"
```

The story still runs, but no door is shut. The start-up line shows
`OPEN_ALL_ROOMS` while it's on. Take it out for real play, and never put it on a
gift unit.

## Review mode: straight to the finale

To try the finale (`doc/EPISODES.md` §6) without playing all five episodes
first, add this and reset:

```
FINALE_NOW = "1"
```

The game starts with every critter already home, and the first tap past the
title sets off the burst. The start-up line shows `FINALE_NOW` while it's on.
Same rule: take it out for real play, never on a gift unit.

`POSTGAME_NOW = "1"` goes one step further, past the ending to the post-game
(`cd-342.54`, `doc/EPISODES.md` §6a): the first tap past the title says KEEP
EXPLORING, and presents are hidden around the house. It wins over
`FINALE_NOW`. Same rule again.

## Diagnostic: the touch log

To see why a tap or swipe didn't do what you meant, add this and reset:

```
TOUCH_LOG = "1"
```

Every stroke then prints a line on the serial console: where the finger went down
and up, how long, how many readings the touch chip gave, and what the game did
with it (a move, a centre tap, a caption moved on, a cutscene beat). The 10s
stats line adds how many reads the chip refused. See `game/touch_log.py`.

## Two boards

With two boards plugged in, a Mac mounts the second as `CIRCUITPY 1`, and Windows
gives it the next drive letter. Which is which depends on plug-in order. `deploy.py`
won't guess: check `DEVICE_ID` in each drive's `settings.toml` and pass the
drive (`/Volumes/CIRCUITPY 1`, or `E:\`).
