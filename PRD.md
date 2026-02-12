# XSDraw API 协同编辑系统 - PRD

> Copyright (c) 2025 Miyang Tech (Zhuhai Hengqin) Co., Ltd.

## 一、项目概述

### 1.1 项目名称

XSDraw API 协同编辑系统

### 1.2 项目目标

为 Excalidraw 画布提供后端 API 服务，实现**前端用户编辑**与**API 编程修改**的双向同步，让用户可以通过 API 动态生成、修改画布内容。

### 1.3 目标用户

- 需要通过 API 生成架构图、流程图的开发者
- 需要在应用中集成画布功能的系统集成商

---

## 二、功能需求

### 2.1 核心功能

| 功能模块       | 描述                            | 优先级 |
| -------------- | ------------------------------- | ------ |
| REST API       | 提供 POST 接口创建/修改画布元素 | P0     |
| WebSocket 同步 | 前端与后端双向实时同步          | P0     |
| 架构图生成     | 简化 API 快速生成架构图         | P0     |
| 导出功能       | 导出 PNG/SVG/JSON               | P1     |
| 一键启动       | 脚本启动前后端服务              | P1     |

### 2.2 同步范围

```mermaid
graph LR
    subgraph 前端
        A[用户编辑] --> B[画布状态]
        B --> C[元素数据]
        B --> D[视图状态]
        B --> E[样式设置]
    end

    subgraph 后端 API
        F[REST API] --> G[场景数据]
        H[WebSocket] --> G
    end

    C <--> H
    D <--> H
    E <--> H
    G <--> F
```

### 2.3 数据同步内容

| 数据类型   | 说明                             | 同步方向 |
| ---------- | -------------------------------- | -------- |
| 元素数据   | 矩形、椭圆、箭头、文本等图形元素 | 双向     |
| 视图状态   | 缩放比例、滚动位置、选中元素     | 双向     |
| 样式设置   | 当前颜色、线宽、字体等           | 双向     |
| 场景元数据 | 场景名称、背景色等               | 双向     |

---

## 三、系统架构

### 3.1 整体架构

```mermaid
flowchart TB
    subgraph 客户端层
        A[浏览器前端]
        B[Python 客户端]
        C[curl/HTTP 客户端]
    end

    subgraph 服务层
        D[FastAPI 后端]
        E[WebSocket 服务]
    end

    subgraph 数据层
        F[(内存存储)]
        G[导出生成器]
    end

    A <-->|WebSocket| E
    B -->|REST API| D
    C -->|REST API| D

    D --> F
    E --> F
    D --> G

    E -->|广播更新| A
```

### 3.2 技术选型

| 层级 | 技术                | 说明             |
| ---- | ------------------- | ---------------- |
| 前端 | React + Excalidraw  | 复用现有画布组件 |
| 后端 | FastAPI + WebSocket | Python 异步框架  |
| 存储 | 内存                | 无持久化需求     |
| 导出 | Pillow + CairoSVG   | 图片生成         |

---

## 四、接口设计

### 4.1 REST API

```mermaid
sequenceDiagram
    participant C as 客户端
    participant S as 后端 API
    participant W as WebSocket
    participant F as 前端画布

    C->>S: POST /api/architecture
    S->>S: 生成元素数据
    S->>W: 广播更新
    W->>F: 推送到前端
    S->>C: 返回结果
```

#### 4.1.1 创建架构图

**请求**

```
POST /api/architecture
Content-Type: application/json

{
  "nodes": [
    {"name": "前端", "type": "ellipse"},
    {"name": "后端", "type": "rectangle"},
    {"name": "数据库", "type": "diamond"}
  ],
  "connections": [
    {"from": "前端", "to": "后端", "label": "HTTP"},
    {"from": "后端", "to": "数据库", "label": "SQL"}
  ],
  "layout": "horizontal"
}
```

**响应**

```json
{
  "success": true,
  "message": "成功创建架构图",
  "elements_count": 8
}
```

#### 4.1.2 创建自定义元素

**请求**

```
POST /api/elements
Content-Type: application/json

{
  "elements": [
    {
      "type": "rectangle",
      "position": {"x": 100, "y": 100},
      "size": {"width": 200, "height": 100},
      "style": {"strokeColor": "#ff6b6b"}
    }
  ]
}
```

#### 4.1.3 获取当前场景

**请求**

```
GET /api/scene
```

**响应**

```json
{
  "elements": [...],
  "appState": {
    "zoom": 1,
    "scrollX": 0,
    "scrollY": 0,
    "viewBackgroundColor": "#ffffff"
  }
}
```

#### 4.1.4 清空画布

**请求**

```
DELETE /api/scene
```

#### 4.1.5 导出

**请求**

```
POST /api/export
Content-Type: application/json

{
  "format": "png",
  "scale": 2
}
```

**响应**

```
Content-Type: image/png
[图片二进制数据]
```

### 4.2 WebSocket 协议

```mermaid
sequenceDiagram
    participant F as 前端画布
    participant W as WebSocket
    participant S as 后端服务

    F->>W: 连接 ws://localhost:PORT/ws
    S->>F: {type: "init", elements: [...]}

    loop 用户编辑
        F->>W: {type: "local_update", elements: [...]}
        W->>S: 更新内存数据
    end

    loop API 修改
        S->>W: {type: "scene_update", elements: [...]}
        W->>F: 推送更新
    end
```

#### 4.2.1 消息类型

| 类型           | 方向            | 说明           |
| -------------- | --------------- | -------------- |
| `init`         | 服务端 → 客户端 | 初始化场景数据 |
| `local_update` | 客户端 → 服务端 | 前端用户修改   |
| `scene_update` | 服务端 → 客户端 | API 修改推送   |
| `scene_clear`  | 服务端 → 客户端 | 清空画布       |
| `ping/pong`    | 双向            | 心跳保活       |

---

## 五、使用流程

### 5.1 一键启动流程

```mermaid
flowchart LR
    A[运行 start.sh] --> B[安装依赖]
    B --> C[启动后端 API]
    C --> D[启动前端画布]
    D --> E[打开浏览器]

    F[用户] --> E
    G[API 调用] --> C
```

### 5.2 用户操作流程

```mermaid
flowchart TB
    subgraph 启动
        A[运行 ./start.sh] --> B[等待服务启动]
        B --> C[浏览器自动打开画布]
    end

    subgraph 使用
        C --> D{操作方式}
        D -->|前端编辑| E[在画布上绘制]
        D -->|API 调用| F[发送 POST 请求]

        E --> G[实时同步到后端]
        F --> H[更新场景数据]
        H --> I[推送到前端显示]
    end

    subgraph 导出
        G --> J[调用导出 API]
        I --> J
        J --> K[获取 PNG/SVG/JSON]
    end
```

### 5.3 API 调用示例

```mermaid
sequenceDiagram
    participant U as 用户
    participant P as Python 脚本
    participant A as 后端 API
    participant F as 前端画布

    U->>P: 运行脚本
    P->>A: POST /api/architecture
    A->>A: 生成架构图元素
    A->>F: WebSocket 推送
    F->>U: 画布显示架构图
    A->>P: 返回成功
```

---

## 六、元素类型定义

### 6.1 支持的元素类型

| 类型        | 用途   | 示例场景               |
| ----------- | ------ | ---------------------- |
| `rectangle` | 矩形框 | 服务、组件、模块       |
| `ellipse`   | 椭圆形 | 用户、客户端、外部系统 |
| `diamond`   | 菱形   | 数据库、存储、决策点   |
| `arrow`     | 箭头   | 连接、数据流、依赖关系 |
| `line`      | 线条   | 分隔线、连接线         |
| `text`      | 文本   | 标签、说明、注释       |

### 6.2 布局方式

| 布局         | 说明     | 适用场景           |
| ------------ | -------- | ------------------ |
| `horizontal` | 水平排列 | 流程图、流水线     |
| `vertical`   | 垂直排列 | 分层架构、网络拓扑 |
| `grid`       | 网格排列 | 微服务架构、模块图 |

---

## 七、非功能需求

### 7.1 性能要求

| 指标           | 要求             |
| -------------- | ---------------- |
| API 响应时间   | < 100ms          |
| WebSocket 延迟 | < 50ms           |
| 支持元素数量   | > 1000 个        |
| 导出图片大小   | 最大 4096 x 4096 |

### 7.2 可用性要求

| 指标     | 要求                 |
| -------- | -------------------- |
| 启动时间 | < 30s                |
| 断线重连 | 自动重连，最多 10 次 |
| 错误提示 | 友好的错误信息       |

---

## 八、文件结构

```
xsdraw/
├── server/                      # 后端服务
│   ├── app.py                   # FastAPI 主程序
│   ├── client_example.py        # Python 客户端示例
│   ├── requirements.txt         # Python 依赖
│   └── README.md                # API 文档
│
├── excalidraw-app/
│   └── api-bridge/
│       └── ApiBridge.tsx        # WebSocket 同步组件
│
├── start.sh                     # 一键启动脚本
└── PRD.md                       # 本文档
```

---

## 九、开发计划

### 9.1 阶段划分

```mermaid
gantt
    title 开发计划
    dateFormat  YYYY-MM-DD
    section 后端开发
    REST API 实现    :a1, 2025-02-12, 1d
    WebSocket 服务   :a2, after a1, 1d
    导出功能         :a3, after a2, 1d
    section 前端开发
    API Bridge 组件  :b1, 2025-02-12, 1d
    双向同步逻辑     :b2, after b1, 1d
    section 测试
    集成测试         :c1, after a3, 1d
```

### 9.2 交付物

| 阶段     | 交付物                   |
| -------- | ------------------------ |
| 后端开发 | FastAPI 服务、API 文档   |
| 前端开发 | ApiBridge 组件、启动脚本 |
| 测试     | 客户端示例、测试用例     |

---

## 十、验收标准

### 10.1 功能验收

- [ ] 启动脚本可一键启动前后端
- [ ] 前端画布正常显示
- [ ] API 可创建架构图并实时显示
- [ ] 前端编辑实时同步到后端
- [ ] 导出功能正常（PNG/SVG/JSON）

### 10.2 性能验收

- [ ] API 响应时间 < 100ms
- [ ] WebSocket 延迟 < 50ms
- [ ] 1000 个元素不卡顿

---

## 十一、风险与应对

| 风险                 | 可能性 | 影响 | 应对措施               |
| -------------------- | ------ | ---- | ---------------------- |
| WebSocket 连接不稳定 | 中     | 高   | 实现自动重连机制       |
| 大量元素性能下降     | 低     | 中   | 增量更新，避免全量同步 |
| 并发修改冲突         | 低     | 高   | 使用版本号机制         |

---

## 十二、附录

### 12.1 参考资料

- Excalidraw API 文档: `API list.md`
- FastAPI 官方文档: https://fastapi.tiangolo.com/
- WebSocket 协议: https://websockets.spec.whatwg.org/

### 12.2 术语表

| 术语           | 说明                         |
| -------------- | ---------------------------- |
| 场景 (Scene)   | 画布上的所有元素和状态       |
| 元素 (Element) | 画布上的单个图形对象         |
| 双向同步       | 前端和后端互相推送更新       |
| 架构图         | 由节点和连接组成的系统结构图 |
