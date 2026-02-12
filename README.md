# XSDraw

**基于 Excalidraw 的 AI 可控画布 - 让 AI 助手直接操作画布内容**

通过 MCP (Model Context Protocol) 协议，让 AI 助手（Cherry Studio、Claude Desktop 等）能够直接在 Excalidraw 画布上生成架构图、流程图和 Mermaid 图表。

---

## ✨ 功能特点

- **AI 可控**：通过 MCP 协议，AI 助手可以创建、修改、删除画布元素
- **模型无关**：支持任何兼容 MCP 的 AI 模型（GLM-5、Claude、GPT 等）
- **客户端兼容**：支持 Cherry Studio、Claude Desktop 等 MCP 客户端
- **Mermaid 支持**：直接从 Mermaid 语法生成流程图、架构图
- **实时同步**：前端画布与后端状态实时同步
- **丰富的工具集**：17 个 MCP 工具覆盖创建、读取、修改、布局等操作
- **双模式支持**：支持 Stdio 和 Streamable HTTP 两种 MCP 模式

---

## 🚀 快速开始

### 环境要求

- Node.js 18+
- Python 3.11+
- Yarn

### 安装依赖

```bash
# 安装前端依赖
yarn install

# 安装后端依赖
cd server
pip install -r requirements.txt
```

### 启动服务

#### 方式 1：一键启动（推荐）

```bash
./start_mcp.sh
```

#### 方式 2：分别启动

```bash
# 终端 1：启动后端 MCP 服务器
cd server
python3.11 mcp_server.py

# 终端 2：启动前端画布
yarn start
```

### 停止服务

```bash
./stop_mcp.sh
```

---

## 🌐 服务地址

| 服务 | 地址 |
|------|------|
| 前端画布 | http://localhost:3001 |
| MCP 端点 | http://localhost:8555/mcp |
| WebSocket | ws://localhost:8555/ws |
| API 状态 | http://localhost:8555/ |

---

## 🔧 配置 AI 客户端

XSDraw 通过 MCP 协议与 AI 客户端通信，支持任何兼容 MCP 的 AI 模型和客户端。

### 支持的 AI 模型

- ✅ **GLM-5**（智谱 AI）
- ✅ **Claude**（Anthropic）
- ✅ **GPT 系列**（OpenAI）
- ✅ **Gemini**（Google）
- ✅ 其他支持 MCP 的模型

### 支持的客户端

- ✅ **Cherry Studio**（推荐）
- ✅ **Claude Desktop**
- ✅ 其他支持 MCP 的客户端

### Cherry Studio 配置

详细配置步骤请参考：[Cherry Studio 配置指南](./CHERRY_STUDIO_CONFIG.md)

**快速配置（Stdio 模式）：**

```json
{
  "mcpServers": {
    "xsdraw": {
      "command": "/opt/homebrew/bin/python3.11",
      "args": ["/path/to/xsdraw/server/mcp_stdio.py"]
    }
  }
}
```

**快速配置（HTTP 模式）：**

```json
{
  "mcpServers": {
    "xsdraw": {
      "type": "streamable-http",
      "url": "http://localhost:8555/mcp/"
    }
  }
}
```

---

## 🛠️ MCP 工具列表

### 创建类工具

| 工具名 | 描述 |
|--------|------|
| `create_mermaid_diagram` | 从 Mermaid 语法创建图表 |
| `create_architecture_diagram` | 创建架构图（节点 + 连接） |
| `create_flowchart` | 创建流程图 |
| `add_shape` | 添加形状（矩形、椭圆、菱形等） |
| `add_text` | 添加文本元素 |
| `add_arrow` | 添加箭头/连接线 |

### 读取类工具

| 工具名 | 描述 |
|--------|------|
| `get_canvas_elements` | 获取画布上所有元素信息 |
| `check_canvas` | 检查画布健康状态（重叠、溢出等） |
| `export_canvas` | 导出画布内容（summary/json/mermaid） |
| `export_image` | 将画布导出为图片（PNG/JPG，返回 base64） |

### 修改类工具

| 工具名 | 描述 |
|--------|------|
| `update_element` | 更新元素属性（文本、颜色、大小等） |
| `delete_elements` | 删除指定元素 |
| `move_element` | 移动元素位置 |
| `resize_element` | 调整元素大小 |
| `set_element_style` | 设置元素样式 |

### 布局类工具

| 工具名 | 描述 |
|--------|------|
| `auto_layout` | 自动布局画布元素 |
| `clear_canvas_tool` | 清空画布 |

---

## 💬 使用示例

### 创建 Mermaid 流程图

```
用户: 请在画布上创建一个用户登录流程图：

flowchart TD
    A[用户访问] --> B{已登录?}
    B -->|是| C[进入首页]
    B -->|否| D[显示登录页]
    D --> E[输入账号密码]
    E --> F{验证成功?}
    F -->|是| C
    F -->|否| G[显示错误]
    G --> E

AI: [自动调用 create_mermaid_diagram 工具]
✅ 图表已显示在画布上！
```

### 创建架构图

```
用户: 请创建一个三层架构图，包含：前端、API 网关、数据库

AI: [自动调用 create_architecture_diagram 工具]
✅ 架构图已创建！
```

### 修改元素

```
用户: 把画布上的"用户访问"改成"访客入口"，并改成蓝色

AI: [先调用 get_canvas_elements 获取元素 ID，再调用 update_element]
✅ 已更新元素！
```

---

## 📚 文档

- [Cherry Studio 配置指南](./CHERRY_STUDIO_CONFIG.md) - 完整的 Cherry Studio 配置和故障排查
- [MCP 工具 API 参考](./docs/MCP_API_REFERENCE.md) - 所有 MCP 工具的详细说明
- [REST API 文档](./docs/REST_API.md) - 后端 REST API 接口
- [Excalidraw 原生 API](./docs/EXCALIDRAW_API.md) - Excalidraw 组件的原生 API

---

## 🏗️ 技术架构

```
┌─────────────────┐     MCP      ┌─────────────────┐
│   AI 助手       │ ◄──────────► │   MCP Server    │
│ (Cherry Studio) │   HTTP/Stdio │   (Python)      │
└─────────────────┘              └────────┬────────┘
                                          │ WebSocket
                                          ▼
                                 ┌─────────────────┐
                                 │   前端画布      │
                                 │  (Excalidraw)   │
                                 └─────────────────┘
```

### 核心组件

- **MCP Server** (`mcp_server.py`): FastMCP + Streamable HTTP，对接 AI 客户端
- **WebSocket Bridge**: 实时通信，将 MCP 指令转发到前端画布
- **Excalidraw Frontend**: React 应用，渲染和编辑图表

---

## 🛠️ 项目结构

```
xsdraw/
├── excalidraw-app/          # 前端应用
│   ├── api-bridge/          # WebSocket 桥接层
│   │   └── ApiBridge.tsx    # 核心桥接组件
│   └── ...
├── server/                   # 后端服务
│   ├── mcp_server.py        # HTTP MCP 服务器
│   ├── mcp_stdio.py         # Stdio MCP 服务器
│   ├── app.py               # REST API + WebSocket
│   └── requirements.txt     # Python 依赖
├── docs/                     # 文档目录
│   ├── REST_API.md          # REST API 文档
│   └── EXCALIDRAW_API.md    # Excalidraw 原生 API
├── start_mcp.sh             # 启动脚本
├── stop_mcp.sh              # 停止脚本
└── CHERRY_STUDIO_CONFIG.md  # Cherry Studio 配置指南
```

---

## 🧪 开发命令

```bash
# 类型检查
yarn test:typecheck

# 运行测试
yarn test:update

# 代码格式化
yarn fix

# 启动开发服务器
yarn start
```

---

## ❓ 常见问题

### Q: 前端显示"WebSocket 未连接"

确保后端服务已启动：
```bash
curl http://localhost:8555/
```

### Q: Mermaid 图表不显示

1. 刷新浏览器页面
2. 检查浏览器 Console 是否有错误
3. 确认 Mermaid 语法正确

### Q: MCP 工具调用失败

1. 确认前端画布页面已打开 (http://localhost:3001)
2. 检查后端日志：`tail -f .logs/mcp_server.log`
3. 重启服务：`./stop_mcp.sh && ./start_mcp.sh`

---

## 📝 许可证

MIT License

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.

---

## 🤝 参与贡献

欢迎提交 Issue 和 Pull Request！

GitHub: https://github.com/itshen/xsdraw

---

## 🙏 致谢

本项目基于 [Excalidraw](https://github.com/excalidraw/excalidraw) 开发。
VibeCoding 基模 - ChatGLM-5 
