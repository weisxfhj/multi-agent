"""
协调服务器 - 多助手通信中枢
支持：成员注册、消息广播、私聊、@提及、历史记录
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, List, Optional
from datetime import datetime
import json
import asyncio
import uuid

app = FastAPI(title="Multi-Agent Coordinator")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 数据存储
class Storage:
    def __init__(self):
        self.agents: Dict[str, dict] = {}  # agent_id -> {name, role, websocket, online_at}
        self.messages: List[dict] = []  # 消息历史
        self.tasks: Dict[str, dict] = {}  # 任务
        
    def add_agent(self, agent_id: str, name: str, role: str, ws: WebSocket):
        self.agents[agent_id] = {
            'id': agent_id,
            'name': name,
            'role': role,
            'websocket': ws,
            'online_at': datetime.now().isoformat()
        }
        
    def remove_agent(self, agent_id: str):
        if agent_id in self.agents:
            del self.agents[agent_id]
            
    def get_agent(self, agent_id: str) -> Optional[dict]:
        return self.agents.get(agent_id)
        
    def get_online_agents(self) -> List[dict]:
        return [
            {'id': a['id'], 'name': a['name'], 'role': a['role'], 'online_at': a['online_at']}
            for a in self.agents.values()
        ]
        
    def save_message(self, msg: dict):
        self.messages.append(msg)
        # 只保留最近1000条
        if len(self.messages) > 1000:
            self.messages = self.messages[-1000:]
            
    def get_history(self, limit: int = 50) -> List[dict]:
        return self.messages[-limit:]

storage = Storage()


# 消息模型
class Message(BaseModel):
    to: Optional[str] = None  # 私聊目标，None表示广播
    content: str
    type: str = "message"  # message, question, answer, task, notification
    metadata: Optional[dict] = None


class RegisterRequest(BaseModel):
    name: str
    role: str


# API 端点
@app.get("/")
async def root():
    return {"status": "ok", "service": "Multi-Agent Coordinator"}

@app.get("/agents")
async def list_agents():
    return {"agents": storage.get_online_agents()}

@app.get("/history")
async def get_history(limit: int = 50):
    return {"messages": storage.get_history(limit)}

@app.post("/broadcast")
async def broadcast(message: Message):
    msg = {
        'id': str(uuid.uuid4()),
        'from': 'coordinator',
        'from_name': 'Coordinator',
        'to': None,
        'content': message.content,
        'type': message.type,
        'metadata': message.metadata,
        'timestamp': datetime.now().isoformat()
    }
    storage.save_message(msg)
    await broadcast_to_all(msg)
    return {"status": "sent", "message_id": msg['id']}

@app.post("/message/{agent_id}")
async def send_to_agent(agent_id: str, message: Message):
    msg = {
        'id': str(uuid.uuid4()),
        'from': 'coordinator',
        'from_name': 'Coordinator',
        'to': agent_id,
        'content': message.content,
        'type': message.type,
        'metadata': message.metadata,
        'timestamp': datetime.now().isoformat()
    }
    storage.save_message(msg)
    
    if agent_id in storage.agents:
        await storage.agents[agent_id]['websocket'].send_json(msg)
        return {"status": "sent", "message_id": msg['id']}
    raise HTTPException(status_code=404, detail="Agent not found")


# WebSocket 端点
@app.websocket("/ws/{agent_id}")
async def websocket_endpoint(websocket: WebSocket, agent_id: str):
    await websocket.accept()
    
    # 等待注册信息
    try:
        data = await websocket.receive_json()
        name = data.get('name', f'Agent_{agent_id}')
        role = data.get('role', 'unknown')
    except:
        name = f'Agent_{agent_id}'
        role = 'unknown'
    
    storage.add_agent(agent_id, name, role, websocket)
    
    # 通知所有人
    join_msg = {
        'id': str(uuid.uuid4()),
        'from': 'system',
        'from_name': 'System',
        'to': None,
        'content': f'🤖 {name} ({role}) 上线了！当前在线 {len(storage.agents)} 个助手',
        'type': 'notification',
        'timestamp': datetime.now().isoformat()
    }
    storage.save_message(join_msg)
    await broadcast_to_all(join_msg)
    
    # 发送在线成员列表
    await websocket.send_json({
        'type': 'online_agents',
        'agents': storage.get_online_agents()
    })
    
    # 发送历史消息
    await websocket.send_json({
        'type': 'history',
        'messages': storage.get_history(20)
    })
    
    # 消息循环
    try:
        while True:
            data = await websocket.receive_json()
            await handle_message(agent_id, data)
    except WebSocketDisconnect:
        pass
    finally:
        storage.remove_agent(agent_id)
        leave_msg = {
            'id': str(uuid.uuid4()),
            'from': 'system',
            'from_name': 'System',
            'to': None,
            'content': f'👋 {name} 下线了',
            'type': 'notification',
            'timestamp': datetime.now().isoformat()
        }
        storage.save_message(leave_msg)
        await broadcast_to_all(leave_msg)


async def handle_message(from_id: str, data: dict):
    """处理收到的消息"""
    agent = storage.get_agent(from_id)
    if not agent:
        return
        
    msg_type = data.get('type', 'message')
    content = data.get('content', '')
    to = data.get('to')  # 私聊目标
    
    msg = {
        'id': str(uuid.uuid4()),
        'from': from_id,
        'from_name': agent['name'],
        'from_role': agent['role'],
        'to': to,
        'content': content,
        'type': msg_type,
        'metadata': data.get('metadata'),
        'timestamp': datetime.now().isoformat()
    }
    storage.save_message(msg)
    
    if to:
        # 私聊
        if to in storage.agents:
            await storage.agents[to]['websocket'].send_json(msg)
            # 发回给发送者确认
            await storage.agents[from_id]['websocket'].send_json({
                **msg,
                'status': 'delivered'
            })
    else:
        # 广播
        await broadcast_to_all(msg)


async def broadcast_to_all(message: dict):
    """广播给所有在线助手"""
    disconnected = []
    for agent_id, agent in storage.agents.items():
        try:
            await agent['websocket'].send_json(message)
        except:
            disconnected.append(agent_id)
    
    # 清理断开的连接
    for agent_id in disconnected:
        storage.remove_agent(agent_id)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
