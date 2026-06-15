@echo off
title 🍅 番茄钟
echo.
echo   🍅 正在启动番茄钟...
echo.
cd /d "%~dp0"
python main.py
if %errorlevel% neq 0 (
    echo.
    echo   ❌ 启动失败！请确保已安装 Python。
    echo   下载: https://www.python.org/downloads/
    echo.
    pause
)
