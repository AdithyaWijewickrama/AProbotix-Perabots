@echo off
echo GuardianBot Quick Drive - http://127.0.0.1:8765/
echo Keep this window open while driving. Disable drive before closing it.
"%USERPROFILE%\.platformio\penv\Scripts\python.exe" "%~dp0Drive\open_drive.py"
