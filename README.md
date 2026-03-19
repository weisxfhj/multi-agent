# 多助手系统完整版 v3

让多个 AI 助手像团队一样协作开发的系统。

---

## 功能概览

```
┌─────────────────────────────────────────────────────────┐
│                    多助手系统 v3                          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  🤖 AI 助手                                              │
│  ├── 🎨 前端助手  - HTML/CSS/JavaScript/React           │
│  ├── ⚙️ 后端助手  - Python/Flask/API                  │
│  ├── 🧪 测试助手  - 代码测试/评审                       │
│  ├── 🗄️ 数据库助手 - SQL/表设计                         │
│  └── 🚀 运维助手  - Docker/部署                        │
│                                                          │
│  🔧 工具能力                                             │
│  ├── 💻 代码执行  - 自动运行 Python 代码                 │
│  ├── 📁 Git操作  - 克隆/提交/推送                       │
│  ├── 📋 任务管理  - 分配和跟踪任务                      │
│  ├── 🌐 网络通信  - 通过 WebSocket 互相通信             │
│  └── 🎨 Web界面  - 可视化控制台                         │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

---

## 快速开始

### 1. 确保 Ollama 运行

```bash
ollama run qwen3:8b
```

### 2. 运行演示

```bash
# 完整功能演示（代码执行 + Git）
python multi_agent_v3.py --full

# 团队协作演示
python multi_agent_v3.py --team
```

### 3. 打开 Web 控制台

```bash
# 方式1：直接在浏览器打开
# 双击 dashboard.html

# 方式2：启动 HTTP 服务器
python -m http.server 8080
# 然后访问 http://localhost:8080/dashboard.html
```

---

## 文件说明

| 文件 | 说明 |
|------|------|
| `multi_agent_v3.py` | 主程序，包含所有助手和功能 |
| `coordinator.py` | WebSocket 协调服务器 |
| `agent.py` | 基础通信助手 |
| `litellm_simple.py` | 简化版多助手 |
| `git_tools.py` | Git 工具 |
| `dashboard.html` | Web 控制台界面 |
| `console.html` | 简单聊天界面 |

---

## 网络部署

### 本地部署

```bash
# 终端1: 启动协调服务器
python coordinator.py

# 终端2: 启动多个助手
python multi_agent_v3.py
```

### 公网部署（使用 ngrok）

```bash
# 1. 启动协调服务器
python coordinator.py

# 2. 新终端：启动 ngrok
ngrok http 8000

# 3. 获取 ngrok 地址，如 https://abc123.ngrok-free.app

# 4. 其他电脑连接
python agent.py frontend wss://abc123.ngrok-free.app/ws
```

---

## Web 控制台功能

- **助手列表** - 查看所有在线助手
- **实时聊天** - 与助手对话
- **快捷命令** - 一键发送常用任务
- **任务统计** - 查看任务进度
- **代码高亮** - 自动格式化代码

---

## 示例任务

### 前端开发

```
帮我写一个用户登录页面，包含表单验证
```

### 后端开发

```
设计一个用户注册和登录的 Flask API，包含 JWT 认证
```

### 数据库设计

```
设计一个电商系统的订单表，包含订单号、用户、商品、金额等字段
```

### 代码测试

```
测试这个函数：def divide(a, b): return a/b
请测试正常情况、边界情况和异常情况
```

---

## 技术栈

- **AI 模型**: Ollama qwen3:8b
- **AI 集成**: litellm
- **通信**: WebSocket (websockets)
- **HTTP**: httpx
- **框架**: asyncio

---

## 下一步扩展

1. **接入 GPT/Claude** - 替换 Ollama 获得更强 AI 能力
2. **多电脑部署** - 在不同电脑上运行不同助手
3. **持续集成** - 集成 CI/CD 自动部署
4. **代码审查** - 添加自动代码审查功能

---

## License

MIT
