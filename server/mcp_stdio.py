#!/usr/bin/env python3.11
"""
XSDraw MCP 服务器 - stdio 模式
用于 Cherry Studio 的 stdio 传输

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
MIT License

注意：使用 stdio 模式时，需要同时运行 mcp_server.py 来提供 WebSocket 服务
      推荐使用 start_mcp.sh 启动服务后，再配置 Cherry Studio 使用 stdio 模式
"""

import sys
import os
import json
import asyncio
import threading
from datetime import datetime
from typing import Dict, Any, List, Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import (
    ConnectionManager,
    NodeItem,
    ConnectionItem,
    Style,
    build_architecture_elements,
    build_flowchart_elements,
)

# WebSocket URL（连接到 MCP HTTP 服务器）
WS_URL = "ws://localhost:8555/ws"

# 画布元素缓存（从 WebSocket 同步）
_canvas_elements: List[Dict] = []
_canvas_lock = threading.Lock()

# WebSocket 连接
_ws_connection = None


async def send_to_canvas(message: Dict[str, Any]) -> Optional[str]:
    """通过 WebSocket 发送消息到画布"""
    import websockets
    try:
        async with websockets.connect(WS_URL) as websocket:
            await websocket.send(json.dumps(message))
            print(f"[DEBUG] 已发送到画布: {message['type']}", file=sys.stderr)
            
            # 等待画布响应（如果需要同步）
            if message.get("type") in ("get_canvas",):
                try:
                    response = await asyncio.wait_for(websocket.recv(), timeout=3.0)
                    return response
                except asyncio.TimeoutError:
                    return None
            return "ok"
    except Exception as e:
        print(f"[ERROR] 发送到画布失败: {e}", file=sys.stderr)
        return None


async def get_canvas_data() -> List[Dict]:
    """获取画布数据"""
    import websockets
    try:
        async with websockets.connect(WS_URL) as websocket:
            # 请求画布数据
            await websocket.send(json.dumps({"type": "get_canvas"}))
            
            # 等待响应
            response = await asyncio.wait_for(websocket.recv(), timeout=5.0)
            data = json.loads(response)
            
            if data.get("type") == "canvas_data":
                return data.get("elements", [])
            return []
    except Exception as e:
        print(f"[ERROR] 获取画布数据失败: {e}", file=sys.stderr)
        return []


# ==================== 工具定义 ====================

TOOLS = [
    # 创建类
    {
        "name": "create_mermaid_diagram",
        "description": "从 Mermaid 语法创建图表（支持 flowchart, graph, sequenceDiagram 等）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "mermaid_code": {"type": "string", "description": "Mermaid 语法代码"},
                "clear_canvas": {"type": "boolean", "default": True, "description": "是否清空现有画布"}
            },
            "required": ["mermaid_code"]
        }
    },
    {
        "name": "create_architecture_diagram",
        "description": "创建系统架构图",
        "inputSchema": {
            "type": "object",
            "properties": {
                "nodes": {
                    "type": "array",
                    "items": {"type": "object", "properties": {"name": {"type": "string"}, "type": {"type": "string"}, "color": {"type": "string"}}},
                    "description": "节点列表，type 可选 rectangle/diamond/ellipse"
                },
                "connections": {
                    "type": "array",
                    "items": {"type": "object", "properties": {"from": {"type": "string"}, "to": {"type": "string"}, "label": {"type": "string"}}},
                    "description": "连接列表"
                },
                "layout": {"type": "string", "default": "horizontal", "description": "布局方向: horizontal/vertical/grid"}
            },
            "required": ["nodes", "connections"]
        }
    },
    {
        "name": "add_shape",
        "description": "添加形状到画布（不清空现有内容）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "shape_type": {"type": "string", "enum": ["rectangle", "diamond", "ellipse"], "description": "形状类型"},
                "text": {"type": "string", "description": "形状内的文字"},
                "x": {"type": "number", "default": 100, "description": "X 坐标"},
                "y": {"type": "number", "default": 100, "description": "Y 坐标"},
                "width": {"type": "number", "default": 150, "description": "宽度"},
                "height": {"type": "number", "default": 80, "description": "高度"},
                "stroke_color": {"type": "string", "default": "#1e1e1e", "description": "边框颜色"},
                "background_color": {"type": "string", "default": "transparent", "description": "背景颜色"}
            },
            "required": ["shape_type", "text"]
        }
    },
    {
        "name": "add_text",
        "description": "添加文字到画布（不清空现有内容）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string", "description": "文字内容"},
                "x": {"type": "number", "default": 100, "description": "X 坐标"},
                "y": {"type": "number", "default": 100, "description": "Y 坐标"},
                "font_size": {"type": "integer", "default": 20, "description": "字体大小"},
                "color": {"type": "string", "default": "#1e1e1e", "description": "文字颜色"}
            },
            "required": ["text"]
        }
    },
    {
        "name": "add_arrow",
        "description": "添加箭头到画布（不清空现有内容）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "start_x": {"type": "number", "description": "起点 X 坐标"},
                "start_y": {"type": "number", "description": "起点 Y 坐标"},
                "end_x": {"type": "number", "description": "终点 X 坐标"},
                "end_y": {"type": "number", "description": "终点 Y 坐标"},
                "label": {"type": "string", "default": "", "description": "箭头标签"},
                "stroke_color": {"type": "string", "default": "#1e1e1e", "description": "箭头颜色"}
            },
            "required": ["start_x", "start_y", "end_x", "end_y"]
        }
    },
    # 读取类
    {
        "name": "get_canvas_elements",
        "description": "获取画布上所有元素的信息（ID、类型、位置、文本等）",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "check_canvas",
        "description": "检查画布健康状态（检测重叠、溢出等问题）",
        "inputSchema": {"type": "object", "properties": {}}
    },
    {
        "name": "export_canvas",
        "description": "导出画布内容（文本格式）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "format": {"type": "string", "enum": ["summary", "json", "mermaid"], "default": "summary", "description": "导出格式"}
            }
        }
    },
    {
        "name": "export_image",
        "description": "将画布导出为图片（PNG/JPG 格式，返回 base64）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "format": {"type": "string", "enum": ["png", "jpg"], "default": "png", "description": "图片格式"},
                "background": {"type": "boolean", "default": True, "description": "是否包含背景"},
                "dark_mode": {"type": "boolean", "default": False, "description": "是否使用深色模式"},
                "quality": {"type": "number", "default": 0.92, "description": "图片质量 0-1（仅 jpg 有效）"}
            }
        }
    },
    # 修改类
    {
        "name": "update_element",
        "description": "更新画布上指定元素的属性（文本、颜色、位置等）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "element_id": {"type": "string", "description": "元素 ID"},
                "text": {"type": "string", "description": "新的文本内容"},
                "stroke_color": {"type": "string", "description": "新的边框颜色"},
                "background_color": {"type": "string", "description": "新的背景颜色"},
                "x": {"type": "number", "description": "新的 X 坐标"},
                "y": {"type": "number", "description": "新的 Y 坐标"}
            },
            "required": ["element_id"]
        }
    },
    {
        "name": "delete_elements",
        "description": "删除画布上指定的元素",
        "inputSchema": {
            "type": "object",
            "properties": {
                "element_ids": {"type": "array", "items": {"type": "string"}, "description": "要删除的元素 ID 列表"}
            },
            "required": ["element_ids"]
        }
    },
    {
        "name": "move_element",
        "description": "移动元素（相对移动）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "element_id": {"type": "string", "description": "元素 ID"},
                "dx": {"type": "number", "default": 0, "description": "X 方向移动距离"},
                "dy": {"type": "number", "default": 0, "description": "Y 方向移动距离"}
            },
            "required": ["element_id"]
        }
    },
    {
        "name": "resize_element",
        "description": "调整元素大小",
        "inputSchema": {
            "type": "object",
            "properties": {
                "element_id": {"type": "string", "description": "元素 ID"},
                "width": {"type": "number", "description": "新宽度"},
                "height": {"type": "number", "description": "新高度"}
            },
            "required": ["element_id"]
        }
    },
    {
        "name": "set_element_style",
        "description": "设置元素样式（颜色、线条粗细、字体大小等）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "element_id": {"type": "string", "description": "元素 ID"},
                "stroke_color": {"type": "string", "description": "边框/线条颜色"},
                "background_color": {"type": "string", "description": "背景颜色"},
                "stroke_width": {"type": "integer", "description": "线条粗细 (1-4)"},
                "font_size": {"type": "integer", "description": "字体大小"}
            },
            "required": ["element_id"]
        }
    },
    # 布局类
    {
        "name": "auto_layout",
        "description": "自动重新排列画布上的形状，消除重叠",
        "inputSchema": {
            "type": "object",
            "properties": {
                "direction": {"type": "string", "enum": ["horizontal", "vertical"], "default": "horizontal", "description": "排列方向"},
                "spacing": {"type": "integer", "default": 50, "description": "元素间距"}
            }
        }
    },
    {
        "name": "clear_canvas",
        "description": "清空画布",
        "inputSchema": {"type": "object", "properties": {}}
    }
]


# ==================== 工具实现 ====================

async def handle_tool_call(tool_name: str, arguments: Dict[str, Any]) -> str:
    """处理工具调用"""
    import uuid
    
    if tool_name == "create_mermaid_diagram":
        await send_to_canvas({
            "type": "mermaid_create",
            "definition": arguments["mermaid_code"],
            "clearExisting": arguments.get("clear_canvas", True),
            "source": "mcp"
        })
        return "✅ Mermaid 图表已发送到画布"
    
    elif tool_name == "create_architecture_diagram":
        node_items = []
        for node in arguments["nodes"]:
            style = Style(strokeColor=node["color"]) if "color" in node else None
            node_items.append(NodeItem(
                name=node["name"],
                type=node.get("type", "rectangle"),
                style=style
            ))
        
        connection_items = []
        for conn in arguments["connections"]:
            connection_items.append(ConnectionItem(
                from_node=conn["from"],
                to=conn["to"],
                label=conn.get("label")
            ))
        
        elements = build_architecture_elements(
            node_items,
            connection_items,
            arguments.get("layout", "horizontal")
        )
        
        await send_to_canvas({
            "type": "scene_update_skeleton",
            "elements": elements,
            "clearExisting": arguments.get("clear_canvas", True),
            "source": "mcp"
        })
        
        return f"✅ 架构图已创建：{len(node_items)} 个节点，{len(connection_items)} 个连接"
    
    elif tool_name == "add_shape":
        element_id = str(uuid.uuid4())[:8]
        element = {
            "id": element_id,
            "type": arguments.get("shape_type", "rectangle"),
            "x": arguments.get("x", 100),
            "y": arguments.get("y", 100),
            "width": arguments.get("width", 150),
            "height": arguments.get("height", 80),
            "strokeColor": arguments.get("stroke_color", "#1e1e1e"),
            "backgroundColor": arguments.get("background_color", "transparent"),
            "label": {"text": arguments.get("text", "")},
        }
        
        await send_to_canvas({
            "type": "add_elements",
            "elements": [element],
            "skeleton": True,
            "scrollTo": True,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return f"✅ 已添加 {arguments.get('shape_type')}，ID: {element_id}"
    
    elif tool_name == "add_text":
        element_id = str(uuid.uuid4())[:8]
        element = {
            "id": element_id,
            "type": "text",
            "x": arguments.get("x", 100),
            "y": arguments.get("y", 100),
            "text": arguments.get("text", ""),
            "fontSize": arguments.get("font_size", 20),
            "strokeColor": arguments.get("color", "#1e1e1e"),
        }
        
        await send_to_canvas({
            "type": "add_elements",
            "elements": [element],
            "skeleton": True,
            "scrollTo": True,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return f"✅ 已添加文字，ID: {element_id}"
    
    elif tool_name == "add_arrow":
        element_id = str(uuid.uuid4())[:8]
        element = {
            "id": element_id,
            "type": "arrow",
            "x": arguments["start_x"],
            "y": arguments["start_y"],
            "width": arguments["end_x"] - arguments["start_x"],
            "height": arguments["end_y"] - arguments["start_y"],
            "strokeColor": arguments.get("stroke_color", "#1e1e1e"),
            "elbowed": True,
            "endArrowhead": "arrow",
        }
        
        if arguments.get("label"):
            element["label"] = {"text": arguments["label"]}
        
        await send_to_canvas({
            "type": "add_elements",
            "elements": [element],
            "skeleton": True,
            "scrollTo": False,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return f"✅ 已添加箭头，ID: {element_id}"
    
    elif tool_name == "get_canvas_elements":
        elements = await get_canvas_data()
        if not elements:
            return "画布为空或无法获取数据"
        
        result = []
        for el in elements:
            info = {
                "id": el.get("id", "?"),
                "type": el.get("type", "unknown"),
                "position": {"x": round(el.get("x", 0)), "y": round(el.get("y", 0))},
                "size": {"width": round(el.get("width", 0)), "height": round(el.get("height", 0))}
            }
            if el.get("text"):
                info["text"] = el.get("text")
            result.append(info)
        
        return json.dumps(result, ensure_ascii=False, indent=2)
    
    elif tool_name == "check_canvas":
        elements = await get_canvas_data()
        if not elements:
            return "画布为空，没有需要检查的内容"
        
        issues = []
        shapes = [el for el in elements if el.get("type") in ("rectangle", "ellipse", "diamond")]
        arrows = [el for el in elements if el.get("type") == "arrow"]
        
        # 检查重叠
        for i, shape1 in enumerate(shapes):
            x1, y1 = shape1.get("x", 0), shape1.get("y", 0)
            w1, h1 = shape1.get("width", 0), shape1.get("height", 0)
            
            for shape2 in shapes[i+1:]:
                x2, y2 = shape2.get("x", 0), shape2.get("y", 0)
                w2, h2 = shape2.get("width", 0), shape2.get("height", 0)
                
                overlap_x = max(0, min(x1 + w1, x2 + w2) - max(x1, x2))
                overlap_y = max(0, min(y1 + h1, y2 + h2) - max(y1, y2))
                overlap_area = overlap_x * overlap_y
                
                area1 = w1 * h1
                area2 = w2 * h2
                min_area = min(area1, area2) if min(area1, area2) > 0 else 1
                
                if overlap_area / min_area > 0.3:
                    issues.append(f"⚠️ 元素重叠: {shape1.get('id', '?')[:8]} 与 {shape2.get('id', '?')[:8]}")
        
        if not issues:
            return f"✅ 画布健康！共 {len(elements)} 个元素，{len(shapes)} 个形状，{len(arrows)} 个箭头，未发现问题。"
        
        return f"发现 {len(issues)} 个问题：\n" + "\n".join(issues)
    
    elif tool_name == "export_canvas":
        elements = await get_canvas_data()
        if not elements:
            return "画布为空"
        
        format_type = arguments.get("format", "summary")
        
        if format_type == "summary":
            type_counts = {}
            for el in elements:
                el_type = el.get("type", "unknown")
                type_counts[el_type] = type_counts.get(el_type, 0) + 1
            
            summary = f"📊 画布摘要:\n总元素数: {len(elements)}\n"
            for t, count in sorted(type_counts.items()):
                summary += f"  - {t}: {count}\n"
            return summary
        
        elif format_type == "json":
            return json.dumps(elements, ensure_ascii=False, indent=2)
        
        else:
            return f"不支持的格式: {format_type}"
    
    elif tool_name == "export_image":
        import uuid as uuid_module
        import asyncio as asyncio_module
        import websockets
        
        # 导出图片需要特殊处理：发送请求并等待响应
        request_id = str(uuid_module.uuid4())[:8]
        
        try:
            async with websockets.connect(WS_URL) as websocket:
                # 发送导出请求
                await websocket.send(json.dumps({
                    "type": "export_image",
                    "requestId": request_id,
                    "format": arguments.get("format", "png"),
                    "background": arguments.get("background", True),
                    "darkMode": arguments.get("dark_mode", False),
                    "quality": arguments.get("quality", 0.92),
                    "timestamp": datetime.now().isoformat(),
                }))
                
                # 等待响应（最多 30 秒）
                try:
                    response = await asyncio_module.wait_for(websocket.recv(), timeout=30)
                    result = json.loads(response)
                    
                    if result.get("type") == "export_image_result":
                        return json.dumps(result, ensure_ascii=False)
                    else:
                        return json.dumps({"success": False, "error": "收到意外响应类型"})
                        
                except asyncio_module.TimeoutError:
                    return json.dumps({"success": False, "error": "导出超时（30秒）"})
        
        except Exception as e:
            return json.dumps({"success": False, "error": str(e)})
    
    elif tool_name == "update_element":
        changes = {}
        if arguments.get("text"):
            changes["text"] = arguments["text"]
        if arguments.get("stroke_color"):
            changes["strokeColor"] = arguments["stroke_color"]
        if arguments.get("background_color"):
            changes["backgroundColor"] = arguments["background_color"]
        if arguments.get("x") is not None:
            changes["x"] = arguments["x"]
        if arguments.get("y") is not None:
            changes["y"] = arguments["y"]
        
        if not changes:
            return "❌ 请至少指定一个要修改的属性"
        
        await send_to_canvas({
            "type": "update_elements",
            "updates": [{"id": arguments["element_id"], "changes": changes}],
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return f"✅ 已更新元素 {arguments['element_id']}"
    
    elif tool_name == "delete_elements":
        await send_to_canvas({
            "type": "delete_elements",
            "elementIds": arguments["element_ids"],
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return f"✅ 已删除 {len(arguments['element_ids'])} 个元素"
    
    elif tool_name == "move_element":
        # 先获取当前位置
        elements = await get_canvas_data()
        current_x, current_y = None, None
        
        for el in elements:
            if el.get("id") == arguments["element_id"]:
                current_x = el.get("x", 0)
                current_y = el.get("y", 0)
                break
        
        if current_x is None:
            return f"❌ 未找到元素 {arguments['element_id']}"
        
        new_x = current_x + arguments.get("dx", 0)
        new_y = current_y + arguments.get("dy", 0)
        
        await send_to_canvas({
            "type": "update_elements",
            "updates": [{"id": arguments["element_id"], "changes": {"x": new_x, "y": new_y}}],
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return f"✅ 已移动元素到 ({round(new_x)}, {round(new_y)})"
    
    elif tool_name == "resize_element":
        changes = {}
        if arguments.get("width") is not None:
            changes["width"] = arguments["width"]
        if arguments.get("height") is not None:
            changes["height"] = arguments["height"]
        
        if not changes:
            return "❌ 请指定 width 或 height"
        
        await send_to_canvas({
            "type": "update_elements",
            "updates": [{"id": arguments["element_id"], "changes": changes}],
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return "✅ 已调整元素大小"
    
    elif tool_name == "set_element_style":
        changes = {}
        if arguments.get("stroke_color"):
            changes["strokeColor"] = arguments["stroke_color"]
        if arguments.get("background_color"):
            changes["backgroundColor"] = arguments["background_color"]
        if arguments.get("stroke_width"):
            changes["strokeWidth"] = arguments["stroke_width"]
        if arguments.get("font_size"):
            changes["fontSize"] = arguments["font_size"]
        
        if not changes:
            return "❌ 请至少指定一个样式属性"
        
        await send_to_canvas({
            "type": "update_elements",
            "updates": [{"id": arguments["element_id"], "changes": changes}],
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return "✅ 已更新元素样式"
    
    elif tool_name == "auto_layout":
        elements = await get_canvas_data()
        if not elements:
            return "画布为空，无需布局"
        
        shapes = [el for el in elements if el.get("type") in ("rectangle", "ellipse", "diamond")]
        if not shapes:
            return "没有形状需要布局"
        
        updates = []
        current_pos = 100
        direction = arguments.get("direction", "horizontal")
        spacing = arguments.get("spacing", 50)
        
        for shape in shapes:
            width = shape.get("width", 150)
            height = shape.get("height", 80)
            
            if direction == "horizontal":
                new_x = current_pos
                new_y = 200
                current_pos += width + spacing
            else:
                new_x = 200
                new_y = current_pos
                current_pos += height + spacing
            
            updates.append({
                "id": shape.get("id"),
                "changes": {"x": new_x, "y": new_y}
            })
        
        await send_to_canvas({
            "type": "update_elements",
            "updates": updates,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return f"✅ 已重新布局 {len(updates)} 个形状（{direction}）"
    
    elif tool_name == "clear_canvas":
        await send_to_canvas({
            "type": "scene_clear",
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        return "✅ 画布已清空"
    
    else:
        return f"❌ 未知工具: {tool_name}"


async def handle_mcp_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """处理 MCP 请求"""
    
    method = request.get("method")
    params = request.get("params", {})
    request_id = request.get("id")
    
    # tools/list
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {"tools": TOOLS}
        }
    
    # tools/call
    elif method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        try:
            result = await handle_tool_call(tool_name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [{"type": "text", "text": result}]
                }
            }
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {"code": -32603, "message": f"Error: {str(e)}"}
            }
    
    else:
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"}
        }


async def main():
    """主循环：读取 stdin，处理请求，写入 stdout"""
    print("[INFO] XSDraw MCP Server (stdio) started", file=sys.stderr)
    print(f"[INFO] 工具数量: {len(TOOLS)}", file=sys.stderr)
    
    while True:
        try:
            # 读取一行 JSON-RPC 请求
            line = sys.stdin.readline()
            if not line:
                break
            
            request = json.loads(line.strip())
            print(f"[DEBUG] 收到请求: {request.get('method')}", file=sys.stderr)
            
            # 处理请求
            response = await handle_mcp_request(request)
            
            # 输出响应到 stdout
            print(json.dumps(response), flush=True)
        
        except Exception as e:
            print(f"[ERROR] {e}", file=sys.stderr)
            error_response = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {str(e)}"}
            }
            print(json.dumps(error_response), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
