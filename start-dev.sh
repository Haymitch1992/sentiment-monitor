#!/bin/bash
set -e

echo "========================================"
echo " 启动舆情监控系统（开发模式）"
echo "========================================"

# 创建并激活虚拟环境
if [ ! -d "backend/venv" ]; then
    echo "[1/4] 创建 Python 虚拟环境..."
    python3 -m venv backend/venv
fi

echo "[2/4] 安装 Python 依赖..."
source backend/venv/bin/activate
pip install -r backend/requirements.txt -q

echo "[3/4] 启动后端服务 (http://localhost:8000)..."
PYTHONPATH=$(pwd) uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

echo "[4/4] 启动前端服务 (http://localhost:5173)..."
cd frontend
[ ! -d "node_modules" ] && npm install
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ 服务启动完成！"
echo "   后端 API:   http://localhost:8000"
echo "   API 文档:   http://localhost:8000/docs"
echo "   前端页面:   http://localhost:5173"
echo ""
echo "按 Ctrl+C 停止所有服务"

wait $BACKEND_PID $FRONTEND_PID
