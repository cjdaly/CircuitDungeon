# Chapter 10 — the boards

Chapter 10 moves beyond the one board Chapter 9 was built for, the
[Waveshare RP2350-Touch-LCD-1.28](https://www.waveshare.com/rp2350-touch-lcd-1.28.htm).
Eight more Waveshare display boards were ordered on 2026-12-02. All of them run
CircuitPython, but they have different chips, screen sizes and shapes, touch
controllers and sensors. Two more RP2350-Touch-LCD-1.28-B boards came in the
same order. This page collects what each new board is, from its circuitpython.org page,
the CircuitPython board definition (`ports/espressif/boards/<id>/`) and
Waveshare's docs. It was checked on 2026-12-06, before the boards arrived:
see [Still to check](#still-to-check). The order arrived on 2026-12-13 (photos
below). A **second order** followed the same day: an ESP32-S3-Touch-LCD-2.8, two
ESP32-S3-Touch-AMOLED-2.41s and a second AMOLED-1.75. Work on Chapter 10 is
tracked in beads under the epic `cd-qmo` (label `ch10`).

**Photos:** [`../pics/`](../pics/), one set per board from the unboxings on
2026-12-13 (first order) and 2026-12-24 (second order). Each file starts
with the SKU on its box, e.g. `sku30697_lcd-2-1b-front-closeup.jpg`;
`all-eight-boxes.jpg` shows the whole first order.

## Focus: the ESP32-S3 boards, Bluetooth and Wi-Fi

Chapter 10 explores **Bluetooth and Wi-Fi**, which the RP2350 board doesn't
have. It works with the ESP32-S3 boards: the AMOLED-1.75, LCD-2.1 / 2.1B,
LCD-2, LCD-1.69 and LCD-1.47 from the first order, and the LCD-2.8 and
AMOLED-2.41 from the second (every row of [Specs](#specs) but the C5 and the
RP2350). They share the same chip, memory and radio, and all have touch
screens.

The **ESP32-C5-LCD-1.47 is ruled out** (2026-12-06): no touch, no PSRAM and only
4 MB of flash. It stays on this page for reference.

## At a glance

| board (as ordered) | CircuitPython board id | chip | screen | touch | motion sensor |
|---|---|---|---|---|---|
| ESP32-S3-Touch-AMOLED-1.75-B | [`waveshare_esp32_s3_amoled_175`](https://circuitpython.org/board/waveshare_esp32_s3_amoled_175/) | ESP32-S3R8 | 1.75" **round AMOLED**, 466×466 | CST9217 | QMI8658 |
| ESP32-S3-Touch-LCD-2.1 | [`waveshare_esp32_s3_touch_lcd_2_1`](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_2_1/) | ESP32-S3R8 | 2.1" **round** IPS, 480×480 | CST820 | QMI8658 |
| ESP32-S3-Touch-LCD-2.1B | the same as the 2.1 | ESP32-S3R8 | the same, under curved (2.5D) glass | CST820 | QMI8658 |
| ESP32-S3-Touch-LCD-2-C | [`waveshare_esp32_s3_touch_lcd_2`](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_2/) | ESP32-S3R8 | 2" IPS, 240×320 | CST816D | QMI8658 |
| ESP32-S3-Touch-LCD-1.69 | [`waveshare_esp32_s3_touch_lcd_1_69`](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_1_69/) | ESP32-S3 | 1.69" IPS, 240×280 (rounded corners) | CST816T | QMI8658C |
| ESP32-S3-Touch-LCD-1.47 | [`waveshare_esp32_s3_touch_lcd_1_47`](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_1_47/) | ESP32-S3R8 | 1.47" IPS, 172×320 | AXS5106L | — |
| ESP32-S3-Touch-LCD-1.47-M | the same as the 1.47 | ESP32-S3R8 | the same | AXS5106L | — |
| ESP32-S3-Touch-LCD-2.8 (2nd order) | [`waveshare_esp32_s3_touch_lcd_2_8`](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_2_8/) | ESP32-S3R8 | 2.8" IPS, 240×320 | CST328 (to confirm) | QMI8658 |
| ESP32-S3-Touch-AMOLED-2.41 and -B (2nd order) | [`waveshare_esp32_s3_amoled_241`](https://circuitpython.org/board/waveshare_esp32_s3_amoled_241/) | ESP32-S3R8 | 2.41" **AMOLED**, 600×450 (landscape) | FT6336 | QMI8658 |
| ESP32-C5-LCD-1.47-M | [`waveshare_esp32_c5_lcd_1_47`](https://circuitpython.org/board/waveshare_esp32_c5_lcd_1_47/) | **ESP32-C5** (RISC-V) | 1.47" TFT, 172×320 | **none** | — |
| *for comparison:* RP2350-Touch-LCD-1.28 (Ch 8, 9) | [`waveshare_rp2350_touch_lcd_1_28`](https://circuitpython.org/board/waveshare_rp2350_touch_lcd_1_28/) | RP2350 | 1.28" **round** IPS, 240×240 | CST816S | QMI8658 |

Every new board has Wi-Fi and Bluetooth LE, a USB-C port with native USB (the
CIRCUITPY drive and REPL), and a screen CircuitPython sets up at start-up as
`board.DISPLAY`.

## Specs

| board | CPU | SRAM | PSRAM | flash | Wi-Fi | Bluetooth | battery charging | microSD | RTC | also |
|---|---|---|---|---|---|---|---|---|---|---|
| AMOLED-1.75 | 2× Xtensa LX7, 240 MHz | 512 KB | 8 MB | 16 MB | 2.4 GHz, 802.11 b/g/n | 5 LE | yes (AXP2101) | yes | yes | speaker, 2 mics, PWR button |
| LCD-2.1 / 2.1B | 2× Xtensa LX7, 240 MHz | 512 KB | 8 MB | 16 MB | 2.4 GHz, 802.11 b/g/n | 5 LE | yes, voltage sense | yes | yes | buzzer, 2nd USB-C (UART) |
| LCD-2 | 2× Xtensa LX7, 240 MHz | 512 KB | 8 MB | 16 MB | 2.4 GHz, 802.11 b/g/n | 5 LE | yes (ETA6098) | yes | — | camera port, 22 GPIO |
| LCD-1.69 | 2× Xtensa LX7, 240 MHz | 512 KB | 8 MB | 16 MB | 2.4 GHz, 802.11 b/g/n | 5 LE | yes (ETA6098), voltage sense | — | yes | buzzer, PWR button |
| LCD-1.47 (S3) | 2× Xtensa LX7, 240 MHz | 512 KB | 8 MB | 16 MB | 2.4 GHz, 802.11 b/g/n | 5 LE | **none** (no battery header) | yes | — | |
| LCD-2.8 | 2× Xtensa LX7, 240 MHz | 512 KB | 8 MB | 16 MB | 2.4 GHz, 802.11 b/g/n | 5 LE | yes, voltage sense | yes | yes | speaker (I2S), battery power key |
| AMOLED-2.41 | 2× Xtensa LX7, 240 MHz | 512 KB | 8 MB | 16 MB | 2.4 GHz, 802.11 b/g/n | 5 LE | yes, voltage sense | yes | yes | PWR button; no audio |
| C5 LCD-1.47 | 1× RISC-V, 240 MHz, + a low-power RISC-V core | 384 KB (+ 16 KB low-power) | **none** | **4 MB** | **2.4 + 5 GHz, Wi-Fi 6** | 5 LE; also Zigbee / Thread | — | yes | — | RGB LED |
| *RP2350 LCD-1.28 (Ch 9)* | 2× Arm Cortex-M33, 150 MHz | 520 KB | none | 16 MB | — | — | yes | — | — | |

SRAM is the chip's own memory; PSRAM is the extra memory chip beside it, which
CircuitPython adds to its heap, so on the ESP32-S3 boards most of the game's
objects and bitmaps live in the 8 MB. Flash holds CircuitPython and the
CIRCUITPY drive.

## Bluetooth and Wi-Fi in CircuitPython (ESP32-S3)

What CircuitPython's ESP32-S3 port turns on (`ports/espressif/mpconfigport.mk`,
2026-12-06), and so what Chapter 10 has to work with:

- **Wi-Fi:** `wifi` (join a network, or be an access point), `socketpool`,
  `ssl` and `mdns`; with the libraries, `adafruit_requests` (HTTP),
  `adafruit_minimqtt` (MQTT) and `adafruit_httpserver` (serve pages). A
  `CIRCUITPY_WIFI_SSID` in settings.toml also starts the web workflow: the
  board's files and REPL in a browser.
- **ESP-NOW:** `espnow`, short messages straight from board to board over the
  Wi-Fi radio, with no router or pairing.
- **Bluetooth LE:** native `_bleio`, with `adafruit_ble` on top: advertising,
  scanning, and connections (e.g. the UART service to a phone app). The BLE
  file and serial services let a phone reach the board's files and REPL.

To find out on the boards: how much heap each one costs, how they share the
one radio (Wi-Fi and BLE at once), and what they draw from a battery.

## CircuitPython builds (2026-12-06)

| board id | releases with a build |
|---|---|
| `waveshare_esp32_s3_amoled_175` | 11.0.0 (2026-12-13; on 2026-12-06 there were only nightly builds) |
| `waveshare_esp32_s3_touch_lcd_2_8` | 11.0.0-beta.0, 11.0.0 (checked 2026-12-13) |
| `waveshare_esp32_s3_amoled_241` | 11.0.0-beta.0, 11.0.0 (checked 2026-12-13) |
| `waveshare_esp32_s3_touch_lcd_2_1` | 11.0.0-beta.0 |
| `waveshare_esp32_s3_touch_lcd_2` | 10.3.2, 11.0.0-beta.0 |
| `waveshare_esp32_s3_touch_lcd_1_69` | 11.0.0-beta.0 |
| `waveshare_esp32_s3_touch_lcd_1_47` | 10.3.2, 11.0.0-beta.0 |
| `waveshare_esp32_c5_lcd_1_47` | 11.0.0-beta.0 |
| `waveshare_rp2350_touch_lcd_1_28` | 10.3.2, 11.0.0-beta.0 (Ch 9's gift units run beta.0) |

So CircuitPython 11 is the common ground, as in Chapter 9. The rows without a
date are as checked on 2026-12-06.

## Each board

### ESP32-S3-Touch-AMOLED-1.75 (ordered: -B)

[circuitpython.org](https://circuitpython.org/board/waveshare_esp32_s3_amoled_175/) ·
[Waveshare](https://www.waveshare.com/esp32-s3-touch-amoled-1.75.htm) ·
[docs](https://docs.waveshare.com/ESP32-S3-Touch-AMOLED-1.75)

- ESP32-S3R8: 8 MB octal PSRAM, 16 MB flash.
- 1.75" round AMOLED, 466×466, CO5300 controller over QSPI. AMOLED: real blacks,
  and black pixels draw no power.
- Touch: CST9217 (I2C 0x5A). Not the CST8xx family, so it needs a new driver.
- AXP2101 power-management chip (I2C 0x34): Li-ion charging, battery on an
  MX1.25 plug, and the power rails.
- QMI8658 IMU, PCF85063 RTC, microSD.
- Audio: ES8311 codec + speaker amp; ES7210 with two microphones (echo
  cancellation).
- PWR and BOOT side buttons; 8-pin 2.54 mm header.
- Waveshare SKUs: **31261 (plain, 2nd order)**, **31262 (-B, 1st order): the
  standard version with a protective case**, 31264 (-G, with a GPS module). A
  metal-cased sibling, the 1.75C, has its own board id
  (`waveshare_esp32_s3_amoled_175c`, 32 MB flash).
- In the box (-B, photos `sku31262_*`): the board already fitted in its
  protective case, and the speaker in a separate bag.
- In the box (plain 31261, photos `sku31261_*`, arrived 2026-12-24): the bare
  board, no case, and the same speaker in its own bag, plus a clear plastic
  box with a printed card. The 8-pin header is a female socket strip, already
  soldered on. The back is marked BAT and SPK at the two plugs, and PWR and
  BOOT at the side buttons.

### ESP32-S3-Touch-LCD-2.1 and 2.1B

[circuitpython.org](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_2_1/) ·
[Waveshare](https://www.waveshare.com/esp32-s3-touch-lcd-2.1.htm) ·
[docs](https://docs.waveshare.com/ESP32-S3-Touch-LCD-2.1)

- ESP32-S3R8: 8 MB PSRAM, 16 MB flash.
- 2.1" round IPS, 480×480, ST7701S over a 16-bit RGB bus (the framebuffer
  lives in PSRAM), PWM backlight.
- Touch: CST820, with gestures (I2C).
- QMI8658 IMU, PCF85063 RTC, microSD, buzzer.
- TCA9554 I/O expander for the display and touch resets, SD select and the
  buzzer (`board.EXIO_*`).
- 3.7 V Li-ion header with charging; battery voltage sense.
- Two USB-C ports: native USB (CircuitPython) and a CH343 USB-UART.
- **2.1** (SKU 28169) has a flat touch panel; **2.1B** (SKU 30697) a curved 2.5D
  one. Same electronics, same firmware.
- In the box (photos `sku28169_*`, `sku30697_*`): the board and **three
  separate jumper cables**. The 2.1's board is marked **Rev2.0**; the 2.1B's
  marking is too small to read in the photos.
- Both boxes hold the same three cables (`sku28169-30697_three-cables.jpg`).
  Each has a small white plug at one end and loose female jumper sockets at
  the other: a 12-wire one and two 4-wire ones. The 4-wire ones look made
  for the sockets marked **I2C** and **UART** on the back of the board
  (`sku28169_lcd-2-1-back-with-three-cables.jpg`); not tried yet.

### ESP32-S3-Touch-LCD-2 (ordered: -C)

[circuitpython.org](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_2/) ·
[Waveshare](https://www.waveshare.com/esp32-s3-touch-lcd-2.htm) ·
[docs](https://docs.waveshare.com/ESP32-S3-Touch-LCD-2)

- ESP32-S3R8: 8 MB PSRAM, 16 MB flash.
- 2" IPS, 240×320, ST7789T3 over SPI.
- Touch: CST816D (I2C).
- QMI8658 IMU (QMI8658C on the first hardware revision), microSD.
- 3.7 V MX1.25 Li-ion header; ETA6098 charger. The newer revision adds
  reverse-battery protection and charge-status detection.
- Camera connector (OV2640 / OV5640), 22 GPIOs.
- SKUs: 29667 (plain), **29668 (-C, ordered)**. **-C adds a camera:** an
  OV5640 module in its own bag (SKU 29456, "ESP32 OV5640 Camera"), seen in
  the photos (`sku29668_*`).

### ESP32-S3-Touch-LCD-1.69

[circuitpython.org](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_1_69/) ·
[Waveshare](https://www.waveshare.com/esp32-s3-touch-lcd-1.69.htm) ·
[docs](https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.69)

- ESP32-S3: 8 MB PSRAM, 16 MB flash. Watch-sized.
- 1.69" IPS, 240×280, ST7789V2 over SPI, PWM backlight.
- Touch: CST816T, with gestures (I2C 0x15, the same address as Ch 9's CST816S).
- QMI8658C IMU (0x6B), PCF85063A RTC (0x51) with its own backup-battery header.
- ETA6098 charger, MX1.25 battery plug, battery voltage sense.
- Buzzer; BOOT and RST buttons; a PWR key with a power-hold circuit. The
  CircuitPython build holds the power on itself, so it runs from the battery;
  `board.PWR_BUTTON` reads the key.

### ESP32-S3-Touch-LCD-1.47 and 1.47-M

[circuitpython.org](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_1_47/) ·
[Waveshare](https://www.waveshare.com/esp32-s3-touch-lcd-1.47.htm) ·
[docs](https://docs.waveshare.com/ESP32-S3-Touch-LCD-1.47)

- ESP32-S3R8: 8 MB PSRAM, 16 MB flash.
- 1.47" IPS, 172×320, JD9853 controller.
- Touch: AXS5106L, on its own I2C bus (`board.TOUCH_I2C`, with `TOUCH_RST`
  and `TOUCH_IRQ`). Not the CST8xx family, so it needs a new driver.
- No IMU listed. microSD.
- **No battery header:** Waveshare's docs and the CircuitPython pin list
  mention none (circuitpython.org's "Battery Charging" looks like a mistake).
  USB power only, unless we add a charger board. Check on the board.
- SKUs: 31202 (plain), 31199 (-M). One of each was ordered. **-M has its pin
  headers already soldered on**; the plain 1.47 comes with two loose header
  strips (photos `sku31199_*`, `sku31202_*`).

### ESP32-S3-Touch-LCD-2.8 (2nd order)

[circuitpython.org](https://circuitpython.org/board/waveshare_esp32_s3_touch_lcd_2_8/) ·
[Waveshare](https://www.waveshare.com/esp32-s3-touch-lcd-2.8.htm) ·
[docs](https://docs.waveshare.com/ESP32-S3-Touch-LCD-2.8)

- ESP32-S3R8: 8 MB octal PSRAM, 16 MB flash.
- 2.8" IPS, 240×320, ST7789 over SPI (the same resolution as the LCD-2).
- Touch: **CST328** per circuitpython.org, 5-point, I2C (`board.TP_*`).
  Waveshare's page may say CST3530: check on the board. Not the CST8xx
  family, so it needs a new driver.
- QMI8658 IMU (on its own I2C pins, `board.IMU_*`), PCF85063 RTC with a
  backup-battery header, microSD.
- Speaker over I2S. Waveshare's page says PCM5101, but the chip on the board
  reads **PCM5102A**. The board has a stereo speaker plug (L and R) and a
  volume knob.
- MX1.25 battery header with charging; battery voltage sense (`BAT_ADC`) and a
  battery power key with a power-hold line (`KEY_BAT`, `BAT_CONTROL`), like the
  1.69's.
- SKU **27690** (with touch, ordered). There is also a version without touch,
  the ESP32-S3-LCD-2.8.
- In the box (photos `sku27690_*`, arrived 2026-12-24): the board, **two
  speakers** wired to one plug, a clear plastic storage box lined with foam,
  and three cables that look the same as the LCD-2.1's (a 12-wire one and two
  4-wire ones, see `sku28169-30697_three-cables.jpg`).
- The board is marked **Rev1.1** and has a "V2" sticker. On the back:
  - a 12-pin socket on the top edge marked GND, VBUS, D-, D+, GND, 3V3, SCL,
    SDA, TXD, RXD, IO18, IO15;
  - 4-pin I2C (GND, 3V3, SDA, SCL) and UART (GND, 3V3, TXD, RXD) sockets;
  - BAT, RTC and Speaker plugs along the bottom edge;
  - BAT_PWR, RESET and BOOT buttons.
- None of the chips in the photos is marked as the touch chip, so CST328 or
  CST3530 is still to check.

### ESP32-S3-Touch-AMOLED-2.41 and -B (2nd order)

[circuitpython.org](https://circuitpython.org/board/waveshare_esp32_s3_amoled_241/) ·
[Waveshare](https://www.waveshare.com/esp32-s3-touch-amoled-2.41.htm) ·
[docs](https://docs.waveshare.com/ESP32-S3-Touch-AMOLED-2.41)

- ESP32-S3R8: 8 MB octal PSRAM, 16 MB flash.
- 2.41" AMOLED, **600×450, landscape**, RM690B0 controller over QSPI: the
  biggest screen in the set. One full 16-bit frame is about 540 KB, more than
  all of the chip's SRAM, so it lives in PSRAM.
- Touch: **FT6336** (I2C, `board.TP_*`), which Adafruit's
  `adafruit_focaltouch` library covers.
- QMI8658 IMU, PCF85063 RTC with a backup-battery header, microSD (SDIO), an
  I/O expander (`board.EXIO_*`).
- MX1.25 battery header with charging, battery voltage sense (`BAT_ADC`),
  `KEY_BAT` / `BAT_CONTROL`; PWR and BOOT buttons. No audio.
- SKUs: **30563 (plain) and 30589 (-B, with a protective case)**, one of each
  ordered. Same electronics, same firmware.
- In the boxes (photos `sku30563_*`, `sku30589_*`, arrived 2026-12-24): the
  board, two 4-wire cables (small white plug to female jumper sockets, like
  two of the LCD-2.1's three), and a clear foam-lined storage box. No speaker,
  as expected.
- The plain 30563 comes bare, marked **Rev2.0**. On the back:
  - a **2×17 female socket header** (34 pins) on the top edge;
  - RTC, I2C and UART sockets and the BAT plug along the bottom, with the
    USB-C port in the middle;
  - RST, BOOT and PWR buttons down the right side, and CHG and PWR lights.
- The -B 30589 comes fitted in a black case, with a "V2" sticker. The case's
  back is a printed **board card** with the pinout and the chips:
  - header, top row: G, 3V3, 3V3, 46, 45, 42, SCL, SDA, G, 3V3, RX, TX, EX7,
    EX6, EX5, G, BAT;
  - header, bottom row: G, 5V, 19, 20, 41, 40, 39, 38, 18, 8, 7, 6, 5, 4, 2,
    1, G;
  - I2C socket: GND, 3V3, SDA 47, SCL 48; UART socket: GND, 3V3, TX 43, RX 44;
  - chips: ETA6098 charger ("PMIC"), QMI8658 IMU, PCF85063 RTC, **TCA9554**
    I/O expander (EX5 to EX7 on the header), FT6336 touch, RM690B0 display;
    16 MB flash, 8 MB PSRAM. All as above.

### ESP32-C5-LCD-1.47 (ordered: -M) — ruled out

[circuitpython.org](https://circuitpython.org/board/waveshare_esp32_c5_lcd_1_47/) ·
[Waveshare](https://www.waveshare.com/esp32-c5-lcd-1.47.htm) ·
[docs](https://docs.waveshare.com/ESP32-C5-LCD-1.47)

- ESP32-C5 (ESP32-C5FH4): RISC-V, up to 240 MHz, plus a low-power RISC-V
  core. **4 MB flash and no PSRAM:** much tighter memory than the S3 boards.
- Dual-band Wi-Fi 6 (2.4 and 5 GHz), Bluetooth 5 LE, 802.15.4 (Zigbee, Thread).
- 1.47" TFT, 172×320, ST7789 over SPI. **No touch.**
- WS2812 RGB LED, microSD, BOOT and RESET buttons. No battery charger listed.
- SKUs: 34961 (plain), **34960 (-M, ordered): pre-soldered headers.**
  Breadboard-friendly.

## Batteries

**The plug is the same as Chapter 9's.** The AMOLED-1.75, LCD-2.1 / 2.1B, LCD-2,
LCD-1.69, LCD-2.8 and AMOLED-2.41 each have an **MX1.25 2-pin** battery header for a single 3.7 V
LiPo cell: Waveshare's name for Molex PicoBlade 1.25 mm (51021 housing), the
same as the RP2350 board's BAT socket. The **S3 LCD-1.47 has none.**

**The polarity may not be.** 2-pin 1.25 mm battery leads come wired both ways,
and Chapter 9 found that out: Adafruit 4720 (a pair of PicoBlade cables) fits
the RP2350 board's socket with its wires reversed. Reversed polarity can destroy a board. So for each
board, before the first battery:

1. Read + and − for the header from the board's silkscreen or Waveshare's
   schematic (docs page, Resources).
2. Put a meter on the battery's plug and check it matches.

**Where to get batteries** (checked 2026-12-07). The aim is batteries from a
reputable source that plug in **without soldering**, so nobody has to splice
leads as in Chapter 9. Adafruit, the first place to look for safe cells, sells
none with a PicoBlade plug: all of its LiPos end in a 2-pin JST-PH (2.0 mm)
plug. So the plan is **an unmodified Adafruit LiPo plus a short adapter cable**,
JST-PH socket to PicoBlade plug.

| option | what | notes |
|---|---|---|
| **Adafruit LiPo + Tinkersphere adapter** (first choice) | [Tinkersphere "JST PH to JST MX Cable Adapter"](https://tinkersphere.com/cables-wires/3544-jst-ph-to-jst-mx-cable-adapter.html): 2-pin JST-PH socket for the battery, 2-pin "JST MX" plug for the board. $4.95, New York shop | No soldering, and the battery stays as Adafruit ships it, so any capacity Adafruit sells works and batteries swap between boards. The listing gives **no pitch, wire colours or polarity**: buy one or two first, check the plug seats in a board's 1.25 mm socket, and meter it against the board. |
| **Adafruit LiPo + Tinytronics adapter** (fallback) | Tinytronics (Netherlands) 5 cm JST-PH to PicoBlade adapter, in two polarities: [Type A](https://www.tinytronics.nl/en/cables-and-connectors/cables-and-adapters/molex-compatible/li-po-adapter-cable-type-a-jst-ph-male-to-molex-picoblade-female-compatible-5cm) and [Type B](https://www.tinytronics.nl/en/cables-and-connectors/cables-and-adapters/molex-compatible/li-po-adapter-cable-type-b-jst-ph-male-to-molex-picoblade-female-compatible-5cm). About €0.80, rated 1 A | The same idea. The pages don't say which type is wired which way, so meter both. Shipping to the US not confirmed. |
| **Chapter 9's recipe** | an Adafruit LiPo (e.g. [4237](https://www.adafruit.com/product/4237), 350 mAh; [4236](https://www.adafruit.com/product/4236), 420 mAh) spliced to an Adafruit [3922](https://www.adafruit.com/product/3922) PicoBlade cable | Known to work, but takes soldering and heat-shrink. Straight through (red to red) is right for the RP2350 board ([`../../Chapter_9/doc/ASSEMBLY.md`](../../Chapter_9/doc/ASSEMBLY.md) step 2). |
| **EEMB cells with a 1.25 mm plug** | e.g. [EEMB 402535, 320 mAh](https://www.amazon.com/EEMB-402535-Rechargeable-Connector-Certified/dp/B08HD1N273), on Amazon | A real battery maker with UL certification (file MH20555), so better than unbranded cells. Polarity varies between listings: meter every batch. |
| **Generic "MX1.25 2-pin" LiPos** (Amazon and the like) | | Cheap and in many sizes, but unknown makers, and polarity and sizes vary from seller to seller. Not recommended. |

**Ruled out:**

- **The Pi Hut's PicoBlade LiPos** (PKCell, e.g. [500 mAh](https://thepihut.com/products/500mah-3-7v-lipo-battery-1-25mm-picoblade-connector)):
  The Pi Hut can't ship lithium batteries outside the UK. Loose cells go only to
  England and Wales.
- **Waveshare's own batteries:** only bundled with some boards (e.g. the
  AMOLED-1.75C), not sold on their own.
- **Adafruit 4720** is a pair of PicoBlade cables (a plug and a socket), not an
  adapter.
- **ReadyMadeRC's 1.25 mm PicoBlade-to-"JST" adapters:** the "JST" end isn't
  named, and in radio-control shops that usually means a larger plug than
  JST-PH.
- **SparkFun, Pololu, DFRobot, Seeed, Adafruit and DigiKey:** no ready-made
  JST-PH to PicoBlade adapter found, only cables with the same plug on both
  ends and loose parts for crimping one.

**If a plug's polarity is wrong**, it can be fixed without soldering: lift the
latch on the PicoBlade housing with a needle, slide the two pins out and swap
them. Meter it again afterwards.

**Or no batteries at all.** For a game at a table, a board can run from a USB-C
cable to a powered hub, or from a small USB power bank inside its case. The
LCD-1.47, with no battery header, needs one of these anyway.

**Size and capacity:** the bigger boards have room for a bigger cell than
Chapter 9's 350 mAh, and Wi-Fi needs one: an ESP32-S3 with its radio on draws
far more than the RP2350 in light sleep. Pick the capacity once the enclosure
and the radio's power draw are known.

## What carries over from Chapter 9

- **Touch:** Chapter 9 reads its CST816S through `adafruit_cst8xx`
  (`Chapter_9/game/touch.py`). The 1.69 (CST816T), the 2 (CST816D) and probably
  the 2.1 (CST820) are the same family. The AMOLED-2.41's FT6336 has an
  Adafruit library (`adafruit_focaltouch`). The AMOLED-1.75's CST9217, the S3
  1.47's AXS5106L and the 2.8's CST328 need new drivers.
- **Motion:** the two AMOLEDs, the 2.8, 2.1, 2 and 1.69 have the same QMI8658 family as
  Chapter 9 (`Chapter_8/vendor/qmi8658c.py`), so wake-on-motion and the
  pick-it-up wake should carry over.
- **Memory:** every ESP32-S3 board has 8 MB of PSRAM, much more than the
  RP2350's heap and pystack budgets that shaped Chapter 9
  (`Chapter_9/doc/ARCHITECTURE.md`). The big screens use it: a 480×480 frame is
  450 KB at 16 bits.
- **Screen shapes:** three round screens (1.75", 2.1" ×2), like Chapter 9's
  1.28", and rectangles in four sizes: 600×450 (the AMOLED-2.41s), 240×320
  (the LCD-2 and LCD-2.8), 240×280, and 172×320 on the two 1.47s. Chapter 9's
  art is 240×240.
- **Power:** Chapter 9's light sleep and drain log are RP2350-specific work
  (`cd-342.30`, `cd-342.43`). The ESP32-S3 has its own light- and deep-sleep
  modes in CircuitPython (`alarm`), still to be measured.
- **Bluetooth and Wi-Fi:** new, and what Chapter 10 is about. Chapter 9's
  boards have neither.

## Still to check

Settled by the unboxing photos (2026-12-13): the LCD-2's **-C** adds an OV5640
camera; the **1.47-M** has its headers pre-soldered, as the C5's -M does; the
AMOLED-1.75 **-B** ships in its protective case. The plain 1.75 (2026-12-24)
comes bare, with the 8-pin socket header already on. See each board above.

Still to check on the boards:

- Confirm the S3 1.47 has no battery header.
- The LCD-2.8's touch chip (CST328 or CST3530): not visible in the unboxing
  photos, so check with an I2C scan or from the firmware.
- The 2.1B's board revision (the 2.1 is Rev2.0).
- Each battery header's polarity, from the silkscreen or the schematic, before
  any battery goes near it: see [Batteries](#batteries).
- Each board boots the CircuitPython 11 build for its id, `board.DISPLAY`
  works, and touch and IMU answer on I2C.
- Hardware revision (the LCD-2 has had one: QMI8658C → QMI8658).
