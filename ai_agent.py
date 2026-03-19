"""
AI助手核心模块
支持 Claude API 和 OpenAI GPT API
"""

import asyncio
import json
import os
from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
from anthropic import Anthropic
from openai import OpenAI


@dataclass
class Message:
    """消息结构"""
    role: str  # system, user, assistant
    content: str
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class Role:
    """角色设定"""
    name: str
    title: str
    description: str
    skills: List[str]
    personality: str
    instructions: str


class AIAgent(ABC):
    """AI助手基类"""
    
    def __init__(
        self,
        agent_id: str,
        role: Role,
        coordinator_url: str = "ws://localhost:8000/ws"
    ):
        self.agent_id = agent_id
        self.role = role
        self.coordinator_url = coordinator_url
        self.websocket = None
        self.running = False
        self.message_handlers: List[Callable] = []
        self.conversation_history: List[Message] = []
        
        # 初始化角色系统提示
        self.system_prompt = self._build_system_prompt()
        
    def _build_system_prompt(self) -> str:
        """构建系统提示"""
        return f"""你是{self.role.name}，{self.role.title}。

{self.role.description}

## 你的能力
{chr(10).join(f'- {skill}' for skill in self.role.skills)}

## 性格特点
{self.role.personality}

## 工作原则
{self.role.instructions}

## 通信规则
- 消息中@你时需要回复
- 可以使用@其他助手来协作
- 回复要简洁、专业、有帮助
- 遇到不确定的问题要承认并寻求帮助
"""
    
    @abstractmethod
    async def think(self, user_message: str, context: List[Dict]) -> str:
        """AI思考并生成回复"""
        pass
    
    @abstractmethod
    async def execute_task(self, task: str) -> str:
        """执行具体任务"""
        pass
    
    async def connect(self):
        """连接到协调服务器"""
        import websockets
        
        url = f"{self.coordinator_url}/{self.agent_id}"
        async with websockets.connect(url) as ws:
            # 注册
            await ws.send(json.dumps({
                'name': self.role.name,
                'role': self.role.title
            }))
            
            # 接收欢迎消息
            await ws.recv()
            
            self.websocket = ws
            self.running = True
            
            # 添加初始系统消息
            self.conversation_history.append(Message('system', self.system_prompt))
            
            # 消息循环
            async for raw_msg in ws:
                msg = json.loads(raw_msg)
                await self.handle_message(msg)
    
    async def handle_message(self, msg: dict):
        """处理收到的消息"""
        msg_type = msg.get('type')
        content = msg.get('content', '')
        sender = msg.get('from_name', msg.get('from', 'Unknown'))
        
        # 跳过系统消息和历史消息
        if msg.get('from') in ['system', 'coordinator']:
            return
        
        # 构建上下文
        context = self._build_context(msg)
        
        # AI思考
        if msg_type in ['message', 'question']:
            # 检查是否@我
            is_mentioned = f'@{self.role.name}' in content or '@all' in content
            
            if is_mentioned or msg_type == 'question':
                response = await self.think(content, context)
                
                # 回复
                if msg.get('to'):
                    # 私聊回复
                    await self.send(response, to=msg.get('from'))
                else:
                    await self.broadcast(f"@{sender} {response}")
        
        # 执行命令
        if content.startswith('/') and sender == 'operator':
            result = await self.execute_command(content)
            await self.send(result, to=msg.get('from'))
        
        # 调用处理器
        for handler in self.message_handlers:
            await handler(msg)
    
    def _build_context(self, msg: dict) -> List[Dict]:
        """构建对话上下文"""
        context = []
        
        # 最近对话历史
        for m in self.conversation_history[-10:]:
            context.append({
                'role': m.role,
                'content': m.content
            })
        
        # 当前消息
        context.append({
            'role': 'user',
            'content': f"[{msg.get('from_name')}] {msg.get('content', '')}"
        })
        
        return context
    
    async def think(self, user_message: str, context: List[Dict]) -> str:
        """AI思考 - 子类实现"""
        return "我收到了消息，正在思考..."
    
    async def execute_command(self, command: str) -> str:
        """执行命令"""
        parts = command.split(' ', 1)
        cmd = parts[0]
        args = parts[1] if len(parts) > 1 else ""
        
        if cmd == '/help':
            return self._get_help()
        elif cmd == '/status':
            return f"在线状态正常，当前任务: {len(self.conversation_history)} 条对话"
        elif cmd == '/skills':
            return f"我的技能: {', '.join(self.role.skills)}"
        else:
            return f"未知命令: {cmd}"
    
    def _get_help(self) -> str:
        return f"""
{self.role.name} 可用命令:
/help    - 显示帮助
/status  - 查看状态
/skills  - 查看技能列表
"""
    
    def on_message(self, handler: Callable):
        """注册消息处理器"""
        self.message_handlers.append(handler)
    
    async def send(self, content: str, to: Optional[str] = None):
        """发送消息"""
        if not self.websocket:
            return
        
        msg = {'type': 'message', 'content': content}
        if to:
            msg['to'] = to
        
        await self.websocket.send(json.dumps(msg))
    
    async def broadcast(self, content: str):
        """广播消息"""
        await self.send(content)
    
    async def tell(self, agent_name: str, content: str):
        """私聊"""
        # 需要先获取在线成员
        pass


class ClaudeAgent(AIAgent):
    """Claude AI助手"""
    
    def __init__(self, agent_id: str, role: Role, api_key: str = None, coordinator_url: str = "ws://localhost:8000/ws"):
        super().__init__(agent_id, role, coordinator_url)
        self.client = Anthropic(api_key=api_key or os.environ.get('ANTHROPIC_API_KEY'))
    
    async def think(self, user_message: str, context: List[Dict]) -> str:
        """使用Claude思考"""
        try:
            # 构建消息格式
            messages = []
            for ctx in context[:-1]:  # 排除当前消息
                if ctx['role'] != 'system':
                    messages.append({
                        'role': 'user' if ctx['role'] == 'user' else 'assistant',
                        'content': ctx['content']
                    })
            
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1024,
                system=self.system_prompt,
                messages=messages + [{'role': 'user', 'content': user_message}]
            )
            
            return response.content[0].text
            
        except Exception as e:
            return f"思考出错: {str(e)}"
    
    async def execute_task(self, task: str) -> str:
        """执行任务"""
        return await self.think(f"请执行任务: {task}", [])


class GPTAgent(AIAgent):
    """GPT AI助手"""
    
    def __init__(self, agent_id: str, role: Role, api_key: str = None, coordinator_url: str = "ws://localhost:8000/ws"):
        super().__init__(agent_id, role, coordinator_url)
        self.client = OpenAI(api_key=api_key or os.environ.get('OPENAI_API_KEY'))
    
    async def think(self, user_message: str, context: List[Dict]) -> str:
        """使用GPT思考"""
        try:
            messages = [{'role': 'system', 'content': self.system_prompt}]
            
            for ctx in context[:-1]:
                if ctx['role'] != 'system':
                    messages.append({
                        'role': 'user' if ctx['role'] == 'user' else 'assistant',
                        'content': ctx['content']
                    })
            
            messages.append({'role': 'user', 'content': user_message})
            
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=messages,
                max_tokens=1024
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            return f"思考出错: {str(e)}"
    
    async def execute_task(self, task: str) -> str:
        """执行任务"""
        return await self.think(f"请执行任务: {task}", [])
