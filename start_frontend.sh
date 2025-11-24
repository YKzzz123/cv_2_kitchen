#!/bin/bash
echo "正在启动前端服务器..."
echo ""
echo "前端界面将在浏览器中自动打开"
echo "如果没有自动打开，请手动访问: http://localhost:8000"
echo ""
echo "按 Ctrl+C 停止服务器"
echo ""

cd frontend
python3 -m http.server 8000


