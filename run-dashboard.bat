@echo off
REM Chạy dashboard

set "CURRENT_DIR=%~dp0"
cd /d "%CURRENT_DIR%"

echo Starting Network Monitoring Dashboard...
python -m src.network_speed_widget.dashboard

pause