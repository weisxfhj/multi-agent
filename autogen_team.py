"""
AutoGen 多助手系统 v2
使用 Ollama (qwen3:8b) + autogen-agentchat 0.7.5
"""

import asyncio
from autogen_agentchat import Team, RoundRobinAgentSelector
from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.ui import Console
from autogen_core.components import ModelClient, ModelInfo
from autogen_core.model_context import BufferedChatCompletionContext
import httpx
import json

# ==================== Ollama 模型客户端 ====================

class OllamaModelClient(ModelClient):
    """Ollama API 客户端"""
    
    def __init__(self, model: str = "qwen3:8b", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=120.0)
    
    async def create(self, messages: list, tools: list = None, **kwargs) -> ModelInfo:
        """调用 Ollama API"""
        # 转换消息格式
        ollama_messages = []
        for msg in messages:
            role = msg.get("type", "user")
            if role == "system":
                role = "system"
            elif role == "assistant":
                role = "assistant"
            else:
                role = "user"
            
            content = msg.get("content", "")
            
            # 处理内容块
            if isinstance(content, list):
                text_parts = []
                for part in content:
                    if isinstance(part, dict):
                        if part.get("type") == "text":
                            text_parts.append(part.get("text", ""))
                        elif part.get("type") == "tool_use":
                            text_parts.append(f"[使用工具: {part.get('name', 'unknown')}]")
                content = "\n".join(text_parts)
            
            ollama_messages.append({"role": role, "content": content})
        
        # 调用 API
        response = await self.client.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model,
                "messages": ollama_messages,
                "stream": False,
                "options": {
                    "temperature": kwargs.get("temperature", 0.7),
                    "num_predict": kwargs.get("max_tokens", 2048)
                }
            }
        )
        
        result = response.json()
        
        return ModelInfo(
            model_id=self.model,
            finish_reason=result.get("done_reason", "stop"),
            content=result.get("message", {}).get("content", ""),
            usage={
                "prompt_tokens": result.get("prompt_eval_count", 0),
                "completion_tokens": result.get("eval_count", 0),
                "total_tokens": result.get("prompt_eval_count", 0) + result.get("eval_count", 0)
            }
        )
    
    async def close(self):
        await self.client.aclose()


# ==================== 创建助手 ====================

def create_team(model_client: OllamaModelClient):
    """创建助手团队"""
    
    # 前端助手
    frontend_agent = AssistantAgent(
        name="前端助手",
        model_client=model_client,
        system_message="""你是一个资深前端开发专家，擅长 React、Vue、HTML、CSS、JavaScript。
你的职责：
- 开发用户界面和页面组件
- 实现交互效果和动画
- 确保响应式设计和移动端适配
- 与后端协作确定 API 接口

回复风格：简洁，专业，用代码示例说明""",
        model_context=BufferedChatCompletionContext(buffer_size=10)
    )
    
    # 后端助手
    backend_agent = AssistantAgent(
        name="后端助手",
        model_client=model_client,
        system_message="""你是一个资深后端开发专家，擅长 Python、Node.js、数据库设计、API开发。
你的职责：
- 设计数据库表结构
- 开发 RESTful API
- 实现业务逻辑
- 编写接口文档

回复风格：简洁，专业，注重性能和安全性""",
        model_context=BufferedChatCompletionContext(buffer_size=10)
    )
    
    # 测试助手
    tester_agent = AssistantAgent(
        name="测试助手",
        model_client=model_client,
        system_message="""你是一个资深测试工程师，擅长各种测试方法和调试。
你的职责：
- 编写单元测试和集成测试
- 发现和报告 bug
- 验证功能正确性

回复风格：严谨，注重细节""",
        model_context=BufferedChatCompletionContext(buffer_size=10)
    )
    
    # 数据库助手
    db_agent = AssistantAgent(
        name="数据库助手",
        model_client=model_client,
        system_message="""你是一个资深数据库专家，擅长 MySQL、PostgreSQL、MongoDB。
你的职责：
- 设计高效的数据库表结构
- 优化 SQL 查询性能
- 管理数据迁移

回复风格：严谨，注重数据完整性""",
        model_context=BufferedChatCompletionContext(buffer_size=10)
    )
    
    # 创建团队
    team = Team(
        agents=[frontend_agent, backend_agent, tester_agent, db_agent],
        model_client=model_client,
        agent_selector=RoundRobinAgentSelector(),
        max_turns=15,
        terminate_when_all_agents_terminated=False
    )
    
    return team


# ==================== 主程序 ====================

async def main():
    print("=" * 60)
    print("   AutoGen 多助手系统 - Ollama qwen3:8b")
    print("=" * 60)
    print()
    print("可用助手:")
    print("  - 前端助手    开发页面和UI")
    print("  - 后端助手    开发API和业务逻辑")
    print("  - 测试助手    测试和调试")
    print("  - 数据库助手  数据库设计")
    print()
    print("=" * 60)
    print()
    
    # 创建模型客户端
    model_client = OllamaModelClient(model="qwen3:8b")
    
    # 创建团队
    team = create_team(model_client)
    
    # 预定义任务
    tasks = {
        "1": ("前端开发", "前端助手", "帮我开发一个用户登录页面，包含用户名密码输入框和登录按钮，使用HTML和CSS"),
        "2": ("后端开发", "后端助手", "帮我设计一个用户登录的API接口，包含JWT认证的Python代码"),
        "3": ("数据库设计", "数据库助手", "帮我设计一个电商系统的用户表结构，包含字段说明"),
        "4": ("全栈开发", None, "帮我设计一个博客系统，包含前端页面、API接口和数据库设计"),
    }
    
    while True:
        print("\n" + "=" * 60)
        print("选择任务:")
        print("  1. 前端开发 - 用户登录页面")
        print("  2. 后端开发 - 登录API")
        print("  3. 数据库设计 - 用户表")
        print("  4. 全栈开发 - 博客系统")
        print("  5. 自定义任务")
        print("  0. 退出")
        print("=" * 60)
        
        choice = input("\n请选择 (0-5): ").strip()
        
        if choice == "0":
            print("再见！")
            break
        
        if choice in tasks:
            task_name, agent_name, task = tasks[choice]
            print(f"\n正在启动 {task_name}...\n")
            
            if agent_name:
                # 指定单个助手
                result = await team.run(task=task, agent=agent_name)
            else:
                # 团队协作
                result = await team.run(task=task)
            
            print("\n" + "=" * 60)
            print("任务完成!")
            print("=" * 60)
            
        elif choice == "5":
            task = input("请输入自定义任务: ").strip()
            if task:
                result = await team.run(task=task)
                print("\n任务完成!")
        else:
            print("无效选择")


async def test_single_agent():
    """测试单个助手"""
    model_client = OllamaModelClient(model="qwen3:8b")
    
    frontend = AssistantAgent(
        name="前端助手",
        model_client=model_client,
        system_message="你是资深前端开发专家，擅长HTML、CSS、JavaScript。简洁回复。",
        model_context=BufferedChatCompletionContext(buffer_size=10)
    )
    
    print("\n测试前端助手...\n")
    result = await frontend.run(task="你好，介绍一下你自己")
    print(result)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        asyncio.run(test_single_agent())
    else:
        asyncio.run(main())
