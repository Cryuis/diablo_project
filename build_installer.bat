@echo off
rem Builds NexodusSetup.exe, the installer that players download.
rem Only needed after Launcher.exe or the installer's pictures change.
rem Needs NSIS once: https://nsis.sourceforge.io
cd /d "%~dp0"
python -m pip install -r requirements.txt || goto :failed
python tools\installer\build_installer.py || goto :failed
echo.
echo Done. Upload NexodusSetup.exe to the Releases page on GitHub.
pause
exit /b 0
:failed
echo.
echo The build failed. See the messages above.
pause
exit /b 1
