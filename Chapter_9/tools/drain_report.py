#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Read a board's battery drain log over USB serial and report it -- cd-342.29.

    python3 Chapter_9/tools/drain_report.py /dev/cu.usbmodemXXXX [--ratio 3] [--csv out.csv]
    python3 Chapter_9/tools/drain_report.py /dev/cu.usbmodemXXXX --clear
    py Chapter_9\\tools\\drain_report.py COM5          (Windows: the board's COM port)

Needs pyserial. Stops whatever the board is running (Ctrl-C) to reach the REPL;
reset the board afterwards. The log (game/drain_log.py) lives in nvm, so it
survived the battery dying; it only records when settings.toml has
POWER_LOG = "<minutes>".

Each boot starts a new run. For each run: how long it lasted, the voltage
curve, and a rough average current from the percent drop and BATTERY_MAH.
Voltage = raw / 65535 * 3.3 * ratio; the BAT_ADC divider is unconfirmed
(cd-bp3.6.1), x3 is the working guess. Readings above ~4.35 V mean USB power
was present (charging or full), so only the stretches between them count as
drain. Each record also says how often motion woke the board from deep idle
and by how much (the peak move from rest, m/s^2): a lot of wakes barely over
power.WAKE_SHIFT means it's waking on bumps, not pickups. And free RAM, in KB
after a garbage collect, as each record went and the least seen in its
interval: a slide over a run's hours is a slow leak (each run starts at boot).
Each boot says why it started (the reset button, power on, a software reset
such as a deploy's, or a restart after a crash), and a crash, which error.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "game"))
from drain_log import CRASHES, KIND_BOOT, KIND_CRASH, RESET_REASONS, RUN_REASONS, records  # noqa: E402

# Rough 3.7 V LiPo curve, as Chapter_8/game/battery.py.
_CURVE = ((4.20, 100), (4.00, 90), (3.85, 75), (3.70, 50), (3.55, 25),
          (3.40, 10), (3.30, 5), (3.00, 0))
_USB_VOLTS = 4.35


def percent(volts):
    if volts >= _CURVE[0][0]:
        return 100.0
    for (v_hi, p_hi), (v_lo, p_lo) in zip(_CURVE, _CURVE[1:]):
        if v_lo <= volts <= v_hi:
            return p_lo + (volts - v_lo) / (v_hi - v_lo) * (p_hi - p_lo)
    return 0.0


def _repl(port, code, wait=4.0):
    import serial

    s = serial.Serial(port, 115200, timeout=0.2)
    s.write(b"\x03")
    time.sleep(0.3)
    s.write(b"\x03")
    time.sleep(0.5)
    s.write(b"\r\n")
    time.sleep(0.5)
    s.read(100000)
    s.write(code.encode() + b"\r\n")
    out = b""
    end = time.time() + wait
    while time.time() < end:
        out += s.read(65536)
    return out.decode(errors="replace")


def fetch(port):
    """(nvm bytes, BATTERY_MAH or None, DEVICE_ID or None) from the board."""
    out = _repl(port, "import microcontroller,binascii,os;print('NVM:'+binascii.hexlify("
                      "microcontroller.nvm[:]).decode()+':'+str(os.getenv('BATTERY_MAH'))"
                      "+':'+str(os.getenv('DEVICE_ID')))")
    for line in out.splitlines():
        if line.startswith("NVM:"):
            _, hexdata, mah, device = line.strip().split(":")
            return bytes.fromhex(hexdata), (None if mah == "None" else float(mah)), device
    sys.exit("no NVM line in the board's reply:\n" + out[-500:])


def battery_stretches(volts):
    """(first, last) index pairs of readings in a row off USB power, 2+ readings long."""
    out, first = [], None
    for i, v in enumerate(volts + [_USB_VOLTS + 1]):
        if v <= _USB_VOLTS:
            if first is None:
                first = i
        else:
            if first is not None and i - 1 > first:
                out.append((first, i - 1))
            first = None
    return out


def runs(recs):
    """Split records into runs, one per boot."""
    out = []
    for rec in recs:
        if rec[0] == KIND_BOOT or not out:
            out.append([])
        out[-1].append(rec)
    return out


def _name(names, code):
    return names[code] if 0 < code < len(names) else "?"


def what_happened(kind, wakes, peak):
    """A boot's why or a crash's error, in words; "" for a sample."""
    if kind == KIND_BOOT:
        if not wakes and not peak:
            return "boot"  # before boots said why (2026-12-11)
        reset, run = _name(RESET_REASONS, wakes), _name(RUN_REASONS, peak)
        if run == "SUPERVISOR_RELOAD":
            return "boot: restarted after a crash (last reset {})".format(reset)
        return "boot: {}{}".format(reset, "" if run == "STARTUP" else " / " + run)
    if kind == KIND_CRASH:
        return "CRASH: {}".format(_name(CRASHES, wakes))
    return ""


STEP_KB = 5  # a jump between readings this big or more...
SETTLE_KB, SETTLE_READINGS = 1, 2  # ...that then holds (the next 2 within 1 KB) is a step


def ram_steps(points):
    """Where free RAM jumped to a new level and stayed there -- the game
    making something it keeps, such as the endgame's scenes (2026-12-11: both
    boards ~12 KB down on entering it, then flat) -- as indexes into `points`
    ((minute, KB) readings). A leak slides and never settles, so it isn't one."""
    steps = []
    for i in range(1, len(points)):
        level = points[i][1]
        after = points[i + 1:i + 1 + SETTLE_READINGS]
        if (abs(level - points[i - 1][1]) >= STEP_KB and len(after) == SETTLE_READINGS
                and all(abs(k - level) <= SETTLE_KB for _, k in after)):
            steps.append(i)
    return steps


def _slope_between(points, steps):
    """KB per minute by a straight-line fit within each stretch between steps,
    pooled (each stretch around its own level, so the steps don't count)."""
    cross = var = 0.0
    bounds = [0] + steps + [len(points)]
    for a, b in zip(bounds, bounds[1:]):
        stretch = points[a:b]
        if len(stretch) < 2:
            continue
        mx = sum(m for m, _ in stretch) / len(stretch)
        my = sum(k for _, k in stretch) / len(stretch)
        cross += sum((m - mx) * (k - my) for m, k in stretch)
        var += sum((m - mx) ** 2 for m, _ in stretch)
    return cross / var if var else 0.0


def ram_summary(run):
    """One line on a run's free RAM: where it started and ended, the least,
    the slide per day by a straight-line fit (a leak, if it keeps going) -- and
    any steps, kept out of the slide."""
    points = [(r[4], r[8]) for r in run if r[8]]
    lows = [r[9] for r in run if r[9]]
    if len(points) < 2:
        return "RAM: not enough readings yet"
    steps = ram_steps(points)
    per_day = _slope_between(points, steps) * 60 * 24
    line = "RAM: {} KB free at minute {}, {} KB at minute {}; least {} KB; trend {:+.1f} KB/day".format(
        points[0][1], points[0][0], points[-1][1], points[-1][0], min(lows or [0]),
        0.0 if abs(per_day) < 0.05 else per_day)  # no "-0.0"
    if steps:
        line += " apart from {} step{} ({}), {}then holding".format(
            len(steps), "" if len(steps) == 1 else "s",
            ", ".join("{:+d} KB at minute {}".format(points[i][1] - points[i - 1][1], points[i][0])
                      for i in steps), "" if len(steps) == 1 else "each ")
    return line


def report(data, ratio, mah, device, csv_path=None):
    recs = records(data)
    print("{}: {} records, {} runs (ratio x{}, {} mAh)".format(
        device, len(recs), len(runs(recs)), ratio, mah or "?"))
    rows = []
    for n, run in enumerate(runs(recs), 1):
        volts = [r[5] / 65535 * 3.3 * ratio for r in run]
        hours = run[-1][4] / 60
        print("\nrun {}: {:.1f} h logged, {:.2f} V -> {:.2f} V".format(
            n, hours, volts[0], volts[-1]))
        stretches = battery_stretches(volts)
        if not stretches:
            print("   (on USB power, or not long enough off it, to measure drain)")
        for first, last in stretches:
            batt_hours = (run[last][4] - run[first][4]) / 60
            drop = percent(volts[first]) - percent(volts[last])
            wakes = sum(r[6] for r in run[first + 1:last + 1] if r[0] != KIND_CRASH)
            print("   on battery, minute {} to {}: {:.1f} h, {:.2f} V -> {:.2f} V, ~{:.0f}% used,"
                  " {} wakes".format(run[first][4], run[last][4], batt_hours, volts[first],
                                     volts[last], drop, wakes))
            if mah and batt_hours > 0:
                print("   -> roughly {:.1f} mA average (rough: voltage-curve percent)".format(
                    mah * drop / 100 / batt_hours))
        print("   " + ram_summary(run))
        print("    min    volts   ~%   lit%  deep%  wakes  peak  freeK  lowK")
        for rec, v in zip(run, volts):
            kind, lit, deep, seq, minutes, raw, wakes, peak, free, low = rec
            note = what_happened(kind, wakes, peak)
            if note:  # wakes and peak hold its reasons, not wakes
                wakes_text, peak_text = "  -", "   -"
            else:
                wakes_text, peak_text = "{:3d}".format(wakes), "{:4.1f}".format(peak / 10)
            print("   {:5d}   {:.3f}  {:3.0f}   {:3d}   {:3d}   {}  {}  {:5}  {:4}{}".format(
                minutes, v, percent(v), lit, deep, wakes_text, peak_text, free or "-",
                low or "-", "  " + note if note else ""))
            rows.append((n, minutes, raw, round(v, 3), lit, deep, wakes, peak / 10, free, low,
                         note))
    if csv_path:
        with open(csv_path, "w") as f:
            f.write("run,minutes,raw,volts,lit_pct,deep_pct,wakes,peak,free_kb,low_kb,event\n")
            for row in rows:
                f.write(",".join(str(x) for x in row) + "\n")
        print("\nwrote", csv_path)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("port")
    ap.add_argument("--ratio", type=float, default=3.0, help="BAT_ADC divider ratio")
    ap.add_argument("--mah", type=float, help="battery capacity (default: BATTERY_MAH)")
    ap.add_argument("--csv", help="also write the records to this CSV file")
    ap.add_argument("--clear", action="store_true", help="erase the log (after showing it)")
    args = ap.parse_args()

    data, mah, device = fetch(args.port)
    report(data, args.ratio, args.mah or mah, device, args.csv)
    if args.clear:
        out = _repl(args.port, "import microcontroller;microcontroller.nvm[0:len("
                               "microcontroller.nvm)]=b'\\xff'*len(microcontroller.nvm);"
                               "print('CLEARED')")
        print("\nlog cleared" if "CLEARED" in out else "\nclear FAILED:\n" + out[-300:])
    print("\nThe board is at the REPL now: reset it to run the game again.")


if __name__ == "__main__":
    main()
