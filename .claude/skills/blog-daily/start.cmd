@echo off
rem Windows Task Scheduler entry point; the work is in start.ps1.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
