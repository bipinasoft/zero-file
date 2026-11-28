@echo off
REM Stops ZeroFile containers (data is kept)
cd /d "%~dp0"
docker compose down
timeout /t 5
