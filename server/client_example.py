#!/usr/bin/env python3
"""
XSDraw Python 客户端示例 v2.0

完整演示所有 API 功能：
- 架构图（水平/垂直/网格布局）
- 流程图（自动顺序连接）
- 批量元素创建（形状、箭头、文本）
- Mermaid 图表
- 场景管理和导出

使用方法：
    python3.11 client_example.py

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
"""

import requests
import json
import sys
from typing import Dict, List, Optional


class XSDrawClient:
    """XSDraw API v2.0 客户端"""
    
    def __init__(self, base_url: str = "http://localhost:8555"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Dict:
        """统一请求处理"""
        url = f"{self.base_url}{endpoint}"
        try:
            response = self.session.request(method, url, timeout=10, **kwargs)
            response.raise_for_status()
            if method == "DELETE" or response.headers.get("content-type", "").startswith("application/json"):
                return response.json()
            return {"success": True, "data": response.text}
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "无法连接到服务器"}
        except requests.exceptions.HTTPError as e:
            return {"success": False, "error": f"HTTP {e.response.status_code}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ========== 场景管理 ==========
    
    def get_scene(self) -> Dict:
        """获取当前场景"""
        return self._request("GET", "/api/scene")
    
    def clear_scene(self) -> Dict:
        """清空场景"""
        return self._request("DELETE", "/api/scene")
    
    # ========== 创建元素 ==========
    
    def create_elements(self, shapes: List[Dict] = None, 
                       arrows: List[Dict] = None,
                       texts: List[Dict] = None,
                       clear: bool = False) -> Dict:
        """
        批量创建元素
        
        Args:
            shapes: 形状列表 (rectangle, ellipse, diamond)
            arrows: 箭头列表
            texts: 文本列表
            clear: 是否清空现有元素
        """
        return self._request("POST", "/api/elements", json={
            "shapes": shapes or [],
            "arrows": arrows or [],
            "texts": texts or [],
            "clearExisting": clear,
        })
    
    def create_architecture(self, nodes: List[Dict], 
                          connections: List[Dict] = None,
                          layout: str = "horizontal",
                          clear: bool = True) -> Dict:
        """
        创建架构图
        
        Args:
            nodes: 节点列表 [{"name": "名称", "type": "rectangle/ellipse/diamond"}]
            connections: 连接列表 [{"from": "起点", "to": "终点", "label": "标签"}]
            layout: horizontal | vertical | grid
            clear: 是否清空现有元素
        """
        return self._request("POST", "/api/architecture", json={
            "nodes": nodes,
            "connections": connections or [],
            "layout": layout,
            "clearExisting": clear,
        })
    
    def create_flowchart(self, steps: List[Dict],
                        sequential: bool = True,
                        layout: str = "vertical",
                        clear: bool = True) -> Dict:
        """
        创建流程图
        
        Args:
            steps: 步骤列表 [{"name": "步骤名", "type": "rectangle/ellipse/diamond"}]
            sequential: 是否按顺序自动连接
            layout: vertical | horizontal
            clear: 是否清空现有元素
        """
        return self._request("POST", "/api/flowchart", json={
            "steps": steps,
            "sequential": sequential,
            "layout": layout,
            "clearExisting": clear,
        })
    
    def create_mermaid(self, definition: str, clear: bool = True) -> Dict:
        """
        Mermaid 语法创建图表
        
        Args:
            definition: Mermaid 语法定义
            clear: 是否清空现有元素
        """
        return self._request("POST", "/api/mermaid", json={
            "definition": definition,
            "clearExisting": clear,
        })
    
    # ========== 导出 ==========
    
    def export_json(self, filename: str = "scene.json") -> bool:
        """导出为 JSON"""
        result = self._request("POST", "/api/export", json={"format": "json"})
        if result.get("success") and result.get("data"):
            with open(filename, "w", encoding="utf-8") as f:
                f.write(result["data"])
            return True
        return False
    
    def export_excalidraw(self, filename: str = "scene.excalidraw") -> bool:
        """导出为 Excalidraw 文件"""
        result = self._request("POST", "/api/export", json={"format": "excalidraw"})
        if result.get("success") and result.get("data"):
            with open(filename, "w", encoding="utf-8") as f:
                f.write(result["data"])
            return True
        return False


# ========== 示例函数 ==========

def print_section(title: str):
    """打印分隔标题"""
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}\n")


def print_result(result: Dict):
    """打印结果"""
    if result.get("success"):
        print(f"✅ {result.get('message', '成功')}")
        if "elements_count" in result:
            print(f"   元素数: {result['elements_count']}")
    else:
        print(f"❌ 错误: {result.get('error', '未知错误')}")


def example_architecture_horizontal(client: XSDrawClient):
    """示例 1: 三层架构（水平布局）"""
    print_section("示例 1: 三层架构 (水平布局)")
    result = client.create_architecture(
        nodes=[
            {"name": "前端", "type": "rectangle"},
            {"name": "API 网关", "type": "rectangle"},
            {"name": "数据库", "type": "ellipse"},
        ],
        connections=[
            {"from": "前端", "to": "API 网关", "label": "HTTP"},
            {"from": "API 网关", "to": "数据库", "label": "SQL"},
        ],
        layout="horizontal",
    )
    print_result(result)


def example_flowchart_vertical(client: XSDrawClient):
    """示例 2: 流程图（垂直布局）"""
    print_section("示例 2: 业务流程图 (垂直布局)")
    result = client.create_flowchart(
        steps=[
            {"name": "开始", "type": "ellipse"},
            {"name": "输入数据", "type": "rectangle"},
            {"name": "数据验证", "type": "diamond"},
            {"name": "处理数据", "type": "rectangle"},
            {"name": "保存结果", "type": "rectangle"},
            {"name": "结束", "type": "ellipse"},
        ],
        sequential=True,
        layout="vertical",
    )
    print_result(result)


def example_microservices_grid(client: XSDrawClient):
    """示例 3: 微服务架构（网格布局）"""
    print_section("示例 3: 微服务架构 (网格布局)")
    result = client.create_architecture(
        nodes=[
            {"name": "用户端", "type": "ellipse"},
            {"name": "API 网关", "type": "rectangle"},
            {"name": "用户服务", "type": "rectangle"},
            {"name": "订单服务", "type": "rectangle"},
            {"name": "支付服务", "type": "rectangle"},
            {"name": "消息队列", "type": "diamond"},
            {"name": "MySQL", "type": "ellipse"},
            {"name": "Redis", "type": "ellipse"},
        ],
        connections=[
            {"from": "用户端", "to": "API 网关"},
            {"from": "API 网关", "to": "用户服务"},
            {"from": "API 网关", "to": "订单服务"},
            {"from": "API 网关", "to": "支付服务"},
            {"from": "订单服务", "to": "消息队列", "label": "MQ"},
            {"from": "用户服务", "to": "MySQL"},
            {"from": "订单服务", "to": "MySQL"},
            {"from": "支付服务", "to": "MySQL"},
            {"from": "用户服务", "to": "Redis", "label": "缓存"},
        ],
        layout="grid",
    )
    print_result(result)


def example_custom_elements(client: XSDrawClient):
    """示例 4: 批量创建自定义元素"""
    print_section("示例 4: 批量创建自定义元素")
    result = client.create_elements(
        shapes=[
            {
                "type": "rectangle",
                "position": {"x": 100, "y": 100},
                "size": {"width": 200, "height": 100},
                "label": "重要模块",
                "style": {
                    "strokeColor": "#ff6b6b",
                    "backgroundColor": "#ffe0e0",
                    "strokeWidth": 2,
                },
            },
            {
                "type": "diamond",
                "position": {"x": 400, "y": 100},
                "size": {"width": 150, "height": 150},
                "label": "决策点",
                "style": {
                    "strokeColor": "#4c6ef5",
                    "backgroundColor": "#dbe4ff",
                },
            },
        ],
        arrows=[
            {
                "start": {"x": 300, "y": 150},
                "end": {"x": 400, "y": 175},
                "label": "流转",
                "options": {
                    "endArrowhead": "triangle",
                    "elbowed": True,
                },
            },
        ],
        texts=[
            {
                "position": {"x": 150, "y": 50},
                "text": "系统架构示意图",
                "fontSize": 28,
                "strokeColor": "#1e1e1e",
            },
        ],
        clear=True,
    )
    print_result(result)


def example_mermaid(client: XSDrawClient):
    """示例 5: Mermaid 语法创建图表"""
    print_section("示例 5: Mermaid 图表")
    
    mermaid_def = """graph TD
    A[开始] --> B{是否登录?}
    B -->|是| C[显示主页]
    B -->|否| D[显示登录页]
    C --> E[处理业务]
    D --> F[用户登录]
    E --> G[结束]
    F --> C"""
    
    result = client.create_mermaid(mermaid_def)
    if result.get("success"):
        print(f"✅ {result.get('message', '成功')}")
        print(f"   {result.get('hint', '')}")
    else:
        print(f"❌ 错误: {result.get('error', '未知错误')}")


def example_bidirectional_flow(client: XSDrawClient):
    """示例 6: 双向连接架构"""
    print_section("示例 6: 双向连接示例")
    result = client.create_architecture(
        nodes=[
            {"name": "前端", "type": "rectangle"},
            {"name": "后端", "type": "rectangle"},
            {"name": "数据库", "type": "ellipse"},
        ],
        connections=[
            {"from": "前端", "to": "后端", "label": "请求", "bidirectional": True},
            {"from": "后端", "to": "数据库", "label": "读写", "bidirectional": True},
        ],
        layout="horizontal",
    )
    print_result(result)


def show_scene_info(client: XSDrawClient):
    """显示场景信息"""
    print_section("当前场景信息")
    scene = client.get_scene()
    if "error" not in scene:
        print(f"✅ 场景版本: {scene.get('version', 0)}")
        print(f"   元素数量: {len(scene.get('elements', []))}")
        print(f"   背景颜色: {scene.get('appState', {}).get('viewBackgroundColor', '#ffffff')}")
        
        # 统计元素类型
        elements = scene.get('elements', [])
        types = {}
        for elem in elements:
            elem_type = elem.get('type', 'unknown')
            types[elem_type] = types.get(elem_type, 0) + 1
        
        if types:
            print("\n   元素类型分布:")
            for elem_type, count in sorted(types.items()):
                print(f"     - {elem_type}: {count}")
    else:
        print(f"❌ 错误: {scene.get('error')}")


def export_scene(client: XSDrawClient):
    """导出场景"""
    print_section("导出场景")
    print("选择导出格式:")
    print("  1. JSON (.json)")
    print("  2. Excalidraw (.excalidraw)")
    choice = input("请选择 (1-2): ").strip()
    
    if choice == "1":
        if client.export_json("scene.json"):
            print("✅ 已导出到 scene.json")
        else:
            print("❌ 导出失败")
    elif choice == "2":
        if client.export_excalidraw("scene.excalidraw"):
            print("✅ 已导出到 scene.excalidraw")
        else:
            print("❌ 导出失败")
    else:
        print("无效选项")


def detect_server():
    """检测服务器端口"""
    ports = [8555, 8080, 8000]
    
    for port in ports:
        try:
            response = requests.get(f"http://localhost:{port}/", timeout=1)
            if response.status_code == 200:
                return f"http://localhost:{port}"
        except:
            continue
    
    return None


def main():
    """主函数 - 交互式菜单"""
    
    print("\n" + "="*60)
    print("  XSDraw Python 客户端 v2.0")
    print("="*60)
    
    # 检测服务器
    server_url = detect_server()
    
    if server_url:
        print(f"\n✅ 已连接到服务器: {server_url}\n")
    else:
        print("\n⚠️  未检测到运行中的服务器")
        print("   请先启动后端: cd server && python3.11 app.py\n")
        server_url = input("请输入服务器地址 (回车使用 http://localhost:8555): ").strip()
        if not server_url:
            server_url = "http://localhost:8555"
        print()
    
    client = XSDrawClient(server_url)
    
    while True:
        print("-"*60)
        print("选择示例:")
        print("  1. 三层架构 (水平布局)")
        print("  2. 业务流程图 (垂直布局)")
        print("  3. 微服务架构 (网格布局)")
        print("  4. 批量自定义元素")
        print("  5. Mermaid 图表")
        print("  6. 双向连接示例")
        print("  ---")
        print("  7. 查看场景信息")
        print("  8. 清空画布")
        print("  9. 导出场景")
        print("  0. 退出")
        print("-"*60)
        
        choice = input("请输入选项 (0-9): ").strip()
        
        if choice == "1":
            example_architecture_horizontal(client)
        elif choice == "2":
            example_flowchart_vertical(client)
        elif choice == "3":
            example_microservices_grid(client)
        elif choice == "4":
            example_custom_elements(client)
        elif choice == "5":
            example_mermaid(client)
        elif choice == "6":
            example_bidirectional_flow(client)
        elif choice == "7":
            show_scene_info(client)
        elif choice == "8":
            result = client.clear_scene()
            print(f"✅ {result.get('message', '场景已清空')}")
        elif choice == "9":
            export_scene(client)
        elif choice == "0":
            print("\n👋 再见！\n")
            break
        else:
            print("❌ 无效选项，请重新选择")
        
        if choice != "0":
            input("\n按 Enter 继续...")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 已退出\n")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 发生错误: {e}\n")
        sys.exit(1)
