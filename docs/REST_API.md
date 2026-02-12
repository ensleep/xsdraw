# XSDraw API Server

Excalidraw 画布 API 服务 - 支持双向实时同步

## 功能特性

✅ **完整的元素创建** - 直接生成 Excalidraw 完整格式元素  
✅ **架构图自动布局** - 水平、垂直、网格布局  
✅ **流程图支持** - 自动顺序连接步骤  
✅ **Mermaid 集成** - 支持 Mermaid 语法创建图表  
✅ **实时同步** - WebSocket 双向同步  
✅ **最佳样式** - 默认使用最佳架构图样式（最细线条、最平滑、圆角、双折角箭头）

## 快速开始

### 1. 安装依赖

```bash
cd server
pip install -r requirements.txt
```

### 2. 启动服务

```bash
python3.11 app.py
```

服务将在 `http://localhost:8555` 启动

### 3. 访问 API 文档

打开浏览器访问：`http://localhost:8555/docs`

## API 端点

### 场景管理

#### 获取当前场景

```bash
GET /api/scene
```

#### 清空场景

```bash
DELETE /api/scene
```

### 元素创建

#### 1. 批量创建元素

```bash
POST /api/elements
```

**请求体：**

```json
{
  "shapes": [
    {
      "type": "rectangle",
      "position": { "x": 100, "y": 100 },
      "size": { "width": 200, "height": 100 },
      "label": "我的形状",
      "style": {
        "strokeColor": "#ff0000",
        "backgroundColor": "#ffcccc",
        "strokeWidth": 1,
        "roughness": 0
      }
    }
  ],
  "arrows": [
    {
      "start": { "x": 300, "y": 150 },
      "end": { "x": 400, "y": 150 },
      "label": "连接",
      "options": {
        "startArrowhead": null,
        "endArrowhead": "triangle",
        "elbowed": true
      }
    }
  ],
  "texts": [
    {
      "position": { "x": 100, "y": 50 },
      "text": "标题文本",
      "fontSize": 24
    }
  ],
  "clearExisting": false
}
```

#### 2. 创建架构图

```bash
POST /api/architecture
```

**请求体：**

```json
{
  "nodes": [
    { "name": "前端", "type": "rectangle" },
    { "name": "API 网关", "type": "rectangle" },
    { "name": "数据库", "type": "ellipse" }
  ],
  "connections": [
    { "from": "前端", "to": "API 网关", "label": "HTTP" },
    {
      "from": "API 网关",
      "to": "数据库",
      "label": "SQL",
      "bidirectional": false
    }
  ],
  "layout": "horizontal",
  "clearExisting": true
}
```

**布局选项：**

- `horizontal` - 水平布局
- `vertical` - 垂直布局
- `grid` - 网格布局

#### 3. 创建流程图

```bash
POST /api/flowchart
```

**请求体：**

```json
{
  "steps": [
    { "name": "开始", "type": "ellipse" },
    { "name": "输入数据", "type": "rectangle" },
    { "name": "处理数据", "type": "rectangle" },
    { "name": "判断结果", "type": "diamond" },
    { "name": "结束", "type": "ellipse" }
  ],
  "sequential": true,
  "layout": "vertical",
  "clearExisting": true
}
```

#### 4. Mermaid 语法

```bash
POST /api/mermaid
```

**请求体：**

```json
{
  "definition": "graph LR\n    A[用户] --> B[服务器]\n    B --> C[(数据库)]",
  "clearExisting": true
}
```

### 导出

#### 导出场景

```bash
POST /api/export
```

**请求体：**

```json
{
  "format": "json" // 或 "excalidraw"
}
```

## Python 客户端示例

### 基础使用

```python
import requests

# 创建架构图
response = requests.post(
    "http://localhost:8555/api/architecture",
    json={
        "nodes": [
            {"name": "前端", "type": "rectangle"},
            {"name": "后端", "type": "rectangle"},
            {"name": "数据库", "type": "ellipse"}
        ],
        "connections": [
            {"from": "前端", "to": "后端", "label": "HTTP"},
            {"from": "后端", "to": "数据库", "label": "SQL"}
        ],
        "layout": "horizontal"
    }
)

print(response.json())
```

### 使用客户端类

```python
from api_test import XSDrawAPI

api = XSDrawAPI()

# 创建架构图
result = api.create_architecture(
    nodes=[
        {"name": "前端", "type": "rectangle"},
        {"name": "API", "type": "rectangle"},
        {"name": "DB", "type": "ellipse"},
    ],
    connections=[
        {"from": "前端", "to": "API"},
        {"from": "API", "to": "DB"},
    ]
)

print(result['message'])
```

### 运行完整测试

```bash
cd server
python3.11 api_test.py
```

## curl 示例

### 创建简单架构图

```bash
curl -X POST http://localhost:8555/api/architecture \
  -H "Content-Type: application/json" \
  -d '{
    "nodes": [
      {"name": "前端", "type": "rectangle"},
      {"name": "API 网关", "type": "rectangle"},
      {"name": "数据库", "type": "ellipse"}
    ],
    "connections": [
      {"from": "前端", "to": "API 网关", "label": "HTTP"},
      {"from": "API 网关", "to": "数据库", "label": "SQL"}
    ],
    "layout": "horizontal"
  }'
```

### 创建流程图

```bash
curl -X POST http://localhost:8555/api/flowchart \
  -H "Content-Type: application/json" \
  -d '{
    "steps": [
      {"name": "开始", "type": "ellipse"},
      {"name": "处理", "type": "rectangle"},
      {"name": "结束", "type": "ellipse"}
    ],
    "sequential": true,
    "layout": "vertical"
  }'
```

### Mermaid 图表

```bash
curl -X POST http://localhost:8555/api/mermaid \
  -H "Content-Type: application/json" \
  -d '{
    "definition": "graph TD\n    A[开始] --> B{判断}\n    B -->|是| C[继续]\n    B -->|否| D[结束]"
  }'
```

### 清空画布

```bash
curl -X DELETE http://localhost:8555/api/scene
```

### 获取当前场景

```bash
curl http://localhost:8555/api/scene
```

## 默认样式

所有生成的元素默认使用最佳架构图样式：

- **线条宽度**: 1 (最细)
- **粗糙度**: 0 (最平滑，architect 模式)
- **填充样式**: solid (实线填充)
- **圆角**: 启用 (type 3)
- **箭头类型**: 双折角 (elbowed)
- **箭头端点**: 三角形 (triangle)

## WebSocket 实时同步

连接到 `ws://localhost:8555/ws` 实现双向同步：

### 消息类型

**服务端 → 客户端：**

- `init` - 初始场景
- `scene_update` - 场景更新
- `scene_clear` - 场景清空
- `mermaid_parse` - Mermaid 解析请求

**客户端 → 服务端：**

- `ping` - 心跳
- `get_scene` - 请求场景
- `local_update` - 本地更新（前端编辑）

## 技术栈

- **FastAPI** - 现代 Python Web 框架
- **Uvicorn** - ASGI 服务器
- **WebSockets** - 实时通信
- **Pydantic** - 数据验证

## 版本

**v2.0.0** - 完整 Excalidraw 元素格式，完美样式支持

## License

MIT License

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
