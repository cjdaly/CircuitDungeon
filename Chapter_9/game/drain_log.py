# SPDX-License-Identifier: MIT
"""Battery drain logger -- cd-342.29.

How long does a charge last? Rather than guess current draw, log it: every
`interval` seconds, append one record to microcontroller.nvm (4 KB of flash
that survives a dead battery and a reset). Next day, on USB,
tools/drain_report.py reads the log back and prints the discharge curve.

Off unless settings.toml has POWER_LOG = "<minutes between records>" (see
main.py): every record rewrites the nvm flash sector, which wears it (~100k
erase cycles: about three years of 10-minute records) and stalls the CPU
briefly.

Each record is 14 bytes, packed little-endian:

    magic   u8   0xD3, so blank flash (0xFF) and other data read as empty
                 (0xD1 was the first, 10-byte layout; 0xD2 the 12-byte one)
    kind    u8   KIND_BOOT (first record after a reset), KIND_SAMPLE, or
                 KIND_CRASH (the game failed; main.py restarts it, so a boot
                 record follows)
    lit     u8   % of the interval the backlight was on
    deep    u8   % of the interval spent in deep idle (power.py)
    seq     u16  ever-increasing record number, so the ring's newest is findable
    minutes u16  since this boot
    raw     u16  BAT_ADC reading (0-65535, averaged). Kept raw because the
                 board's divider ratio is still unconfirmed (cd-bp3.6.1);
                 the report converts it.
    wakes   u8   motion wakes from deep idle during the interval
    peak    u8   the biggest of those wakes' moves from rest, x10 (m/s^2),
                 so false wakes (just over power.WAKE_SHIFT) stand out
                 (In a boot record, wakes and peak say why it started:
                 RESET_REASONS and RUN_REASONS codes -- a reset button, power
                 on, a software reset, a restart after a crash. In a crash
                 record, wakes is the error's CRASHES code. 2026-12-11.)
    free    u8   free RAM in KB after a gc.collect, as the record's written
                 (0 = not measured, as at boot, before the game has loaded):
                 over days, a slow leak shows as a slide
    low     u8   the least free RAM, KB, seen after a collect in the interval
                 (the game's own collects, while it's awake: note_free)

The log is a ring of RECORDS slots: when full, the oldest record goes.

Pure logic -- `nvm` is anything sliceable and `read_raw` any callable, so this
runs under plain desktop Python (see tests/test_drain_log.py).
"""
import struct

# The log's slots fill nvm but its last _TAIL bytes: 292 on the 4096-byte nvm
# (73 h of 15-minute records). Of those last four, the first says which layout
# the log is in (LAYOUT): any other, and the log is wiped at boot -- an older
# log's bytes can read as records of this size (0xD2 logs did, in a test). The
# last is the gift tag's turn counter (gift_tag.next_turn): keep clear of it.
MAGIC = 0xD3
LAYOUT = 0xD3
_TAIL = 4
KIND_BOOT = 0
KIND_SAMPLE = 1
KIND_CRASH = 2

# Codes for a boot record's reasons (index = code; 0 = not known), by the
# names CircuitPython gives: microcontroller.cpu.reset_reason (the last hard
# reset: it stays through a reload) and supervisor.runtime.run_reason (why the
# code started: SUPERVISOR_RELOAD is main.py restarting after a crash).
RESET_REASONS = ("?", "POWER_ON", "BROWNOUT", "SOFTWARE", "DEEP_SLEEP_ALARM", "RESET_PIN",
                 "WATCHDOG", "UNKNOWN", "RESCUE_DEBUG")
RUN_REASONS = ("?", "STARTUP", "AUTO_RELOAD", "SUPERVISOR_RELOAD", "REPL_RELOAD")
# ...and a crash record's error.
CRASHES = ("?", "MemoryError", "OSError", "RuntimeError", "ValueError", "TypeError",
           "AttributeError", "IndexError", "KeyError", "other")


def code_of(name, names):
    """`name`'s code in `names` (RESET_REASONS, ...): 0 if None, the last if unlisted
    (CRASHES' "other"), else 0."""
    if name is None:
        return 0
    if name in names:
        return names.index(name)
    return len(names) - 1 if names is CRASHES else 0
_FORMAT = "<BBBBHHHBBBB"
SIZE = 14


def slots(nvm):
    """How many records the log holds."""
    return (len(nvm) - _TAIL) // SIZE


def records(nvm):
    """Every valid record, oldest first:
    (kind, lit, deep, seq, minutes, raw, wakes, peak, free KB, low KB)."""
    found = []
    if nvm[len(nvm) - _TAIL] != LAYOUT:
        return found  # an older log (the game wipes it at its next boot)
    for slot in range(slots(nvm)):
        start = slot * SIZE
        fields = struct.unpack(_FORMAT, bytes(nvm[start:start + SIZE]))
        if fields[0] == MAGIC:
            found.append(fields[1:])
    found.sort(key=lambda record: record[3])
    return found


class DrainLog:
    """Call .tick(now, lit, asleep) every loop (it writes a record when one is due),
    .woke(shift) on each motion wake from deep idle, and .note_free(bytes) after
    each of the game's own gc.collect()s. `free`, if given, is a callable
    giving free RAM in bytes after a collect, measured as each record goes."""

    def __init__(self, nvm, read_raw, interval, now, free=None, reasons=(None, None)):
        """`reasons`: (reset reason, run reason) names, as CircuitPython gives
        them (RESET_REASONS, RUN_REASONS), for the boot record."""
        self._nvm = nvm
        self._read_raw = read_raw
        self._free = free
        self._low = None  # least free RAM noted this interval, bytes
        self._interval = interval
        self._slots = slots(nvm)
        self._wipe_old()
        self._started = now
        self._last = now
        self._lit = self._deep = self._total = 0.0
        self._wakes, self._peak = 0, 0.0
        self.writes = 0
        self.failed = None  # the error that stopped logging, if one did

        newest = None
        for slot in range(self._slots):
            start = slot * SIZE
            fields = struct.unpack(_FORMAT, bytes(nvm[start:start + SIZE]))
            if fields[0] == MAGIC and (newest is None or fields[4] > newest[1]):
                newest = (slot, fields[4])
        if newest is None:
            self._slot, self._seq = 0, 0
        else:
            self._slot, self._seq = (newest[0] + 1) % self._slots, newest[1] + 1
        self._wakes = code_of(reasons[0], RESET_REASONS)  # the boot record's why
        self._peak = code_of(reasons[1], RUN_REASONS) / 10  # (_write packs peak x10)
        self._write(KIND_BOOT, now, 100, 0)
        self._wakes, self._peak = 0, 0.0
        self._next = now + interval

    def tick(self, now, lit, asleep):
        if self.failed is not None:
            return
        dt = now - self._last
        self._last = now
        self._total += dt
        if lit:
            self._lit += dt
        if asleep:
            self._deep += dt
        if now >= self._next:
            total = self._total or 1.0
            self._write(KIND_SAMPLE, now, self._lit * 100 / total, self._deep * 100 / total)
            self._lit = self._deep = self._total = 0.0
            self._wakes, self._peak = 0, 0.0
            self._next = now + self._interval

    def _wipe_old(self):
        """Not this layout's log (an older one, or blank flash): blank all of it
        but the gift tag's byte, and mark it as this layout."""
        nvm = self._nvm
        mark = len(nvm) - _TAIL
        if nvm[mark] == LAYOUT:
            return
        try:
            nvm[0:mark + 1] = b"\xff" * mark + bytes((LAYOUT,))
        except Exception as exc:  # noqa: BLE001 -- _write reports a failing nvm
            print("drain log: old log not wiped:", repr(exc))

    def note_free(self, free):
        """Free RAM (bytes) just after a gc.collect(): the interval's least is kept."""
        if self._low is None or free < self._low:
            self._low = free

    def crashed(self, now, error):
        """The game failed with `error` (its type's name): a crash record, with
        the interval so far and free RAM now. main.py restarts it after."""
        if self.failed is not None:
            return
        total = self._total or 1.0
        self._wakes, self._peak = code_of(error, CRASHES), 0.0
        self._write(KIND_CRASH, now, self._lit * 100 / total, self._deep * 100 / total)

    def woke(self, shift):
        self._wakes += 1
        self._peak = max(self._peak, shift)

    def _write(self, kind, now, lit_pct, deep_pct):
        minutes = min(int((now - self._started) / 60), 0xFFFF)
        # Not at boot: the game hasn't loaded yet, so it'd read ~120 KB high.
        free = self._free() if self._free is not None and kind != KIND_BOOT else None
        if free is not None:
            self.note_free(free)
        low, self._low = self._low, None
        record = struct.pack(
            _FORMAT, MAGIC, kind, int(lit_pct + 0.5), int(deep_pct + 0.5),
            self._seq & 0xFFFF, minutes, self._read_raw(),
            min(self._wakes, 255), min(int(self._peak * 10 + 0.5), 255),
            _kb(free), _kb(low),
        )
        start = self._slot * SIZE
        try:
            self._nvm[start:start + SIZE] = record
        except Exception as exc:  # noqa: BLE001 -- never take the game down for a log
            self.failed = exc
            print("drain log stopped:", repr(exc))
            return
        self.writes += 1
        self._slot = (self._slot + 1) % self._slots
        self._seq += 1


def _kb(free):
    """Bytes as whole KB for a record, 1..255; 0 for not measured."""
    if free is None:
        return 0
    return max(1, min(free // 1024, 255))
