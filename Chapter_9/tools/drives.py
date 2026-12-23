# SPDX-License-Identifier: MIT
"""Find a board's USB drives on macOS, Windows or Linux -- cd-342.81.

The board shows up as a drive with a known name (volume label): CIRCUITPY
when it runs CircuitPython, RP2350 when it's in the bootloader. Where that
drive is depends on the computer:

    macOS    /Volumes/CIRCUITPY  (a second board: /Volumes/CIRCUITPY 1)
    Windows  a drive letter, such as D:\\  (the label is CIRCUITPY)
    Linux    /media/<user>/CIRCUITPY or /run/media/<user>/CIRCUITPY

Standard library only, so it runs on any Python 3 without installing
anything.
"""
import glob
import os
import sys


def _windows_volumes():
    """(root, label) for each drive letter Windows has, such as ('D:\\', 'CIRCUITPY')."""
    import ctypes

    kernel32 = ctypes.windll.kernel32
    # No "insert a disk" dialog for an empty card reader.
    kernel32.SetErrorMode(1)  # SEM_FAILCRITICALERRORS
    mask = kernel32.GetLogicalDrives()
    found = []
    for i in range(26):
        if not mask & (1 << i):
            continue
        root = chr(ord("A") + i) + ":\\"
        if kernel32.GetDriveTypeW(root) not in (2, 3):  # removable, fixed
            continue
        label = ctypes.create_unicode_buffer(261)
        if kernel32.GetVolumeInformationW(root, label, 261, None, None, None, None, 0):
            found.append((root, label.value))
    return found


def find(label, platform=None, windows_volumes=None):
    """Every mounted drive named `label` ('CIRCUITPY', 'RP2350'), as paths."""
    platform = platform or sys.platform
    if platform == "win32":
        volumes = (windows_volumes or _windows_volumes)()
        return sorted(root for root, name in volumes if name.upper() == label.upper())
    if platform == "darwin":
        patterns = ["/Volumes/" + label, "/Volumes/" + label + " *"]
    else:
        patterns = ["/media/*/" + label + "*", "/run/media/*/" + label + "*",
                    "/media/" + label + "*"]
    return sorted({path for pattern in patterns for path in glob.glob(pattern)
                   if os.path.isdir(path)})


def circuitpy(platform=None, windows_volumes=None):
    """The CIRCUITPY drives that really are CircuitPython boards (have boot_out.txt)."""
    return [path for path in find("CIRCUITPY", platform, windows_volumes)
            if os.path.isfile(os.path.join(path, "boot_out.txt"))]


def drive_root(path):
    """'D:' -> 'D:\\' (bare 'D:' means 'the current folder on D:' to Windows)."""
    if len(path) == 2 and path[1] == ":" and path[0].isalpha():
        return path + "\\"
    return path
