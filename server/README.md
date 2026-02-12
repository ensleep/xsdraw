# XSDraw Server

XSDraw 后端服务，提供 MCP 协议支持和 REST API。

## 快速启动

```bash
# 安装依赖
pip install -r requirements.txt

# 启动 MCP 服务器
python3.11 mcp_server.py
```

## 文档

- [REST API 文档](../docs/REST_API.md) - 完整的 REST API 接口说明
- [MCP 工具 API 参考](../docs/MCP_API_REFERENCE.md) - 所有 MCP 工具的详细说明

## 服务端口

- MCP 服务器: `http://localhost:8555`
- WebSocket: `ws://localhost:8555/ws`

## 许可证

MIT License

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
