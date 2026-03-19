"""
测试脚本 - 验证多助手通信系统
"""

import asyncio
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from agent import Agent, create_role_agent


async def test_communication():
    """测试助手间通信"""
    print("=" * 60)
    print("Multi-Agent 通信测试")
    print("=" * 60)
    
    # 创建3个测试助手
    agents = []
    
    print("\n[1] 创建助手...")
    
    agent1 = create_role_agent("frontend", "ws://localhost:8000/ws")
    agent2 = create_role_agent("backend", "ws://localhost:8000/ws")
    agent3 = create_role_agent("database", "ws://localhost:8000/ws")
    
    agents = [agent1, agent2, agent3]
    
    # 注册消息处理器
    @agent1.on_message
    async def handle_frontend(msg):
        if msg.get('type') in ['message', 'question']:
            print(f"\n[前端助手] 收到: {msg.get('content', '')[:50]}...")
            # 简单回复
            if '@' in msg.get('content', '') or msg.get('type') == 'question':
                await asyncio.sleep(1)
                await agent1.reply_to(msg, "前端助手收到！正在处理...")

    @agent2.on_message
    async def handle_backend(msg):
        if msg.get('type') in ['message', 'question']:
            print(f"\n[后端助手] 收到: {msg.get('content', '')[:50]}...")
            if '@' in msg.get('content', '') or msg.get('type') == 'question':
                await asyncio.sleep(1)
                await agent2.reply_to(msg, "后端助手收到！API开发中...")

    @agent3.on_message
    async def handle_database(msg):
        if msg.get('type') in ['message', 'question']:
            print(f"\n[数据库助手] 收到: {msg.get('content', '')[:50]}...")
            if '@' in msg.get('content', '') or msg.get('type') == 'question':
                await asyncio.sleep(1)
                await agent3.reply_to(msg, "数据库助手收到！表结构设计好了！")
    
    print("\n[2] 连接助手到协调服务器...")
    
    # 连接所有助手
    tasks = [asyncio.create_task(agent.connect()) for agent in agents]
    
    # 等待连接
    await asyncio.sleep(5)
    
    print("\n[3] 测试广播消息...")
    await agent1.broadcast("大家好！我是前端助手，上线了！")
    await asyncio.sleep(2)
    
    print("\n[4] 测试@提及...")
    await agent2.send("@前端助手 前端页面需要什么API规范？", to=None)
    await asyncio.sleep(3)
    
    print("\n[5] 测试私聊...")
    online = agent3.get_online_agents()
    if online:
        await agent1.tell("数据库助手", "用户表需要加什么字段？")
    await asyncio.sleep(3)
    
    print("\n[6] 查看在线助手...")
    for agent in agents:
        print(f"  {agent.name}: {[a['name'] for a in agent.get_online_agents()]}")
    
    print("\n[7] 等待消息处理...")
    await asyncio.sleep(5)
    
    print("\n[8] 清理...")
    for agent in agents:
        await agent.close()
    
    print("\n" + "=" * 60)
    print("测试完成！")
    print("=" * 60)


async def test_coordinator_api():
    """测试协调服务器API"""
    import httpx
    
    print("\n测试协调服务器API...")
    
    async with httpx.AsyncClient() as client:
        # 测试根路径
        r = await client.get("http://localhost:8000/")
        print(f"GET / : {r.json()}")
        
        # 获取助手列表
        r = await client.get("http://localhost:8000/agents")
        print(f"GET /agents : {r.json()}")
        
        # 获取历史
        r = await client.get("http://localhost:8000/history?limit=5")
        print(f"GET /history : {len(r.json().get('messages', []))} 条消息")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser()
    parser.add_argument("--api", action="store_true", help="只测试API")
    parser.add_argument("--full", action="store_true", help="完整测试")
    args = parser.parse_args()
    
    if args.api:
        asyncio.run(test_coordinator_api())
    elif args.full:
        asyncio.run(test_communication())
    else:
        print("""
使用方式:
    python test.py --api   # 测试API
    python test.py --full  # 完整通信测试
    docker-compose up      # 启动完整系统
""")
