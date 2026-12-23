#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Copy Chapter_9/game/ onto a board's CIRCUITPY drive -- on macOS, Windows or Linux.

    python3 Chapter_9/tools/deploy.py [options] [DRIVE]        (Mac, Linux)
    py Chapter_9\\tools\\deploy.py [options] [DRIVE]             (Windows)

DRIVE is the board's CIRCUITPY drive: /Volumes/CIRCUITPY on a Mac, a drive
letter such as D:\\ on Windows (the drive itself, not a CIRCUITPY folder on
it). Leave it out and the one CIRCUITPY drive plugged in is used; with none or
several, it stops and lists what it found. See Chapter_9/doc/DEPLOY.md.

Options:
    --art-set NAME  which room art goes on the board (Chapter_9/art_sets/).
                    Default: the set the board already has (its
                    art/rooms/SET.txt), or drawn on a new board.
    --demo NAME     after the deploy, game/NAME.py becomes the board's main.py,
                    so a look-test runs instead of the game (e.g. critter_demo).
                    A plain deploy puts the game back.
    --mpy           the game modules precompiled to .mpy by mpy-cross (set
                    MPY_CROSS, or downloads/mpy-cross/). Saves no RAM
                    (DEPLOY.md); plain .py is the default.
    --no-eject      macOS: leave the drive mounted (default: eject it, which
                    flushes the Mac's write cache).

The CONTENTS of game/ go to the drive's root. The board's own files are never
touched: lib/ (the libraries), settings.toml (its name, DEVICE_ID, battery),
boot_out.txt, sd/, and hidden or system files. Anything else that isn't in
game/ -- an old game module, a demo's main.py, a code.py -- is deleted, so
the board ends up with exactly this game. A file already the same isn't
rewritten. The one thing a deploy adds to settings.toml, when missing, is
CIRCUITPY_PYSTACK_SIZE = 4096: a bigger Python stack, as a backstop
(cd-342.47.5, doc/ARCHITECTURE.md sec 5). It takes effect on the next reset.

After copying it reads the files back and checks them. Then RESET the board
(its reset button) to run the new code: game/boot.py turns auto-reload off,
so writing files never restarts the board halfway through a deploy.

Standard library only: any Python 3.8 or later, nothing to install. Replaces
deploy.sh's bash + rsync (deploy.sh now just runs this), cd-342.81.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CH9 = os.path.dirname(HERE)
REPO = os.path.dirname(CH9)
GAME = os.path.join(CH9, "game")
sys.path.insert(0, HERE)

import art_set  # noqa: E402
import drives  # noqa: E402

PYSTACK = 4096  # bytes; CircuitPython's default is 1536
DEFAULT_MPY_CROSS = os.path.join(REPO, "downloads", "mpy-cross",
                                 "mpy-cross-macos-10.3.1-arm64")

# The board's own: never deleted or overwritten (paths from the drive's root,
# lower case, since the drive's FAT file system ignores case). art/rooms is the
# art set's, copied on its own.
KEEP = frozenset(("lib", "boot_out.txt", "settings.toml", "sd", "art/rooms",
                  "system volume information", "$recycle.bin"))  # Windows makes these

# What a deploy needs in lib/ (warned about, not installed: see DEPLOY.md).
LIB_DIRS = ("adafruit_bitmap_font", "adafruit_display_text", "adafruit_register")
LIB_MPYS = ("adafruit_cst8xx", "adafruit_gc9a01a", "adafruit_ticks")


class DeployError(Exception):
    pass


def say(msg):
    print("deploy: " + msg, flush=True)


def _skipped(name):
    """Hidden files (.Trashes, .fseventsd, ...) and Python caches: never copied, never deleted."""
    return name.startswith(".") or name == "__pycache__" or name.endswith(".pyc")


def _kept(rel, keep):
    return rel.lower() in keep


def _same(src, dst):
    if not os.path.isfile(dst) or os.path.getsize(src) != os.path.getsize(dst):
        return False
    with open(src, "rb") as a, open(dst, "rb") as b:
        return a.read() == b.read()


def _write(src, dst):
    """Copy a file and push it out to the drive now (fsync), not when the OS gets round to it."""
    with open(src, "rb") as f:
        data = f.read()
    with open(dst, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def _remove(path):
    if os.path.isdir(path) and not os.path.islink(path):
        shutil.rmtree(path)
    else:
        os.remove(path)


def mirror(src, dst, keep=frozenset(), rel="", log=say):
    """Make folder `dst` hold exactly what `src` holds, but for `keep` and
    skipped names (rsync -r --delete, by content). Returns (written, deleted)."""
    written = deleted = 0
    os.makedirs(dst, exist_ok=True)
    wanted = {n for n in os.listdir(src) if not _skipped(n)}
    for name in sorted(os.listdir(dst)):
        path = os.path.join(dst, name)
        if _skipped(name) or _kept(rel + name, keep) or name in wanted:
            continue
        log("deleting " + rel + name)
        _remove(path)
        deleted += 1
    for name in sorted(wanted):
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if os.path.isdir(s):
            if os.path.exists(d) and not os.path.isdir(d):
                _remove(d)
            w, x = mirror(s, d, keep, rel + name + "/", log)
            written, deleted = written + w, deleted + x
        elif not _same(s, d):
            if os.path.isdir(d):
                _remove(d)
            _write(s, d)
            written += 1
    return written, deleted


def differences(src, dst, keep=frozenset(), rel=""):
    """What `mirror` would still change: a list of 'missing x', 'differs x', 'extra x'."""
    found = []
    wanted = {n for n in os.listdir(src) if not _skipped(n)}
    present = set(os.listdir(dst)) if os.path.isdir(dst) else set()
    for name in sorted(present - wanted):
        if not (_skipped(name) or _kept(rel + name, keep)):
            found.append("extra " + rel + name)
    for name in sorted(wanted):
        s, d = os.path.join(src, name), os.path.join(dst, name)
        if os.path.isdir(s):
            if os.path.isdir(d):
                found += differences(s, d, keep, rel + name + "/")
            else:
                found.append("missing " + rel + name + "/")
        elif name not in present:
            found.append("missing " + rel + name)
        elif not _same(s, d):
            found.append("differs " + rel + name)
    return found


def check(target, art, src=GAME, demo=None):
    """How the board's drive differs from a deploy of `src` + art set `art`
    (+ `demo` as main.py): [] when it matches."""
    with tempfile.TemporaryDirectory() as tmp:
        rooms = os.path.join(tmp, "rooms")
        art_set.compose(art, rooms)
        found = differences(rooms, os.path.join(target, "art", "rooms"), rel="art/rooms/")
        if demo:
            game = os.path.join(tmp, "game")
            shutil.copytree(src, game, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".*"))
            shutil.copyfile(os.path.join(src, demo + ".py"), os.path.join(game, "main.py"))
            src = game
        return differences(src, target, KEEP) + found


def find_target(arg, platform=None, windows_volumes=None):
    """The board's drive: `arg` if given (checked), else the one CIRCUITPY drive."""
    if arg:
        target = drives.drive_root(arg)
        if not os.path.isfile(os.path.join(target, "boot_out.txt")):
            found = drives.circuitpy(platform, windows_volumes)
            hint = ("; the board's drive is " + " or ".join(found)) if found else ""
            raise DeployError("{} isn't a CircuitPython drive (no boot_out.txt){}".format(
                target, hint))
        return target
    found = drives.circuitpy(platform, windows_volumes)
    if len(found) == 1:
        return found[0]
    if not found:
        raise DeployError("no CIRCUITPY drive found: plug the board in (not holding BOOT), "
                          "or name its drive, e.g. deploy.py D:\\ or deploy.py /Volumes/CIRCUITPY")
    raise DeployError("several CIRCUITPY drives: {} -- name the one to deploy to (check "
                      "DEVICE_ID in each one's settings.toml)".format(", ".join(found)))


def board_info(target):
    """(first line of boot_out.txt, DEVICE_ID or '', art set on the board or '')."""
    with open(os.path.join(target, "boot_out.txt"), errors="replace") as f:
        banner = f.readline().strip()
    device = ""
    try:
        with open(os.path.join(target, "settings.toml"), errors="replace") as f:
            m = re.search(r'^\s*DEVICE_ID\s*=\s*"([^"]*)"', f.read(), re.M)
            device = m.group(1) if m else ""
    except OSError:
        pass
    art = ""
    try:
        with open(os.path.join(target, "art", "rooms", art_set.MARKER)) as f:
            art = f.read().strip()
    except OSError:
        pass
    return banner, device, art


def stage_mpy(work, target, mpy_cross):
    """game/ with every module but main.py and boot.py compiled to .mpy, in `work`."""
    if not os.path.isfile(mpy_cross):
        raise DeployError("--mpy needs mpy-cross at {} (or set MPY_CROSS)".format(mpy_cross))
    with open(os.path.join(target, "boot_out.txt"), errors="replace") as f:
        board = re.search(r"CircuitPython (\d+\.\d+)", f.readline())
    cross = re.search(r"CircuitPython (\d+\.\d+)", subprocess.run(
        [mpy_cross, "--version"], capture_output=True, text=True).stdout)
    board_ver = board.group(1) if board else "?"
    cross_ver = cross.group(1) if cross else "?"
    if board_ver != cross_ver:
        raise DeployError("board runs CircuitPython {} but mpy-cross is for {} -- refusing".format(
            board_ver, cross_ver))
    staged = os.path.join(work, "game")
    shutil.copytree(GAME, staged, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".*"))
    count = 0
    for name in sorted(os.listdir(GAME)):
        module, ext = os.path.splitext(name)
        if ext != ".py" or module in ("main", "boot"):
            continue
        subprocess.run([mpy_cross, "-o", os.path.join(staged, module + ".mpy"),
                        os.path.join(GAME, name)], check=True)
        os.remove(os.path.join(staged, name))
        count += 1
    say("compiled {} modules to .mpy (CircuitPython {})".format(count, cross_ver))
    return staged


def missing_libs(target):
    lib = os.path.join(target, "lib")
    missing = [d + "/" for d in LIB_DIRS if not os.path.isdir(os.path.join(lib, d))]
    missing += [m for m in LIB_MPYS if not os.path.exists(os.path.join(lib, m + ".mpy"))]
    if not os.path.exists(os.path.join(lib, "qmi8658c.py")):
        missing.append("qmi8658c.py (vendored, Chapter_8/vendor/)")
    return missing


def add_pystack(target):
    """Append CIRCUITPY_PYSTACK_SIZE to settings.toml if it has no such line. True if added."""
    path = os.path.join(target, "settings.toml")
    text = b""
    if os.path.exists(path):
        with open(path, "rb") as f:
            text = f.read()
    if re.search(rb"^[ \t]*CIRCUITPY_PYSTACK_SIZE", text, re.M):
        return False
    with open(path, "ab") as f:
        f.write("\n# A bigger Python stack, as a backstop (added by deploy: Chapter_9 "
                "cd-342.47.5)\nCIRCUITPY_PYSTACK_SIZE = {}\n".format(PYSTACK).encode())
        f.flush()
        os.fsync(f.fileno())
    return True


def finish(target, eject, platform=None):
    """Get the writes onto the board's flash, and say what to do next."""
    platform = platform or sys.platform
    if platform == "darwin":
        subprocess.run(["sync"])
        if eject:
            say("ejecting {} (flushes the Mac's write cache)...".format(target))
            subprocess.run(["diskutil", "eject", target], check=True, stdout=subprocess.DEVNULL)
            say("done. Press RESET on the board to run the new code (its drive comes back).")
            return
        say("done (not ejected). Eject {} before resetting the board.".format(target))
    elif platform == "win32":
        # Every file was fsynced as it was written, and Windows doesn't hold
        # back writes to a USB drive by default ("quick removal").
        say("done. Wait a few seconds, then press RESET on the board to run the new code.")
    else:
        os.sync()
        say("done. Press RESET on the board to run the new code.")


def deploy(target, art, demo=None, mpy=False, eject=True, mpy_cross=None):
    if demo and not os.path.isfile(os.path.join(GAME, demo + ".py")):
        raise DeployError("no such demo: " + os.path.join(GAME, demo + ".py"))
    try:
        art_set.manifest(art)
    except KeyError as e:
        raise DeployError(e.args[0])

    with tempfile.TemporaryDirectory() as work:
        src = stage_mpy(work, target, mpy_cross or DEFAULT_MPY_CROSS) if mpy else GAME
        say("{}  ->  {}   (art set: {})".format(src, target, art))
        written, deleted = mirror(src, target, KEEP)

        rooms = os.path.join(work, "rooms")
        art_set.compose(art, rooms)
        w, x = mirror(rooms, os.path.join(target, "art", "rooms"), rel="art/rooms/")
        written, deleted = written + w, deleted + x
        if demo:
            _write(os.path.join(GAME, demo + ".py"), os.path.join(target, "main.py"))
            written += 1
            say("running demo '{}' as main.py (game/main.py unchanged)".format(demo))
        say("{} files written, {} deleted, the rest already up to date".format(written, deleted))

        problems = check(target, art, src, demo)
    if problems:
        raise DeployError("the board's files don't match after copying:\n  " +
                          "\n  ".join(problems[:20]))
    say("checked: the board's game files and art match the repo")

    missing = missing_libs(target)
    if missing:
        say("WARNING -- missing from {}: {}".format(os.path.join(target, "lib"),
                                                     ", ".join(missing)))
        say("  see 'One-time setup' in Chapter_9/doc/DEPLOY.md")
    if add_pystack(target):
        say("added CIRCUITPY_PYSTACK_SIZE = {} to settings.toml".format(PYSTACK))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="See the top of this file, and Chapter_9/doc/DEPLOY.md.")
    ap.add_argument("drive", nargs="?", help="the board's CIRCUITPY drive (default: find it)")
    ap.add_argument("--art-set", help="room art (default: what the board has, else drawn)")
    ap.add_argument("--demo", help="run game/NAME.py as main.py instead of the game")
    ap.add_argument("--mpy", action="store_true", help="modules precompiled to .mpy")
    ap.add_argument("--no-eject", action="store_true", help="macOS: don't eject the drive")
    args = ap.parse_args(argv)
    try:
        target = find_target(args.drive)
        banner, device, on_board = board_info(target)
        say("board {}: {}".format(device or "(no DEVICE_ID)", banner))
        art = args.art_set or on_board or art_set.DEFAULT
        if not args.art_set:
            say("art set {} ({})".format(art, "as the board has" if on_board
                                         else "the default; the board had none"))
        deploy(target, art, args.demo, args.mpy, not args.no_eject,
               os.environ.get("MPY_CROSS"))
        finish(target, not args.no_eject)
    except DeployError as e:
        sys.exit("deploy: " + str(e))


if __name__ == "__main__":
    main()
