@echo off
rem Windows Task Scheduler entry point: opens a Claude terminal in hc that runs /blog-daily.
rem The prompt is sent after startup because a prompt passed as an argument is dropped by hc run.
cd /d "%~dp0..\..\.."
set HC="%LOCALAPPDATA%\Programs\herdr-core\hc.exe"
set NAME=blog-daily-%RANDOM%
%HC% run --bg --no-parent --name %NAME% --label job=blog-daily --cwd "%CD%" claude --permission-mode auto
%HC% wait %NAME% --timeout 60
%HC% send %NAME% "/blog-daily"
