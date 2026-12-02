# SPDX-License-Identifier: MIT
"""The game's version, shown small on the title screen -- cd-342.55.

Bump VERSION by hand now and then when the game changes enough to matter (not
for every commit), so a board's title says which build it has. firmware() adds
which CircuitPython runs it (cp10, cp11): the two behave differently enough
(light sleep, cd-342.30) that it's worth seeing at a glance.
"""
import sys

VERSION = "1.0"


def firmware(impl=sys.implementation):
    """'cp10' on CircuitPython 10.x; '' anywhere else (the desktop)."""
    if getattr(impl, "name", "") != "circuitpython":
        return ""
    return "cp{}".format(impl.version[0])


def label(impl=sys.implementation):
    """'v1.0, cp10', as the title shows it."""
    fw = firmware(impl)
    return "v{}, {}".format(VERSION, fw) if fw else "v" + VERSION


def release():
    """The full firmware release ('10.3.1'), for the boot line; '' off the board."""
    try:
        import os

        return os.uname().release
    except (AttributeError, ImportError):
        return ""
