@echo off
REM multi-agent-start.bat - Windows一键启动脚本

echo ==========================================
echo    Multi-Agent 协作系统启动脚本
echo ==========================================

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [X] Python 未安装
    pause
    exit /b 1
)
echo [OK] Python 已安装

REM 检查ngrok
where ngrok >nul 2>&1
if errorlevel 1 (
    echo [X] ngrok 未安装
    echo 请先安装: https://ngrok.com/download
    pause
    exit /b 1
)
echo [OK] ngrok 已安装

echo.
echo ==========================================
echo 1. 启动协调服务器...
echo ==========================================
start "Coordinator" cmd /c "cd /d %~dp0 && python coordinator.py"

echo.
echo 等待服务器启动 (5秒)...
timeout /t 5 /nobreak >nul

echo.
echo ==========================================
echo 2. 启动 ngrok 隧道
echo ==========================================
start "ngrok" cmd /c "ngrok http 8000"

echo.
echo ==========================================
echo [OK] 系统启动中！
echo ==========================================
echo.
echo 请检查:
echo   - Coordinator 窗口: 应显示 "Uvicorn running on http://0.0.0.0:8000"
echo   - ngrok 窗口: 应显示 "Forwarding https://xxx.ngrok-free.app"
echo.
echo 复制 ngrok 的 https://xxx.ngrok-free.app 地址
echo.
pause
