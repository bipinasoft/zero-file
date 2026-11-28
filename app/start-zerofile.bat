@echo off
REM Starts ZeroFile (Postgres + API + Web) with Docker. Output is saved to start-log.txt
cd /d "%~dp0"
echo Starting ZeroFile... this takes a few minutes the first time.
docker compose up --build -d > start-log.txt 2>&1
docker compose ps >> start-log.txt 2>&1
type start-log.txt
echo.
echo Web app: http://localhost:8080    API docs: http://localhost:8000/docs
start "" http://localhost:8080
timeout /t 15
