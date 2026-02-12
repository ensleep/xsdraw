# XSDraw API 协同编辑系统

通过 REST API 和 WebSocket 控制 Excalidraw 画布，支持双向同步。

## 快速开始

### 一键启动

```bash
./start.sh
```

这将同时启动：
- 后端 API 服务（随机端口 8000-9000）
- 前端画布（浏览器自动打开）

### 使用 API

启动后，在新终端窗口运行：

```bash
cd server
python3 client_example.py
```

## 功能特性

### ✅ 双向同步

| 方向 | 说明 |
|-----|------|
| 前端 → 后端 | 用户在画布上编辑，自动同步到后端 |
| 后端 → 前端 | API 修改画布，实时推送到前端显示 |

### ✅ REST API

| 端点 | 方法 | 功能 |
|-----|------|------|
| `/api/scene` | GET | 获取当前场景 |
| `/api/scene` | DELETE | 清空画布 |
| `/api/elements` | POST | 创建自定义元素 |
| `/api/architecture` | POST | 创建架构图 |
| `/api/export` | POST | 导出 (SVG/JSON) |

### ✅ 架构图生成

简化 API，快速生成架构图：

```bash
curl -X POST http://localhost:8080/api/architecture \
  -H "Content-Type: application/json" \
  -d '{
    "nodes": [
      {"name": "前端", "type": "ellipse"},
      {"name": "后端", "type": "rectangle"},
      {"name": "数据库", "type": "diamond"}
    ],
    "connections": [
      {"from": "前端", "to": "后端"},
      {"from": "后端", "to": "数据库"}
    ],
    "layout": "horizontal"
  }'
```

## 节点类型

| 类型 | 用途 |
|-----|------|
| `rectangle` | 服务、组件（默认） |
| `ellipse` | 用户、客户端 |
| `diamond` | 数据库、存储 |

## 布局方式

| 布局 | 说明 |
|-----|------|
| `horizontal` | 水平排列 |
| `vertical` | 垂直排列 |
| `grid` | 网格排列 |

## Python 客户端

```python
from client_example import XSDrawClient

client = XSDrawClient("http://localhost:8080")

# 创建架构图
client.create_architecture(
    nodes=[
        {"name": "前端", "type": "ellipse"},
        {"name": "后端", "type": "rectangle"},
    ],
    connections=[
        {"from": "前端", "to": "后端"},
    ]
)

# 清空画布
client.clear_scene()

# 导出 JSON
json_data = client.export_json()
```

## 文件结构

```
xsdraw/
├── server/
│   ├── app.py              # FastAPI 后端服务
│   ├── client_example.py   # Python 客户端示例
│   └── requirements.txt    # Python 依赖
│
├── excalidraw-app/
│   └── api-bridge/
│       └── ApiBridge.tsx   # WebSocket 同步组件
│
├── start.sh                # 一键启动脚本
├── PRD.md                  # 产品需求文档
└── API list.md             # Excalidraw API 列表
```

---

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
