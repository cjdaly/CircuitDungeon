# SPDX-License-Identifier: MIT
# Off-device tests for game/drain_log.py -- pure logic, no hardware needed.
#
#   python3 Chapter_9/tests/test_drain_log.py

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "game"))

from drain_log import (KIND_BOOT, KIND_CRASH, KIND_SAMPLE, SIZE, DrainLog,  # noqa: E402
                       records)


def _blank(slots=8):
    return bytearray(b"\xff" * (SIZE * slots + 4))  # and the layout byte, 2 spare, the tag's


class _Adc:
    def __init__(self):
        self.value = 40000

    def __call__(self):
        self.value -= 100
        return self.value


class TestDrainLog(unittest.TestCase):
    def test_blank_flash_has_no_records(self):
        self.assertEqual(records(_blank()), [])

    def test_boot_writes_a_boot_record(self):
        nvm = _blank()
        DrainLog(nvm, _Adc(), 600, 0.0)
        (rec,) = records(nvm)
        self.assertEqual(rec[0], KIND_BOOT)
        self.assertEqual(rec[4], 0)  # minutes
        self.assertEqual(rec[5], 39900)

    def test_samples_every_interval_with_time_split(self):
        nvm = _blank()
        log = DrainLog(nvm, _Adc(), 600, 0.0)
        for i in range(1, 601):  # 600 s of 1 s ticks: lit, then dark, then asleep
            t = float(i)
            log.tick(t, lit=t <= 150, asleep=t > 300)
        recs = records(nvm)
        self.assertEqual([r[0] for r in recs], [KIND_BOOT, KIND_SAMPLE])
        kind, lit, deep, seq, minutes, raw, wakes, peak, free, low = recs[1]
        self.assertEqual((lit, deep, seq, minutes), (25, 50, 1, 10))
        self.assertEqual((wakes, peak), (0, 0))
        self.assertEqual((free, low), (0, 0))  # no RAM reader: not measured

    def test_counts_wakes_and_the_biggest_move_per_interval(self):
        nvm = _blank()
        log = DrainLog(nvm, _Adc(), 60, 0.0)
        log.woke(2.13)
        log.woke(7.46)
        log.tick(60.0, False, True)
        log.tick(120.0, False, True)
        recs = records(nvm)
        self.assertEqual([(r[6], r[7]) for r in recs], [(0, 0), (2, 75), (0, 0)])

    def test_a_huge_move_is_capped(self):
        nvm = _blank()
        log = DrainLog(nvm, _Adc(), 60, 0.0)
        log.woke(80.0)
        log.tick(60.0, False, True)
        self.assertEqual(records(nvm)[1][7], 255)

    def test_a_new_boot_continues_after_the_old_log(self):
        nvm = _blank()
        log = DrainLog(nvm, _Adc(), 60, 0.0)
        log.tick(60.0, True, False)
        DrainLog(nvm, _Adc(), 60, 5.0)
        kinds = [r[0] for r in records(nvm)]
        seqs = [r[3] for r in records(nvm)]
        self.assertEqual(kinds, [KIND_BOOT, KIND_SAMPLE, KIND_BOOT])
        self.assertEqual(seqs, [0, 1, 2])

    def test_ring_drops_the_oldest_when_full(self):
        nvm = _blank(slots=4)
        log = DrainLog(nvm, _Adc(), 60, 0.0)
        for i in range(1, 7):
            log.tick(60.0 * i, False, True)
        seqs = [r[3] for r in records(nvm)]
        self.assertEqual(seqs, [3, 4, 5, 6])

    def test_a_failed_write_stops_logging_without_raising(self):
        class _ReadOnly(bytearray):
            def __setitem__(self, key, value):
                raise OSError(30, "read-only")

        log = DrainLog(_ReadOnly(_blank()), _Adc(), 60, 0.0)
        self.assertIsNotNone(log.failed)
        log.tick(120.0, True, False)  # quietly does nothing
        self.assertEqual(log.writes, 0)

    def test_a_boot_says_why_it_started(self):
        nvm = _blank()
        DrainLog(nvm, _Adc(), 60, 0.0, reasons=("RESET_PIN", "STARTUP"))
        DrainLog(nvm, _Adc(), 60, 0.0, reasons=("SOFTWARE", "SUPERVISOR_RELOAD"))
        DrainLog(nvm, _Adc(), 60, 0.0, reasons=("NEW_ONE", None))  # unknown: 0
        import drain_log

        whys = [(drain_log.RESET_REASONS[r[6]], drain_log.RUN_REASONS[r[7]])
                for r in records(nvm)]
        self.assertEqual(whys, [("RESET_PIN", "STARTUP"), ("SOFTWARE", "SUPERVISOR_RELOAD"),
                                ("?", "?")])

    def test_a_boot_why_does_not_count_as_wakes(self):
        nvm = _blank()
        log = DrainLog(nvm, _Adc(), 60, 0.0, reasons=("POWER_ON", "STARTUP"))
        log.tick(60.0, False, True)
        self.assertEqual(records(nvm)[1][6:8], (0, 0))

    def test_a_crash_is_recorded_with_its_error_and_ram(self):
        nvm = _blank()
        log = DrainLog(nvm, _Adc(), 600, 0.0, free=lambda: 90 * 1024)
        for i in range(1, 121):
            log.tick(float(i), lit=True, asleep=False)
        log.crashed(120.0, "MemoryError")
        log2 = DrainLog(_blank(), _Adc(), 60, 0.0)
        log2.crashed(5.0, "ZeroDivisionError")  # not listed: "other"
        import drain_log

        crash = records(nvm)[-1]
        self.assertEqual(crash[0], KIND_CRASH)
        self.assertEqual(crash[1], 100)  # lit through the interval so far
        self.assertEqual(drain_log.CRASHES[crash[6]], "MemoryError")
        self.assertEqual(crash[8], 90)
        self.assertEqual(drain_log.CRASHES[records(log2._nvm)[-1][6]], "other")

    def test_free_ram_as_each_record_goes_and_the_least_in_between(self):
        nvm = _blank()
        frees = iter([140 * 1024 + 500])
        log = DrainLog(nvm, _Adc(), 60, 0.0, free=lambda: next(frees))
        log.note_free(120 * 1024)  # the game's own collects, while awake
        log.note_free(131 * 1024)
        log.tick(60.0, True, False)
        recs = records(nvm)
        # Not at boot (the game's not loaded yet); then as it goes, and the least.
        self.assertEqual([(r[8], r[9]) for r in recs], [(0, 0), (140, 120)])

    def test_the_least_starts_again_each_interval(self):
        nvm = _blank()
        log = DrainLog(nvm, _Adc(), 60, 0.0, free=lambda: 100 * 1024)
        log.note_free(50 * 1024)
        log.tick(60.0, False, True)
        log.tick(120.0, False, True)
        self.assertEqual([r[9] for r in records(nvm)], [0, 50, 100])

    def test_ram_is_capped_to_a_byte(self):
        nvm = _blank()
        log = DrainLog(nvm, _Adc(), 60, 0.0, free=lambda: 400 * 1024)
        log.tick(60.0, False, True)
        self.assertEqual(records(nvm)[1][8], 255)

    def test_an_old_layout_log_is_wiped_not_misread(self):
        import struct

        nvm = bytearray(b"\xff" * 4096)
        nvm[4095] = 7  # the gift tag's turn counter: left alone
        for slot in range(341):  # a full log of the 12-byte layout, raw bytes all 0xD3
            nvm[slot * 12:slot * 12 + 12] = struct.pack(
                "<BBBBHHHBB", 0xD2, 1, 0xD3, 0xD3, slot, slot, 0xD3D3, 0xD3, 0xD3)
        DrainLog(nvm, _Adc(), 60, 0.0)
        recs = records(nvm)
        self.assertEqual(len(recs), 1)  # just this boot's
        self.assertEqual(recs[0][0], KIND_BOOT)
        self.assertEqual(nvm[4095], 7)
        self.assertTrue(all(b == 0xFF for b in nvm[SIZE:4092]))

    def test_a_log_in_this_layout_is_kept(self):
        nvm = bytearray(b"\xff" * 4096)
        log = DrainLog(nvm, _Adc(), 60, 0.0)
        log.tick(60.0, False, True)
        DrainLog(nvm, _Adc(), 60, 0.0)
        self.assertEqual(len(records(nvm)), 3)

    def test_slots_keep_clear_of_the_gift_tag_byte(self):
        nvm = bytearray(b"\xff" * 4096)
        nvm[4095] = 3
        log = DrainLog(nvm, _Adc(), 1, 0.0)
        for i in range(1, 400):  # round the ring and more
            log.tick(float(i), False, True)
        self.assertEqual(nvm[4095], 3)
        self.assertEqual(len(records(nvm)), 292)


class TestReport(unittest.TestCase):
    def setUp(self):
        tools = os.path.join(os.path.dirname(__file__), "..", "tools")
        sys.path.insert(0, tools)
        self.addCleanup(sys.path.remove, tools)
        import drain_report

        self.report = drain_report

    def _run(self, frees):
        return [(KIND_SAMPLE, 0, 0, i, i * 60, 40000, 0, 0, free, free - 5)
                for i, free in enumerate(frees)]

    def test_a_steady_run_shows_no_trend(self):
        line = self.report.ram_summary(self._run([120, 120, 120, 120, 120]))
        self.assertIn("trend +0.0 KB/day", line)
        self.assertIn("least 115 KB", line)

    def test_a_slide_shows_as_a_trend(self):
        line = self.report.ram_summary(self._run([130, 128, 126, 124, 122]))  # 2 KB/hour
        self.assertIn("trend -48.0 KB/day", line)

    def test_a_step_that_holds_is_not_a_trend(self):
        # 2026-12-11, both boards: flat idle overnight, ~12 KB down on entering
        # the endgame, then flat -- shown as a -7 KB/day "trend" before this.
        line = self.report.ram_summary(self._run([141] * 20 + [128, 128, 129, 128]))
        self.assertIn("trend +0.0 KB/day apart from 1 step (-13 KB at minute 1200), then holding",
                      line)

    def test_a_slide_after_a_step_still_shows(self):
        line = self.report.ram_summary(self._run([141, 141, 141, 128, 128, 128, 126, 124, 122]))
        self.assertIn("1 step", line)
        self.assertIn("trend -", line)
        self.assertNotIn("trend -0.", line)

    def test_a_fast_slide_is_not_steps(self):
        # 6 KB a reading never settles: a leak, not a step.
        line = self.report.ram_summary(self._run([140, 134, 128, 122, 116, 110]))
        self.assertNotIn("step", line)
        self.assertIn("trend -144.0 KB/day", line)

    def test_boots_and_crashes_in_words(self):
        import drain_log

        reset = drain_log.RESET_REASONS.index
        run = drain_log.RUN_REASONS.index
        what = self.report.what_happened
        self.assertEqual(what(KIND_BOOT, reset("RESET_PIN"), run("STARTUP")), "boot: RESET_PIN")
        self.assertEqual(what(KIND_BOOT, reset("SOFTWARE"), run("SUPERVISOR_RELOAD")),
                         "boot: restarted after a crash (last reset SOFTWARE)")
        self.assertEqual(what(KIND_BOOT, 0, 0), "boot")  # an older log's
        self.assertEqual(what(KIND_CRASH, drain_log.CRASHES.index("MemoryError"), 0),
                         "CRASH: MemoryError")
        self.assertEqual(what(KIND_SAMPLE, 3, 12), "")

    def test_no_readings_says_so(self):
        run = [(KIND_BOOT, 0, 0, 0, 0, 40000, 0, 0, 0, 0)]
        self.assertIn("not enough", self.report.ram_summary(run))


if __name__ == "__main__":
    unittest.main()
