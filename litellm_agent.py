"""
AutoGen 多助手系统 - 使用 litellm + Ollama
"""

import asyncio
import litellm
from litellm import acompletion
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat

# ==================== 配置 ====================

# 配置 litellm 使用 Ollama
litellm.api_base = "http://localhost:11434"
litellm.model = "qwen3:8b"
litellm.api_key = "ollama"  # 随便填

# ==================== 模型客户端 ====================

class LiteLLMClient:
    """LiteLLM 模型客户端（用于 AutoGen）"""
    
    def __init__(self):
        self.model_info = {
            "vision": False,
            "function_calling": True,
            "json_output": True,
            "family": "unknown",
        }
    
    async def create(self, messages: list, **kwargs) -> dict:
        """调用 LiteLLM"""
        try:
            response = await acompletion(
                model="ollama/qwen3:8b",
                messages=messages,
                api_base="http://localhost:11434",
            )
            
            return {
                "content": response['choices'][0]['message']['content'],
                "usage": {
                    "prompt_tokens": response['usage']['prompt_tokens'],
                    "completion_tokens": response['usage']['completion_tokens'],
                    "total_tokens": response['usage']['total_tokens']
                }
            }
        except Exception as e:
            return {
                "content": f"错误: {e}",
                "usage": {"total": 0}
            }


# ==================== 测试函数 ====================

async def simple_test():
    """简单测试"""
    print("=" * 60)
    print("AutoGen 多助手测试 - Ollama qwen3:8b")
    print("=" * 60)
    print()
    
    client = LiteLLMClient()
    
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


async def frontend_test():
    """测试前端助手"""
    client = LiteLLMClient()
    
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
    
    await frontend_test()


async def team_test():
    """测试多助手团队"""
    client = LiteLLMClient()
    
    frontend = AssistantAgent(
        name="前端助手",
        model_client=client,
        system_message="你是前端开发专家，擅长 HTML、CSS、JavaScript。简洁回复，用中文。"
    )
    
    backend = AssistantAgent(
        name="后端助手",
        model_client=client,
        system_message="你是后端开发专家，擅长 Python、API设计。简洁回复，用中文。"
    )
    
    group_chat = RoundRobinGroupChat(
        [frontend, backend],
        max_turns=10
    )
    
    print("\n" + "=" * 60)
    print("测试多助手团队...")
    print("=" * 60)
    
    async for message in group_chat.run_stream(
        task="前端助手设计一个登录页面，后端助手设计对应的登录API，完成后说'完成'"
    ):
        if hasattr(message, 'content'):
            print(f"\n[{message.source}]:")
            print(message.content)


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
            print("用法: python litellm_agent.py [--simple|--frontend|--team]")
    else:
        asyncio.run(main())
