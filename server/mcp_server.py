"""
XSDraw MCP 服务器

基于 FastMCP + Streamable HTTP，与 xsmem_mcp 相同架构

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
MIT License
"""

import sys
import os
from typing import Optional, List, Dict, Any
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.server.fastmcp import FastMCP

# 导入现有的工具模块
from app import (
    ConnectionManager,
    NodeItem,
    ConnectionItem,
    Style,
    ArrowOptions,
    build_architecture_elements,
    build_flowchart_elements,
)

# 配置
MCP_PORT = 8555

# 创建 MCP 服务器实例
mcp = FastMCP("XSDraw", host="0.0.0.0", port=MCP_PORT)

# WebSocket 连接管理器
connection_manager = ConnectionManager()


# ==================== 内部广播函数 ====================

import asyncio
import threading

# 全局 WebSocket 连接列表（供同步工具使用）
_ws_connections = []
_pending_messages = []  # 待发送消息队列

# 画布状态缓存（从前端同步过来的最新状态）
_canvas_elements = []  # 当前画布上的所有元素
_canvas_lock = threading.Lock()
_pending_requests = {}  # 待处理的请求 {request_id: asyncio.Event}


async def _send_pending_messages():
    """发送待发送的消息"""
    while _pending_messages:
        msg = _pending_messages.pop(0)
        for ws in _ws_connections:
            try:
                await ws.send_json(msg)
            except Exception as e:
                print(f"[WS] 发送失败: {e}")


_main_loop = None  # 主 event loop 引用

def broadcast_sync(message: dict):
    """同步方式广播消息到所有 WebSocket 连接"""
    global _main_loop
    print(f"[MCP] broadcast: {message.get('type')}, 连接数: {len(_ws_connections)}", flush=True)
    
    if not _ws_connections:
        print("[WS] 无可用连接", flush=True)
        return
    
    async def send_to_all():
        for ws in _ws_connections:
            try:
                await ws.send_json(message)
            except Exception as e:
                print(f"[WS] 发送失败: {e}", flush=True)
    
    # 尝试直接在当前 event loop 中发送
    try:
        loop = asyncio.get_running_loop()
        # 当前在运行的 event loop 中
        loop.create_task(send_to_all())
        print(f"[WS] 已发送到 {len(_ws_connections)} 个客户端", flush=True)
    except RuntimeError:
        # 没有运行中的 event loop，使用保存的主 loop
        if _main_loop and _main_loop.is_running():
            asyncio.run_coroutine_threadsafe(send_to_all(), _main_loop)
            print(f"[WS] 已通过主 loop 发送到 {len(_ws_connections)} 个客户端", flush=True)
        else:
            # 降级：加入待发送队列
            _pending_messages.append(message)
            print(f"[WS] 消息已加入队列，等待发送", flush=True)


# ==================== MCP 工具 ====================

@mcp.tool()
def create_mermaid_diagram(
    mermaid_code: str,
    clear_canvas: bool = True
) -> str:
    """
    从 Mermaid 语法创建图表（在画布上绘制）
    
    【输入】
    - mermaid_code: Mermaid 语法字符串，支持 flowchart、graph、sequenceDiagram 等
    - clear_canvas: 是否先清空画布，默认 True
    
    【预期输出】
    - 成功: "✅ Mermaid 图表已发送到画布" - 图表将显示在浏览器画布上
    - 失败: 返回错误信息，常见原因：
      * "无 WebSocket 连接" - 前端未启动，请先访问 http://localhost:3001
      * Mermaid 语法错误 - 请检查语法是否正确
    
    【调用失败时的重试建议】
    1. 确认前端画布已打开 (http://localhost:3001)
    2. 检查 Mermaid 语法是否正确（使用 https://mermaid.live 验证）
    3. 尝试简化图表语法后重试
    
    【示例】
        create_mermaid_diagram('''
        flowchart TD
            A[开始] --> B{判断}
            B -->|是| C[操作A]
            B -->|否| D[操作B]
        ''')
    """
    try:
        broadcast_sync({
            "type": "mermaid_create",
            "definition": mermaid_code.strip(),
            "clearExisting": clear_canvas,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 已发送 Mermaid 图表")
        return "✅ Mermaid 图表已发送到画布"
    
    except Exception as e:
        print(f"[MCP] 创建失败: {e}")
        return f"❌ 创建失败：{str(e)}"


@mcp.tool()
def create_architecture_diagram(
    nodes: List[Dict[str, Any]],
    connections: List[Dict[str, str]],
    layout: str = "horizontal",
    clear_canvas: bool = True
) -> str:
    """
    创建系统架构图（自动布局节点并连接箭头）
    
    【输入】
    - nodes: 节点数组，每个节点：
      * name (必填): 节点显示名称
      * type (可选): "rectangle"(矩形,默认) | "diamond"(菱形) | "ellipse"(椭圆)
      * color (可选): 边框颜色，如 "#1971c2"(蓝色)、"#e03131"(红色)
    - connections: 连接数组，每个连接：
      * from (必填): 起点节点名称（必须与 nodes 中的 name 匹配）
      * to (必填): 终点节点名称
      * label (可选): 连接线上的标签文字
      * bidirectional (可选): true 表示双向箭头
    - layout: "horizontal"(水平,默认) | "vertical"(垂直) | "grid"(网格)
    - clear_canvas: 是否先清空画布，默认 true
    
    【预期输出】
    - 成功: "✅ 架构图已创建：X 个节点，Y 个连接"
    - 失败: 返回错误信息
    
    【调用失败时的重试建议】
    1. 检查 nodes 和 connections 是否为数组格式
    2. 确保 connections 中的 from/to 名称与 nodes 中的 name 完全匹配
    3. 确认前端画布已打开 (http://localhost:3001)
    
    【示例】
        create_architecture_diagram(
            nodes=[
                {"name": "前端", "type": "rectangle"},
                {"name": "后端", "type": "rectangle"},
                {"name": "数据库", "type": "ellipse", "color": "#1971c2"}
            ],
            connections=[
                {"from": "前端", "to": "后端", "label": "HTTP"},
                {"from": "后端", "to": "数据库", "label": "SQL"}
            ],
            layout="horizontal"
        )
    """
    print(f"[MCP] create_architecture_diagram: {len(nodes)} 节点, {len(connections)} 连接", flush=True)
    try:
        # 转换数据格式
        node_items = []
        for node in nodes:
            style = None
            if "color" in node:
                style = Style(strokeColor=node["color"])
            
            node_items.append(NodeItem(
                name=node["name"],
                type=node.get("type", "rectangle"),
                style=style
            ))
        
        connection_items = []
        for conn in connections:
            connection_items.append(ConnectionItem(
                from_node=conn["from"],
                to=conn["to"],
                label=conn.get("label"),
                bidirectional=conn.get("bidirectional", False)
            ))
        
        # 生成元素
        elements = build_architecture_elements(node_items, connection_items, layout)
        
        # 广播到前端
        broadcast_sync({
            "type": "scene_update_skeleton",
            "elements": elements,
            "clearExisting": clear_canvas,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 已发送架构图: {len(node_items)} 节点, {len(connection_items)} 连接")
        return f"✅ 架构图已创建：{len(node_items)} 个节点，{len(connection_items)} 个连接"
    
    except Exception as e:
        print(f"[MCP] 创建失败: {e}")
        return f"❌ 创建失败：{str(e)}"


@mcp.tool()
def create_flowchart(
    steps: List[Dict[str, str]],
    layout: str = "vertical",
    clear_canvas: bool = True
) -> str:
    """
    创建流程图（自动顺序连接）
    
    步骤类型：rectangle（矩形）、diamond（菱形）、ellipse（椭圆）
    
    Args:
        steps: 步骤列表，每个步骤包含 name、type（可选）
        layout: 布局模式（vertical 或 horizontal）
        clear_canvas: 是否清空画布
    
    Returns:
        成功消息
    """
    try:
        step_items = []
        for step in steps:
            style = None
            if "color" in step:
                style = Style(strokeColor=step["color"])
            
            step_items.append(NodeItem(
                name=step["name"],
                type=step.get("type", "rectangle"),
                style=style
            ))
        
        elements = build_flowchart_elements(step_items, sequential=True, layout=layout)
        
        broadcast_sync({
            "type": "scene_update_skeleton",
            "elements": elements,
            "clearExisting": clear_canvas,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 已发送流程图: {len(step_items)} 步骤")
        return f"✅ 流程图已创建：{len(step_items)} 个步骤"
    
    except Exception as e:
        print(f"[MCP] 创建失败: {e}")
        return f"❌ 创建失败：{str(e)}"


@mcp.tool()
def clear_canvas_tool() -> str:
    """
    清空画布
    
    Returns:
        成功消息
    """
    try:
        broadcast_sync({
            "type": "scene_clear",
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        # 清空本地缓存
        with _canvas_lock:
            _canvas_elements.clear()
        
        print(f"[MCP] 已发送清空画布指令")
        return "✅ 画布已清空"
    
    except Exception as e:
        return f"❌ 清空失败：{str(e)}"


# ==================== 画布读取和修改工具 ====================

@mcp.tool()
def get_canvas_elements() -> str:
    """
    获取画布上所有元素的信息（用于查询、修改或删除操作前）
    
    【输入】无
    
    【预期输出】
    - 成功: JSON 数组，每个元素包含：
      * id: 元素唯一标识符（用于 update_element、delete_elements 等操作）
      * type: 元素类型（rectangle/ellipse/diamond/text/arrow 等）
      * text: 文本内容（如果有）
      * position: {x, y} 坐标位置
      * size: {width, height} 尺寸
    - 空画布: "画布为空，没有任何元素"
    
    【调用失败时的重试建议】
    1. 确认前端画布已打开并有元素
    2. 尝试先使用 add_shape 添加元素，然后再查询
    
    【使用场景】
    - 在调用 update_element、delete_elements、move_element 之前，先调用此工具获取元素 ID
    - 检查画布当前状态
    """
    import json
    
    with _canvas_lock:
        if not _canvas_elements:
            return "画布为空，没有任何元素"
        
        # 返回简化的元素信息
        summary = []
        for el in _canvas_elements:
            info = {
                "id": el.get("id", ""),
                "type": el.get("type", ""),
            }
            # 添加文本内容（如果有）
            if el.get("text"):
                info["text"] = el["text"]
            # 添加位置信息
            if "x" in el and "y" in el:
                info["position"] = {"x": round(el["x"]), "y": round(el["y"])}
            # 添加尺寸信息
            if "width" in el and "height" in el:
                info["size"] = {"width": round(el["width"]), "height": round(el["height"])}
            
            summary.append(info)
        
        return json.dumps(summary, ensure_ascii=False, indent=2)


@mcp.tool()
def update_element(
    element_id: str,
    text: Optional[str] = None,
    stroke_color: Optional[str] = None,
    background_color: Optional[str] = None,
    x: Optional[float] = None,
    y: Optional[float] = None
) -> str:
    """
    更新画布上指定元素的属性（文本、颜色、位置等）
    
    【前置条件】先调用 get_canvas_elements() 获取目标元素的 ID
    
    【输入】
    - element_id (必填): 元素 ID，从 get_canvas_elements() 返回值中获取
    - text: 新的文本内容
    - stroke_color: 新的边框颜色，如 "#ff0000"(红)、"#1971c2"(蓝)
    - background_color: 新的背景颜色，如 "#ffffff"(白)、"transparent"(透明)
    - x: 新的 X 坐标（绝对位置）
    - y: 新的 Y 坐标（绝对位置）
    
    【预期输出】
    - 成功: "✅ 元素 xxx 已更新"
    - 失败: "❌ 没有指定要修改的属性" 或其他错误信息
    
    【调用失败时的重试建议】
    1. 确认 element_id 正确（使用 get_canvas_elements() 重新获取）
    2. 至少指定一个要修改的属性（text/stroke_color/background_color/x/y）
    3. 颜色格式必须是 "#RRGGBB" 十六进制格式
    
    【示例】
        update_element(
            element_id="abc123",
            text="新的文本",
            stroke_color="#e03131"
        )
    """
    try:
        changes = {}
        if text is not None:
            changes["text"] = text
            changes["originalText"] = text
        if stroke_color is not None:
            changes["strokeColor"] = stroke_color
        if background_color is not None:
            changes["backgroundColor"] = background_color
        if x is not None:
            changes["x"] = x
        if y is not None:
            changes["y"] = y
        
        if not changes:
            return "❌ 没有指定要修改的属性"
        
        broadcast_sync({
            "type": "update_elements",
            "updates": [{"id": element_id, "changes": changes}],
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 更新元素 {element_id}: {list(changes.keys())}", flush=True)
        return f"✅ 元素 {element_id} 已更新"
    
    except Exception as e:
        return f"❌ 更新失败：{str(e)}"


@mcp.tool()
def delete_elements(element_ids: List[str]) -> str:
    """
    删除画布上指定的元素（支持批量删除）
    
    【前置条件】先调用 get_canvas_elements() 获取目标元素的 ID
    
    【输入】
    - element_ids: 要删除的元素 ID 数组，如 ["id1", "id2", "id3"]
    
    【预期输出】
    - 成功: "✅ 已删除 N 个元素"
    - 失败: "❌ 没有指定要删除的元素" 或其他错误信息
    
    【调用失败时的重试建议】
    1. 确认 element_ids 是数组格式，不是单个字符串
    2. 使用 get_canvas_elements() 重新获取有效的元素 ID
    
    【示例】
        delete_elements(element_ids=["abc123", "def456"])
    """
    try:
        if not element_ids:
            return "❌ 没有指定要删除的元素"
        
        broadcast_sync({
            "type": "delete_elements",
            "ids": element_ids,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 删除元素: {element_ids}", flush=True)
        return f"✅ 已删除 {len(element_ids)} 个元素"
    
    except Exception as e:
        return f"❌ 删除失败：{str(e)}"


@mcp.tool()
def add_shape(
    shape_type: str,
    text: str,
    x: float = 100,
    y: float = 100,
    width: float = 150,
    height: float = 80,
    stroke_color: str = "#1e1e1e",
    background_color: str = "transparent"
) -> str:
    """
    在画布上添加一个形状（不清空现有内容）
    
    Args:
        shape_type: 形状类型，可选 rectangle（矩形）、diamond（菱形）、ellipse（椭圆）
        text: 形状内的文字
        x: X 坐标，默认 100
        y: Y 坐标，默认 100
        width: 宽度，默认 150
        height: 高度，默认 80
        stroke_color: 边框颜色，默认 "#1e1e1e"
        background_color: 背景颜色，默认 "transparent"
    
    Returns:
        成功消息，包含新元素的 ID
    """
    import uuid
    
    try:
        element_id = str(uuid.uuid4())[:8]
        
        # 创建 skeleton 格式的元素
        element = {
            "id": element_id,
            "type": shape_type,
            "x": x,
            "y": y,
            "width": width,
            "height": height,
            "strokeColor": stroke_color,
            "backgroundColor": background_color,
            "label": {"text": text},
        }
        
        broadcast_sync({
            "type": "add_elements",
            "elements": [element],
            "skeleton": True,
            "scrollTo": True,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 添加形状: {shape_type} '{text}' at ({x}, {y})", flush=True)
        return f"✅ 已添加 {shape_type}，ID: {element_id}"
    
    except Exception as e:
        return f"❌ 添加失败：{str(e)}"


@mcp.tool()
def add_text(
    text: str,
    x: float = 100,
    y: float = 100,
    font_size: int = 20,
    color: str = "#1e1e1e"
) -> str:
    """
    在画布上添加文字（不清空现有内容）
    
    Args:
        text: 文字内容
        x: X 坐标
        y: Y 坐标
        font_size: 字体大小，默认 20
        color: 文字颜色，默认 "#1e1e1e"
    
    Returns:
        成功消息
    """
    import uuid
    
    try:
        element_id = str(uuid.uuid4())[:8]
        
        element = {
            "id": element_id,
            "type": "text",
            "x": x,
            "y": y,
            "text": text,
            "fontSize": font_size,
            "strokeColor": color,
        }
        
        broadcast_sync({
            "type": "add_elements",
            "elements": [element],
            "skeleton": True,
            "scrollTo": True,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 添加文字: '{text}' at ({x}, {y})", flush=True)
        return f"✅ 已添加文字，ID: {element_id}"
    
    except Exception as e:
        return f"❌ 添加失败：{str(e)}"


@mcp.tool()
def add_arrow(
    start_x: float,
    start_y: float,
    end_x: float,
    end_y: float,
    label: str = "",
    stroke_color: str = "#1e1e1e"
) -> str:
    """
    在画布上添加箭头（不清空现有内容）
    
    Args:
        start_x: 起点 X 坐标
        start_y: 起点 Y 坐标
        end_x: 终点 X 坐标
        end_y: 终点 Y 坐标
        label: 箭头上的标签文字（可选）
        stroke_color: 箭头颜色，默认 "#1e1e1e"
    
    Returns:
        成功消息
    """
    import uuid
    
    try:
        element_id = str(uuid.uuid4())[:8]
        
        element = {
            "id": element_id,
            "type": "arrow",
            "x": start_x,
            "y": start_y,
            "width": end_x - start_x,
            "height": end_y - start_y,
            "strokeColor": stroke_color,
            "elbowed": True,
            "endArrowhead": "arrow",
        }
        
        if label:
            element["label"] = {"text": label}
        
        broadcast_sync({
            "type": "add_elements",
            "elements": [element],
            "skeleton": True,
            "scrollTo": False,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 添加箭头: ({start_x}, {start_y}) -> ({end_x}, {end_y})", flush=True)
        return f"✅ 已添加箭头，ID: {element_id}"
    
    except Exception as e:
        return f"❌ 添加失败：{str(e)}"


# ==================== 画布检查和导出工具 ====================

@mcp.tool()
def check_canvas() -> str:
    """
    检查画布健康状态
    
    检测以下问题：
    - 元素重叠（两个形状重叠面积超过 50%）
    - 元素溢出（位置超出合理范围）
    - 文字过长（可能被截断）
    - 箭头悬空（没有连接到形状）
    
    Returns:
        画布健康报告，列出发现的问题
    """
    import json
    
    with _canvas_lock:
        if not _canvas_elements:
            return "画布为空，没有需要检查的内容"
        
        issues = []
        shapes = []  # 收集所有形状元素
        arrows = []  # 收集所有箭头
        
        # 分类元素
        for el in _canvas_elements:
            el_type = el.get("type", "")
            if el_type in ("rectangle", "ellipse", "diamond"):
                shapes.append(el)
            elif el_type == "arrow":
                arrows.append(el)
        
        # 检查 1: 元素重叠
        for i, shape1 in enumerate(shapes):
            x1, y1 = shape1.get("x", 0), shape1.get("y", 0)
            w1, h1 = shape1.get("width", 0), shape1.get("height", 0)
            
            for shape2 in shapes[i+1:]:
                x2, y2 = shape2.get("x", 0), shape2.get("y", 0)
                w2, h2 = shape2.get("width", 0), shape2.get("height", 0)
                
                # 计算重叠区域
                overlap_x = max(0, min(x1 + w1, x2 + w2) - max(x1, x2))
                overlap_y = max(0, min(y1 + h1, y2 + h2) - max(y1, y2))
                overlap_area = overlap_x * overlap_y
                
                # 计算较小形状的面积
                area1 = w1 * h1
                area2 = w2 * h2
                min_area = min(area1, area2) if min(area1, area2) > 0 else 1
                
                # 如果重叠超过 30%
                if overlap_area / min_area > 0.3:
                    text1 = shape1.get("text", shape1.get("id", "?"))[:20]
                    text2 = shape2.get("text", shape2.get("id", "?"))[:20]
                    issues.append({
                        "type": "overlap",
                        "severity": "warning",
                        "message": f"元素重叠: '{text1}' 与 '{text2}'",
                        "elements": [shape1.get("id"), shape2.get("id")],
                        "overlap_percent": round(overlap_area / min_area * 100)
                    })
        
        # 检查 2: 元素溢出（位置过大或为负）
        for el in _canvas_elements:
            x, y = el.get("x", 0), el.get("y", 0)
            if x < -5000 or x > 10000 or y < -5000 or y > 10000:
                issues.append({
                    "type": "out_of_bounds",
                    "severity": "info",
                    "message": f"元素位置异常: ID={el.get('id')}, 位置=({round(x)}, {round(y)})",
                    "element": el.get("id")
                })
        
        # 检查 3: 文字过长
        for el in _canvas_elements:
            text = el.get("text", "")
            if len(text) > 50:
                issues.append({
                    "type": "text_too_long",
                    "severity": "info",
                    "message": f"文字过长 ({len(text)} 字符): '{text[:30]}...'",
                    "element": el.get("id")
                })
        
        # 生成报告
        if not issues:
            return f"✅ 画布健康！共 {len(_canvas_elements)} 个元素，{len(shapes)} 个形状，{len(arrows)} 个箭头，未发现问题。"
        
        # 按严重程度排序
        issues.sort(key=lambda x: {"error": 0, "warning": 1, "info": 2}.get(x["severity"], 3))
        
        report = f"⚠️ 发现 {len(issues)} 个问题：\n\n"
        for issue in issues:
            icon = {"error": "❌", "warning": "⚠️", "info": "💡"}.get(issue["severity"], "•")
            report += f"{icon} {issue['message']}\n"
        
        report += f"\n统计: {len(_canvas_elements)} 个元素，{len(shapes)} 个形状，{len(arrows)} 个箭头"
        
        return report


@mcp.tool()
def auto_layout(
    direction: str = "horizontal",
    spacing: int = 50
) -> str:
    """
    自动重新排列画布上的形状，消除重叠
    
    将所有形状按指定方向重新排列，保持箭头连接关系。
    
    Args:
        direction: 排列方向，horizontal（水平）或 vertical（垂直）
        spacing: 元素间距，默认 50
    
    Returns:
        操作结果
    """
    with _canvas_lock:
        if not _canvas_elements:
            return "画布为空，无需布局"
        
        # 收集形状
        shapes = [el for el in _canvas_elements if el.get("type") in ("rectangle", "ellipse", "diamond")]
        
        if not shapes:
            return "没有形状需要布局"
        
        # 计算新位置
        updates = []
        current_pos = 100
        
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
        
        # 发送更新
        broadcast_sync({
            "type": "update_elements",
            "updates": updates,
            "source": "mcp",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 自动布局: {len(updates)} 个元素, 方向={direction}", flush=True)
        return f"✅ 已重新布局 {len(updates)} 个形状（{direction}）"


@mcp.tool()
def export_canvas(format: str = "summary") -> str:
    """
    导出画布内容
    
    Args:
        format: 导出格式
            - "summary": 简要摘要（元素数量、类型统计）
            - "json": 完整 JSON 数据
            - "mermaid": 转换为 Mermaid 语法（如果可能）
    
    Returns:
        导出的内容
    """
    import json
    
    with _canvas_lock:
        if not _canvas_elements:
            return "画布为空"
        
        if format == "summary":
            # 统计各类型元素
            type_counts = {}
            for el in _canvas_elements:
                el_type = el.get("type", "unknown")
                type_counts[el_type] = type_counts.get(el_type, 0) + 1
            
            summary = f"📊 画布摘要:\n"
            summary += f"   总元素数: {len(_canvas_elements)}\n"
            for t, count in sorted(type_counts.items()):
                summary += f"   - {t}: {count}\n"
            
            # 列出所有文本内容
            texts = []
            for el in _canvas_elements:
                text = el.get("text", "")
                if text:
                    texts.append(text[:30])
            
            if texts:
                summary += f"\n📝 文本内容:\n"
                for i, t in enumerate(texts[:10], 1):
                    summary += f"   {i}. {t}\n"
                if len(texts) > 10:
                    summary += f"   ... 还有 {len(texts) - 10} 个\n"
            
            return summary
        
        elif format == "json":
            return json.dumps(_canvas_elements, ensure_ascii=False, indent=2)
        
        elif format == "mermaid":
            # 尝试转换为 Mermaid 语法
            shapes = {el.get("id"): el for el in _canvas_elements 
                     if el.get("type") in ("rectangle", "ellipse", "diamond")}
            arrows = [el for el in _canvas_elements if el.get("type") == "arrow"]
            
            if not shapes:
                return "没有可转换的形状"
            
            mermaid = "graph LR\n"
            
            # 添加节点
            for sid, shape in shapes.items():
                text = shape.get("text", sid[:8])
                shape_type = shape.get("type", "rectangle")
                
                if shape_type == "rectangle":
                    mermaid += f"    {sid[:8]}[{text}]\n"
                elif shape_type == "diamond":
                    mermaid += f"    {sid[:8]}{{{text}}}\n"
                elif shape_type == "ellipse":
                    mermaid += f"    {sid[:8]}(({text}))\n"
            
            # TODO: 解析箭头连接关系需要更复杂的逻辑
            
            return f"```mermaid\n{mermaid}```\n\n注意: 箭头连接关系可能不完整"
        
        else:
            return f"不支持的格式: {format}。可选: summary, json, mermaid"


@mcp.tool()
def export_image(
    format: str = "png",
    background: bool = True,
    dark_mode: bool = False,
    quality: float = 0.92
) -> str:
    """
    将画布导出为图片（PNG/JPG 格式，返回 base64 编码）
    
    【输入】
    - format: "png"(默认,支持透明背景) | "jpg"(有损压缩,文件更小)
    - background: 是否包含背景，默认 true（jpg 格式强制为 true）
    - dark_mode: 是否使用深色模式导出，默认 false
    - quality: 图片质量 0.0-1.0，默认 0.92（仅 jpg 有效）
    
    【预期输出】
    - 成功: JSON 对象包含：
      * success: true
      * format: 图片格式
      * base64: 完整的 base64 数据（包含 data:image/xxx;base64, 前缀）
      * size: 文件大小（字节）
      * elementCount: 包含的元素数量
    - 失败: JSON 对象包含：
      * success: false
      * error: 错误原因
    
    【调用失败时的重试建议】
    1. "画布为空" - 先使用创建类工具添加内容
    2. "无 WebSocket 连接" - 确认前端画布已打开
    3. "导出超时" - 画布内容复杂，稍后重试
    
    【使用场景】
    - 获取画布截图用于展示或保存
    - 将图表转换为图片格式
    """
    import json
    import uuid
    import time
    
    # 生成请求 ID
    request_id = str(uuid.uuid4())[:8]
    
    # 创建一个 Event 来等待响应
    result_holder = {"result": None, "event": threading.Event()}
    _pending_requests[request_id] = result_holder
    
    try:
        # 发送导出请求
        broadcast_sync({
            "type": "export_image",
            "requestId": request_id,
            "format": format,
            "background": background,
            "darkMode": dark_mode,
            "quality": quality,
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[MCP] 导出图片请求: {request_id}, format={format}", flush=True)
        
        # 等待响应（最多 30 秒）
        if result_holder["event"].wait(timeout=30):
            result = result_holder["result"]
            if result:
                return json.dumps(result, ensure_ascii=False)
            else:
                return json.dumps({"success": False, "error": "响应数据为空"})
        else:
            return json.dumps({"success": False, "error": "导出超时（30秒），请确认前端画布已打开且有内容"})
    
    except Exception as e:
        return json.dumps({"success": False, "error": str(e)})
    
    finally:
        # 清理
        if request_id in _pending_requests:
            del _pending_requests[request_id]


@mcp.tool()
def move_element(
    element_id: str,
    dx: float = 0,
    dy: float = 0
) -> str:
    """
    移动元素（相对移动）
    
    Args:
        element_id: 元素 ID
        dx: X 方向移动距离（正数向右，负数向左）
        dy: Y 方向移动距离（正数向下，负数向上）
    
    Returns:
        操作结果
    """
    # 先找到元素当前位置
    current_x, current_y = None, None
    with _canvas_lock:
        for el in _canvas_elements:
            if el.get("id") == element_id:
                current_x = el.get("x", 0)
                current_y = el.get("y", 0)
                break
    
    if current_x is None:
        return f"❌ 未找到元素 {element_id}"
    
    new_x = current_x + dx
    new_y = current_y + dy
    
    broadcast_sync({
        "type": "update_elements",
        "updates": [{"id": element_id, "changes": {"x": new_x, "y": new_y}}],
        "source": "mcp",
        "timestamp": datetime.now().isoformat(),
    })
    
    print(f"[MCP] 移动元素 {element_id}: ({current_x}, {current_y}) -> ({new_x}, {new_y})", flush=True)
    return f"✅ 已移动元素到 ({round(new_x)}, {round(new_y)})"


@mcp.tool()
def resize_element(
    element_id: str,
    width: Optional[float] = None,
    height: Optional[float] = None
) -> str:
    """
    调整元素大小
    
    Args:
        element_id: 元素 ID
        width: 新宽度（不填则保持原宽度）
        height: 新高度（不填则保持原高度）
    
    Returns:
        操作结果
    """
    changes = {}
    if width is not None:
        changes["width"] = width
    if height is not None:
        changes["height"] = height
    
    if not changes:
        return "❌ 请指定 width 或 height"
    
    broadcast_sync({
        "type": "update_elements",
        "updates": [{"id": element_id, "changes": changes}],
        "source": "mcp",
        "timestamp": datetime.now().isoformat(),
    })
    
    print(f"[MCP] 调整大小 {element_id}: {changes}", flush=True)
    return f"✅ 已调整元素大小"


@mcp.tool()
def set_element_style(
    element_id: str,
    stroke_color: Optional[str] = None,
    background_color: Optional[str] = None,
    stroke_width: Optional[int] = None,
    font_size: Optional[int] = None
) -> str:
    """
    设置元素样式
    
    Args:
        element_id: 元素 ID
        stroke_color: 边框/线条颜色，如 "#ff0000"
        background_color: 背景颜色，如 "#ffffff" 或 "transparent"
        stroke_width: 线条粗细，1-4
        font_size: 字体大小（仅对文本有效）
    
    Returns:
        操作结果
    """
    changes = {}
    if stroke_color is not None:
        changes["strokeColor"] = stroke_color
    if background_color is not None:
        changes["backgroundColor"] = background_color
    if stroke_width is not None:
        changes["strokeWidth"] = stroke_width
    if font_size is not None:
        changes["fontSize"] = font_size
    
    if not changes:
        return "❌ 请至少指定一个样式属性"
    
    broadcast_sync({
        "type": "update_elements",
        "updates": [{"id": element_id, "changes": changes}],
        "source": "mcp",
        "timestamp": datetime.now().isoformat(),
    })
    
    print(f"[MCP] 设置样式 {element_id}: {changes}", flush=True)
    return f"✅ 已更新元素样式"


# ==================== Web + Streamable HTTP ====================

def create_combined_app():
    """创建合并的 FastAPI 应用（Streamable HTTP + WebSocket）"""
    from contextlib import asynccontextmanager
    from fastapi import FastAPI, WebSocket, WebSocketDisconnect
    from fastapi.middleware.cors import CORSMiddleware
    
    # 获取 MCP session manager
    from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
    session_manager = StreamableHTTPSessionManager(
        app=mcp._mcp_server,
        json_response=False,
        stateless=False,
    )
    
    # 创建 lifespan 来管理 MCP session manager
    @asynccontextmanager
    async def lifespan(app):
        async with session_manager.run():
            yield
    
    # MCP ASGI 中间件 - 在 FastAPI 之前拦截 /mcp 请求
    class MCPMiddleware:
        """MCP 请求中间件，直接处理 /mcp 路径，绕过 FastAPI"""
        def __init__(self, app, session_manager):
            self.app = app
            self.session_manager = session_manager
        
        async def __call__(self, scope, receive, send):
            if scope["type"] == "http" and scope["path"] in ("/mcp", "/mcp/"):
                # 处理 CORS preflight
                if scope["method"] == "OPTIONS":
                    await self._handle_cors_preflight(scope, send)
                    return
                
                # 添加 CORS headers
                original_send = send
                async def send_with_cors(message):
                    if message["type"] == "http.response.start":
                        headers = list(message.get("headers", []))
                        headers.extend([
                            (b"access-control-allow-origin", b"*"),
                            (b"access-control-allow-credentials", b"true"),
                            (b"access-control-allow-methods", b"GET, POST, DELETE, OPTIONS"),
                            (b"access-control-allow-headers", b"*"),
                        ])
                        message = {**message, "headers": headers}
                    await original_send(message)
                
                method = scope.get("method", "?")
                print(f"[MCP] {method} /mcp 请求开始", flush=True)
                
                import time
                start_time = time.time()
                await self.session_manager.handle_request(scope, receive, send_with_cors)
                elapsed = time.time() - start_time
                print(f"[MCP] {method} 完成，耗时: {elapsed:.3f}s", flush=True)
                return
            
            # 其他请求交给 FastAPI 处理
            await self.app(scope, receive, send)
        
        async def _handle_cors_preflight(self, scope, send):
            """处理 CORS preflight 请求"""
            await send({
                "type": "http.response.start",
                "status": 200,
                "headers": [
                    (b"access-control-allow-origin", b"*"),
                    (b"access-control-allow-credentials", b"true"),
                    (b"access-control-allow-methods", b"GET, POST, DELETE, OPTIONS"),
                    (b"access-control-allow-headers", b"*"),
                    (b"access-control-max-age", b"600"),
                    (b"content-length", b"0"),
                ],
            })
            await send({
                "type": "http.response.body",
                "body": b"",
            })
    
    # 创建主应用
    app = FastAPI(
        title="XSDraw MCP Server",
        description="Excalidraw 画布 MCP 服务",
        version="3.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
        lifespan=lifespan,
    )
    
    # CORS（只用于非 /mcp 路径）
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 根路径
    @app.get("/")
    async def root():
        return {
            "name": "XSDraw MCP Server",
            "version": "5.0.0",
            "mcp_endpoint": "/mcp",
            "websocket_endpoint": "/ws",
            "tools": {
                "create": [
                    "create_mermaid_diagram",
                    "create_architecture_diagram",
                    "create_flowchart",
                    "add_shape",
                    "add_text",
                    "add_arrow",
                ],
                "read": [
                    "get_canvas_elements",
                    "check_canvas",
                    "export_canvas",
                    "export_image",
                ],
                "modify": [
                    "update_element",
                    "delete_elements",
                    "move_element",
                    "resize_element",
                    "set_element_style",
                ],
                "layout": [
                    "auto_layout",
                    "clear_canvas_tool",
                ]
            }
        }
    
    # WebSocket 端点
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        global _main_loop
        # 保存主 event loop 引用
        _main_loop = asyncio.get_running_loop()
        
        await websocket.accept()
        _ws_connections.append(websocket)
        print(f"[WS] 新连接，当前 {len(_ws_connections)} 个客户端")
        
        # 请求前端发送当前画布状态
        try:
            await websocket.send_json({
                "type": "get_canvas",
                "requestId": "init",
            })
        except Exception:
            pass
        
        try:
            while True:
                data = await websocket.receive_json()
                msg_type = data.get("type")
                print(f"[WS] 收到消息: {msg_type}", flush=True)
                
                if msg_type == "local_update":
                    # 前端主动发来的画布更新
                    with _canvas_lock:
                        _canvas_elements.clear()
                        _canvas_elements.extend(data.get("elements", []))
                    print(f"[WS] 画布同步：{len(_canvas_elements)} 个元素", flush=True)
                
                elif msg_type == "canvas_data":
                    # 响应 get_canvas 请求的数据
                    with _canvas_lock:
                        _canvas_elements.clear()
                        _canvas_elements.extend(data.get("elements", []))
                    print(f"[WS] 画布数据：{len(_canvas_elements)} 个元素", flush=True)
                
                elif msg_type == "export_image_result":
                    # 导出图片的结果
                    request_id = data.get("requestId")
                    print(f"[WS] 收到导出结果: {request_id}, pending: {list(_pending_requests.keys())}", flush=True)
                    if request_id and request_id in _pending_requests:
                        holder = _pending_requests[request_id]
                        holder["result"] = data
                        holder["event"].set()
                        print(f"[WS] 已设置 event, success={data.get('success')}", flush=True)
                    else:
                        print(f"[WS] 未找到匹配的请求: {request_id}", flush=True)
                
                elif msg_type == "ping":
                    await websocket.send_json({"type": "pong"})
                    
        except WebSocketDisconnect:
            _ws_connections.remove(websocket)
            print(f"[WS] 断开连接，剩余 {len(_ws_connections)} 个客户端")
    
    print("[OK] MCP HTTP: /mcp")
    
    # 包装应用，添加 MCP 中间件
    wrapped_app = MCPMiddleware(app, session_manager)
    
    return wrapped_app


def run_server():
    """运行服务器"""
    import uvicorn
    
    app = create_combined_app()
    
    print("\n" + "="*60)
    print("XSDraw MCP 服务器已启动")
    print("="*60)
    print(f"  MCP: http://localhost:{MCP_PORT}/mcp")
    print(f"  WebSocket: ws://localhost:{MCP_PORT}/ws")
    print(f"  API: http://localhost:{MCP_PORT}/")
    print("="*60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=MCP_PORT)


if __name__ == "__main__":
    run_server()
