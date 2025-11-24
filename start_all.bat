@echo off
chcp 65001 >nul
echo ========================================
echo 超市场景视觉问答系统 - 完整启动
echo ========================================
echo.
echo 注意：需要打开两个终端窗口
echo 1. 第一个窗口运行后端服务器（本脚本）
echo 2. 第二个窗口运行前端服务器（start_frontend.bat）
echo.
echo 或者：
echo - 在浏览器中直接打开 frontend/index.html
echo - 但需要确保后端服务器正在运行
echo.
echo 按任意键启动后端服务器...
pause >nul

cd backend
python app.py


