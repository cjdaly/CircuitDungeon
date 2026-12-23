# SPDX-License-Identifier: MIT
"""tools/deploy.py and tools/drives.py on a fake drive (a temp folder) -- cd-342.81."""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import deploy  # noqa: E402
import drives  # noqa: E402


def _put(path, data=b"x"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode())


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def _board(root, settings='DEVICE_ID = "ws-07"\nPLAYER = "Sam"\n', art=None):
    """A drive that looks like a board's: boot_out.txt, settings.toml, lib/, sd/."""
    _put(os.path.join(root, "boot_out.txt"),
         "Adafruit CircuitPython 11.0.0-beta.0 on 2026-11-24; Waveshare RP2350-TOUCH-LCD-1.28\n")
    _put(os.path.join(root, "settings.toml"), settings)
    _put(os.path.join(root, "lib", "adafruit_ticks.mpy"), b"lib")
    _put(os.path.join(root, "sd", "placeholder.txt"), b"sd")
    if art:
        _put(os.path.join(root, "art", "rooms", "SET.txt"), art + "\n")
    return root


def _quiet():
    return contextlib.redirect_stdout(io.StringIO())


class TestMirror(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.src = os.path.join(self._tmp.name, "game")
        self.dst = _board(os.path.join(self._tmp.name, "drive"))
        _put(os.path.join(self.src, "main.py"), "new main")
        _put(os.path.join(self.src, "app.py"), "app")
        _put(os.path.join(self.src, "art", "critters.bmp"), b"bmp")
        _put(os.path.join(self.src, "__pycache__", "app.cpython-39.pyc"), b"pyc")
        _put(os.path.join(self.dst, "main.py"), "old main")
        _put(os.path.join(self.dst, "old_module.py"), "stale")
        _put(os.path.join(self.dst, "code.py"), "runs instead of main.py")
        _put(os.path.join(self.dst, "art", "stale.bmp"), b"old")
        _put(os.path.join(self.dst, "art", "rooms", "hall.bmp"), b"room")
        _put(os.path.join(self.dst, ".Trashes"), b"")
        _put(os.path.join(self.dst, "System Volume Information", "IndexerVolumeGuid"), b"w")

    def mirror(self):
        return deploy.mirror(self.src, self.dst, deploy.KEEP, log=lambda msg: None)

    def test_the_game_goes_on_and_strays_go(self):
        written, deleted = self.mirror()
        self.assertEqual(_read(os.path.join(self.dst, "main.py")), b"new main")
        self.assertTrue(os.path.isfile(os.path.join(self.dst, "app.py")))
        self.assertTrue(os.path.isfile(os.path.join(self.dst, "art", "critters.bmp")))
        for gone in ("old_module.py", "code.py", os.path.join("art", "stale.bmp")):
            self.assertFalse(os.path.exists(os.path.join(self.dst, gone)), gone)
        self.assertFalse(os.path.exists(os.path.join(self.dst, "__pycache__")))
        self.assertEqual((written, deleted), (3, 3))

    def test_the_boards_own_files_stay(self):
        self.mirror()
        self.assertEqual(_read(os.path.join(self.dst, "settings.toml")),
                         b'DEVICE_ID = "ws-07"\nPLAYER = "Sam"\n')
        for kept in ("boot_out.txt", os.path.join("lib", "adafruit_ticks.mpy"),
                     os.path.join("sd", "placeholder.txt"), os.path.join("art", "rooms", "hall.bmp"),
                     ".Trashes", os.path.join("System Volume Information", "IndexerVolumeGuid")):
            self.assertTrue(os.path.exists(os.path.join(self.dst, kept)), kept)

    def test_a_second_run_writes_nothing_and_finds_no_differences(self):
        self.mirror()
        self.assertEqual(self.mirror(), (0, 0))
        self.assertEqual(deploy.differences(self.src, self.dst, deploy.KEEP), [])

    def test_differences_name_what_is_off(self):
        self.assertEqual(deploy.differences(self.src, self.dst, deploy.KEEP),
                         ["extra code.py", "extra old_module.py", "missing app.py",
                          "extra art/stale.bmp", "missing art/critters.bmp", "differs main.py"])


class TestDeploy(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.drive = _board(os.path.join(self._tmp.name, "drive"))

    def test_a_deploy_matches_the_repo_and_keeps_settings(self):
        with _quiet():
            deploy.deploy(self.drive, "drawn", eject=False)
        self.assertEqual(deploy.check(self.drive, "drawn"), [])
        self.assertNotEqual(deploy.check(self.drive, "sdxl-repaint"), [])
        with open(os.path.join(self.drive, "art", "rooms", "SET.txt")) as f:
            self.assertEqual(f.read().strip(), "drawn")
        settings = _read(os.path.join(self.drive, "settings.toml")).decode()
        self.assertTrue(settings.startswith('DEVICE_ID = "ws-07"\nPLAYER = "Sam"\n'))
        self.assertEqual(settings.count("CIRCUITPY_PYSTACK_SIZE = 4096"), 1)

    def test_a_demo_becomes_main(self):
        with _quiet():
            deploy.deploy(self.drive, "drawn", demo="critter_demo", eject=False)
        self.assertEqual(_read(os.path.join(self.drive, "main.py")),
                         _read(os.path.join(deploy.GAME, "critter_demo.py")))
        self.assertEqual(deploy.check(self.drive, "drawn", demo="critter_demo"), [])
        self.assertIn("differs main.py", deploy.check(self.drive, "drawn"))

    def test_unknown_demo_or_art_set_stops_before_copying(self):
        for kwargs in ({"demo": "no_such_demo"}, {}):
            art = "drawn" if kwargs else "no-such-set"
            with self.assertRaises(deploy.DeployError):
                deploy.deploy(self.drive, art, eject=False, **kwargs)
        self.assertFalse(os.path.exists(os.path.join(self.drive, "main.py")))

    def test_missing_libraries_are_listed(self):
        missing = deploy.missing_libs(self.drive)
        self.assertIn("adafruit_bitmap_font/", missing)
        self.assertNotIn("adafruit_ticks", missing)
        self.assertTrue(any(m.startswith("qmi8658c.py") for m in missing))

    def test_a_pystack_line_already_there_is_left_alone(self):
        _put(os.path.join(self.drive, "settings.toml"), "CIRCUITPY_PYSTACK_SIZE = 2048\n")
        self.assertFalse(deploy.add_pystack(self.drive))
        self.assertEqual(_read(os.path.join(self.drive, "settings.toml")),
                         b"CIRCUITPY_PYSTACK_SIZE = 2048\n")

    def test_main_keeps_the_art_set_the_board_has(self):
        with _quiet():
            deploy.deploy(self.drive, "sdxl-repaint", eject=False)
            deploy.main(["--no-eject", self.drive])
        self.assertEqual(deploy.check(self.drive, "sdxl-repaint"), [])


class TestFindingTheDrive(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.d = _board(os.path.join(self._tmp.name, "D"))
        self.e = _board(os.path.join(self._tmp.name, "E"))
        self.usb = os.path.join(self._tmp.name, "F")  # a USB stick, not a board
        os.makedirs(self.usb)

    def volumes(self, *pairs):
        return lambda: list(pairs)

    def test_windows_finds_the_drive_by_its_label(self):
        found = deploy.find_target(None, "win32", self.volumes(
            (self.d, "CIRCUITPY"), (self.usb, "KINGSTON")))
        self.assertEqual(found, self.d)

    def test_a_named_drive_is_used_as_given(self):
        self.assertEqual(deploy.find_target(self.e, "win32", self.volumes()), self.e)

    def test_none_or_several_stop_with_a_reason(self):
        with self.assertRaisesRegex(deploy.DeployError, "no CIRCUITPY drive"):
            deploy.find_target(None, "win32", self.volumes((self.usb, "KINGSTON")))
        with self.assertRaisesRegex(deploy.DeployError, "several"):
            deploy.find_target(None, "win32", self.volumes(
                (self.d, "CIRCUITPY"), (self.e, "CIRCUITPY")))

    def test_a_folder_on_the_drive_is_not_the_drive(self):
        with self.assertRaisesRegex(deploy.DeployError, "the board's drive is " + self.d):
            deploy.find_target(os.path.join(self.d, "CIRCUITPY"), "win32",
                               self.volumes((self.d, "CIRCUITPY")))

    def test_bare_drive_letter_means_its_root(self):
        self.assertEqual(drives.drive_root("D:"), "D:\\")
        self.assertEqual(drives.drive_root("D:\\"), "D:\\")
        self.assertEqual(drives.drive_root("/Volumes/CIRCUITPY"), "/Volumes/CIRCUITPY")

    def test_board_info(self):
        _put(os.path.join(self.d, "art", "rooms", "SET.txt"), "sdxl-repaint\n")
        banner, device, art = deploy.board_info(self.d)
        self.assertTrue(banner.startswith("Adafruit CircuitPython 11.0.0-beta.0"))
        self.assertEqual((device, art), ("ws-07", "sdxl-repaint"))
        self.assertEqual(deploy.board_info(self.e)[2], "")


if __name__ == "__main__":
    unittest.main()
