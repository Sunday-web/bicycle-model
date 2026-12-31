#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
B="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
if [ "${1:-}" = build ]; then
  "$B" -b --factory-startup --python-exit-code 1 -P scripts/build.py
  shift
fi
if [ "$#" -gt 0 ]; then
  "$B" -b models/giant/propel-s/source/Propel-S.blend --python-exit-code 1 -P scripts/render.py -- "$@"
fi
