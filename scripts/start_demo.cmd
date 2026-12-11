@echo off
rem One click to run Aria locally on Windows: the voice worker (in WSL), the app (API, job
rem worker and web), then the browser. Anything already running is left as it is.
rem To stop Aria, close the two windows this opens.
title Starting Aria
cd /d "%~dp0.."

echo Starting Aria...
echo.

rem 1. Voice worker, in WSL (Windows Smart App Control blocks one of its libraries).
rem    "[a]gent" keeps pgrep from finding its own command line.
wsl -d Ubuntu -- bash -lc "pgrep -f '[a]gent.voice_agent start' >/dev/null"
if %errorlevel%==0 (
    echo Voice worker: already running
) else (
    echo Voice worker: starting in its own window
    start "Aria voice worker - close to stop" wsl -d Ubuntu --cd "%CD%" -- bash -lc "exec $HOME/aria-venv/bin/python -m agent.voice_agent start"
)

rem 2. The app: API on port 8000, job worker, web on port 3000.
curl.exe -s -o nul http://localhost:3000/
if %errorlevel%==0 (
    echo App: already running
) else (
    echo App: starting in its own window
    start "Aria app - close to stop" cmd /k npm.cmd run dev
)

rem 3. Wait for the web page and the API, then open the browser.
echo.
echo Waiting for Aria to be ready (about 30 seconds)...
set /a tries=0
:wait
curl.exe -s -f -o nul http://localhost:3000/ && curl.exe -s -f -o nul http://localhost:8000/health && goto ready
set /a tries+=1
if %tries% geq 60 goto slow
timeout /t 2 /nobreak >nul
goto wait

:slow
echo.
echo Aria is taking longer than usual. Check the "Aria app" window for errors.
pause
exit /b 1

:ready
rem The voice worker needs a few more seconds to register with LiveKit.
timeout /t 10 /nobreak >nul
start "" http://localhost:3000/
echo.
echo Aria is running. Candidates: Apply. Hiring team: HR login.
echo This window closes in 10 seconds.
timeout /t 10 >nul
exit /b 0
