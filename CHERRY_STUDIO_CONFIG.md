# Cherry Studio 配置指南

> **提示**：XSDraw 通过 MCP 协议工作，支持任何 AI 模型（GLM-5、Claude、GPT、Gemini 等）。选择你喜欢的模型即可！

## 方式 1：Streamable HTTP 模式（推荐）⭐

**优点：** 与 xsmem_mcp 相同架构，完全支持 MCP 协议

### 配置步骤

1. **启动服务**
   ```bash
   cd /Users/easontsui/Documents/GitHub/xsdraw
   
   # 启动 MCP 服务器
   cd server
   python3.11 mcp_server.py &
   
   # 启动前端
   cd ..
   yarn start
   ```
   
   或使用一键启动脚本：
   ```bash
   ./start_mcp.sh
   ```

2. **在 Cherry Studio 中配置 MCP**
   
   打开 Cherry Studio → 设置 → MCP 服务器 → 添加服务器
   
   **配置如下：**
   - **名称**: `xsdraw`
   - **类型**: `Streamable HTTP`
   - **URL**: `http://localhost:8555/mcp/`
   
   **重要：URL 必须以斜杠结尾！** ✅ `/mcp/` ❌ `/mcp`
   
   或者直接编辑配置文件：
   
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

3. **选择 AI 模型**
   
   在 Cherry Studio 中选择你喜欢的模型：
   - **GLM-5**（智谱 AI）- 推荐，中文理解优秀
   - **Claude 3.5 Sonnet** - 推荐，工具调用准确
   - **GPT-4** - 可用
   - **Gemini** - 可用

4. **测试**
   
   在 Cherry Studio 中说：
   ```
   帮我画一个系统架构图，包含前端、后端和数据库
   ```
   
   AI 会自动调用工具，图表会显示在浏览器的画布上！

---

## 方式 2：stdio 模式

**优点：** 不需要启动 HTTP 服务器，Cherry Studio 直接启动进程

### 配置步骤

1. **启动前端画布**
   ```bash
   cd /Users/easontsui/Documents/GitHub/xsdraw
   yarn start
   ```
   
   等待前端启动完成（访问 http://localhost:3001 或 3002）

2. **在 Cherry Studio 中配置 MCP**
   
   打开 Cherry Studio → 设置 → MCP 服务器 → 添加服务器
   
   **配置如下：**
   - **名称**: `xsdraw`
   - **类型**: `stdio`
   - **命令**: `/opt/homebrew/bin/python3.11`
   - **参数**: 
     ```
     /Users/easontsui/Documents/GitHub/xsdraw/server/mcp_stdio.py
     ```
   
   或者直接编辑配置文件：
   
   ```json
   {
     "mcpServers": {
       "xsdraw": {
         "command": "/opt/homebrew/bin/python3.11",
         "args": [
           "/Users/easontsui/Documents/GitHub/xsdraw/server/mcp_stdio.py"
         ]
       }
     }
   }
   ```

---

## 可用工具（共 17 个）

### 创建类工具

#### 1. create_mermaid_diagram
从 Mermaid 语法创建图表

**参数：**
- `mermaid_code` (string, 必填): Mermaid 语法代码
- `clear_canvas` (boolean): 是否清空画布，默认 true

**成功返回：** `✅ Mermaid 图表已发送到画布`

**示例对话：**
```
帮我用 Mermaid 画一个流程图：
flowchart TD
    A[开始] --> B{判断}
    B -->|是| C[操作A]
    B -->|否| D[操作B]
```

#### 2. create_architecture_diagram
创建系统架构图（自动布局）

**参数：**
- `nodes` (array, 必填): 节点列表
  - `name` (string): 节点名称
  - `type` (string): rectangle(矩形)/diamond(菱形)/ellipse(椭圆)
  - `color` (string): 边框颜色，如 "#1971c2"
- `connections` (array, 必填): 连接列表
  - `from` (string): 起点名称（必须与 nodes 的 name 匹配）
  - `to` (string): 终点名称
  - `label` (string): 连接标签
- `layout` (string): horizontal/vertical/grid
- `clear_canvas` (boolean): 是否清空画布

**成功返回：** `✅ 架构图已创建：X 个节点，Y 个连接`

#### 3. add_shape / add_text / add_arrow
单独添加形状、文字或箭头（不清空现有内容）

### 读取类工具

#### 4. get_canvas_elements
获取画布上所有元素信息

**返回：** JSON 数组，包含每个元素的 id、type、text、position、size

**用途：** 在调用 update_element、delete_elements 前获取元素 ID

#### 5. check_canvas
检查画布健康状态（检测重叠等问题）

**返回：** 健康报告或问题列表

#### 6. export_canvas
导出画布内容（文本格式）

**参数：**
- `format`: "summary"(摘要) / "json"(完整数据) / "mermaid"(语法)

#### 7. export_image ⭐ 新增
将画布导出为图片

**参数：**
- `format`: "png"(支持透明) / "jpg"(文件更小)
- `background`: 是否包含背景，默认 true
- `dark_mode`: 是否深色模式，默认 false
- `quality`: 图片质量 0-1，默认 0.92

**成功返回：** JSON 对象，包含 base64 图片数据
```json
{
  "success": true,
  "format": "png",
  "base64": "data:image/png;base64,...",
  "size": 12345,
  "elementCount": 5
}
```

### 修改类工具

#### 8. update_element
更新元素属性

**前置条件：** 先调用 get_canvas_elements() 获取 ID

**参数：**
- `element_id` (string, 必填): 元素 ID
- `text`: 新文本
- `stroke_color`: 新边框颜色
- `background_color`: 新背景颜色
- `x`, `y`: 新位置

#### 9. delete_elements
批量删除元素

**参数：**
- `element_ids` (array, 必填): 要删除的元素 ID 数组

#### 10. move_element / resize_element / set_element_style
移动、调整大小、设置样式

### 布局类工具

#### 11. auto_layout
自动重新排列形状，消除重叠

**参数：**
- `direction`: "horizontal" / "vertical"
- `spacing`: 元素间距，默认 50

#### 12. clear_canvas_tool
清空画布

---

## 故障排查与错误处理指南

### 常见错误及解决方案

#### 错误 1: "无 WebSocket 连接" 或 "连接数: 0"
**原因：** 前端画布未启动或未打开

**解决步骤：**
1. 在浏览器中打开 http://localhost:3001
2. 等待页面完全加载
3. 重新调用工具

#### 错误 2: "画布为空，没有任何元素"
**原因：** 画布上没有内容

**解决步骤：**
1. 先使用创建类工具（add_shape、create_architecture_diagram 等）添加内容
2. 然后再调用读取或修改类工具

#### 错误 3: "未找到元素 xxx"
**原因：** element_id 不正确或元素已被删除

**解决步骤：**
1. 调用 get_canvas_elements() 获取最新元素列表
2. 使用返回的正确 ID 重新调用

#### 错误 4: "没有指定要修改的属性"
**原因：** update_element 调用时没有指定任何修改内容

**解决步骤：**
至少指定一个属性：text、stroke_color、background_color、x、y

#### 错误 5: "导出超时（30秒）"
**原因：** 画布为空或前端未响应

**解决步骤：**
1. 确认前端画布已打开且有内容
2. 刷新浏览器页面后重试
3. 检查浏览器控制台是否有错误

#### 错误 6: Cherry Studio 报错 "net::ERR_FAILED"
**原因：** 服务器未启动或 URL 配置错误

**解决步骤：**
1. 运行 `./start_mcp.sh` 启动服务
2. 检查 URL：`http://localhost:8555/mcp/`（注意尾部斜杠！）

### 工具调用最佳实践

1. **修改前先查询**：调用 update_element、delete_elements、move_element 之前，先调用 get_canvas_elements() 获取有效 ID

2. **检查画布状态**：不确定画布内容时，先调用 check_canvas() 或 export_canvas(format="summary")

3. **错误重试策略**：
   - 连接问题 → 等待 2-3 秒后重试
   - ID 无效 → 重新获取元素列表
   - 画布为空 → 先创建内容

4. **颜色格式**：使用 "#RRGGBB" 格式，如 "#ff0000"（红色）、"#1971c2"（蓝色）

---

## 测试脚本

**测试 Streamable HTTP 模式：**
```bash
# 获取 session ID
SESSION_ID=$(curl -s -i "http://localhost:8555/mcp/" \
  -H "Accept: text/event-stream, application/json" | \
  grep -i "mcp-session-id" | sed 's/.*: //' | tr -d '\r')

echo "Session ID: $SESSION_ID"

# 初始化
curl -X POST "http://localhost:8555/mcp/" \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream, application/json" \
  -H "Mcp-Session-Id: $SESSION_ID" \
  -d '{"jsonrpc":"2.0","method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1.0"}},"id":1}'

# 列出工具
curl -X POST "http://localhost:8555/mcp/" \
  -H "Content-Type: application/json" \
  -H "Accept: text/event-stream, application/json" \
  -H "Mcp-Session-Id: $SESSION_ID" \
  -d '{"jsonrpc":"2.0","method":"tools/list","params":{},"id":2}'
```

**测试 stdio 模式：**
```bash
cd /Users/easontsui/Documents/GitHub/xsdraw/server

# 发送 tools/list 请求
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | python3.11 mcp_stdio.py
```

---

## 服务器管理

**启动服务：**
```bash
./start_mcp.sh
```

**停止服务：**
```bash
./stop_mcp.sh
```

**查看日志：**
```bash
tail -f .logs/mcp_server.log   # MCP 服务器日志
tail -f .logs/frontend.log     # 前端日志
```

**固定端口：**
- MCP 服务器: `8555`
- 前端画布: `3001`

---

## License

MIT License

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
