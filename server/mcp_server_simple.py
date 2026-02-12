"""
XSDraw MCP 服务器 - 简化版

不使用 FastMCP，直接用 FastAPI + WebSocket

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
MIT License
"""

import sys
import os
from typing import Optional, List, Dict, Any
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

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

# WebSocket 连接管理器
connection_manager = ConnectionManager()

# 创建 FastAPI 应用
app = FastAPI(
    title="XSDraw MCP Server",
    description="Excalidraw MCP 服务器",
    version="3.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== 数据模型 ====================

class MermaidRequest(BaseModel):
    mermaid_code: str
    clear_canvas: bool = True


class ArchitectureRequest(BaseModel):
    nodes: List[Dict[str, Any]]
    connections: List[Dict[str, str]]
    layout: str = "horizontal"
    clear_canvas: bool = True


class FlowchartRequest(BaseModel):
    steps: List[Dict[str, str]]
    layout: str = "vertical"
    clear_canvas: bool = True


# ==================== API 端点 ====================

@app.get("/")
async def root():
    return {
        "name": "XSDraw MCP Server (Simple)",
        "version": "3.0.0",
        "websocket_endpoint": "/ws",
        "mcp_endpoint": "/mcp",
        "api_endpoints": {
            "POST /api/mermaid": "创建 Mermaid 图表",
            "POST /api/architecture": "创建架构图",
            "POST /api/flowchart": "创建流程图",
            "POST /api/clear": "清空画布",
        }
    }


# ==================== MCP JSON-RPC 端点 ====================

class MCPRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Optional[int] = None
    method: str
    params: Optional[Dict[str, Any]] = None


@app.post("/mcp")
async def mcp_endpoint(request: MCPRequest):
    """MCP JSON-RPC 端点"""
    
    # list-tools
    if request.method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": request.id,
            "result": {
                "tools": [
                    {
                        "name": "create_mermaid_diagram",
                        "description": "从 Mermaid 语法创建图表",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "mermaid_code": {
                                    "type": "string",
                                    "description": "Mermaid 语法代码"
                                },
                                "clear_canvas": {
                                    "type": "boolean",
                                    "description": "是否清空画布",
                                    "default": True
                                }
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
                                    "description": "节点列表",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string"},
                                            "type": {"type": "string", "enum": ["rectangle", "diamond", "ellipse"]},
                                            "color": {"type": "string"}
                                        }
                                    }
                                },
                                "connections": {
                                    "type": "array",
                                    "description": "连接列表",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "from": {"type": "string"},
                                            "to": {"type": "string"},
                                            "label": {"type": "string"}
                                        }
                                    }
                                },
                                "layout": {
                                    "type": "string",
                                    "enum": ["horizontal", "vertical", "grid"],
                                    "default": "horizontal"
                                },
                                "clear_canvas": {
                                    "type": "boolean",
                                    "default": True
                                }
                            },
                            "required": ["nodes", "connections"]
                        }
                    },
                    {
                        "name": "create_flowchart",
                        "description": "创建流程图（自动顺序连接）",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "steps": {
                                    "type": "array",
                                    "description": "步骤列表",
                                    "items": {
                                        "type": "object",
                                        "properties": {
                                            "name": {"type": "string"},
                                            "type": {"type": "string", "enum": ["rectangle", "diamond", "ellipse"]}
                                        }
                                    }
                                },
                                "layout": {
                                    "type": "string",
                                    "enum": ["vertical", "horizontal"],
                                    "default": "vertical"
                                },
                                "clear_canvas": {
                                    "type": "boolean",
                                    "default": True
                                }
                            },
                            "required": ["steps"]
                        }
                    }
                ]
            }
        }
    
    # call-tool
    elif request.method == "tools/call":
        tool_name = request.params.get("name")
        arguments = request.params.get("arguments", {})
        
        try:
            if tool_name == "create_mermaid_diagram":
                req = MermaidRequest(**arguments)
                result = await create_mermaid(req)
                return {
                    "jsonrpc": "2.0",
                    "id": request.id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": result["message"]
                            }
                        ]
                    }
                }
            
            elif tool_name == "create_architecture_diagram":
                req = ArchitectureRequest(**arguments)
                result = await create_architecture(req)
                return {
                    "jsonrpc": "2.0",
                    "id": request.id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": result["message"]
                            }
                        ]
                    }
                }
            
            elif tool_name == "create_flowchart":
                req = FlowchartRequest(**arguments)
                result = await create_flowchart(req)
                return {
                    "jsonrpc": "2.0",
                    "id": request.id,
                    "result": {
                        "content": [
                            {
                                "type": "text",
                                "text": result["message"]
                            }
                        ]
                    }
                }
            
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": request.id,
                    "error": {
                        "code": -32601,
                        "message": f"Unknown tool: {tool_name}"
                    }
                }
        
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": request.id,
                "error": {
                    "code": -32603,
                    "message": f"Tool execution failed: {str(e)}"
                }
            }
    
    else:
        return {
            "jsonrpc": "2.0",
            "id": request.id,
            "error": {
                "code": -32601,
                "message": f"Method not found: {request.method}"
            }
        }


@app.post("/api/mermaid")
async def create_mermaid(request: MermaidRequest):
    """创建 Mermaid 图表"""
    try:
        await connection_manager.broadcast({
            "type": "mermaid_create",
            "definition": request.mermaid_code.strip(),
            "clearExisting": request.clear_canvas,
            "source": "api",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[API] 已发送 Mermaid 图表")
        
        return {
            "success": True,
            "message": "Mermaid 图表已发送到画布"
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"创建失败：{str(e)}"
        }


@app.post("/api/architecture")
async def create_architecture(request: ArchitectureRequest):
    """创建架构图"""
    try:
        # 转换为内部数据格式
        node_items = []
        for node in request.nodes:
            style = None
            if "color" in node:
                style = Style(strokeColor=node["color"])
            
            node_items.append(NodeItem(
                name=node["name"],
                type=node.get("type", "rectangle"),
                style=style
            ))
        
        connection_items = []
        for conn in request.connections:
            connection_items.append(ConnectionItem(
                from_node=conn["from"],
                to=conn["to"],
                label=conn.get("label"),
                bidirectional=conn.get("bidirectional", False)
            ))
        
        # 生成元素
        elements = build_architecture_elements(node_items, connection_items, request.layout)
        
        # 广播到前端
        await connection_manager.broadcast({
            "type": "scene_update_skeleton",
            "elements": elements,
            "clearExisting": request.clear_canvas,
            "source": "api",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[API] 已发送架构图: {len(node_items)} 节点, {len(connection_items)} 连接")
        
        return {
            "success": True,
            "message": f"架构图已创建：{len(node_items)} 个节点，{len(connection_items)} 个连接"
        }
    except Exception as e:
        print(f"[API] 创建失败: {e}")
        return {
            "success": False,
            "message": f"创建失败：{str(e)}"
        }


@app.post("/api/flowchart")
async def create_flowchart(request: FlowchartRequest):
    """创建流程图"""
    try:
        # 转换为内部数据格式
        step_items = []
        for step in request.steps:
            style = None
            if "color" in step:
                style = Style(strokeColor=step["color"])
            
            step_items.append(NodeItem(
                name=step["name"],
                type=step.get("type", "rectangle"),
                style=style
            ))
        
        # 生成元素
        elements = build_flowchart_elements(step_items, sequential=True, layout=request.layout)
        
        # 广播到前端
        await connection_manager.broadcast({
            "type": "scene_update_skeleton",
            "elements": elements,
            "clearExisting": request.clear_canvas,
            "source": "api",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[API] 已发送流程图: {len(step_items)} 步骤")
        
        return {
            "success": True,
            "message": f"流程图已创建：{len(step_items)} 个步骤"
        }
    except Exception as e:
        print(f"[API] 创建失败: {e}")
        return {
            "success": False,
            "message": f"创建失败：{str(e)}"
        }


@app.post("/api/clear")
async def clear_canvas():
    """清空画布"""
    try:
        await connection_manager.broadcast({
            "type": "scene_clear",
            "source": "api",
            "timestamp": datetime.now().isoformat(),
        })
        
        print(f"[API] 已发送清空画布指令")
        
        return {
            "success": True,
            "message": "画布已清空"
        }
    except Exception as e:
        return {
            "success": False,
            "message": f"清空失败：{str(e)}"
        }


# ==================== WebSocket ====================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 连接端点"""
    await connection_manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            
            # 前端发来的更新（用户编辑）
            if data.get("type") == "canvas_update":
                print(f"[WS] 画布更新：{len(data.get('elements', []))} 个元素")
    
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket)


# ==================== 启动 ====================

if __name__ == "__main__":
    import uvicorn
    
    print("\n" + "="*60)
    print("XSDraw MCP 服务器已启动 (Simple)")
    print("="*60)
    print(f"  API: http://localhost:{MCP_PORT}/")
    print(f"  WebSocket: ws://localhost:{MCP_PORT}/ws")
    print("="*60 + "\n")
    
    uvicorn.run(app, host="0.0.0.0", port=MCP_PORT)
