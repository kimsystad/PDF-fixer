#!/bin/bash
# Dobbeltklikk i Finder for å starte PDF-fixer.
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "Set opp Python-miljø første gong …"
  python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt || exit 1
fi
exec .venv/bin/python pdf_fixer_gui.py "$@"
