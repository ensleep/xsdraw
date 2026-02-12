"""
XSDraw API 测试脚本 - 完整演示所有 API 功能

Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.
"""

import requests
import json
from typing import Dict, Any


class XSDrawAPI:
    """XSDraw API 客户端"""
    
    def __init__(self, base_url: str = "http://localhost:8555"):
        self.base_url = base_url
        self.session = requests.Session()
    
    def _post(self, endpoint: str, data: Dict[str, Any]) -> Dict:
        """发送 POST 请求"""
        url = f"{self.base_url}{endpoint}"
        response = self.session.post(url, json=data)
        response.raise_for_status()
        return response.json()
    
    def _get(self, endpoint: str) -> Dict:
        """发送 GET 请求"""
        url = f"{self.base_url}{endpoint}"
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()
    
    def _delete(self, endpoint: str) -> Dict:
        """发送 DELETE 请求"""
        url = f"{self.base_url}{endpoint}"
        response = self.session.delete(url)
        response.raise_for_status()
        return response.json()
    
    # ========== 场景管理 ==========
    
    def get_scene(self) -> Dict:
        """获取当前场景"""
        return self._get("/api/scene")
    
    def clear_scene(self) -> Dict:
        """清空场景"""
        return self._delete("/api/scene")
    
    # ========== 创建元素 ==========
    
    def create_elements(self, shapes=None, arrows=None, texts=None, clear=False) -> Dict:
        """批量创建元素"""
        data = {
            "shapes": shapes or [],
            "arrows": arrows or [],
            "texts": texts or [],
            "clearExisting": clear,
        }
        return self._post("/api/elements", data)
    
    def create_architecture(self, nodes, connections=None, layout="horizontal", clear=True) -> Dict:
        """创建架构图"""
        data = {
            "nodes": nodes,
            "connections": connections or [],
            "layout": layout,
            "clearExisting": clear,
        }
        return self._post("/api/architecture", data)
    
    def create_flowchart(self, steps, sequential=True, layout="vertical", clear=True) -> Dict:
        """创建流程图"""
        data = {
            "steps": steps,
            "sequential": sequential,
            "layout": layout,
            "clearExisting": clear,
        }
        return self._post("/api/flowchart", data)
    
    def create_mermaid(self, definition: str, clear=True) -> Dict:
        """Mermaid 语法创建图表"""
        data = {
            "definition": definition,
            "clearExisting": clear,
        }
        return self._post("/api/mermaid", data)
    
    # ========== 导出 ==========
    
    def export_json(self) -> Dict:
        """导出为 JSON"""
        return self._post("/api/export", {"format": "json"})


def print_section(title: str):
    """打印分隔线"""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")


def main():
    """主函数 - 演示所有 API"""
    
    api = XSDrawAPI()
    
    print_section("XSDraw API 完整测试")
    
    # 测试 1: 创建架构图
    print_section("测试 1: 创建三层架构图")
    result = api.create_architecture(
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
    print(f"✅ {result['message']}")
    print(f"   元素数: {result['elements_count']}")
    
    input("\n按 Enter 继续下一个测试...")
    
    # 测试 2: 创建流程图
    print_section("测试 2: 创建垂直流程图")
    result = api.create_flowchart(
        steps=[
            {"name": "开始", "type": "ellipse"},
            {"name": "输入数据", "type": "rectangle"},
            {"name": "处理数据", "type": "rectangle"},
            {"name": "判断结果", "type": "diamond"},
            {"name": "输出结果", "type": "rectangle"},
            {"name": "结束", "type": "ellipse"},
        ],
        sequential=True,
        layout="vertical",
    )
    print(f"✅ {result['message']}")
    print(f"   元素数: {result['elements_count']}")
    
    input("\n按 Enter 继续下一个测试...")
    
    # 测试 3: 创建微服务架构（网格布局）
    print_section("测试 3: 创建微服务架构（网格布局）")
    result = api.create_architecture(
        nodes=[
            {"name": "用户端", "type": "rectangle"},
            {"name": "API 网关", "type": "rectangle"},
            {"name": "用户服务", "type": "rectangle"},
            {"name": "订单服务", "type": "rectangle"},
            {"name": "支付服务", "type": "rectangle"},
            {"name": "数据库", "type": "ellipse"},
        ],
        connections=[
            {"from": "用户端", "to": "API 网关"},
            {"from": "API 网关", "to": "用户服务"},
            {"from": "API 网关", "to": "订单服务"},
            {"from": "API 网关", "to": "支付服务"},
            {"from": "用户服务", "to": "数据库"},
            {"from": "订单服务", "to": "数据库"},
            {"from": "支付服务", "to": "数据库"},
        ],
        layout="grid",
    )
    print(f"✅ {result['message']}")
    print(f"   元素数: {result['elements_count']}")
    
    input("\n按 Enter 继续下一个测试...")
    
    # 测试 4: 批量创建自定义元素
    print_section("测试 4: 批量创建自定义元素")
    result = api.create_elements(
        shapes=[
            {
                "type": "rectangle",
                "position": {"x": 100, "y": 100},
                "size": {"width": 200, "height": 100},
                "label": "自定义形状 1",
                "style": {
                    "strokeColor": "#ff0000",
                    "backgroundColor": "#ffcccc",
                    "strokeWidth": 2,
                },
            },
            {
                "type": "diamond",
                "position": {"x": 400, "y": 100},
                "size": {"width": 150, "height": 150},
                "label": "决策节点",
                "style": {
                    "strokeColor": "#0000ff",
                    "backgroundColor": "#ccccff",
                },
            },
        ],
        arrows=[
            {
                "start": {"x": 300, "y": 150},
                "end": {"x": 400, "y": 150},
                "label": "流程",
                "options": {
                    "startArrowhead": None,
                    "endArrowhead": "triangle",
                    "elbowed": True,
                },
            },
        ],
        texts=[
            {
                "position": {"x": 100, "y": 50},
                "text": "这是一个标题",
                "fontSize": 24,
                "strokeColor": "#000000",
            },
        ],
        clear=True,
    )
    print(f"✅ {result['message']}")
    print(f"   元素数: {result['elements_count']}")
    
    input("\n按 Enter 继续下一个测试...")
    
    # 测试 5: Mermaid 图表
    print_section("测试 5: Mermaid 语法创建图表")
    mermaid_def = """
graph TD
    A[开始] --> B{是否登录?}
    B -->|是| C[显示主页]
    B -->|否| D[显示登录页]
    C --> E[结束]
    D --> E
"""
    result = api.create_mermaid(mermaid_def)
    print(f"✅ {result['message']}")
    print(f"   提示: {result.get('hint', '')}")
    
    input("\n按 Enter 查看场景信息...")
    
    # 测试 6: 获取场景信息
    print_section("测试 6: 获取当前场景信息")
    scene = api.get_scene()
    print(f"✅ 场景版本: {scene['version']}")
    print(f"   元素数量: {len(scene['elements'])}")
    print(f"   背景颜色: {scene['appState']['viewBackgroundColor']}")
    
    input("\n按 Enter 清空场景...")
    
    # 测试 7: 清空场景
    print_section("测试 7: 清空场景")
    result = api.clear_scene()
    print(f"✅ {result['message']}")
    scene = api.get_scene()
    print(f"   当前元素数: {len(scene['elements'])}")
    
    print_section("✅ 所有测试完成！")
    print("\n可以访问以下地址查看完整 API 文档：")
    print("  📖 http://localhost:8555/docs")
    print()


if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("\n❌ 错误：无法连接到服务器")
        print("   请确保后端服务已启动：")
        print("   cd server && python3.11 app.py")
    except Exception as e:
        print(f"\n❌ 错误：{e}")
