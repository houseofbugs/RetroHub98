@echo off
title RetroHub 98 - Digital Forge Systems (dfsys.it)
cd /d "%~dp0"
py -3 retrohub98.py --headless
if errorlevel 1 (
    python retrohub98.py --headless
)
pause
