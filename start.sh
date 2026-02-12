#!/bin/bash

# XSDraw 一键启动脚本
# 同时启动后端 API 和前端画布
#
# 使用方法: ./start.sh

echo ""
echo "╔════════════════════════════════════════════╗"
echo "║         XSDraw API 协同编辑系统            ║"
echo "║         一键启动脚本                       ║"
echo "╚════════════════════════════════════════════╝"
echo ""

# 进入项目目录
cd "$(dirname "$0")"
PROJECT_DIR=$(pwd)

# ========== 1. 检查/安装 Python 依赖 ==========
echo "[1/4] 🔍 检查 Python 依赖..."
pip3 install -q fastapi uvicorn websockets pydantic python-multipart 2>/dev/null
if [ $? -eq 0 ]; then
    echo "      ✅ Python 依赖就绪"
else
    echo "      ⚠️ Python 依赖安装失败，请手动安装: pip3 install fastapi uvicorn websockets pydantic"
fi

# ========== 2. 启动后端 API ==========
echo ""
echo "[2/4] 🚀 启动后端 API 服务..."
cd "$PROJECT_DIR/server"

# 后台启动
python3 app.py > /tmp/xsdraw-server.log 2>&1 &
SERVER_PID=$!
cd "$PROJECT_DIR"

# 等待启动
sleep 2

# 获取端口
SERVER_PORT=$(grep -o "localhost:[0-9]*" /tmp/xsdraw-server.log 2>/dev/null | head -1 | cut -d: -f2)
if [ -z "$SERVER_PORT" ]; then
    SERVER_PORT=$(lsof -i -P 2>/dev/null | grep LISTEN | grep "$SERVER_PID" | head -1 | awk '{print $9}' | cut -d: -f2)
fi

if [ -z "$SERVER_PORT" ]; then
    SERVER_PORT="8080"
fi

# 更新配置
if [ -f ".env.development" ]; then
    if grep -q "VITE_API_WS_URL" .env.development; then
        sed -i.bak "s|VITE_API_WS_URL=.*|VITE_API_WS_URL=ws://localhost:$SERVER_PORT/ws|" .env.development 2>/dev/null || \
        sed -i '' "s|VITE_API_WS_URL=.*|VITE_API_WS_URL=ws://localhost:$SERVER_PORT/ws|" .env.development 2>/dev/null
    else
        echo "VITE_API_WS_URL=ws://localhost:$SERVER_PORT/ws" >> .env.development
    fi
fi

echo "      ✅ 后端 API 已启动 (端口: $SERVER_PORT)"

# ========== 3. 检查/安装前端依赖 ==========
echo ""
echo "[3/4] 🔍 检查前端依赖..."
if [ ! -d "node_modules" ]; then
    echo "      📦 安装前端依赖（首次需要几分钟）..."
    yarn install --silent 2>/dev/null || npm install --silent 2>/dev/null
fi
echo "      ✅ 前端依赖就绪"

# ========== 4. 启动前端 ==========
echo ""
echo "[4/4] 🚀 启动前端画布..."
echo ""
echo "╔════════════════════════════════════════════╗"
echo "║  服务已启动！                              ║"
echo "╠════════════════════════════════════════════╣"
echo "║  📍 后端 API:   http://localhost:$SERVER_PORT"
echo "║  📖 API 文档:   http://localhost:$SERVER_PORT/docs"
echo "║  🔌 WebSocket:  ws://localhost:$SERVER_PORT/ws"
echo "╠════════════════════════════════════════════╣"
echo "║  使用方法:                                 ║"
echo "║  1. 浏览器会自动打开画布                   ║"
echo "║  2. 在画布上自由编辑                       ║"
echo "║  3. 另开终端运行:                          ║"
echo "║     cd server && python3 client_example.py ║"
echo "║  4. 选择示例生成架构图                     ║"
echo "╠════════════════════════════════════════════╣"
echo "║  按 Ctrl+C 停止所有服务                    ║"
echo "╚════════════════════════════════════════════╝"
echo ""

# 保存 PID 到文件
echo $SERVER_PID > /tmp/xsdraw-server.pid

# 捕获退出
cleanup() {
    echo ""
    echo "🛑 正在停止服务..."
    if [ -f /tmp/xsdraw-server.pid ]; then
        kill $(cat /tmp/xsdraw-server.pid) 2>/dev/null
        rm /tmp/xsdraw-server.pid
    fi
    exit 0
}
trap cleanup SIGINT SIGTERM

# 启动前端
yarn start
