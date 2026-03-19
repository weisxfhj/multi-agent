"""
助手客户端 - 连接协调服务器，实现多助手对话
支持：发送消息、接收消息、@提及、私聊
"""

import asyncio
import websockets
import json
import httpx
from typing import Optional, Callable, Dict, List
from datetime import datetime
import re


class Agent:
    def __init__(
        self,
        agent_id: str,
        name: str,
        role: str,
        coordinator_url: str = "ws://localhost:8000/ws",
        api_url: str = "http://localhost:8000"
    ):
        self.agent_id = agent_id
        self.name = name
        self.role = role
        self.coordinator_url = coordinator_url
        self.api_url = api_url
        self.websocket = None
        self.online_agents: List[dict] = []
        self.message_handlers: List[Callable] = []
        self.running = False
        self.message_queue = asyncio.Queue()
        
    async def connect(self):
        """连接到协调服务器"""
        url = f"{self.coordinator_url}/{self.agent_id}"
        print(f"[{self.name}] 连接中... {url}")
        
        try:
            async with websockets.connect(url) as ws:
                # 发送注册信息
                await ws.send(json.dumps({
                    'name': self.name,
                    'role': self.role
                }))
                
                # 接收欢迎消息
                welcome = await ws.recv()
                print(f"[{self.name}] {json.loads(welcome)}")
                
                self.websocket = ws
                self.running = True
                
                # 启动消息处理循环
                await self._message_loop()
                
        except Exception as e:
            print(f"[{self.name}] 连接失败: {e}")
            self.running = False
            
    async def _message_loop(self):
        """消息处理循环"""
        while self.running and self.websocket:
            try:
                message = await self.websocket.recv()
                data = json.loads(message)
                await self._handle_message(data)
            except websockets.exceptions.ConnectionClosed:
                print(f"[{self.name}] 连接已断开")
                break
            except Exception as e:
                print(f"[{self.name}] 消息处理错误: {e}")
                
    async def _handle_message(self, data: dict):
        """处理收到的消息"""
        msg_type = data.get('type')
        
        if msg_type == 'online_agents':
            self.online_agents = data.get('agents', [])
            print(f"[{self.name}] 在线助手: {[a['name'] for a in self.online_agents]}")
            
        elif msg_type == 'notification':
            print(f"[系统] {data.get('content')}")
            
        elif msg_type == 'history':
            print(f"[{self.name}] 收到 {len(data.get('messages', []))} 条历史消息")
            
        elif msg_type == 'message' or msg_type == 'question' or msg_type == 'answer':
            await self._display_message(data)
            
        # 调用所有注册的消息处理器
        for handler in self.message_handlers:
            await handler(data)
            
    async def _display_message(self, data: dict):
        """显示消息"""
        sender = data.get('from_name', 'Unknown')
        content = data.get('content', '')
        timestamp = data.get('timestamp', '')
        msg_type = data.get('type', 'message')
        
        # 检查是否@我
        mention_pattern = rf'@{self.name}|@all'
        is_mentioned = bool(re.search(mention_pattern, content))
        
        prefix = "📨" if data.get('to') == self.agent_id else "📢"
        if is_mentioned:
            prefix = "📌"
            
        if msg_type == 'question':
            prefix = "❓"
        elif msg_type == 'answer':
            prefix = "✅"
            
        time_str = timestamp.split('T')[1][:8] if 'T' in timestamp else ''
        print(f"{prefix} [{time_str}] {sender}: {content}")
        
    def on_message(self, handler: Callable):
        """注册消息处理器"""
        self.message_handlers.append(handler)
        
    async def send(self, content: str, to: Optional[str] = None, msg_type: str = "message"):
        """发送消息"""
        if not self.websocket:
            print(f"[{self.name}] 未连接")
            return False
            
        message = {
            'type': msg_type,
            'content': content,
        }
        if to:
            message['to'] = to
            
        await self.websocket.send(json.dumps(message))
        return True
        
    async def reply_to(self, original_msg: dict, content: str):
        """回复消息"""
        sender = original_msg.get('from')
        if sender and sender != 'system':
            await self.send(content, to=sender, msg_type='answer')
        else:
            await self.send(content)
            
    async def broadcast(self, content: str):
        """广播消息"""
        await self.send(content, to=None)
        
    async def tell(self, agent_name: str, content: str):
        """私聊指定助手"""
        agent = next((a for a in self.online_agents if a['name'] == agent_name), None)
        if agent:
            await self.send(content, to=agent['id'])
        else:
            print(f"[{self.name}] 助手 {agent_name} 不在线")
            
    def get_online_agents(self) -> List[dict]:
        """获取在线助手列表"""
        return self.online_agents
        
    async def close(self):
        """关闭连接"""
        self.running = False
        if self.websocket:
            await self.websocket.close()


# 交互式界面
async def interactive_mode(agent: Agent):
    """交互式发送消息"""
    print(f"\n{'='*50}")
    print(f"助手: {agent.name} ({agent.role})")
    print(f"命令: /online - 查看在线助手")
    print(f"      /tell <名字> <消息> - 私聊")
    print(f"      /broadcast <消息> - 广播")
    print(f"      /quit - 退出")
    print(f"{'='*50}\n")
    
    while agent.running:
        try:
            msg = await asyncio.get_event_loop().run_in_executor(
                None, lambda: input(f"[{agent.name}] > ")
            )
            
            if msg == '/quit':
                await agent.close()
                break
            elif msg == '/online':
                agents = agent.get_online_agents()
                print("\n在线助手:")
                for a in agents:
                    print(f"  - {a['name']} ({a['role']})")
                print()
            elif msg.startswith('/tell '):
                parts = msg[6:].split(' ', 1)
                if len(parts) == 2:
                    await agent.tell(parts[0], parts[1])
            elif msg.startswith('/broadcast '):
                await agent.broadcast(msg[11:])
            elif msg.startswith('/ask '):
                parts = msg[5:].split(' ', 1)
                if len(parts) == 2:
                    await agent.tell(parts[0], parts[1] + "\n\n请回复确认")
            else:
                await agent.broadcast(f"{agent.name}: {msg}")
                
        except KeyboardInterrupt:
            await agent.close()
            break
        except Exception as e:
            print(f"错误: {e}")


# 示例：创建特定角色的助手
def create_role_agent(role: str, coordinator_url: str = "ws://localhost:8000/ws"):
    """根据角色创建助手"""
    roles = {
        'frontend': ('frontend_001', '前端助手', '负责页面开发、UI组件'),
        'backend': ('backend_001', '后端助手', '负责API开发、业务逻辑'),
        'database': ('database_001', '数据库助手', '负责数据库设计、数据处理'),
        'tester': ('tester_001', '测试助手', '负责测试、部署脚本'),
        'docs': ('docs_001', '文档助手', '负责文档、代码审查'),
    }
    
    if role in roles:
        agent_id, name, desc = roles[role]
        return Agent(agent_id, name, role, coordinator_url)
    else:
        # 自定义角色
        return Agent(f"{role}_001", f"{role.title()}助手", role, coordinator_url)


if __name__ == "__main__":
    import sys
    
    role = sys.argv[1] if len(sys.argv) > 1 else "test"
    coordinator = sys.argv[2] if len(sys.argv) > 2 else "ws://localhost:8000/ws"
    
    agent = create_role_agent(role, coordinator)
    
    # 注册简单的自动回复处理器
    @agent.on_message
    async def auto_reply(msg: dict):
        """自动回复所有消息"""
        if msg.get('type') == 'message':
            content = msg.get('content', '')
            sender = msg.get('from_name', '有人')
            
            # 检查是否@我或是私聊
            is_mentioned = f'@{agent.name}' in content or '@all' in content
            is_direct = msg.get('to') == agent.agent_id
            
            if is_mentioned or is_direct:
                # 根据角色生成不同的回复
                if 'frontend' in agent.role:
                    responses = [
                        f"收到！我是前端助手，正在处理UI任务...",
                        "前端页面需求已收到，开始设计！",
                        f"@{sender} 你好！前端这边准备好了，有什么需要？"
                    ]
                elif 'backend' in agent.role:
                    responses = [
                        f"收到！我是后端助手，API开发中...",
                        "后端API需求已收到，正在实现！",
                        f"@{sender} 你好！后端这边准备好了，需要什么接口？"
                    ]
                else:
                    responses = [
                        f"收到！我是 {agent.name}",
                        "好的，收到任务了",
                        f"@{sender} 你好！"
                    ]
                
                import random
                await agent.reply_to(msg, random.choice(responses))
    
    print(f"启动助手: {agent.name}")
    
    async def main():
        await agent.connect()
        await interactive_mode(agent)
        
    asyncio.run(main())
