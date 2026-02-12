#!/usr/bin/env python3
"""
XSDraw Python 客户端示例
通过 POST API 创建架构图和元素

使用方法：
    python3 client_example.py

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
"""

import requests
import json
import sys


class XSDrawClient:
    """XSDraw API 客户端"""
    
    def __init__(self, base_url: str = "http://localhost:8080"):
        self.base_url = base_url
    
    def create_architecture(self, nodes: list, connections: list, 
                            layout: str = "horizontal", clear: bool = True):
        """
        创建架构图
        
        Args:
            nodes: 节点列表，每个节点包含 name, type(可选，默认 rectangle)
                   type 可选: rectangle, ellipse, diamond
            connections: 连接列表，每个连接包含 from, to, label(可选)
            layout: 布局方式 - horizontal, vertical, grid
            clear: 是否清空现有元素
        """
        url = f"{self.base_url}/api/architecture"
        
        payload = {
            "nodes": nodes,
            "connections": connections,
            "layout": layout,
            "clearExisting": clear
        }
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "无法连接到服务器"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def create_elements(self, elements: list, clear: bool = False):
        """
        创建自定义元素
        
        Args:
            elements: 元素列表
            clear: 是否清空现有元素
        """
        url = f"{self.base_url}/api/elements"
        
        payload = {
            "elements": elements,
            "clearExisting": clear
        }
        
        try:
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "无法连接到服务器"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def get_scene(self):
        """获取当前场景"""
        url = f"{self.base_url}/api/scene"
        try:
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def clear_scene(self):
        """清空场景"""
        url = f"{self.base_url}/api/scene"
        try:
            response = requests.delete(url, timeout=10)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def export_json(self):
        """导出为 JSON"""
        url = f"{self.base_url}/api/export"
        try:
            response = requests.post(url, json={"format": "json"}, timeout=30)
            response.raise_for_status()
            return response.text
        except Exception as e:
            return None


# ========== 示例函数 ==========

def example_simple():
    """示例：简单三层架构"""
    print("\n" + "="*50)
    print("示例 1: 简单三层架构")
    print("="*50)
    
    client = XSDrawClient()
    
    result = client.create_architecture(
        nodes=[
            {"name": "前端", "type": "ellipse"},
            {"name": "后端 API", "type": "rectangle"},
            {"name": "数据库", "type": "diamond"},
        ],
        connections=[
            {"from": "前端", "to": "后端 API", "label": "HTTP"},
            {"from": "后端 API", "to": "数据库", "label": "SQL"},
        ],
        layout="horizontal"
    )
    
    if result.get("success"):
        print(f"✅ {result['message']}")
        print(f"   元素数量: {result['elements_count']}")
    else:
        print(f"❌ 错误: {result.get('error', result)}")


def example_microservices():
    """示例：微服务架构"""
    print("\n" + "="*50)
    print("示例 2: 微服务架构")
    print("="*50)
    
    client = XSDrawClient()
    
    result = client.create_architecture(
        nodes=[
            {"name": "客户端", "type": "ellipse"},
            {"name": "API 网关", "type": "rectangle"},
            {"name": "用户服务", "type": "rectangle"},
            {"name": "订单服务", "type": "rectangle"},
            {"name": "MySQL", "type": "diamond"},
            {"name": "Redis", "type": "diamond"},
        ],
        connections=[
            {"from": "客户端", "to": "API 网关"},
            {"from": "API 网关", "to": "用户服务"},
            {"from": "API 网关", "to": "订单服务"},
            {"from": "用户服务", "to": "MySQL"},
            {"from": "订单服务", "to": "MySQL"},
            {"from": "订单服务", "to": "Redis", "label": "缓存"},
        ],
        layout="grid"
    )
    
    if result.get("success"):
        print(f"✅ {result['message']}")
    else:
        print(f"❌ 错误: {result.get('error', result)}")


def example_custom_elements():
    """示例：自定义元素"""
    print("\n" + "="*50)
    print("示例 3: 自定义元素")
    print("="*50)
    
    client = XSDrawClient()
    
    result = client.create_elements(
        elements=[
            # 红色矩形
            {
                "type": "rectangle",
                "position": {"x": 100, "y": 100},
                "size": {"width": 200, "height": 100},
                "style": {
                    "strokeColor": "#ff6b6b",
                    "backgroundColor": "#ffe0e0"
                }
            },
            # 绿色椭圆
            {
                "type": "ellipse",
                "position": {"x": 350, "y": 100},
                "size": {"width": 150, "height": 100},
                "style": {
                    "strokeColor": "#51cf66",
                    "backgroundColor": "#d3f9d8"
                }
            },
            # 文本
            {
                "type": "text",
                "position": {"x": 150, "y": 250},
                "text": {
                    "text": "Hello XSDraw!",
                    "fontSize": 24
                }
            },
        ],
        clear=True
    )
    
    if result.get("success"):
        print(f"✅ {result['message']}")
    else:
        print(f"❌ 错误: {result.get('error', result)}")


def example_vertical():
    """示例：垂直流程图"""
    print("\n" + "="*50)
    print("示例 4: 垂直流程图")
    print("="*50)
    
    client = XSDrawClient()
    
    result = client.create_architecture(
        nodes=[
            {"name": "用户请求", "type": "ellipse"},
            {"name": "负载均衡", "type": "diamond"},
            {"name": "Web 服务器", "type": "rectangle"},
            {"name": "数据库", "type": "diamond"},
        ],
        connections=[
            {"from": "用户请求", "to": "负载均衡"},
            {"from": "负载均衡", "to": "Web 服务器"},
            {"from": "Web 服务器", "to": "数据库"},
        ],
        layout="vertical"
    )
    
    if result.get("success"):
        print(f"✅ {result['message']}")
    else:
        print(f"❌ 错误: {result.get('error', result)}")


def main():
    """主函数"""
    print("")
    print("╔════════════════════════════════════════════╗")
    print("║       XSDraw Python 客户端示例             ║")
    print("╚════════════════════════════════════════════╝")
    
    # 检测服务器端口
    ports_to_try = [8080, 8000, 8001, 8168]
    server_url = None
    
    for port in ports_to_try:
        try:
            response = requests.get(f"http://localhost:{port}/", timeout=1)
            if response.status_code == 200:
                server_url = f"http://localhost:{port}"
                break
        except:
            continue
    
    if not server_url:
        # 尝试从日志获取
        import subprocess
        try:
            result = subprocess.run(
                ["grep", "-o", "localhost:[0-9]*", "/tmp/xsdraw-server.log"],
                capture_output=True, text=True
            )
            if result.stdout:
                port = result.stdout.strip().split(":")[-1]
                server_url = f"http://localhost:{port}"
        except:
            pass
    
    if server_url:
        print(f"✅ 已连接到服务器: {server_url}")
        client = XSDrawClient(server_url)
    else:
        print("⚠️ 未检测到运行中的服务器")
        print("   请先运行: ./start.sh")
        print("")
        server_url = input("请输入服务器地址 (回车使用默认 localhost:8080): ").strip()
        if not server_url:
            server_url = "http://localhost:8080"
        client = XSDrawClient(server_url)
    
    while True:
        print("\n" + "-"*50)
        print("选择示例:")
        print("  1. 简单三层架构")
        print("  2. 微服务架构")
        print("  3. 自定义元素")
        print("  4. 垂直流程图")
        print("  5. 清空画布")
        print("  6. 查看当前场景")
        print("  7. 导出 JSON")
        print("  0. 退出")
        print("-"*50)
        
        choice = input("请输入选项 (0-7): ").strip()
        
        if choice == "1":
            example_simple()
        elif choice == "2":
            example_microservices()
        elif choice == "3":
            example_custom_elements()
        elif choice == "4":
            example_vertical()
        elif choice == "5":
            result = client.clear_scene()
            print(f"✅ {result.get('message', '已清空')}")
        elif choice == "6":
            scene = client.get_scene()
            print(f"当前元素数量: {len(scene.get('elements', []))}")
        elif choice == "7":
            data = client.export_json()
            if data:
                print("✅ JSON 导出成功，已保存到 scene.excalidraw")
                with open("scene.excalidraw", "w", encoding="utf-8") as f:
                    f.write(data)
            else:
                print("❌ 导出失败")
        elif choice == "0":
            print("再见! 👋")
            break
        else:
            print("无效选项，请重新选择")


if __name__ == "__main__":
    main()
