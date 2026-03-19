"""
多助手系统扩展版 v2
- Ollama qwen3:8b 驱动
- 网络通信（WebSocket）
- 代码执行
- 任务系统
"""

import asyncio
import websockets
import json
import httpx
import subprocess
import os
import uuid
from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum

import litellm
from litellm import acompletion

# ==================== 配置 ====================

litellm.api_base = "http://localhost:11434"
litellm.api_key = "ollama"
litellm.model = "ollama/qwen3:8b"

COORDINATOR_URL = "ws://localhost:8000/ws"  # 本地或 ngrok 地址

# ==================== 任务系统 ====================

class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "progress"
    DONE = "done"
    FAILED = "failed"

@dataclass
class Task:
    id: str
    title: str
    description: str
    assignee: str
    creator: str
    status: TaskStatus = TaskStatus.PENDING
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None
    result: Optional[str] = None

class TaskManager:
    def __init__(self):
        self.tasks: Dict[str, Task] = {}
    
    def create_task(self, title: str, assignee: str, creator: str = "user") -> Task:
        task = Task(
            id=str(uuid.uuid4())[:8],
            title=title,
            description="",
            assignee=assignee,
            creator=creator
        )
        self.tasks[task.id] = task
        return task
    
    def get_task(self, task_id: str) -> Optional[Task]:
        return self.tasks.get(task_id)
    
    def update_status(self, task_id: str, status: TaskStatus, result: str = None):
        if task_id in self.tasks:
            self.tasks[task_id].status = status
            if result:
                self.tasks[task_id].result = result
            if status == TaskStatus.DONE:
                self.tasks[task_id].completed_at = datetime.now().isoformat()

# ==================== 代码执行器 ====================

class CodeExecutor:
    """执行代码"""
    
    def __init__(self, work_dir: str = "agent_workspace"):
        self.work_dir = work_dir
        os.makedirs(work_dir, exist_ok=True)
    
    def execute_python(self, code: str) -> dict:
        """执行 Python 代码"""
        try:
            result = subprocess.run(
                ["python", "-c", code],
                capture_output=True,
                text=True,
                timeout=30,
                cwd=self.work_dir
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "执行超时（30秒）"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def execute_bash(self, command: str) -> dict:
        """执行 Bash 命令"""
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=60,
                cwd=self.work_dir
            )
            return {
                "success": result.returncode == 0,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "returncode": result.returncode
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

# ==================== AI 助手 ====================

class AIAgent:
    """AI 助手"""
    
    def __init__(
        self,
        name: str,
        role: str,
        system_prompt: str,
        coordinator_url: str = None,
        executor: CodeExecutor = None,
        task_manager: TaskManager = None
    ):
        self.name = name
        self.role = role
        self.system_prompt = system_prompt
        self.coordinator_url = coordinator_url
        self.executor = executor or CodeExecutor()
        self.task_manager = task_manager or TaskManager()
        self.messages = []
        self.websocket = None
        self.running = False
        self.agent_id = f"{name}_{uuid.uuid4().hex[:8]}"
    
    async def think(self, user_message: str, context: List[dict] = None) -> str:
        """AI 思考"""
        messages = [{"role": "system", "content": self.system_prompt}]
        
        # 添加对话历史
        messages.extend(self.messages)
        
        # 添加上下文
        if context:
            for ctx in context:
                messages.append(ctx)
        
        # 添加用户消息
        messages.append({"role": "user", "content": user_message})
        
        try:
            response = await acompletion(
                model="ollama/qwen3:8b",
                messages=messages,
                api_base="http://localhost:11434"
            )
            reply = response['choices'][0]['message']['content']
            
            self.messages.append({"role": "user", "content": user_message})
            self.messages.append({"role": "assistant", "content": reply})
            
            return reply
        except Exception as e:
            return f"思考出错: {e}"
    
    async def connect_coordinator(self):
        """连接到协调服务器"""
        if not self.coordinator_url:
            return
        
        try:
            async with websockets.connect(self.coordinator_url) as ws:
                await ws.send(json.dumps({
                    "name": self.name,
                    "role": self.role
                }))
                
                # 接收欢迎消息
                welcome = await ws.recv()
                print(f"[{self.name}] 已连接协调服务器")
                
                self.websocket = ws
                self.running = True
                
                # 消息循环
                async for msg in ws:
                    data = json.loads(msg)
                    await self.handle_message(data)
                    
        except Exception as e:
            print(f"[{self.name}] 连接失败: {e}")
    
    async def handle_message(self, msg: dict):
        """处理消息"""
        msg_type = msg.get("type")
        content = msg.get("content", "")
        sender = msg.get("from_name", "Unknown")
        
        # 检查是否@我
        is_mentioned = f"@{self.name}" in content or "@all" in content
        is_direct = msg.get("to") == self.agent_id
        
        if is_mentioned or is_direct or msg_type == "task":
            # 智能回复
            if "执行代码" in content or "run code" in content.lower():
                reply = await self.handle_code_task(content)
            elif "完成任务" in content:
                reply = await self.handle_task_complete(content)
            else:
                reply = await self.think(content)
            
            # 发送回复
            if self.websocket:
                await self.websocket.send(json.dumps({
                    "type": "message",
                    "content": f"@{sender} {reply}",
                    "to": msg.get("from")
                }))
    
    async def handle_code_task(self, content: str) -> str:
        """处理代码任务"""
        # 提取代码（简化版）
        if "```python" in content:
            start = content.find("```python") + 9
            end = content.find("```", start)
            code = content[start:end].strip()
        else:
            # 让AI生成代码
            code = await self.think(
                f"{content}\n\n请只返回需要执行的Python代码，用```python包裹，不要其他解释。"
            )
            if "```python" in code:
                start = code.find("```python") + 9
                end = code.find("```", start)
                code = code[start:end].strip()
        
        if code:
            result = self.executor.execute_python(code)
            if result["success"]:
                return f"代码执行成功！\n输出:\n{result['stdout']}"
            else:
                return f"代码执行失败:\n{result.get('stderr', result.get('error'))}"
        return "没有找到可执行的代码"
    
    async def handle_task_complete(self, content: str) -> str:
        """完成任务"""
        return f"[{self.name}] 任务处理完成！"
    
    async def run_task(self, task_description: str) -> str:
        """运行任务"""
        reply = await self.think(task_description)
        return reply


# ==================== 创建助手 ====================

def create_agents(
    coordinator_url: str = None,
    executor: CodeExecutor = None,
    task_manager: TaskManager = None
) -> Dict[str, AIAgent]:
    """创建助手团队"""
    agents = {}
    
    agents["frontend"] = AIAgent(
        name="前端助手",
        role="前端开发",
        system_prompt="""你是一个资深前端开发专家，擅长 HTML、CSS、JavaScript、React、Vue。

你的职责：
- 开发用户界面和页面组件
- 实现交互效果和动画
- 确保响应式设计和移动端适配

当你收到代码任务时，可以执行代码来验证。

回复风格：简洁，用代码示例说明。""",
        coordinator_url=coordinator_url,
        executor=executor,
        task_manager=task_manager
    )
    
    agents["backend"] = AIAgent(
        name="后端助手",
        role="后端开发",
        system_prompt="""你是一个资深后端开发专家，擅长 Python、Node.js、API开发。

你的职责：
- 设计数据库表结构
- 开发 RESTful API
- 实现业务逻辑
- 编写接口文档

当你收到代码任务时，可以执行代码来验证。

回复风格：简洁专业，注重性能和安全性。""",
        coordinator_url=coordinator_url,
        executor=executor,
        task_manager=task_manager
    )
    
    agents["tester"] = AIAgent(
        name="测试助手",
        role="测试工程",
        system_prompt="""你是一个资深测试工程师。

你的职责：
- 编写单元测试和集成测试
- 发现和报告 bug
- 验证功能正确性

你可以执行代码来测试。

回复风格：严谨，注重细节，用数据说话。""",
        coordinator_url=coordinator_url,
        executor=executor,
        task_manager=task_manager
    )
    
    agents["database"] = AIAgent(
        name="数据库助手",
        role="数据库",
        system_prompt="""你是一个资深数据库专家，擅长 MySQL、PostgreSQL。

你的职责：
- 设计高效的数据库表结构
- 优化 SQL 查询性能
- 管理数据迁移

回复风格：严谨，注重数据完整性。""",
        coordinator_url=coordinator_url,
        executor=executor,
        task_manager=task_manager
    )
    
    return agents


# ==================== 演示函数 ====================

async def demo_local():
    """本地演示（不连接网络）"""
    print("=" * 60)
    print("   多助手系统扩展版 - 本地演示")
    print("   Ollama qwen3:8b")
    print("=" * 60)
    print()
    
    executor = CodeExecutor()
    task_manager = TaskManager()
    agents = create_agents(executor=executor, task_manager=task_manager)
    
    # 演示：前端助手生成代码并执行
    print("【演示1】前端助手生成并执行代码")
    print("-" * 40)
    
    result = await agents["frontend"].think(
        """写一个 Python 函数计算斐波那契数列，
        然后执行它计算前10个数。
        只返回代码，用```python包裹。"""
    )
    print(f"前端助手回复:\n{result[:500]}...")
    
    # 提取并执行代码
    if "```python" in result:
        start = result.find("```python") + 9
        end = result.find("```", start)
        code = result[start:end].strip()
        print(f"\n执行代码:\n{code}")
        exec_result = executor.execute_python(code)
        print(f"\n执行结果: {'成功' if exec_result['success'] else '失败'}")
        if exec_result.get("stdout"):
            print(f"输出: {exec_result['stdout']}")
        if exec_result.get("stderr"):
            print(f"错误: {exec_result['stderr']}")
    
    print()
    print("【演示2】测试助手代码评审")
    print("-" * 40)
    
    test_code = """
def add(a, b):
    return a + b

print(add(1, 2))
"""
    review = await agents["tester"].think(f"评审以下Python代码:\n{test_code}")
    print(f"测试助手评审:\n{review[:300]}...")
    
    print()
    print("【演示3】后端助手设计API")
    print("-" * 40)
    
    api_design = await agents["backend"].think("设计一个用户注册和登录的 Flask API")
    print(f"后端助手设计:\n{api_design[:400]}...")
    
    print()
    print("=" * 60)
    print("演示完成！")
    print("=" * 60)


async def demo_network():
    """网络演示（连接协调服务器）"""
    print("=" * 60)
    print("   多助手系统 - 网络模式")
    print("=" * 60)
    print()
    
    agents = create_agents(coordinator_url=COORDINATOR_URL)
    
    print("助手将连接到协调服务器...")
    print("使用 @前端助手 @后端助手 等来触发响应")
    print()
    
    # 并行运行所有助手
    tasks = [agent.connect_coordinator() for agent in agents.values()]
    await asyncio.gather(*tasks)


# ==================== 主程序 ====================

async def main():
    print("=" * 60)
    print("   多助手系统扩展版 v2")
    print("   Ollama qwen3:8b")
    print("=" * 60)
    print()
    print("功能:")
    print("  1. 本地演示 - 不连接网络，直接测试")
    print("  2. 网络模式 - 连接协调服务器（需要先启动coordinator）")
    print("  3. 单助手测试 - 测试单个助手")
    print("  0. 退出")
    print()
    
    choice = input("选择: ").strip()
    
    if choice == "1":
        await demo_local()
    elif choice == "2":
        url = input(f"协调服务器地址 (直接回车使用 {COORDINATOR_URL}): ").strip()
        if url:
            for agent in create_agents().values():
                agent.coordinator_url = url
        await demo_network()
    elif choice == "3":
        agents = create_agents()
        agent = agents["frontend"]
        result = await agent.think("介绍一下你自己")
        print(result)
    elif choice == "0":
        print("再见!")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--local":
            asyncio.run(demo_local())
        elif sys.argv[1] == "--network":
            asyncio.run(demo_network())
        else:
            print("用法: python multi_agent_v2.py [--local|--network]")
    else:
        asyncio.run(main())
