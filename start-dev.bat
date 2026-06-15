@echo off
echo ========================================
echo  启动舆情监控系统（开发模式）
echo ========================================

:: 检查 Python 虚拟环境
if not exist "backend\venv" (
    echo [1/4] 创建 Python 虚拟环境...
    python -m venv backend\venv
)

echo [2/4] 安装 Python 依赖...
call backend\venv\Scripts\activate.bat
pip install -r backend\requirements.txt -q

echo [3/4] 启动后端服务 (http://localhost:8000)...
set PYTHONPATH=%~dp0
start "后端服务" cmd /k "call backend\venv\Scripts\activate.bat && uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000"

echo [4/4] 安装前端依赖并启动 (http://localhost:5173)...
cd frontend
if not exist "node_modules" (
    npm install
)
start "前端服务" cmd /k "npm run dev"
cd ..

echo.
echo ✅ 服务启动完成！
echo    后端 API:   http://localhost:8000
echo    API 文档:   http://localhost:8000/docs
echo    前端页面:   http://localhost:5173
echo.
echo 注意：请确保已配置 backend\.env 文件（复制 backend\.env.example）
pause
