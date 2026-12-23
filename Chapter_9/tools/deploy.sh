#!/usr/bin/env bash
# Copy Chapter_9/game/ onto the board: runs tools/deploy.py, which does the
# work on macOS, Windows and Linux (cd-342.81). Same options as before:
#
#   Chapter_9/tools/deploy.sh [--no-eject] [--demo NAME] [--art-set NAME] [--mpy] [CIRCUITPY_PATH]
#
# See deploy.py's docstring and Chapter_9/doc/DEPLOY.md.
set -euo pipefail
exec python3 "$(cd "$(dirname "$0")" && pwd)/deploy.py" "$@"
