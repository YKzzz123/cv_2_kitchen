@echo off
chcp 65001 >nul
echo 正在启动超市场景视觉问答系统后端服务器...
echo.

cd backend
python app.py

pause


