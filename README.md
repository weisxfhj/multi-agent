# Multi-Agent 协作系统

让多个AI助手能够互相通信、协同工作的系统。

## 架构

```
┌─────────────────────────────────────────────────────────┐
│                    协调服务器 (Coordinator)               │
│                         :8000                           │
│  ┌─────────────────────────────────────────────────┐   │
│  │  • 成员注册/管理                                  │   │
│  │  • 消息路由 (广播/私聊)                            │   │
│  │  • @提及通知                                      │   │
│  │  • 历史记录                                       │   │
│  └─────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
         ▲               ▲               ▲
         │               │               │
    ┌────┴────┐    ┌────┴────┐    ┌────┴────┐
    │ 助手1   │    │ 助手2   │    │ 助手3   │
    │ 前端    │    │ 后端    │    │ 数据库  │
    └─────────┘    └─────────┘    └─────────┘
```

## 快速启动

### 方式1: Docker Compose (推荐)

```bash
docker-compose up
```

### 方式2: 本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 启动协调服务器
python coordinator.py

# 在另一个终端启动助手
python agent.py frontend
python agent.py backend
python agent.py database
```

## 公网访问配置

### 使用 ngrok（推荐）

#### 1. 安装 ngrok

去 https://ngrok.com/download 下载安装

#### 2. 配置 token

注册账号后获取 token：
```bash
ngrok config add-authtoken 你的token
```

#### 3. 启动

```bash
# Windows
start.bat

# Linux/Mac
./start.sh
```

#### 4. 获取公网地址

ngrok 会显示类似：
```
Forwarding  https://abc123.ngrok-free.app -> http://localhost:8000
```

#### 5. 其他电脑连接

```bash
# 安装依赖
pip install websockets httpx

# 连接（替换下面的URL）
python agent.py frontend https://abc123.ngrok-free.app/ws
python agent.py backend https://abc123.ngrok-free.app/ws
python agent.py database https://abc123.ngrok-free.app/ws
```

## 访问

- **协调服务器API**: http://localhost:8000
- **Web控制台**: http://localhost:8000 (打开 console.html)
- **WebSocket**: ws://localhost:8000/ws/[agent_id]

## API

### HTTP API

```bash
# 获取在线助手列表
GET /agents

# 获取消息历史
GET /history?limit=50

# 广播消息
POST /broadcast
{"content": "Hello everyone!", "type": "message"}

# 发送消息给指定助手
POST /message/{agent_id}
{"content": "Private message", "type": "message"}
```

### WebSocket 消息格式

```javascript
// 连接
ws://localhost:8000/ws/agent_001
{"name": "前端助手", "role": "frontend"}

// 发送广播
{"type": "message", "content": "大家好"}

// 发送私聊
{"type": "message", "content": "后端API好了吗？", "to": "backend_001"}

// 收到消息
{
    "from": "backend_001",
    "from_name": "后端助手",
    "content": "API已经完成",
    "type": "message",
    "timestamp": "2024-01-01T12:00:00"
}
```

## 助手命令

在助手终端中：

```
/online          - 查看在线助手
/tell <名字> <消息> - 私聊
/broadcast <消息>   - 广播
/ask <名字> <问题>  - 提问并等待回复
/quit            - 退出
```

## AI助手（需要API Key）

### Claude API

```bash
export ANTHROPIC_API_KEY=sk-xxx
python ai_agent.py frontend  # 使用Claude
```

### OpenAI GPT

```bash
export OPENAI_API_KEY=sk-xxx
python ai_agent.py --gpt frontend  # 使用GPT
```

## 自定义助手

```python
from ai_agent import ClaudeAgent
from roles import FRONTEND_ROLE

agent = ClaudeAgent(
    agent_id="my_agent",
    role=FRONTEND_ROLE,
    coordinator_url="ws://localhost:8000/ws"
)

await agent.connect()
```

## 文件结构

```
multi-agent/
├── coordinator.py    # 协调服务器
├── agent.py          # 助手客户端
├── ai_agent.py       # AI助手（集成Claude/GPT）
├── roles.py          # 角色预设
├── tasks.py          # 任务系统
├── console.html     # Web控制台
├── start.sh         # Linux/Mac启动脚本
├── start.bat        # Windows启动脚本
├── connect.sh       # 远程连接脚本
├── requirements.txt  # Python依赖
├── Dockerfile        # Docker镜像
├── docker-compose.yml # 编排配置
└── README.md        # 说明文档
```

## License

MIT
