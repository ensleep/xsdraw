"""
测试 XSDraw MCP 服务器
"""

import requests
import json

BASE_URL = "http://localhost:8555"

def test_server_info():
    """测试服务器信息"""
    print("\n=== 测试 1: 服务器信息 ===")
    resp = requests.get(f"{BASE_URL}/")
    data = resp.json()
    print(f"✅ 服务器名称: {data['name']}")
    print(f"✅ 版本: {data['version']}")
    print(f"✅ 可用工具: {', '.join(data['tools'])}")


def test_mcp_tools_list():
    """测试 MCP 工具列表"""
    print("\n=== 测试 2: MCP 工具列表 ===")
    
    # MCP 协议的 tools/list 请求
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list"
    }
    
    resp = requests.post(
        f"{BASE_URL}/mcp",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    if resp.status_code == 200:
        data = resp.json()
        tools = data.get("result", {}).get("tools", [])
        print(f"✅ 发现 {len(tools)} 个 MCP 工具:")
        for tool in tools:
            print(f"   - {tool['name']}: {tool.get('description', '')[:50]}...")
    else:
        print(f"❌ 请求失败: {resp.status_code}")


def test_create_architecture():
    """测试创建架构图"""
    print("\n=== 测试 3: 创建架构图 ===")
    
    # MCP 协议的 tools/call 请求
    payload = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "create_architecture_diagram",
            "arguments": {
                "nodes": [
                    {"name": "前端", "type": "rectangle"},
                    {"name": "后端", "type": "rectangle"},
                    {"name": "数据库", "type": "rectangle", "color": "#1971c2"}
                ],
                "connections": [
                    {"from": "前端", "to": "后端", "label": "API"},
                    {"from": "后端", "to": "数据库"}
                ],
                "layout": "horizontal",
                "clear_canvas": True
            }
        }
    }
    
    resp = requests.post(
        f"{BASE_URL}/mcp",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    if resp.status_code == 200:
        data = resp.json()
        result = data.get("result", {})
        content = result.get("content", [])
        if content:
            print(f"✅ {content[0].get('text', '')}")
    else:
        print(f"❌ 请求失败: {resp.status_code}")


def test_create_flowchart():
    """测试创建流程图"""
    print("\n=== 测试 4: 创建流程图 ===")
    
    payload = {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {
            "name": "create_flowchart",
            "arguments": {
                "steps": [
                    {"name": "开始", "type": "ellipse"},
                    {"name": "处理数据", "type": "rectangle"},
                    {"name": "是否成功？", "type": "diamond"},
                    {"name": "结束", "type": "ellipse"}
                ],
                "layout": "vertical",
                "clear_canvas": True
            }
        }
    }
    
    resp = requests.post(
        f"{BASE_URL}/mcp",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    if resp.status_code == 200:
        data = resp.json()
        result = data.get("result", {})
        content = result.get("content", [])
        if content:
            print(f"✅ {content[0].get('text', '')}")
    else:
        print(f"❌ 请求失败: {resp.status_code}")


def test_mermaid():
    """测试 Mermaid 图表"""
    print("\n=== 测试 5: Mermaid 图表 ===")
    
    mermaid_code = """
flowchart TD
    A[客户端] --> B{认证?}
    B -->|通过| C[访问资源]
    B -->|失败| D[返回错误]
    """
    
    payload = {
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/call",
        "params": {
            "name": "create_mermaid_diagram",
            "arguments": {
                "mermaid_code": mermaid_code.strip(),
                "clear_canvas": True
            }
        }
    }
    
    resp = requests.post(
        f"{BASE_URL}/mcp",
        json=payload,
        headers={"Content-Type": "application/json"}
    )
    
    if resp.status_code == 200:
        data = resp.json()
        result = data.get("result", {})
        content = result.get("content", [])
        if content:
            print(f"✅ {content[0].get('text', '')}")
    else:
        print(f"❌ 请求失败: {resp.status_code}")


if __name__ == "__main__":
    print("\n" + "="*60)
    print("XSDraw MCP 服务器测试")
    print("="*60)
    
    try:
        test_server_info()
        test_mcp_tools_list()
        test_create_architecture()
        test_create_flowchart()
        test_mermaid()
        
        print("\n" + "="*60)
        print("✅ 所有测试完成！")
        print("\n提示：打开 http://localhost:5173 查看画布效果")
        print("="*60 + "\n")
    
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
