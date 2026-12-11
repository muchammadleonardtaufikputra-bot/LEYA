@echo off
REM LEYA - jalankan HUD + Bubble mengambang bersamaan.
REM File ini harus sejajar dengan main.py dan bubble.py. Double-click untuk jalan.
cd /d "%~dp0"
powershell -NoProfile -NonInteractive -Command "$p = Get-CimInstance Win32_Process -Filter 'Name=''python.exe''' | Where-Object { $_.CommandLine -match 'main\.py' }; if (-not $p) { Start-Process py -ArgumentList '-3.13','main.py' -WorkingDirectory '%~dp0' }"
timeout /t 2 /nobreak >nul
start "" py -3.13 bubble.py
