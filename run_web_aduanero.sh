#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
python -m pip install -r requirements_web_aduanero.txt
python web_aduanero/main.py
