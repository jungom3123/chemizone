@echo off
cd /d "%~dp0"
python scripts/build_blog.py build
if errorlevel 1 goto failed
python scripts/package_cafe24.py
if errorlevel 1 goto failed
echo Ready: production_artifacts\cafe24\chemizone-cafe24-site.zip
pause
exit /b 0
:failed
echo Export failed. Please check the error above.
pause
exit /b 1
