#!/bin/bash

# XSDraw MCP 服务停止脚本

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$PROJECT_ROOT/.logs"

MCP_PORT=8555
FRONTEND_PORT=3001

echo ""
echo "🛑 停止 XSDraw 服务..."
echo ""

# 停止 MCP 服务器
if lsof -ti:$MCP_PORT > /dev/null 2>&1; then
    echo "   停止 MCP 服务 (端口 $MCP_PORT)..."
    lsof -ti:$MCP_PORT | xargs kill -9 2>/dev/null || true
fi

# 停止前端
if lsof -ti:$FRONTEND_PORT > /dev/null 2>&1; then
    echo "   停止前端服务 (端口 $FRONTEND_PORT)..."
    lsof -ti:$FRONTEND_PORT | xargs kill -9 2>/dev/null || true
fi

# 杀掉相关进程
pkill -f "python3.*mcp_server" 2>/dev/null || true
pkill -f "vite.*excalidraw" 2>/dev/null || true

# 清理 PID 文件
rm -f "$LOG_DIR"/*.pid 2>/dev/null || true

echo ""
echo "✅ 服务已停止"
echo ""
