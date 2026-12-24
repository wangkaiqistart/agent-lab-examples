#!/usr/bin/env bash
set -eu
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest --collect-only -q
.venv/bin/python -m pytest -q
