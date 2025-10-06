@echo off
REM Chạy widget và giữ cửa sổ lại để xem lỗi (nếu có)

set "CURRENT_DIR=%~dp0"
cd /d "%CURRENT_DIR%"

echo Starting Network Speed Widget...
python run.py

echo.
echo Process finished.
pause