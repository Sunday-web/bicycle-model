#!/bin/bash
# Rebuild the review scene, reopen it, run the static checks, then render.
set -eu
cd "$(dirname "$0")/.."
B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
scripts/run.sh build
"$B" -b models/giant/propel-s/source/Propel-S.blend --python-exit-code 1 -P scripts/check.py
scripts/run.sh 01 02 03 04 05 06 07 08 09
