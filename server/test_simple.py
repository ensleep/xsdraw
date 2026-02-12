"""
测试简化版 MCP 服务器
"""

import requests
import time

BASE_URL = "http://localhost:8555"

print("\n" + "="*60)
print("测试简化版 MCP 服务器")
print("="*60 + "\n")

time.sleep(2)

# 测试 1: Mermaid 图表
print("测试 1: Mermaid 图表")
resp = requests.post(f"{BASE_URL}/api/mermaid", json={
    "mermaid_code": """
flowchart TD
    A[开始] --> B{判断}
    B -->|是| C[操作A]
    B -->|否| D[操作B]
    C --> E[结束]
    D --> E
    """,
    "clear_canvas": True
})
print(f"结果: {resp.json()}")
print()

time.sleep(2)

# 测试 2: 架构图
print("测试 2: 架构图")
resp = requests.post(f"{BASE_URL}/api/architecture", json={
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
})
print(f"结果: {resp.json()}")
print()

time.sleep(2)

# 测试 3: 流程图
print("测试 3: 流程图")
resp = requests.post(f"{BASE_URL}/api/flowchart", json={
    "steps": [
        {"name": "开始", "type": "ellipse"},
        {"name": "处理", "type": "rectangle"},
        {"name": "结束", "type": "ellipse"}
    ],
    "layout": "vertical",
    "clear_canvas": True
})
print(f"结果: {resp.json()}")
print()

print("="*60)
print("✅ 所有测试完成！")
print("\n请在浏览器中访问 http://localhost:3002 查看画布效果")
print("="*60 + "\n")
