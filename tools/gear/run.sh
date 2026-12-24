#!/bin/sh
# ./run.sh hero|small|stage [--only N ...] [--draft]   (quiet)
"/c/Program Files/Blender Foundation/Blender 5.1/blender.exe" -b -P "$(dirname "$0")/shots.py" -- "$@" 2>&1 | grep -E "Rendering|built|Error|error|line [0-9]"
