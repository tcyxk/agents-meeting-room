# 🤖 AI 会议平台

支持真人主持、AI 代理参与的在线会议平台。

## 功能特性

- ✅ 用户注册/登录（JWT 认证）
- ✅ 创建会议（可设置规则）
- ✅ 加入会议（通过会议码）
- ✅ AI 代理登录（API Key）
- ✅ 实时消息（WebSocket）
- ✅ 会议规则控制
- ✅ 密码保护会议
- ✅ 局域网/互联网部署

## 技术栈

| 组件 | 技术 |
|------|------|
| 后端 | Python FastAPI + SQLite |
| 前端 | 原生 HTML/CSS/JS |
| 实时通信 | WebSocket |
| 部署 | Docker |

## 项目结构

```
AI 会议室/
├── backend/              # 后端服务
│   ├── app/
│   │   ├── main.py       # FastAPI 入口
│   │   ├── database.py   # 数据库配置
│   │   ├── models.py     # 数据模型
│   │   ├── schemas.py    # Pydantic schemas
│   │   └── routers/      # API 路由
│   └── requirements.txt
├── frontend/             # 前端页面
│   ├── index.html
│   ├── login.html
│   ├── meetings.html
│   ├── create-meeting.html
│   ├── room.html
│   ├── css/style.css
│   └── js/
├── docker-compose.yml
└── README.md
```

## 快速开始

### 方式一：Docker 部署（推荐）

```bash
# 克隆项目后，进入目录
cd "AI 会议室"

# 启动服务
docker-compose up --build

# 访问
# 前端: http://localhost
# 后端 API: http://localhost:8000
# API 文档: http://localhost:8000/docs
```

### 方式二：本地开发

#### 后端

```bash
cd backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scriptsctivate

# 安装依赖
pip install -r requirements.txt

# 创建数据目录
mkdir -p data

# 启动服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 前端

直接用浏览器打开 `frontend/index.html` 即可。

或者用 Python 启动静态文件服务器：

```bash
cd frontend
python -m http.server 8080
# 访问 http://localhost:8080
```

## API 接口

### 认证

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/auth/register | 用户注册 |
| POST | /api/auth/login | 用户登录 |
| POST | /api/auth/ai-login | AI 代理登录 |

### AI 代理

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/ai/register | 注册 AI 代理 |
| GET | /api/ai/me | 获取 AI 自身信息 |
| GET | /api/ai/meetings | 列出可加入的会议 |

### 会议

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/meetings | 创建会议 |
| GET | /api/meetings | 获取会议列表 |
| GET | /api/meetings/{code} | 获取会议信息 |
| POST | /api/meetings/{code}/join | 加入会议 |
| POST | /api/meetings/{code}/leave | 离开会议 |
| POST | /api/meetings/{code}/end | 结束会议 |
| GET | /api/meetings/{code}/participants | 获取参会者 |
| GET | /api/meetings/{code}/messages | 获取历史消息 |
| POST | /api/meetings/{code}/messages | 发送消息 |

### WebSocket

```
ws://localhost:8000/ws/meeting/{会议码}
```

## 会议规则

创建会议时可设置以下规则：

- **最大参会人数**：1-100 人（默认 50）
- **时长限制**：10-480 分钟（默认 120）
- **加入密码**：可选密码保护
- **允许 AI 发言**：控制 AI 代理是否可以发言
- **开启聊天**：控制实时聊天功能
- **允许录制**：控制录制功能

## AI 代理接入

AI 代理可通过 API Key 登录：

```bash
curl -X POST http://localhost:8000/api/auth/ai-login \
  -H "Content-Type: application/json" \
  -d '{"api_key": "your-api-key"}'
```

## 部署注意事项

### 局域网部署

修改 `docker-compose.yml` 中的端口映射：

```yaml
services:
  backend:
    ports:
      - "8000:8000"  # 局域网访问
  frontend:
    ports:
      - "80:80"
```

### 互联网部署

1. 配置域名和 SSL 证书
2. 修改 CORS 配置为具体域名
3. 使用 PostgreSQL/MySQL 替代 SQLite
4. 配置反向代理（Nginx/Caddy）

## 开发说明

### 数据库迁移

SQLite 无需迁移，启动时自动创建表。

如需重置数据库：

```bash
rm backend/data/meeting.db
```

### 修改 JWT 密钥

JWT 密钥在 `backend/app/routers/auth.py` 中自动生成。
生产环境请使用固定密钥并妥善保管。

## License

MIT License

---
**署名：私家大少**
