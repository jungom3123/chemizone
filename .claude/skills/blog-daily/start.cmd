@echo off
rem Windows Task Scheduler entry point: opens a Claude terminal in hc that runs /blog-daily.
cd /d "%~dp0..\..\.."
"%LOCALAPPDATA%\Programs\herdr-core\hc.exe" run --bg --no-parent --label job=blog-daily --cwd "%CD%" claude --permission-mode auto "/blog-daily"
