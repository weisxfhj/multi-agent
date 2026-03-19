"""
AutoGen 多助手系统 - 简化版
使用 Ollama (qwen3:8b) 驱动的 AI 助手
"""

import asyncio
import httpx
import autogen_core
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat


# ==================== Ollama 模型客户端 ====================

class OllamaClient:
    """Ollama API 客户端"""
    
    def __init__(self, model: str = "qwen3:8b", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=180.0)
        self.model_info = {
            "vision": False,
            "function_calling": True,
            "json_output": True,
            "family": "unknown",
        }
    
    async def create(self, messages: list, **kwargs) -> dict:
        """调用 Ollama API"""
        ollama_messages = []
        for msg in messages:
            # 处理 Pydantic 对象或字典
            if hasattr(msg, 'model_dump'):
                msg_dict = msg.model_dump()
            else:
                msg_dict = msg
            
            msg_type = msg_dict.get("type", "user")
            content = msg_dict.get("content", "")
            
            # 确定角色
            if "system" in str(msg_type).lower():
                role = "system"
            elif "assistant" in str(msg_type).lower():
                role = "assistant"
            else:
                role = "user"
            
            # 处理内容
            if isinstance(content, list):
                text_parts = []
                for part in content:
                    if isinstance(part, dict):
                        if part.get("type") == "text":
                            text_parts.append(part.get("text", ""))
                content = "\n".join(text_parts) if text_parts else str(content)
            
            ollama_messages.append({"role": role, "content": str(content)})
        
        try:
            response = await self.client.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": ollama_messages,
                    "stream": False
                }
            )
            result = response.json()
            return {
                "content": result.get("message", {}).get("content", ""),
                "usage": {"total": 0}
            }
        except Exception as e:
            return {"content": f"错误: {e}", "usage": {"total": 0}}
    
    async def close(self):
        await self.client.aclose()


# ==================== 测试函数 ====================

async def simple_test():
    """简单测试单个助手"""
    print("=" * 60)
    print("AutoGen 多助手测试 - Ollama qwen3:8b")
    print("=" * 60)
    print()
    
    client = OllamaClient(model="qwen3:8b")
    
    assistant = AssistantAgent(
        name="AI助手",
        model_client=client,
        system_message="你是一个友好的AI助手，擅长回答问题和帮助编程。用中文回复。"
    )
    
    print("助手已创建，正在测试...")
    print()
    
    result = await assistant.run(task="你好，介绍一下你自己")
    print(result)
    print()
    
    await client.close()


async def frontend_test():
    """测试前端助手"""
    client = OllamaClient(model="qwen3:8b")
    
    frontend = AssistantAgent(
        name="前端助手",
        model_client=client,
        system_message="你是前端开发专家，擅长 HTML、CSS、JavaScript。简洁回复，用中文。"
    )
    
    print("\n" + "=" * 60)
    print("测试前端助手...")
    print("=" * 60)
    
    result = await frontend.run(task="用HTML写一个登录页面，包含用户名和密码输入框")
    print(result)
    
    await client.close()


async def team_test():
    """测试多助手团队"""
    client = OllamaClient(model="qwen3:8b")
    
    frontend = AssistantAgent(
        name="前端助手",
        model_client=client,
        system_message="你是前端开发专家，擅长 HTML、CSS、JavaScript。简洁回复。"
    )
    
    backend = AssistantAgent(
        name="后端助手",
        model_client=client,
        system_message="你是后端开发专家，擅长 Python、API设计。简洁回复。"
    )
    
    group_chat = RoundRobinGroupChat(
        [frontend, backend],
        max_turns=10
    )
    
    print("\n" + "=" * 60)
    print("测试多助手团队...")
    print("=" * 60)
    
    async for message in group_chat.run_stream(task="前端助手设计一个登录页面，后端助手设计对应的登录API，完成后说'完成'"):
        if hasattr(message, 'content'):
            print(f"\n[{message.source}]:")
            print(message.content)
    
    await client.close()


# ==================== 主程序 ====================

async def main():
    print("=" * 60)
    print("   AutoGen 多助手系统")
    print("   使用 Ollama qwen3:8b")
    print("=" * 60)
    print()
    print("1. 测试单个助手")
    print("2. 测试前端助手")
    print("3. 测试多助手团队")
    print("0. 退出")
    print()
    
    choice = input("选择: ").strip()
    
    if choice == "1":
        await simple_test()
    elif choice == "2":
        await frontend_test()
    elif choice == "3":
        await team_test()
    elif choice == "0":
        print("再见!")
    else:
        print("无效选择")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--simple":
            asyncio.run(simple_test())
        elif sys.argv[1] == "--frontend":
            asyncio.run(frontend_test())
        elif sys.argv[1] == "--team":
            asyncio.run(team_test())
        else:
            print("用法: python autogen_simple.py [--simple|--frontend|--team]")
    else:
        asyncio.run(main())
