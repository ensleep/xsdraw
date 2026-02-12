#!/bin/bash

# XSDraw MCP 服务启动脚本
# 固定端口: MCP=8555, 前端=3001

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVER_DIR="$PROJECT_ROOT/server"
LOG_DIR="$PROJECT_ROOT/.logs"

MCP_PORT=8555
FRONTEND_PORT=3001

mkdir -p "$LOG_DIR"

echo ""
echo "============================================================"
echo "  XSDraw MCP 服务启动"
echo "============================================================"
echo ""

# 停止旧进程
echo "🧹 清理旧进程..."

# 杀掉占用 MCP 端口的进程
if lsof -ti:$MCP_PORT > /dev/null 2>&1; then
    echo "   停止 MCP 服务 (端口 $MCP_PORT)..."
    lsof -ti:$MCP_PORT | xargs kill -9 2>/dev/null || true
fi

# 杀掉占用前端端口的进程
if lsof -ti:$FRONTEND_PORT > /dev/null 2>&1; then
    echo "   停止前端服务 (端口 $FRONTEND_PORT)..."
    lsof -ti:$FRONTEND_PORT | xargs kill -9 2>/dev/null || true
fi

# 杀掉相关 Python 进程
pkill -f "python3.*mcp_server" 2>/dev/null || true

sleep 2

# 启动 MCP 服务器
echo "🚀 启动 MCP 服务器 (端口 $MCP_PORT)..."
cd "$SERVER_DIR"
nohup python3.11 mcp_server.py > "$LOG_DIR/mcp_server.log" 2>&1 &
MCP_PID=$!
echo "   PID: $MCP_PID"
echo "$MCP_PID" > "$LOG_DIR/mcp_server.pid"

# 等待 MCP 服务器
echo "⏳ 等待 MCP 服务器启动..."
for i in {1..10}; do
    if curl -s http://localhost:$MCP_PORT/ > /dev/null 2>&1; then
        echo "✅ MCP 服务器启动成功"
        break
    fi
    sleep 1
done

if ! curl -s http://localhost:$MCP_PORT/ > /dev/null 2>&1; then
    echo "❌ MCP 服务器启动失败，请查看日志:"
    echo "   tail -f $LOG_DIR/mcp_server.log"
    exit 1
fi

# 启动前端（指定固定端口）
echo "🚀 启动前端画布 (端口 $FRONTEND_PORT)..."
cd "$PROJECT_ROOT"
export VITE_APP_PORT=$FRONTEND_PORT
nohup yarn start > "$LOG_DIR/frontend.log" 2>&1 &
FRONTEND_PID=$!
echo "   PID: $FRONTEND_PID"
echo "$FRONTEND_PID" > "$LOG_DIR/frontend.pid"

# 等待前端启动
echo "⏳ 等待前端启动..."
for i in {1..30}; do
    if curl -s http://localhost:$FRONTEND_PORT/ > /dev/null 2>&1; then
        echo "✅ 前端启动成功"
        break
    fi
    sleep 2
done

echo ""
echo "============================================================"
echo "✅ 服务已启动"
echo "============================================================"
echo ""
echo "📍 服务地址："
echo "   前端画布:  http://localhost:$FRONTEND_PORT"
echo "   MCP 端点:  http://localhost:$MCP_PORT/mcp"
echo ""
echo "📋 Cherry Studio 配置（推荐 stdio 模式）："
echo "   类型: stdio"
echo "   命令: /opt/homebrew/bin/python3.11"
echo "   参数: $SERVER_DIR/mcp_stdio.py"
echo ""
echo "📝 查看日志："
echo "   tail -f $LOG_DIR/mcp_server.log"
echo "   tail -f $LOG_DIR/frontend.log"
echo ""
echo "🛑 停止服务："
echo "   $PROJECT_ROOT/stop_mcp.sh"
echo ""
