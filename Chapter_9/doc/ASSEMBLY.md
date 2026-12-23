# Chapter 9 — Building a Christmas Critters ornament

How one gift ornament goes together: a Waveshare round touch-screen board, a
350 mAh battery, a 3D-printed backplate with a hanger loop, and two small
push-rods that reach the board's BOOT and RESET buttons. Then the game goes on
with one command. Photos are in [`../pics/`](../pics/).

![Everything for one ornament](../pics/parts-kit.jpg)

## What you need

| part | notes |
|---|---|
| **Waveshare RP2350-Touch-LCD-1.28** | the box says RP2350-Touch-LCD-1.28-B, SKU 29075 |
| **Adafruit 4237** battery | 3.7 V 350 mAh LiPo; comes with a JST-PH plug |
| **Adafruit 3922** cable | PicoBlade 1.25 mm, the plug the board's BAT socket takes |
| **Printed backplate** | [`../cad/ornament_backplate.stl`](../cad/ornament_backplate.stl) |
| **Two button extenders** | [`../cad/button_extender_ornament.stl`](../cad/button_extender_ornament.stl), the same rod twice |
| **Hanger** | a length of hook-up wire (Adafruit 1311); string or an ornament hook works too |

Tools: a small Phillips screwdriver, wire cutters, and what you need to splice
two wires (solder and heat-shrink). A multimeter, to check the battery's
polarity before it goes near the board.

From the box you **keep** the board and its four backplate screws. You **don't
use** the stock backplate, the colored jumper cable, or the packaging.

![Left: not used. Right: used](../pics/parts-unused-and-used.jpg)

## 1. Print the backplate and button extenders

- **Backplate:** `ornament_backplate.stl`, back face down, no supports. A sliced
  Bambu Studio project is in [`../cad/backplate_ornament.3mf`](../cad/backplate_ornament.3mf).
- **Button extenders:** `button_extender_ornament.stl` has both rods. Flat side
  down, no supports.

The prints here are Bambu Lab PLA: Galaxy purple and green, Sparkle Crimson
Red and Classic Gold, and Basic gold and silver; any color works. The design
notes are in [`../cad/README.md`](../cad/README.md).

![Backplates in six colors, outside and inside](../pics/backplate-colors.jpg)

## 2. Make the battery

The board's BAT socket is a PicoBlade 1.25 mm; the 4237 battery comes with a
larger JST-PH plug. Cut the JST-PH plug off the battery and splice its leads to
the 3922 cable **straight through: red to red, black to black**. No wire swap
with these two parts. Insulate each joint with heat-shrink.

![The two Adafruit parts, and a finished battery above them](../pics/battery-splice-parts.jpg)

> **Check polarity before the first plug-in.** Put a meter on the new plug and
> make sure + lands where the board's BAT socket expects it. Reversed polarity
> can destroy the board. **Don't use Adafruit 4720** as-is: it fits the BAT
> socket but its wires are reversed.

Keep sharp points and screw tips away from the battery's pouch.

## 3. Unbox the board and take off the stock backplate

![The box, the jumper cable, the board in its bag](../pics/unboxing-box-cable-bag.jpg)

![The board unpacked](../pics/unboxing-unpacked.jpg)

The back is held on by four small Phillips screws. Take them out and **keep
them**: they hold on the new backplate. Under it are the BOOT and RESET buttons,
the BAT socket, and the USB-C port.

![The stock backplate and its four screws](../pics/stock-backplate-screws.jpg)

![Stock backplate off: BOOT, RESET, BAT, USB-C](../pics/stock-backplate-off.jpg)

## 4. Plug in the battery; fit the button extenders

Plug the battery into the BAT socket. A new board powers up into Waveshare's
factory demo: motion-sensor numbers and a battery voltage. The Chinese line at
the top means "long-press the screen to exit". It's a quick check that the board
and battery work.

Push the two button extenders into the tubes in the printed backplate. We
recommend printing them **red for RESET** and **blue for BOOT** (R for Reset, B
for Boot), as in the photos: the user guide tells people to press the red one if
it freezes.

![Battery plugged in; extenders in the backplate](../pics/battery-in-extenders-in.jpg)

![The factory demo on first power-up](../pics/factory-demo.jpg)

## 5. Add the hanger

Thread the wire through the two holes at the top of the backplate (by the
notch), from outside to inside, and twist the ends together a few times inside
so the loop can't pull out. String, ribbon, or an ordinary ornament hook
through the same holes works too.

![Wire, cutters, and the parts so far](../pics/hanger-wire-and-cutters.jpg)

![Wire through the two holes](../pics/hanger-wire-through-holes.jpg)

![Ends twisted inside](../pics/hanger-wire-twisted.jpg)

## 6. Close it up

This is the fiddly part: the battery only just fits inside the backplate, and
it takes some trial and error to find a way it goes in.

1. Fold the battery over onto the back of the board.
2. Hold the backplate over it, its notch lined up with the board's, and try the
   battery in different positions (turned, flipped, shifted) until the backplate
   sits down flat all the way round. **Don't force it:** if the backplate rocks
   or won't seat, the battery is sitting on something, so try another way.
3. Watch the wires as it closes: none should be pinched under the rim, a screw
   post, or the button extenders, and the battery's pouch shouldn't sit on a
   sharp point.
4. Put the four stock screws back in, snug but not tight.
5. Press each extender: each should click its button. If one doesn't, the
   battery or a wire is in its way.

![Assembled, still on the factory demo](../pics/assembled-factory-demo.jpg)

## 7. Put the game on it

This works before or after step 6. Leaving the backplate off until last lets
whoever gets the ornament pick its color.

One command flashes CircuitPython, installs the libraries and settings, copies
the game, and checks the board (`cd-342.32`). The firmware and libraries every
ornament gets are in [`../tools/golden.json`](../tools/golden.json):
CircuitPython 11.0.0 with light sleep on, chosen for battery life
(`cd-342.43`; 11.0.0 replaced 11.0.0-beta.0 on 2026-12-10, `cd-342.30`).

1. Plug in the board. Other CircuitPython boards can stay plugged in (the script
   tells them apart by which drive and port are new), but one at a time is simplest.
2. A new board: **hold BOOT** while you plug in USB-C, so the RP2350 drive
   appears: the blue extender if the backplate is on, the button itself if
   it's still open. You only do this once. A board already running
   CircuitPython: just plug it in and add `--port`.
3. Run, with the ornament's id, battery and player name:

   ```bash
   /usr/bin/python3 Chapter_9/tools/provision.py --id ws-NN \
       --battery-product gift-350 --battery-mah 350 --player NAME [--art-set drawn]
   ```

On Windows it's `py Chapter_9\tools\provision.py ...`, after `py -m pip install
pyserial`. `--port` is then a `COM` port (`doc/DEPLOY.md`, Serial output). It
finds the board's drives by name there too, but so far it has only been run on
a Mac.

It ends with `ws-NN is provisioned`, and saves the board's hardware fingerprint
to `Chapter_9/units/ws-NN.json`. The ornament shows a gift tag with the player's
name, then the title: the board's id bottom left, the game and CircuitPython
version bottom right.

![The title screen, hanger up](../pics/title-screen-with-hanger.jpg)

![The title screen up close](../pics/title-screen-closeup.jpg)

## 8. Charge it and try it on battery

Charge over USB-C from any USB charger; the board charges the battery itself.
New batteries arrive part-charged, so give it an hour or two. Then unplug it,
leave it still for a few minutes so it goes to sleep, and pick it up: it should
wake into the game. A full charge lasts about two and a half days hanging on the
tree (65 hours measured, `cd-342.30`), less with a lot of play.
