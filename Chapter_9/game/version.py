# SPDX-License-Identifier: MIT
"""The game's version, shown small on the title screen -- cd-342.55.

Bump VERSION by hand now and then when the game changes enough to matter (not
for every commit), so a board's title says which build it has. firmware() adds
which CircuitPython runs it (cp10, cp11): the two behave differently enough
(light sleep, cd-342.30) that it's worth seeing at a glance.
"""
import sys

VERSION = "1.2"


def firmware(impl=sys.implementation):
    """'cp10' on CircuitPython 10.x; '' anywhere else (the desktop)."""
    if getattr(impl, "name", "") != "circuitpython":
        return ""
    return "cp{}".format(impl.version[0])


def label(impl=sys.implementation):
    """'v1.0, cp10', as the title shows it."""
    fw = firmware(impl)
    return "v{}, {}".format(VERSION, fw) if fw else "v" + VERSION


def release(uname=None):
    """The full firmware build ('10.3.1', '11.0.0-beta.0'), for the boot line;
    '' off the board.

    From uname().version ('11.0.0-beta.0 on 2026-11-24'), not .release: on
    11.0.0-beta.0 .release already said '11.0.0', so a beta board and a stable
    one printed the same boot line (cd-342.41).
    """
    try:
        if uname is None:
            import os

            uname = os.uname()
        build = uname.version.split(" on ")[0].strip()
        return build or uname.release
    except (AttributeError, ImportError):
        return ""
