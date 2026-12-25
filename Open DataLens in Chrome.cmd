@echo off
cd /d "%~dp0"
python start_chrome.py
if errorlevel 1 pause

