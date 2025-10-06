@echo off
REM File này dùng để khởi động widget "tàng hình" cùng Windows

set "CURRENT_DIR=%~dp0"
cd /d "%CURRENT_DIR%"

REM Sử dụng pythonw.exe để không hiện cửa sổ console
REM Lệnh "start" sẽ chạy tiến trình và thoát ngay lập tức
start "NetworkSpeedWidget" pythonw run.py