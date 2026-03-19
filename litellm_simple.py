"""
多助手系统 - 直接用 litellm
支持 Ollama qwen3:8b
"""

import asyncio
import litellm
from litellm import acompletion

# ==================== 配置 ====================

litellm.api_base = "http://localhost:11434"
litellm.api_key = "ollama"
litellm.model = "ollama/qwen3:8b"

# ==================== 助手类 ====================

class Assistant:
    """AI 助手"""
    
    def __init__(self, name: str, role: str, system_prompt: str):
        self.name = name
        self.role = role
        self.system_prompt = system_prompt
        self.messages = []
    
    async def think(self, user_message: str) -> str:
        """思考并回复"""
        messages = [
            {"role": "system", "content": self.system_prompt}
        ] + self.messages + [
            {"role": "user", "content": user_message}
        ]
        
        try:
            response = await acompletion(
                model="ollama/qwen3:8b",
                messages=messages,
                api_base="http://localhost:11434"
            )
            reply = response['choices'][0]['message']['content']
            
            # 保存对话历史
            self.messages.append({"role": "user", "content": user_message})
            self.messages.append({"role": "assistant", "content": reply})
            
            return reply
        except Exception as e:
            return f"错误: {e}"


# ==================== 创建助手 ====================

def create_assistants():
    """创建助手团队"""
    assistants = {}
    
    assistants['frontend'] = Assistant(
        name="前端助手",
        role="前端开发",
        system_prompt="""你是一个资深前端开发专家，擅长 HTML、CSS、JavaScript、React、Vue。
你的职责：
- 开发用户界面和页面组件
- 实现交互效果
- 确保响应式设计

回复风格：简洁，用代码示例说明。"""
    )
    
    assistants['backend'] = Assistant(
        name="后端助手",
        role="后端开发",
        system_prompt="""你是一个资深后端开发专家，擅长 Python、Node.js、API开发。
你的职责：
- 设计数据库
- 开发 API
- 实现业务逻辑

回复风格：简洁专业，注重性能和安全。"""
    )
    
    assistants['tester'] = Assistant(
        name="测试助手",
        role="测试工程",
        system_prompt="""你是一个资深测试工程师。
你的职责：
- 编写测试用例
- 发现和报告 bug
- 验证功能正确性

回复风格：严谨，注重细节。"""
    )
    
    assistants['database'] = Assistant(
        name="数据库助手",
        role="数据库",
        system_prompt="""你是一个资深数据库专家，擅长 MySQL、PostgreSQL。
你的职责：
- 设计数据库表结构
- 优化查询
- 数据迁移

回复风格：严谨，注重数据完整性。"""
    )
    
    return assistants


# ==================== 测试 ====================

async def test_single():
    """测试单个助手"""
    print("=" * 60)
    print("测试单个助手 - Ollama qwen3:8b")
    print("=" * 60)
    print()
    
    assistant = Assistant(
        name="AI助手",
        role="通用助手",
        system_prompt="你是一个友好的AI助手，用中文回答问题。"
    )
    
    print("提问: 你好，介绍一下你自己")
    print()
    
    reply = await assistant.think("你好，介绍一下你自己")
    print(f"回复:\n{reply}")
    print()


async def test_frontend():
    """测试前端助手"""
    print("=" * 60)
    print("测试前端助手")
    print("=" * 60)
    print()
    
    assistant = Assistant(
        name="前端助手",
        role="前端开发",
        system_prompt="你是一个资深前端开发专家，擅长 HTML、CSS、JavaScript。简洁回复，用代码示例。"
    )
    
    print("提问: 用 HTML 和 CSS 写一个登录页面")
    print()
    
    reply = await assistant.think("用 HTML 和 CSS 写一个简单的登录页面，包含用户名和密码输入框")
    print(f"回复:\n{reply}")
    print()


async def test_team():
    """测试多助手协作"""
    print("=" * 60)
    print("测试多助手团队协作")
    print("=" * 60)
    print()
    
    assistants = create_assistants()
    
    # 前端助手设计页面
    print("【前端助手】设计登录页面...")
    frontend_reply = await assistants['frontend'].think(
        "设计一个登录页面，需要包含用户名、密码输入框和登录按钮，用 HTML 实现"
    )
    print(f"\n前端助手:\n{frontend_reply[:500]}...")
    
    # 后端助手设计 API
    print("\n\n【后端助手】设计登录 API...")
    backend_reply = await assistants['backend'].think(
        "设计一个用户登录的 Python Flask API，包含 JWT 认证"
    )
    print(f"\n后端助手:\n{backend_reply[:500]}...")
    
    # 测试助手评审
    print("\n\n【测试助手】评审代码...")
    tester_reply = await assistants['tester'].think(
        f"评审以下代码，找出潜在问题：\n{frontend_reply[:300]}\n{backend_reply[:300]}"
    )
    print(f"\n测试助手:\n{tester_reply[:300]}...")


# ==================== 主程序 ====================

async def main():
    print("=" * 60)
    print("   多助手系统")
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
        await test_single()
    elif choice == "2":
        await test_frontend()
    elif choice == "3":
        await test_team()
    elif choice == "0":
        print("再见!")
    else:
        print("无效选择")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--single":
            asyncio.run(test_single())
        elif sys.argv[1] == "--frontend":
            asyncio.run(test_frontend())
        elif sys.argv[1] == "--team":
            asyncio.run(test_team())
        else:
            print("用法: python litellm_simple.py [--single|--frontend|--team]")
    else:
        asyncio.run(main())
