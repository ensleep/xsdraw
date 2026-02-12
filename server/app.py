"""
XSDraw API Server - 后端 API 服务

功能：
1. REST API - 创建/更新画布元素（完整 Excalidraw 格式）
2. WebSocket - 双向实时同步（前端编辑 + API 修改）
3. 导出功能 - JSON / Excalidraw 文件

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
"""

import json
import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any, Literal
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field, ConfigDict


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
    """元素样式 - 默认为最佳架构图样式"""
    strokeColor: str = "#1e1e1e"
    backgroundColor: str = "transparent"
    fillStyle: Literal["solid", "hachure", "cross-hatch"] = "solid"
    strokeWidth: int = 1  # 最细线条
    strokeStyle: Literal["solid", "dashed", "dotted"] = "solid"
    roughness: int = 0  # 0=最平滑（architect模式）
    opacity: int = 100


class TextOptions(BaseModel):
    """文本选项"""
    text: str
    fontSize: int = 20
    fontFamily: int = 6  # 默认使用清晰字体
    textAlign: Literal["left", "center", "right"] = "center"
    verticalAlign: Literal["top", "middle"] = "middle"


class ArrowOptions(BaseModel):
    """箭头选项"""
    startArrowhead: Optional[Literal["arrow", "bar", "dot", "triangle"]] = None
    endArrowhead: Literal["arrow", "bar", "dot", "triangle"] = "triangle"
    elbowed: bool = True  # 双折角


class CreateShapeRequest(BaseModel):
    """创建形状请求"""
    type: Literal["rectangle", "ellipse", "diamond"]
    position: Position
    size: Size = Size()
    style: Style = Style()
    label: Optional[str] = None


class CreateArrowRequest(BaseModel):
    """创建箭头请求"""
    start: Position
    end: Position
    style: Style = Style()
    options: ArrowOptions = ArrowOptions()
    label: Optional[str] = None
    startElementId: Optional[str] = None  # 绑定到起始元素
    endElementId: Optional[str] = None  # 绑定到结束元素


class CreateTextRequest(BaseModel):
    """创建文本请求"""
    position: Position
    text: str
    fontSize: int = 20
    fontFamily: int = 6
    strokeColor: str = "#1e1e1e"


class CreateElementsRequest(BaseModel):
    """批量创建元素请求"""
    shapes: List[CreateShapeRequest] = []
    arrows: List[CreateArrowRequest] = []
    texts: List[CreateTextRequest] = []
    clearExisting: bool = False


class NodeItem(BaseModel):
    """架构图节点"""
    name: str
    type: Literal["rectangle", "ellipse", "diamond"] = "rectangle"
    style: Optional[Style] = None


class ConnectionItem(BaseModel):
    """架构图连接"""
    model_config = ConfigDict(populate_by_name=True)
    
    from_node: str = Field(..., alias="from")
    to: str
    label: Optional[str] = None
    bidirectional: bool = False  # 是否双向箭头


class CreateArchitectureRequest(BaseModel):
    """创建架构图请求"""
    nodes: List[NodeItem]
    connections: List[ConnectionItem] = []
    layout: Literal["horizontal", "vertical", "grid"] = "horizontal"
    clearExisting: bool = True


class CreateFlowchartRequest(BaseModel):
    """创建流程图请求"""
    steps: List[NodeItem]  # 步骤节点
    sequential: bool = True  # 是否按顺序自动连接
    layout: Literal["horizontal", "vertical"] = "vertical"
    clearExisting: bool = True


class CreateMermaidRequest(BaseModel):
    """创建 Mermaid 图请求"""
    definition: str = Field(..., description="Mermaid 语法定义")
    clearExisting: bool = True


class ExportRequest(BaseModel):
    """导出请求"""
    format: Literal["json", "excalidraw"] = "json"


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

    def add_elements(self, new_elements: List[Dict], source: str = "api"):
        """添加元素"""
        self.elements.extend(new_elements)
        self.version += 1
        print(f"[Scene] 添加 {len(new_elements)} 个元素，来源: {source}，版本: {self.version}")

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
            "version": self.version,
        }


class ConnectionManager:
    """WebSocket 连接管理器"""
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        print(f"[WS] 新连接，当前连接数: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        print(f"[WS] 断开，当前连接数: {len(self.active_connections)}")

    async def broadcast(self, message: dict, exclude: WebSocket = None):
        """广播消息到所有连接"""
        disconnected = []
        for conn in self.active_connections:
            if conn != exclude:
                try:
                    await conn.send_json(message)
                except Exception as e:
                    print(f"[WS] 发送失败: {e}")
                    disconnected.append(conn)
        for conn in disconnected:
            self.disconnect(conn)

    async def send_to(self, websocket: WebSocket, message: dict):
        """发送消息到指定连接"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            print(f"[WS] 发送失败: {e}")


scene_state = SceneState()
connection_manager = ConnectionManager()


# ========== 元素生成工具函数 ==========

def gen_id() -> str:
    """生成元素 ID"""
    return str(uuid.uuid4()).replace("-", "")[:20]


def make_shape(shape_type: str, x: float, y: float,
               width: float, height: float,
               label_text: Optional[str] = None,
               style: Optional[Style] = None,
               **kw) -> Dict:
    """
    创建形状 skeleton（使用 label 属性，由前端自动处理文本容器）
    
    返回 skeleton 对象，前端会通过 convertToExcalidrawElements 自动：
    - 生成完整的 Excalidraw 元素
    - 正确计算文本容器位置和尺寸（中文字符也准确）
    - 自动绑定文本到容器
    """
    shape_id = kw.pop("id", gen_id())
    st = style or Style()
    
    # Skeleton 格式（最小化）
    skeleton = {
        "type": shape_type,
        "id": shape_id,
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "strokeColor": st.strokeColor,
        "backgroundColor": st.backgroundColor,
        "fillStyle": st.fillStyle,
        "strokeWidth": st.strokeWidth,
        "strokeStyle": st.strokeStyle,
        "roughness": st.roughness,
        "opacity": st.opacity,
        "roundness": {"type": 3} if shape_type in ["rectangle", "diamond"] else None,
    }
    
    # 使用 skeleton 的 label 属性，让前端自动处理文本容器
    if label_text:
        skeleton["label"] = {
            "text": label_text,
            "fontSize": 20,
        }
    
    return skeleton


def make_arrow(x: float, y: float,
               width: float, height: float,
               start_id: Optional[str] = None,
               end_id: Optional[str] = None,
               label_text: Optional[str] = None,
               style: Optional[Style] = None,
               options: Optional[ArrowOptions] = None,
               **kw) -> Dict:
    """
    创建箭头元素（完整 Excalidraw 格式）
    
    默认样式：最细线条、最平滑、双折角、三角形箭头
    """
    timestamp = int(datetime.now().timestamp() * 1000)
    arrow_id = kw.pop("id", gen_id())
    
    st = style or Style()
    opts = options or ArrowOptions()
    
    arrow = {
        "type": "arrow",
        "id": arrow_id,
        "x": x,
        "y": y,
        "width": width,
        "height": height,
        "angle": 0,
        "strokeColor": st.strokeColor,
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": st.strokeWidth,
        "strokeStyle": st.strokeStyle,
        "roughness": st.roughness,
        "opacity": st.opacity,
        "groupIds": [],
        "frameId": None,
        "index": kw.pop("index", "a0"),
        "roundness": None,
        "seed": int(timestamp % 2147483647),
        "version": 1,
        "versionNonce": int(timestamp % 2147483647),
        "isDeleted": False,
        "boundElements": None,
        "updated": timestamp,
        "link": None,
        "locked": False,
        "points": [[0, 0], [width, height]],
        "lastCommittedPoint": None,
        "startBinding": None,
        "endBinding": None,
        "startArrowhead": opts.startArrowhead,
        "endArrowhead": opts.endArrowhead,
        "elbowed": opts.elbowed,
        "moveMidPointsWithElement": False,
    }
    
    # 绑定到元素
    if start_id:
        arrow["startBinding"] = {
            "elementId": start_id,
            "mode": "orbit",
            "fixedPoint": [1.0, 0.5],
        }
    if end_id:
        arrow["endBinding"] = {
            "elementId": end_id,
            "mode": "orbit",
            "fixedPoint": [0.0, 0.5],
        }
    
    # 箭头标签
    if label_text:
        arrow["label"] = {"text": label_text, "fontSize": 12}
    
    return arrow


def make_text(x: float, y: float, text: str,
              fontSize: int = 20,
              fontFamily: int = 6,
              strokeColor: str = "#1e1e1e",
              **kw) -> Dict:
    """创建独立文本元素（完整 Excalidraw 格式）"""
    timestamp = int(datetime.now().timestamp() * 1000)
    text_id = kw.pop("id", gen_id())
    
    return {
        "type": "text",
        "id": text_id,
        "x": x,
        "y": y,
        "width": len(text) * fontSize * 0.6,
        "height": fontSize * 1.25,
        "angle": 0,
        "strokeColor": strokeColor,
        "backgroundColor": "transparent",
        "fillStyle": "solid",
        "strokeWidth": 1,
        "strokeStyle": "solid",
        "roughness": 0,
        "opacity": 100,
        "groupIds": [],
        "frameId": None,
        "index": "a0",
        "roundness": None,
        "seed": int(timestamp % 2147483647),
        "version": 1,
        "versionNonce": int(timestamp % 2147483647),
        "isDeleted": False,
        "boundElements": None,
        "updated": timestamp,
        "link": None,
        "locked": False,
        "text": text,
        "fontSize": fontSize,
        "fontFamily": fontFamily,
        "textAlign": "left",
        "verticalAlign": "top",
        "containerId": None,
        "originalText": text,
        "autoResize": True,
        "lineHeight": 1.25,
    }


def build_architecture_elements(nodes: List[NodeItem],
                                connections: List[ConnectionItem],
                                layout: str = "horizontal") -> List[Dict]:
    """生成架构图元素"""
    elements = []
    id_map = {}

    node_w, node_h = 160, 70
    gap_x, gap_y = 220, 130
    ox, oy = 100, 100

    total = len(nodes)
    if layout == "horizontal":
        cols = total
    elif layout == "vertical":
        cols = 1
    else:  # grid
        cols = max(1, int(total ** 0.5))

    # 创建节点
    for i, node in enumerate(nodes):
        col = i % cols
        row = i // cols
        x = ox + col * gap_x
        y = oy + row * gap_y
        nid = f"node_{i}_{gen_id()[:8]}"
        
        node_skeleton = make_shape(
            node.type, x, y, node_w, node_h,
            label_text=node.name,
            style=node.style,
            id=nid
        )
        elements.append(node_skeleton)  # skeleton 单个对象
        id_map[node.name] = nid

    # 创建连接箭头
    for conn in connections:
        src = conn.from_node
        dst = conn.to
        if src not in id_map or dst not in id_map:
            print(f"[Warn] 跳过连接: {src} -> {dst}")
            continue
        
        # 计算箭头位置
        src_idx = [n.name for n in nodes].index(src)
        dst_idx = [n.name for n in nodes].index(dst)
        
        src_col = src_idx % cols
        src_row = src_idx // cols
        dst_col = dst_idx % cols
        dst_row = dst_idx // cols
        
        src_x = ox + src_col * gap_x + node_w
        src_y = oy + src_row * gap_y + node_h / 2
        dst_x = ox + dst_col * gap_x
        dst_y = oy + dst_row * gap_y + node_h / 2
        
        arrow_options = ArrowOptions(
            startArrowhead="triangle" if conn.bidirectional else None,
            endArrowhead="triangle"
        )
        
        arrow = make_arrow(
            x=src_x, y=src_y,
            width=dst_x - src_x,
            height=dst_y - src_y,
            start_id=id_map[src],
            end_id=id_map[dst],
            label_text=conn.label,
            options=arrow_options,
        )
        
        # skeleton 不需要手动更新 boundElements（前端会自动处理）
        elements.append(arrow)

    return elements


def build_flowchart_elements(steps: List[NodeItem],
                             sequential: bool = True,
                             layout: str = "vertical") -> List[Dict]:
    """生成流程图元素"""
    elements = []
    id_map = {}

    node_w, node_h = 160, 70
    gap_x, gap_y = 220, 130
    ox, oy = 100, 100

    # 创建步骤节点
    for i, step in enumerate(steps):
        if layout == "vertical":
            x = ox
            y = oy + i * gap_y
        else:  # horizontal
            x = ox + i * gap_x
            y = oy
        
        step_id = f"step_{i}_{gen_id()[:8]}"
        
        step_skeleton = make_shape(
            step.type, x, y, node_w, node_h,
            label_text=step.name,
            style=step.style,
            id=step_id
        )
        elements.append(step_skeleton)  # skeleton 单个对象
        id_map[step.name] = step_id

    # 顺序连接
    if sequential and len(steps) > 1:
        for i in range(len(steps) - 1):
            src_name = steps[i].name
            dst_name = steps[i + 1].name
            
            if layout == "vertical":
                src_x = ox + node_w / 2
                src_y = oy + i * gap_y + node_h
                dst_x = ox + node_w / 2
                dst_y = oy + (i + 1) * gap_y
            else:
                src_x = ox + (i + 1) * node_w + i * (gap_x - node_w)
                src_y = oy + node_h / 2
                dst_x = ox + (i + 1) * gap_x
                dst_y = oy + node_h / 2
            
            arrow = make_arrow(
                x=src_x, y=src_y,
                width=dst_x - src_x,
                height=dst_y - src_y,
                start_id=id_map[src_name],
                end_id=id_map[dst_name],
            )
            
            # 更新 boundElements
            for elem in elements:
                if elem["id"] == id_map[src_name]:
                    elem["boundElements"].append({"id": arrow["id"], "type": "arrow"})
                elif elem["id"] == id_map[dst_name]:
                    elem["boundElements"].append({"id": arrow["id"], "type": "arrow"})
            
            elements.append(arrow)

    return elements


# ========== FastAPI 应用 ==========

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    print("[Server] XSDraw API Server 启动")
    yield
    print("[Server] XSDraw API Server 关闭")


app = FastAPI(
    title="XSDraw API",
    description="Excalidraw 画布 API 服务 - 支持双向实时同步",
    version="2.0.0",
    lifespan=lifespan
)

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
        "version": "2.0.0",
        "description": "Excalidraw 画布 API 服务",
        "endpoints": {
            "scene": {
                "GET /api/scene": "获取当前场景",
                "DELETE /api/scene": "清空场景",
            },
            "elements": {
                "POST /api/elements": "批量创建元素（形状、箭头、文本）",
                "POST /api/architecture": "创建架构图",
                "POST /api/flowchart": "创建流程图",
                "POST /api/mermaid": "Mermaid 语法创建图表",
            },
            "export": {
                "POST /api/export": "导出场景（JSON/Excalidraw）",
            },
            "realtime": {
                "WS /ws": "WebSocket 双向同步",
            },
        },
        "docs": "/docs",
    }


@app.get("/api/scene")
async def get_scene():
    """获取当前场景"""
    return scene_state.to_dict()


@app.delete("/api/scene")
async def clear_scene():
    """清空场景"""
    scene_state.clear()
    await connection_manager.broadcast({
        "type": "scene_clear",
        "timestamp": datetime.now().isoformat(),
    })
    return {"success": True, "message": "场景已清空"}


@app.post("/api/elements")
async def create_elements(request: CreateElementsRequest):
    """
    批量创建元素
    
    支持同时创建：
    - 形状（rectangle, ellipse, diamond）
    - 箭头（带绑定支持）
    - 独立文本
    """
    elements = []
    
    # 创建形状
    for shape_req in request.shapes:
        shape_elements = make_shape(
            shape_req.type,
            shape_req.position.x,
            shape_req.position.y,
            shape_req.size.width,
            shape_req.size.height,
            label_text=shape_req.label,
            style=shape_req.style,
        )
        elements.extend(shape_elements)
    
    # 创建箭头
    for arrow_req in request.arrows:
        arrow_width = arrow_req.end.x - arrow_req.start.x
        arrow_height = arrow_req.end.y - arrow_req.start.y
        arrow = make_arrow(
            x=arrow_req.start.x,
            y=arrow_req.start.y,
            width=arrow_width,
            height=arrow_height,
            start_id=arrow_req.startElementId,
            end_id=arrow_req.endElementId,
            label_text=arrow_req.label,
            style=arrow_req.style,
            options=arrow_req.options,
        )
        elements.append(arrow)
    
    # 创建文本
    for text_req in request.texts:
        text_elem = make_text(
            text_req.position.x,
            text_req.position.y,
            text_req.text,
            fontSize=text_req.fontSize,
            fontFamily=text_req.fontFamily,
            strokeColor=text_req.strokeColor,
        )
        elements.append(text_elem)
    
    if not elements:
        raise HTTPException(status_code=400, detail="没有有效的元素")
    
    print(f"[API] /api/elements => {len(elements)} 元素")
    
    # 广播到前端（使用 skeleton 格式）
    await connection_manager.broadcast({
        "type": "scene_update_skeleton",
        "elements": elements,
        "clearExisting": request.clearExisting,
        "source": "api",
        "timestamp": datetime.now().isoformat(),
    })
    
    return {
        "success": True,
        "message": f"成功创建 {len(elements)} 个元素",
        "elements": elements,
        "elements_count": len(elements),
    }


@app.post("/api/architecture")
async def create_architecture(request: CreateArchitectureRequest):
    """
    创建架构图
    
    自动布局节点并连接，支持：
    - horizontal: 水平布局
    - vertical: 垂直布局
    - grid: 网格布局
    """
    elements = build_architecture_elements(
        request.nodes,
        request.connections,
        request.layout
    )
    
    print(f"[API] /api/architecture => {len(elements)} 元素")
    
    await connection_manager.broadcast({
        "type": "scene_update_skeleton",
        "elements": elements,
        "clearExisting": request.clearExisting,
        "source": "api",
        "timestamp": datetime.now().isoformat(),
    })
    
    return {
        "success": True,
        "message": f"架构图已创建（{len(request.nodes)} 节点，{len(request.connections)} 连接）",
        "elements": elements,
        "elements_count": len(elements),
    }


@app.post("/api/flowchart")
async def create_flowchart(request: CreateFlowchartRequest):
    """
    创建流程图
    
    自动按顺序连接步骤节点
    """
    elements = build_flowchart_elements(
        request.steps,
        request.sequential,
        request.layout
    )
    
    print(f"[API] /api/flowchart => {len(elements)} 元素")
    
    await connection_manager.broadcast({
        "type": "scene_update_skeleton",
        "elements": elements,
        "clearExisting": request.clearExisting,
        "source": "api",
        "timestamp": datetime.now().isoformat(),
    })
    
    return {
        "success": True,
        "message": f"流程图已创建（{len(request.steps)} 步骤）",
        "elements": elements,
        "elements_count": len(elements),
    }


@app.post("/api/mermaid")
async def create_mermaid(request: CreateMermaidRequest):
    """
    Mermaid 语法创建图表
    
    由前端解析 Mermaid 定义并渲染，自动绑定元素
    
    示例：
    ```
    graph LR
        A[用户] --> B[服务器]
        B --> C[(数据库)]
    ```
    """
    if not request.definition or not request.definition.strip():
        raise HTTPException(status_code=400, detail="Mermaid 定义不能为空")
    
    print(f"[API] /api/mermaid => 发送到前端")
    
    await connection_manager.broadcast({
        "type": "mermaid_parse",
        "definition": request.definition,
        "clearExisting": request.clearExisting,
        "source": "api",
        "timestamp": datetime.now().isoformat(),
    })
    
    return {
        "success": True,
        "message": "Mermaid 定义已发送到前端解析",
        "hint": "请在前端画布查看结果",
    }


@app.post("/api/export")
async def export_scene(request: ExportRequest):
    """
    导出场景
    
    支持格式：
    - json: 纯 JSON 格式
    - excalidraw: Excalidraw 文件格式（.excalidraw）
    """
    if not scene_state.elements:
        raise HTTPException(status_code=400, detail="画布为空，无法导出")
    
    data = {
        "type": "excalidraw",
        "version": 2,
        "source": "xsdraw-api",
        "elements": scene_state.elements,
        "appState": scene_state.appState,
        "files": {},
    }
    
    if request.format == "json":
        return Response(
            content=json.dumps(data, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=scene.json"},
        )
    elif request.format == "excalidraw":
        return Response(
            content=json.dumps(data, ensure_ascii=False, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": "attachment; filename=scene.excalidraw"},
        )
    
    raise HTTPException(status_code=400, detail=f"不支持的格式: {request.format}")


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
            "version": scene_state.version,
        })
        
        # 接收消息循环
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            
            if msg_type == "ping":
                await connection_manager.send_to(websocket, {"type": "pong"})
            
            elif msg_type == "get_scene":
                await connection_manager.send_to(websocket, {
                    "type": "scene",
                    "elements": scene_state.elements,
                    "appState": scene_state.appState,
                })
            
            elif msg_type == "local_update":
                # 前端用户修改，更新场景并广播给其他客户端
                elements = data.get("elements", [])
                scene_state.update_elements(elements, "frontend")
                
                await connection_manager.broadcast({
                    "type": "scene_update_skeleton",
                    "elements": elements,
                    "source": "frontend",
                    "timestamp": datetime.now().isoformat(),
                }, exclude=websocket)
    
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)
    except Exception as e:
        print(f"[WS] 错误: {e}")
        connection_manager.disconnect(websocket)


# ========== 启动入口 ==========

if __name__ == "__main__":
    import uvicorn
    
    port = 8555
    print(f"\n{'=' * 60}")
    print(f"  XSDraw API Server v2.0")
    print(f"{'=' * 60}")
    print(f"  服务地址:    http://localhost:{port}")
    print(f"  API 文档:    http://localhost:{port}/docs")
    print(f"  WebSocket:   ws://localhost:{port}/ws")
    print(f"{'=' * 60}\n")
    
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
