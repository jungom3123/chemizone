@echo off
rem Opens the redesign lab at http://127.0.0.1:8770/redesign-lab/
cd /d "%~dp0"
python serve.py --open
