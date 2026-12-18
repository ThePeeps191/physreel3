#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHON="${PYTHON:-.venv/bin/python}"
mkdir -p out/notes
"$PYTHON" src/typeset.py
swiftc -O src/notes.swift -o out/notes-bin
out/notes-bin
"$PYTHON" src/music.py
"$PYTHON" src/render.py --render
bash src/export.sh
