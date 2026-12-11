@echo off
rem One click to put Aria on the internet from this PC, free and with no account: the voice
rem worker (WSL), the API and job worker, the website (production build), and a Cloudflare quick
rem tunnel that gives a public https://....trycloudflare.com address.
rem The address works while this PC is on and these windows are open. It changes each time the
rem tunnel starts; the new one is shown here, copied to the clipboard and saved in
rem data\public_url.txt. To stop, close the windows this opens.
title Starting Aria (public)
cd /d "%~dp0.."

echo Starting Aria for the internet...
echo.

rem 1. Voice worker, in WSL. "[a]gent" keeps pgrep from finding its own command line.
wsl -d Ubuntu -- bash -lc "pgrep -f '[a]gent.voice_agent start' >/dev/null"
if %errorlevel%==0 (
    echo Voice worker: already running
) else (
    echo Voice worker: starting
    start "Aria voice worker - close to stop" wsl -d Ubuntu --cd "%CD%" -- bash -lc "exec $HOME/aria-venv/bin/python -m agent.voice_agent start"
)

rem 2. API on port 8000 and the job worker.
curl.exe -s -f -o nul http://localhost:8000/health
if %errorlevel%==0 (
    echo API: already running
) else (
    echo API and job worker: starting
    start "Aria API - close to stop" cmd /k uv run python -m uvicorn api.main:app --port 8000
    start "Aria job worker - close to stop" cmd /k uv run python -m api.worker
)

rem 3. Website on port 3000, built for public mode: the browser calls /api on the same address
rem    and the website forwards it to the API. Built once; rebuilt if the build is missing.
curl.exe -s -o nul http://localhost:3000/
if %errorlevel%==0 (
    echo Website: already running on port 3000. If it is the "npm run dev" one, close it and
    echo run this again, because the dev website cannot forward /api.
) else (
    if not exist web\.next\BUILD_ID (
        echo Website: building, about a minute...
        pushd web
        set NEXT_PUBLIC_API_URL=/api
        set API_PROXY_TARGET=http://127.0.0.1:8000
        call npx.cmd next build
        popd
    )
    echo Website: starting
    start "Aria website - close to stop" cmd /k "cd web && set API_PROXY_TARGET=http://127.0.0.1:8000&& npx.cmd next start -p 3000"
)

echo.
echo Waiting for Aria to be ready...
set /a tries=0
:wait
curl.exe -s -f -o nul http://localhost:3000/ && curl.exe -s -f -o nul http://localhost:3000/api/health && goto ready
set /a tries+=1
if %tries% geq 90 (
    echo Aria is taking longer than usual. Check the Aria windows for errors.
    pause
    exit /b 1
)
timeout /t 2 /nobreak >nul
goto wait

:ready
rem 4. The public address.
if exist data\tunnel.log del data\tunnel.log
set CLOUDFLARED=cloudflared
if exist "%ProgramFiles(x86)%\cloudflared\cloudflared.exe" set CLOUDFLARED="%ProgramFiles(x86)%\cloudflared\cloudflared.exe"
if exist "%ProgramFiles%\cloudflared\cloudflared.exe" set CLOUDFLARED="%ProgramFiles%\cloudflared\cloudflared.exe"
start "Aria public link (Cloudflare) - close to stop" cmd /k %CLOUDFLARED% tunnel --no-autoupdate --url http://localhost:3000 --logfile data\tunnel.log
set /a tries=0
:url
timeout /t 2 /nobreak >nul
powershell -NoProfile -Command "$m = Select-String -Path 'data\tunnel.log' -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' -ErrorAction SilentlyContinue | Select-Object -First 1; if ($m) { $u = $m.Matches[0].Value; Set-Content -Path 'data\public_url.txt' -Value $u -Encoding ascii; Set-Clipboard $u; exit 0 } else { exit 1 }"
if %errorlevel%==0 goto done
set /a tries+=1
if %tries% geq 30 (
    echo The tunnel did not give an address. Check the "Aria public link" window.
    pause
    exit /b 1
)
goto url

:done
set /p URL=<data\public_url.txt
echo.
echo Aria is on the internet at:
echo.
echo     %URL%
echo.
echo (copied to the clipboard; also saved in data\public_url.txt)
start "" %URL%
pause
