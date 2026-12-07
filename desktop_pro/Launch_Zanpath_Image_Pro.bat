@echo off
cd /d %~dp0
python zanpath_image_pro.py
if errorlevel 1 pause
