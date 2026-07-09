@echo off
cd /d %~dp0
python -m pip install -r requirements_web_aduanero.txt
python web_aduanero\main.py
pause
