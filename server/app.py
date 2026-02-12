"""
XSDraw API Server - 后端 API 服务
提供 REST API 和 WebSocket 实时通信

功能：
1. REST API - POST 请求创建/更新画布元素
2. WebSocket - 双向实时同步（前端编辑 + API 修改）
3. 导出功能 - PNG / SVG / JSON

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
"""

import json
import uuid
import asyncio
import io
from datetime import datetime
from typing import Optional, List, Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, StreamingResponse
from pydantic import BaseModel, Field


# ========== 数据模型 ==========

class Position(BaseModel):
    """元素位置"""
    x: float = 0
    y: float = 0


class Size(BaseModel):
    """元素尺寸"""
    width: float = 100
    height: float = 100


class Style(BaseModel):
    """元素样式"""
    strokeColor: str = "#1e1e1e"
    backgroundColor: str = "transparent"
    fillStyle: str = "solid"
    strokeWidth: int = 2
    strokeStyle: str = "solid"
    roughness: int = 1
    opacity: int = 100


class TextOptions(BaseModel):
    """文本选项"""
    text: str = ""
    fontSize: int = 20
    fontFamily: int = 1
    textAlign: str = "center"


class CreateElementRequest(BaseModel):
    """创建单个元素请求"""
    type: str = Field(..., description="元素类型: rectangle, ellipse, diamond, arrow, line, text")
    position: Position = Position()
    size: Size = Size()
    style: Style = Style()
    text: Optional[TextOptions] = None


class CreateElementsRequest(BaseModel):
    """批量创建元素请求"""
    elements: List[CreateElementRequest]
    clearExisting: bool = False


class NodeItem(BaseModel):
    """架构图节点"""
    name: str
    type: str = "rectangle"  # rectangle, ellipse, diamond


class ConnectionItem(BaseModel):
    """架构图连接"""
    from_node: str = Field(..., alias="from", description="起始节点名称")
    to: str = Field(..., description="目标节点名称")
    label: Optional[str] = None

    class Config:
        populate_by_name = True


class CreateArchitectureRequest(BaseModel):
    """创建架构图请求"""
    nodes: List[NodeItem]
    connections: List[ConnectionItem] = []
    layout: str = "horizontal"  # horizontal, vertical, grid
    clearExisting: bool = True


class CreateMermaidRequest(BaseModel):
    """创建 Mermaid 图请求"""
    definition: str = Field(..., description="Mermaid 语法定义")
    clearExisting: bool = True


class ExportRequest(BaseModel):
    """导出请求"""
    format: str = "png"  # png, svg, json
    scale: int = 2
    background: bool = True
    darkMode: bool = False


# ========== 全局状态 ==========

class SceneState:
    """场景状态管理"""
    def __init__(self):
        self.elements: List[Dict] = []
        self.appState: Dict = {
            "viewBackgroundColor": "#ffffff",
            "zoom": {"value": 1},
            "scrollX": 0,
            "scrollY": 0,
        }
        self.version: int = 0
    
    def update_elements(self, elements: List[Dict], source: str = "api"):
        """更新元素"""
        self.elements = elements
        self.version += 1
        print(f"[Scene] 元素已更新，来源: {source}，版本: {self.version}，元素数: {len(elements)}")
    
    def clear(self):
        """清空场景"""
        self.elements = []
        self.version += 1
        print(f"[Scene] 场景已清空，版本: {self.version}")
    
    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "elements": self.elements,
            "appState": self.appState,
            "version": self.version
        }


class ConnectionManager:
    """WebSocket 连接管理器"""
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"[WebSocket] 新连接，当前连接数: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        print(f"[WebSocket] 断开连接，当前连接数: {len(self.active_connections)}")
    
    async def broadcast(self, message: dict, exclude: WebSocket = None):
        """广播消息到所有连接（排除指定的）"""
        for connection in self.active_connections:
            if connection != exclude:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    print(f"[WebSocket] 发送失败: {e}")
    
    async def send_to(self, websocket: WebSocket, message: dict):
        """发送消息到指定连接"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            print(f"[WebSocket] 发送失败: {e}")


# 全局实例
scene_state = SceneState()
connection_manager = ConnectionManager()


# ========== 元素生成工具 ==========

def generate_id() -> str:
    """生成元素 ID"""
    return str(uuid.uuid4()).replace("-", "")[:20]


def create_base_element(element_type: str, x: float, y: float, 
                        width: float, height: float, **kwargs) -> Dict:
    """创建基础元素"""
    element_id = generate_id()
    timestamp = int(datetime.now().timestamp() * 1000)
    
    element = {
        "type": element_type,
        "id": element_id,
        "version": 1,
        "versionNonce": 1,
        "isDeleted": False,
        "fillStyle": kwargs.get("fillStyle", "solid"),
        "strokeWidth": kwargs.get("strokeWidth", 2),
        "strokeStyle": kwargs.get("strokeStyle", "solid"),
        "roughness": kwargs.get("roughness", 1),
        "opacity": kwargs.get("opacity", 100),
        "angle": 0,
        "x": x,
        "y": y,
        "strokeColor": kwargs.get("strokeColor", "#1e1e1e"),
        "backgroundColor": kwargs.get("backgroundColor", "transparent"),
        "width": width,
        "height": height,
        "seed": 1,
        "groupIds": [],
        "frameId": None,
        "roundness": {"type": 3} if element_type == "rectangle" else None,
        "boundElements": None,
        "updated": timestamp,
        "link": None,
        "locked": False,
    }
    
    return element


def create_text_element(x: float, y: float, text: str, 
                        width: float = None, height: float = None, **kwargs) -> Dict:
    """创建文本元素"""
    element_id = generate_id()
    timestamp = int(datetime.now().timestamp() * 1000)
    font_size = kwargs.get("fontSize", 16)
    
    # 估算尺寸
    estimated_width = width or max(len(text) * font_size * 0.6, 50)
    estimated_height = height or font_size * 1.5
    
    return {
        "type": "text",
        "id": element_id,
        "version": 1,
        "versionNonce": 1,
        "isDeleted": False,
        "fillStyle": "solid",
        "strokeWidth": 2,
        "strokeStyle": "solid",
        "roughness": 1,
        "opacity": 100,
        "angle": 0,
        "x": x,
        "y": y,
        "strokeColor": kwargs.get("strokeColor", "#1e1e1e"),
        "backgroundColor": "transparent",
        "width": estimated_width,
        "height": estimated_height,
        "seed": 1,
        "groupIds": [],
        "frameId": None,
        "roundness": None,
        "boundElements": None,
        "updated": timestamp,
        "link": None,
        "locked": False,
        "text": text,
        "fontSize": font_size,
        "fontFamily": kwargs.get("fontFamily", 1),
        "textAlign": kwargs.get("textAlign", "center"),
        "verticalAlign": "middle",
        "containerId": None,
        "originalText": text,
        "lineHeight": 1.25,
    }


def create_arrow_element(x1: float, y1: float, x2: float, y2: float, **kwargs) -> Dict:
    """创建箭头元素"""
    element_id = generate_id()
    timestamp = int(datetime.now().timestamp() * 1000)
    
    # 计算边界框
    min_x, max_x = min(x1, x2), max(x1, x2)
    min_y, max_y = min(y1, y2), max(y1, y2)
    
    return {
        "type": "arrow",
        "id": element_id,
        "version": 1,
        "versionNonce": 1,
        "isDeleted": False,
        "fillStyle": "solid",
        "strokeWidth": kwargs.get("strokeWidth", 2),
        "strokeStyle": "solid",
        "roughness": 1,
        "opacity": 100,
        "angle": 0,
        "x": min_x,
        "y": min_y,
        "strokeColor": kwargs.get("strokeColor", "#1e1e1e"),
        "backgroundColor": "transparent",
        "width": max(max_x - min_x, 1),
        "height": max(max_y - min_y, 1),
        "seed": 1,
        "groupIds": [],
        "frameId": None,
        "roundness": None,
        "boundElements": None,
        "updated": timestamp,
        "link": None,
        "locked": False,
        "points": [[x1 - min_x, y1 - min_y], [x2 - min_x, y2 - min_y]],
        "lastCommittedPoint": None,
        "startBinding": None,
        "endBinding": None,
        "startArrowhead": None,
        "endArrowhead": "arrow",
        "elbowed": False,
    }


def generate_architecture_diagram(nodes: List[NodeItem], connections: List[ConnectionItem],
                                   layout: str = "horizontal") -> List[Dict]:
    """生成架构图元素"""
    elements = []
    node_map = {}  # name -> {id, x, y, width, height, center}
    
    # 布局参数
    node_width = 160
    node_height = 70
    spacing_x = 220
    spacing_y = 130
    start_x = 100
    start_y = 100
    
    # 计算布局
    total = len(nodes)
    if layout == "horizontal":
        cols, rows = total, 1
    elif layout == "vertical":
        cols, rows = 1, total
    else:  # grid
        cols = max(1, int(total ** 0.5))
        rows = (total + cols - 1) // cols
    
    # 创建节点
    for i, node in enumerate(nodes):
        col = i % cols
        row = i // cols
        x = start_x + col * spacing_x
        y = start_y + row * spacing_y
        
        # 根据类型创建形状
        if node.type == "ellipse":
            shape = create_base_element("ellipse", x, y, node_width, node_height)
        elif node.type == "diamond":
            shape = create_base_element("diamond", x, y, node_width, node_height)
        else:
            shape = create_base_element("rectangle", x, y, node_width, node_height)
        
        elements.append(shape)
        
        # 创建文本标签
        text = create_text_element(
            x + node_width / 2 - len(node.name) * 4,
            y + node_height / 2 - 8,
            node.name,
            fontSize=14
        )
        elements.append(text)
        
        node_map[node.name] = {
            "id": shape["id"],
            "x": x, "y": y,
            "width": node_width,
            "height": node_height,
            "center_x": x + node_width / 2,
            "center_y": y + node_height / 2,
        }
    
    # 创建连接箭头
    for conn in connections:
        from_name = conn.from_node
        to_name = conn.to
        
        if from_name not in node_map or to_name not in node_map:
            continue
        
        from_node = node_map[from_name]
        to_node = node_map[to_name]
        
        # 计算箭头端点
        dx = to_node["center_x"] - from_node["center_x"]
        dy = to_node["center_y"] - from_node["center_y"]
        
        # 根据方向调整端点到元素边缘
        if abs(dx) > abs(dy):
            # 水平方向
            if dx > 0:
                x1 = from_node["x"] + from_node["width"]
                x2 = to_node["x"]
            else:
                x1 = from_node["x"]
                x2 = to_node["x"] + to_node["width"]
            y1 = from_node["center_y"]
            y2 = to_node["center_y"]
        else:
            # 垂直方向
            if dy > 0:
                y1 = from_node["y"] + from_node["height"]
                y2 = to_node["y"]
            else:
                y1 = from_node["y"]
                y2 = to_node["y"] + to_node["height"]
            x1 = from_node["center_x"]
            x2 = to_node["center_x"]
        
        arrow = create_arrow_element(x1, y1, x2, y2)
        elements.append(arrow)
        
        # 连接标签
        if conn.label:
            mid_x = (x1 + x2) / 2
            mid_y = (y1 + y2) / 2 - 15
            label_elem = create_text_element(mid_x, mid_y, conn.label, fontSize=11)
            elements.append(label_elem)
    
    return elements


# ========== FastAPI 应用 ==========

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("[Server] XSDraw API Server 启动中...")
    yield
    print("[Server] XSDraw API Server 关闭中...")


app = FastAPI(
    title="XSDraw API",
    description="Excalidraw 画布 API 服务 - 支持双向同步",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ========== REST API 端点 ==========

@app.get("/")
async def root():
    """API 根路径"""
    return {
        "name": "XSDraw API Server",
        "version": "1.0.0",
        "endpoints": {
            "GET /": "API 信息",
            "GET /api/scene": "获取当前场景",
            "DELETE /api/scene": "清空场景",
            "POST /api/elements": "创建元素",
            "POST /api/architecture": "创建架构图",
            "POST /api/export": "导出画布",
            "WebSocket /ws": "WebSocket 双向同步",
        }
    }


@app.get("/api/scene")
async def get_scene():
    """获取当前场景"""
    return scene_state.to_dict()


@app.delete("/api/scene")
async def clear_scene():
    """清空场景"""
    scene_state.clear()
    
    # 广播清空消息
    await connection_manager.broadcast({
        "type": "scene_clear",
        "timestamp": datetime.now().isoformat()
    })
    
    return {"success": True, "message": "场景已清空"}


@app.post("/api/elements")
async def create_elements(request: CreateElementsRequest):
    """创建元素"""
    elements = []
    
    if request.clearExisting:
        scene_state.elements = []
    
    for item in request.elements:
        x, y = item.position.x, item.position.y
        w, h = item.size.width, item.size.height
        style = item.style
        
        if item.type == "text":
            if not item.text or not item.text.text:
                continue
            elem = create_text_element(
                x, y, item.text.text,
                width=w, height=h,
                fontSize=item.text.fontSize,
                fontFamily=item.text.fontFamily,
                textAlign=item.text.textAlign,
                strokeColor=style.strokeColor
            )
        elif item.type == "arrow":
            elem = create_arrow_element(x, y, x + w, y + h,
                                        strokeColor=style.strokeColor,
                                        strokeWidth=style.strokeWidth)
        elif item.type == "line":
            elem = create_arrow_element(x, y, x + w, y + h,
                                        strokeColor=style.strokeColor,
                                        strokeWidth=style.strokeWidth)
            elem["type"] = "line"
        else:
            elem = create_base_element(
                item.type, x, y, w, h,
                strokeColor=style.strokeColor,
                backgroundColor=style.backgroundColor,
                fillStyle=style.fillStyle,
                strokeWidth=style.strokeWidth,
                opacity=style.opacity
            )
        
        elements.append(elem)
    
    # 更新场景
    new_elements = scene_state.elements + elements
    scene_state.update_elements(new_elements, "api")
    
    # 广播更新
    await connection_manager.broadcast({
        "type": "scene_update",
        "elements": new_elements,
        "source": "api",
        "timestamp": datetime.now().isoformat()
    })
    
    return {
        "success": True,
        "message": f"成功创建 {len(elements)} 个元素",
        "elements_count": len(elements)
    }


@app.post("/api/architecture")
async def create_architecture(request: CreateArchitectureRequest):
    """创建架构图"""
    if request.clearExisting:
        scene_state.clear()
    
    # 生成架构图
    elements = generate_architecture_diagram(
        request.nodes,
        request.connections,
        request.layout
    )
    
    # 更新场景
    new_elements = scene_state.elements + elements
    scene_state.update_elements(new_elements, "api")
    
    # 广播更新
    await connection_manager.broadcast({
        "type": "scene_update",
        "elements": new_elements,
        "source": "api",
        "timestamp": datetime.now().isoformat()
    })
    
    return {
        "success": True,
        "message": f"成功创建架构图",
        "elements_count": len(elements)
    }


@app.post("/api/mermaid")
async def create_mermaid(request: CreateMermaidRequest):
    """
    通过 Mermaid 语法创建图表
    
    Mermaid 会被发送到前端解析，生成正确绑定的元素。
    
    示例:
    ```
    graph LR
        A[用户] --> B[服务器]
        B --> C[(数据库)]
    ```
    """
    if not request.definition or not request.definition.strip():
        raise HTTPException(status_code=400, detail="Mermaid 定义不能为空")
    
    # 广播 Mermaid 消息到前端，让前端解析
    await connection_manager.broadcast({
        "type": "mermaid_parse",
        "definition": request.definition,
        "clearExisting": request.clearExisting,
        "source": "api",
        "timestamp": datetime.now().isoformat()
    })
    
    return {
        "success": True,
        "message": "Mermaid 定义已发送到前端解析",
        "hint": "请在前端画布查看结果"
    }


@app.post("/api/export")
async def export_scene(request: ExportRequest):
    """导出画布"""
    if not scene_state.elements:
        raise HTTPException(status_code=400, detail="画布为空，无法导出")
    
    if request.format == "json":
        # 导出 JSON
        data = {
            "type": "excalidraw",
            "version": 2,
            "source": "xsdraw-api",
            "elements": scene_state.elements,
            "appState": scene_state.appState,
        }
        return Response(
            content=json.dumps(data, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=scene.excalidraw"}
        )
    
    elif request.format == "svg":
        # 导出 SVG（简化版）
        svg_content = generate_svg(scene_state.elements, request)
        return Response(
            content=svg_content,
            media_type="image/svg+xml",
            headers={"Content-Disposition": "attachment; filename=scene.svg"}
        )
    
    elif request.format == "png":
        # 导出 PNG（返回提示，需要前端生成）
        return {
            "success": False,
            "message": "PNG 导出需要在前端执行，请在前端使用导出功能",
            "hint": "可以使用 /api/export?format=svg 导出 SVG"
        }
    
    else:
        raise HTTPException(status_code=400, detail=f"不支持的格式: {request.format}")


def generate_svg(elements: List[Dict], options: ExportRequest) -> str:
    """生成 SVG"""
    # 计算边界
    min_x = min(e.get("x", 0) for e in elements)
    min_y = min(e.get("y", 0) for e in elements)
    max_x = max(e.get("x", 0) + e.get("width", 100) for e in elements)
    max_y = max(e.get("y", 0) + e.get("height", 100) for e in elements)
    
    width = max_x - min_x + 40
    height = max_y - min_y + 40
    bg_color = "#1e1e1e" if options.darkMode else "#ffffff"
    
    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width * options.scale}" height="{height * options.scale}" viewBox="{min_x - 20} {min_y - 20} {width} {height}">',
        f'<rect x="{min_x - 20}" y="{min_y - 20}" width="{width}" height="{height}" fill="{bg_color}"/>',
    ]
    
    for elem in elements:
        elem_type = elem.get("type")
        x = elem.get("x", 0)
        y = elem.get("y", 0)
        w = elem.get("width", 100)
        h = elem.get("height", 100)
        stroke = elem.get("strokeColor", "#1e1e1e")
        fill = elem.get("backgroundColor", "transparent")
        
        if elem_type == "rectangle":
            svg_parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        elif elem_type == "ellipse":
            svg_parts.append(f'<ellipse cx="{x + w/2}" cy="{y + h/2}" rx="{w/2}" ry="{h/2}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        elif elem_type == "diamond":
            points = f"{x + w/2},{y} {x + w},{y + h/2} {x + w/2},{y + h} {x},{y + h/2}"
            svg_parts.append(f'<polygon points="{points}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
        elif elem_type == "text":
            text = elem.get("text", "")
            font_size = elem.get("fontSize", 16)
            svg_parts.append(f'<text x="{x}" y="{y + font_size}" fill="{stroke}" font-size="{font_size}">{text}</text>')
        elif elem_type == "arrow":
            points = elem.get("points", [[0, 0], [w, h]])
            path = f"M {x + points[0][0]} {y + points[0][1]} L {x + points[1][0]} {y + points[1][1]}"
            svg_parts.append(f'<path d="{path}" stroke="{stroke}" stroke-width="2" fill="none" marker-end="url(#arrowhead)"/>')
        elif elem_type == "line":
            points = elem.get("points", [[0, 0], [w, h]])
            path = f"M {x + points[0][0]} {y + points[0][1]} L {x + points[1][0]} {y + points[1][1]}"
            svg_parts.append(f'<path d="{path}" stroke="{stroke}" stroke-width="2" fill="none"/>')
    
    svg_parts.append('</svg>')
    return '\n'.join(svg_parts)


# ========== WebSocket 端点 ==========

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 双向同步"""
    await connection_manager.connect(websocket)
    
    try:
        # 发送初始场景
        await connection_manager.send_to(websocket, {
            "type": "init",
            "elements": scene_state.elements,
            "appState": scene_state.appState,
            "version": scene_state.version
        })
        
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            
            if msg_type == "ping":
                await connection_manager.send_to(websocket, {"type": "pong"})
            
            elif msg_type == "get_scene":
                await connection_manager.send_to(websocket, {
                    "type": "scene",
                    "elements": scene_state.elements,
                    "appState": scene_state.appState
                })
            
            elif msg_type == "local_update":
                # 前端用户修改，更新场景并广播给其他客户端
                elements = data.get("elements", [])
                scene_state.update_elements(elements, "frontend")
                
                # 广播给其他客户端
                await connection_manager.broadcast({
                    "type": "scene_update",
                    "elements": elements,
                    "source": "frontend",
                    "timestamp": datetime.now().isoformat()
                }, exclude=websocket)
            
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
    except Exception as e:
        print(f"[WebSocket] 错误: {e}")
        connection_manager.disconnect(websocket)


# ========== 启动入口 ==========

if __name__ == "__main__":
    import uvicorn
    
    # 固定端口 8555
    port = 8555
    print(f"\n{'='*50}")
    print(f"XSDraw API Server")
    print(f"{'='*50}")
    print(f"📍 服务地址:    http://localhost:{port}")
    print(f"📖 API 文档:    http://localhost:{port}/docs")
    print(f"🔌 WebSocket:   ws://localhost:{port}/ws")
    print(f"{'='*50}\n")
    
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)
