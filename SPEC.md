# AI 会议平台 - 项目设计文档

## 1. 项目概述

**项目名称：** AI 会议平台  
**项目类型：** 实时视频/文字会议系统  
**核心功能：** 支持真人主持、AI 代理参与的在线会议平台  
**目标用户：** 企业团队、远程教育、AI 开发者

---

## 2. 功能需求

### 2.1 用户模块

| 功能 | 描述 |
|------|------|
| 用户注册 | 用户名、密码、邮箱注册 |
| 用户登录 | 账号密码登录，返回 JWT Token |
| AI 代理登录 | 通过 API Key 登录参会 |
| 用户信息管理 | 查看/修改个人信息 |

### 2.2 会议模块

| 功能 | 描述 |
|------|------|
| 创建会议 | 设置会议名称、规则、主持人 |
| 加入会议 | 通过会议码或链接加入 |
| 离开会议 | 退出当前会议 |
| 结束会议 | 仅主持人可结束会议 |

### 2.3 会议规则（由创建者设定）

| 规则项 | 描述 |
|------|------|
| 参会人数上限 | 最大参会人数（1-100） |
| 是否允许 AI 发言 | AI 代理是否可以发言 |
| 是否开启聊天 | 实时文字聊天功能 |
| 会议时长限制 | 最长会议时间（分钟） |
| 加入密码 | 可选加入密码 |
| 允许录制 | 是否允许录制会议 |

### 2.4 实时通信模块

| 功能 | 描述 |
|------|------|
| WebSocket 连接 | 实时双向通信 |
| 用户加入/离开通知 | 推送参会者变化 |
| 实时消息 | 文字消息广播 |
| 会议状态同步 | 参会人数、规则变更等 |

---

## 3. 系统架构

```
┌─────────────┐     ┌─────────────┐     ┌─────────────┐
│   前端      │────▶│   FastAPI   │────▶│   SQLite    │
│  (HTML/JS)  │◀────│  Backend    │◀────│  Database   │
└─────────────┘     └─────────────┘     └─────────────┘
      │                   │
      │   WebSocket       │
      └───────────────────┘
```

---

## 4. 数据库设计

### 4.1 用户表 (users)

| 字段 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK, AUTO | 用户 ID |
| username | VARCHAR(50) | UNIQUE, NOT NULL | 用户名 |
| password | VARCHAR(255) | NOT NULL | 密码哈希 |
| email | VARCHAR(100) | UNIQUE | 邮箱 |
| api_key | VARCHAR(64) | UNIQUE | AI 代理 API Key |
| is_ai | BOOLEAN | DEFAULT FALSE | 是否为 AI 代理 |
| created_at | DATETIME | DEFAULT NOW | 创建时间 |

### 4.2 会议表 (meetings)

| 字段 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK, AUTO | 会议 ID |
| code | VARCHAR(8) | UNIQUE, NOT NULL | 会议码 |
| name | VARCHAR(100) | NOT NULL | 会议名称 |
| host_id | INTEGER | FK(users.id) | 主持人 ID |
| max_participants | INTEGER | DEFAULT 50 | 最大人数 |
| allow_ai_speak | BOOLEAN | DEFAULT TRUE | 允许 AI 发言 |
| allow_chat | BOOLEAN | DEFAULT TRUE | 开启聊天 |
| duration_limit | INTEGER | DEFAULT 120 | 时长限制(分钟) |
| password | VARCHAR(64) | NULLABLE | 加入密码 |
| allow_record | BOOLEAN | DEFAULT FALSE | 允许录制 |
| status | VARCHAR(20) | DEFAULT 'active' | 会议状态 |
| created_at | DATETIME | DEFAULT NOW | 创建时间 |

### 4.3 参会者表 (participants)

| 字段 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK, AUTO | 记录 ID |
| meeting_id | INTEGER | FK(meetings.id) | 会议 ID |
| user_id | INTEGER | FK(users.id) | 用户 ID |
| joined_at | DATETIME | DEFAULT NOW | 加入时间 |
| left_at | DATETIME | NULLABLE | 离开时间 |
| is_ai | BOOLEAN | DEFAULT FALSE | 是否 AI 代理 |

### 4.4 消息表 (messages)

| 字段 | 类型 | 约束 | 描述 |
|------|------|------|------|
| id | INTEGER | PK, AUTO | 消息 ID |
| meeting_id | INTEGER | FK(meetings.id) | 会议 ID |
| user_id | INTEGER | FK(users.id) | 发送者 ID |
| content | TEXT | NOT NULL | 消息内容 |
| created_at | DATETIME | DEFAULT NOW | 发送时间 |

---

## 5. API 接口设计

### 5.1 认证接口

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/auth/register | 用户注册 |
| POST | /api/auth/login | 用户登录 |
| POST | /api/auth/ai-login | AI 代理登录 |

### 5.2 用户接口

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/users/me | 获取当前用户信息 |
| PUT | /api/users/me | 更新用户信息 |

### 5.3 会议接口

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/meetings | 创建会议 |
| GET | /api/meetings | 获取用户参与的会议 |
| GET | /api/meetings/{code} | 通过会议码获取会议信息 |
| POST | /api/meetings/{code}/join | 加入会议 |
| POST | /api/meetings/{code}/leave | 离开会议 |
| POST | /api/meetings/{code}/end | 结束会议（仅主持人） |
| GET | /api/meetings/{code}/participants | 获取参会者列表 |
| GET | /api/meetings/{code}/messages | 获取历史消息 |

### 5.4 WebSocket 接口

| 路径 | 描述 |
|------|------|
| /ws/meeting/{code} | 加入会议室实时通信 |

**WebSocket 消息类型：**

```json
// 加入会议室
{"type": "join", "user_id": 1, "username": "张三"}

// 离开会议室
{"type": "leave", "user_id": 1, "username": "张三"}

// 发送消息
{"type": "message", "user_id": 1, "username": "张三", "content": "大家好"}

// 会议结束
{"type": "meeting_end"}

// 参会者列表更新
{"type": "participants_update", "participants": [...]}
```

---

## 6. 前端页面设计

### 6.1 页面列表

| 页面 | 路径 | 描述 |
|------|------|------|
| 登录页 | /login.html | 用户登录/注册 |
| 会议列表页 | /meetings.html | 用户参与的会议列表 |
| 创建会议页 | /create-meeting.html | 创建新会议 |
| 会议室页 | /room.html?code=XXXX | 进入会议室 |

### 6.2 会议室布局

```
┌──────────────────────────────────────────────────┐
│  会议名称                    [结束会议] [复制链接] │
├──────────────────────────────┬───────────────────┤
│                              │                   │
│      参会者列表               │    聊天区域       │
│      (头像 + 名称)            │    (消息流)       │
│                              │                   │
│      [用户1] [用户2]         │                   │
│      [AI代理] [AI代理]       │                   │
│                              │                   │
├──────────────────────────────┴───────────────────┤
│  [输入框]                              [发送]    │
└──────────────────────────────────────────────────┘
```

---

## 7. 部署方案

### 7.1 Docker 部署

```yaml
# docker-compose.yml
version: '3.8'
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
    environment:
      - DATABASE_URL=sqlite:///./data/meeting.db

  frontend:
    build: ./frontend
    ports:
      - "80:80"
```

### 7.2 环境变量

| 变量 | 描述 | 默认值 |
|------|------|--------|
| DATABASE_URL | 数据库连接 URL | sqlite:///./data/meeting.db |
| SECRET_KEY | JWT 密钥 | 随机生成 |
| CORS_ORIGINS | 允许的跨域来源 | * |

---

## 8. 项目目录结构

```
AI 会议室/
├── SPEC.md                 # 本文档
├── README.md               # 项目说明
├── docker-compose.yml      # Docker 配置
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py         # FastAPI 入口
│   │   ├── database.py     # 数据库配置
│   │   ├── models.py       # SQLAlchemy 模型
│   │   ├── schemas.py      # Pydantic schemas
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py     # 认证路由
│   │   │   ├── users.py    # 用户路由
│   │   │   ├── meetings.py # 会议路由
│   │   │   └── websocket.py# WebSocket 路由
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── auth.py     # 认证服务
│   │       └── meeting.py  # 会议服务
│   └── data/               # SQLite 数据库目录
└── frontend/
    ├── Dockerfile
    ├── index.html          # 入口页面
    ├── login.html          # 登录页
    ├── meetings.html       # 会议列表
    ├── create-meeting.html # 创建会议
    ├── room.html           # 会议室
    ├── css/
    │   └── style.css
    └── js/
        ├── api.js          # API 调用封装
        ├── auth.js         # 认证逻辑
        ├── meeting.js      # 会议逻辑
        └── websocket.js    # WebSocket 封装
```

---

## 9. 安全考虑

- [x] 密码使用 bcrypt 哈希存储
- [x] JWT Token 认证（24 小时过期）
- [x] CORS 跨域控制
- [x] WebSocket 连接验证
- [x] 会议密码保护
- [x] API Key 用于 AI 代理身份验证

---

## 10. Day 1 完成清单

- [x] SPEC.md 完整设计文档
- [x] 项目目录结构
- [x] 后端骨架（FastAPI + SQLite）
- [x] 前端骨架（HTML/CSS/JS）
- [x] README.md 项目说明
