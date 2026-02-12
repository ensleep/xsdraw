# XSDraw API 快速参考

## API v5.0 完整功能列表

### 📍 基础信息

- **服务地址**: `http://localhost:8555`
- **MCP 端点**: `http://localhost:8555/mcp`
- **WebSocket**: `ws://localhost:8555/ws`
- **前端画布**: `http://localhost:3001`

---

## 🤖 MCP 工具列表 (共 16 个)

### 创建类工具
| 工具名 | 描述 |
|--------|------|
| `create_mermaid_diagram` | 从 Mermaid 语法创建图表 |
| `create_architecture_diagram` | 创建系统架构图 |
| `create_flowchart` | 创建流程图（自动顺序连接）|
| `add_shape` | 添加形状到画布（不清空现有内容）|
| `add_text` | 添加文字到画布 |
| `add_arrow` | 添加箭头到画布 |

### 读取类工具
| 工具名 | 描述 |
|--------|------|
| `get_canvas_elements` | 获取画布上所有元素的信息（ID、类型、位置、文本等）|
| `check_canvas` | 检查画布健康状态（检测重叠、溢出等问题）|
| `export_canvas` | 导出画布内容（summary/json/mermaid 格式）|
| `export_image` | 将画布导出为图片（PNG/JPG，返回 base64）|

### 修改类工具
| 工具名 | 描述 |
|--------|------|
| `update_element` | 更新元素的属性（文本、颜色、位置等）|
| `delete_elements` | 删除指定的元素 |
| `move_element` | 移动元素（相对移动）|
| `resize_element` | 调整元素大小 |
| `set_element_style` | 设置元素样式（颜色、线条粗细等）|

### 布局类工具
| 工具名 | 描述 |
|--------|------|
| `auto_layout` | 自动重新排列画布上的形状，消除重叠 |
| `clear_canvas_tool` | 清空画布 |

---

## 🎯 场景管理

### 获取场景

```bash
GET /api/scene
```

**响应示例：**

```json
{
  "elements": [...],
  "appState": {...},
  "version": 5
}
```

### 清空场景

```bash
DELETE /api/scene
```

**响应：**

```json
{ "success": true, "message": "场景已清空" }
```

---

## 🎨 创建元素

### 1️⃣ 批量创建元素

**端点：** `POST /api/elements`

**功能：** 同时创建形状、箭头、文本

**示例：**

```json
{
  "shapes": [
    {
      "type": "rectangle", // rectangle | ellipse | diamond
      "position": { "x": 100, "y": 100 },
      "size": { "width": 200, "height": 100 },
      "label": "我的形状", // 可选：内嵌文本
      "style": {
        // 可选：自定义样式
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
      "end": { "x": 500, "y": 150 },
      "label": "连接", // 可选
      "startElementId": "elem_123", // 可选：绑定到起始元素
      "endElementId": "elem_456", // 可选：绑定到结束元素
      "options": {
        // 可选
        "startArrowhead": null, // null | arrow | bar | dot | triangle
        "endArrowhead": "triangle",
        "elbowed": true // 双折角
      }
    }
  ],
  "texts": [
    {
      "position": { "x": 100, "y": 50 },
      "text": "标题文本",
      "fontSize": 24, // 默认: 20
      "fontFamily": 6, // 默认: 6 (清晰字体)
      "strokeColor": "#1e1e1e"
    }
  ],
  "clearExisting": false // 是否清空现有元素
}
```

### 2️⃣ 创建架构图

**端点：** `POST /api/architecture`

**功能：** 自动布局节点并连接

**示例：**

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
      "bidirectional": true
    }
  ],
  "layout": "horizontal", // horizontal | vertical | grid
  "clearExisting": true
}
```

**布局说明：**

- `horizontal` - 水平排列所有节点
- `vertical` - 垂直排列所有节点
- `grid` - 自动计算网格布局

### 3️⃣ 创建流程图

**端点：** `POST /api/flowchart`

**功能：** 自动按顺序连接步骤节点

**示例：**

```json
{
  "steps": [
    { "name": "开始", "type": "ellipse" },
    { "name": "输入数据", "type": "rectangle" },
    { "name": "判断", "type": "diamond" },
    { "name": "处理", "type": "rectangle" },
    { "name": "结束", "type": "ellipse" }
  ],
  "sequential": true, // 是否自动连接
  "layout": "vertical", // vertical | horizontal
  "clearExisting": true
}
```

### 4️⃣ Mermaid 图表

**端点：** `POST /api/mermaid`

**功能：** 使用 Mermaid 语法创建图表

**示例：**

```json
{
  "definition": "graph TD\n    A[开始] --> B{判断}\n    B -->|是| C[继续]\n    B -->|否| D[结束]",
  "clearExisting": true
}
```

**支持的 Mermaid 语法：**

- `graph LR` / `graph TD` - 流程图
- `sequenceDiagram` - 时序图
- 更多详见 Mermaid 官方文档

---

## 📤 导出

**端点：** `POST /api/export`

**支持格式：**

```json
{"format": "json"}        // 导出 JSON
{"format": "excalidraw"}  // 导出 .excalidraw 文件
```

---

## 🎨 默认样式

所有 API 生成的元素默认使用最佳架构图样式：

| 属性           | 默认值      | 说明                     |
| -------------- | ----------- | ------------------------ |
| `strokeWidth`  | 1           | 最细线条                 |
| `roughness`    | 0           | 最平滑（architect 模式） |
| `fillStyle`    | solid       | 实线填充                 |
| `roundness`    | {"type": 3} | 圆角 (形状)              |
| `elbowed`      | true        | 双折角 (箭头)            |
| `endArrowhead` | triangle    | 三角形箭头端点           |

---

## 🐍 Python 客户端快速上手

### 安装依赖

```bash
pip install requests
```

### 基础使用

```python
from client_example import XSDrawClient

client = XSDrawClient()

# 创建架构图
result = client.create_architecture(
    nodes=[
        {"name": "前端", "type": "rectangle"},
        {"name": "API", "type": "rectangle"},
        {"name": "DB", "type": "ellipse"},
    ],
    connections=[
        {"from": "前端", "to": "API", "label": "HTTP"},
        {"from": "API", "to": "DB", "label": "SQL"},
    ]
)

print(result['message'])
```

### 流程图

```python
result = client.create_flowchart(
    steps=[
        {"name": "开始", "type": "ellipse"},
        {"name": "处理", "type": "rectangle"},
        {"name": "结束", "type": "ellipse"},
    ],
    sequential=True,
    layout="vertical",
)
```

### 批量创建

```python
result = client.create_elements(
    shapes=[
        {
            "type": "rectangle",
            "position": {"x": 100, "y": 100},
            "size": {"width": 200, "height": 100},
            "label": "我的形状",
        }
    ],
    texts=[
        {
            "position": {"x": 100, "y": 50},
            "text": "标题",
            "fontSize": 24,
        }
    ]
)
```

### 场景管理

```python
# 获取场景
scene = client.get_scene()
print(f"元素数: {len(scene['elements'])}")

# 清空场景
client.clear_scene()

# 导出
client.export_json("my_diagram.json")
client.export_excalidraw("my_diagram.excalidraw")
```

---

## 🔥 curl 快速示例

### 架构图

```bash
curl -X POST http://localhost:8555/api/architecture \
  -H "Content-Type: application/json" \
  -d '{"nodes": [{"name": "前端", "type": "rectangle"}, {"name": "后端", "type": "rectangle"}], "connections": [{"from": "前端", "to": "后端"}]}'
```

### 流程图

```bash
curl -X POST http://localhost:8555/api/flowchart \
  -H "Content-Type: application/json" \
  -d '{"steps": [{"name": "开始", "type": "ellipse"}, {"name": "处理", "type": "rectangle"}, {"name": "结束", "type": "ellipse"}], "sequential": true}'
```

### Mermaid

```bash
curl -X POST http://localhost:8555/api/mermaid \
  -H "Content-Type: application/json" \
  -d '{"definition": "graph LR\n    A --> B\n    B --> C"}'
```

### 清空

```bash
curl -X DELETE http://localhost:8555/api/scene
```

---

## 🔌 WebSocket 消息格式

### 服务端 → 客户端

#### init - 初始场景

```json
{
  "type": "init",
  "elements": [...],
  "appState": {...},
  "version": 0
}
```

#### scene_update - 场景更新

```json
{
  "type": "scene_update",
  "elements": [...],
  "clearExisting": true,
  "source": "api",
  "timestamp": "2025-02-12T10:00:00"
}
```

#### scene_clear - 清空场景

```json
{
  "type": "scene_clear",
  "timestamp": "2025-02-12T10:00:00"
}
```

#### mermaid_parse - Mermaid 解析请求

```json
{
  "type": "mermaid_parse",
  "definition": "graph LR...",
  "clearExisting": true,
  "source": "api"
}
```

### 客户端 → 服务端

#### local_update - 本地修改

```json
{
  "type": "local_update",
  "elements": [...],
  "timestamp": 1234567890
}
```

#### ping - 心跳

```json
{ "type": "ping" }
```

#### get_scene - 请求场景

```json
{ "type": "get_scene" }
```

---

## 💡 使用技巧

### 1. 自定义颜色

```python
client.create_architecture(
    nodes=[
        {
            "name": "关键服务",
            "type": "rectangle",
            "style": {
                "strokeColor": "#ff0000",
                "backgroundColor": "#ffeeee",
            }
        }
    ]
)
```

### 2. 双向箭头

```json
{
  "connections": [{ "from": "A", "to": "B", "bidirectional": true }]
}
```

### 3. 复杂流程

```python
# 先创建主流程
client.create_flowchart(steps=[...], sequential=True)

# 再添加分支箭头
client.create_elements(
    arrows=[{"start": {...}, "end": {...}}],
    clear=False  # 不清空，追加
)
```

---

## 🧪 测试方法

### 方法 1: 交互式测试

```bash
cd server
python3.11 client_example.py
```

### 方法 2: 完整测试套件

```bash
cd server
python3.11 api_test.py
```

### 方法 3: 直接 curl

```bash
# 测试架构图
curl -X POST http://localhost:8555/api/architecture \
  -H "Content-Type: application/json" \
  -d '{"nodes": [{"name": "A"}, {"name": "B"}], "connections": [{"from": "A", "to": "B"}]}'
```

---

## ⚙️ 高级配置

### 自定义服务器地址

```python
client = XSDrawClient("http://your-server:8555")
```

### 批量操作

```python
# 创建多个图表
for i in range(5):
    client.create_architecture(
        nodes=[{"name": f"Node {j}"} for j in range(3)],
        connections=[{"from": f"Node {j}", "to": f"Node {j+1}"} for j in range(2)],
        clear=(i == 0)  # 第一次清空，后续追加
    )
```

---

## 📝 完整示例脚本

```python
#!/usr/bin/env python3
from client_example import XSDrawClient

# 初始化客户端
client = XSDrawClient()

# 1. 清空画布
client.clear_scene()

# 2. 创建架构图
client.create_architecture(
    nodes=[
        {"name": "前端", "type": "rectangle"},
        {"name": "后端", "type": "rectangle"},
        {"name": "数据库", "type": "ellipse"},
    ],
    connections=[
        {"from": "前端", "to": "后端", "label": "HTTP"},
        {"from": "后端", "to": "数据库", "label": "SQL"},
    ],
    layout="horizontal",
)

# 3. 导出
client.export_excalidraw("my_architecture.excalidraw")

print("✅ 完成！")
```

---

## 🆘 常见问题

### Q: 连接失败？

**A**: 确保后端已启动：

```bash
cd server && python3.11 app.py
```

### Q: 样式不对？

**A**: 检查是否传入了自定义 `style` 覆盖了默认样式

### Q: 箭头没有绑定？

**A**: 确保传入了 `startElementId` 和 `endElementId`

### Q: 元素位置重叠？

**A**: 使用 `architecture` 或 `flowchart` API 自动布局

---

## 🚀 更多示例

访问以下文件查看更多示例：

- `server/client_example.py` - 交互式客户端（9 个示例）
- `server/api_test.py` - 完整测试套件（7 个测试）
- `server/README.md` - 完整 API 文档

**在线 API 文档（Swagger UI）:**

```bash
open http://localhost:8555/docs
```
