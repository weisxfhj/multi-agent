"""
多助手系统完整版 v3
集成了所有功能：
- Ollama qwen3:8b AI
- 代码执行
- Git 操作
- 任务管理
- 网络通信
"""

import asyncio
import websockets
import json
import os
import subprocess
import shutil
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

# ==================== 工具类 ====================

class GitManager:
    """Git 管理"""
    
    def __init__(self, work_dir: str = "agent_workspace"):
        self.work_dir = work_dir
        os.makedirs(work_dir, exist_ok=True)
    
    def _run(self, cmd: str, cwd: str = None) -> dict:
        try:
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60, cwd=cwd or self.work_dir)
            return {"success": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def clone(self, repo_url: str, name: str = None) -> dict:
        if not name:
            name = repo_url.split("/")[-1].replace(".git", "")
        path = os.path.join(self.work_dir, name)
        if os.path.exists(path):
            shutil.rmtree(path)
        result = self._run(f"git clone {repo_url}", cwd=self.work_dir)
        return result
    
    def write_file(self, path: str, content: str) -> dict:
        try:
            full_path = os.path.join(self.work_dir, path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            return {"success": True, "path": full_path}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def add_commit_push(self, message: str, branch: str = None) -> dict:
        self._run("git add .")
        r = self._run(f'git commit -m "{message}"')
        if r["success"] and branch:
            self._run(f"git push origin {branch}")
        return r


class CodeExecutor:
    """代码执行器"""
    
    def __init__(self, work_dir: str = "agent_workspace"):
        self.work_dir = work_dir
        os.makedirs(work_dir, exist_ok=True)
    
    def run_python(self, code: str) -> dict:
        try:
            r = subprocess.run(["python", "-c", code], capture_output=True, text=True, timeout=30, cwd=self.work_dir)
            return {"success": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def run_bash(self, cmd: str) -> dict:
        try:
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=60, cwd=self.work_dir)
            return {"success": r.returncode == 0, "stdout": r.stdout, "stderr": r.stderr}
        except Exception as e:
            return {"success": False, "error": str(e)}


# ==================== AI 助手 ====================

class AIAgent:
    """AI 助手"""
    
    def __init__(self, name: str, role: str, system: str, tools: dict = None):
        self.name = name
        self.role = role
        self.system = system
        self.tools = tools or {}
        self.messages = []
        self.ws = None
        self.agent_id = f"{name}_{uuid.uuid4().hex[:8]}"
    
    async def think(self, msg: str) -> str:
        messages = [{"role": "system", "content": self.system}] + self.messages + [{"role": "user", "content": msg}]
        try:
            resp = await acompletion(model="ollama/qwen3:8b", messages=messages, api_base="http://localhost:11434")
            reply = resp['choices'][0]['message']['content']
            self.messages.extend([{"role": "user", "content": msg}, {"role": "assistant", "content": reply}])
            return reply
        except Exception as e:
            return f"思考出错: {e}"
    
    async def execute_task(self, task: str) -> str:
        """执行任务"""
        result = await self.think(task)
        
        # 提取并执行代码
        if "```python" in result:
            start = result.find("```python") + 9
            end = result.find("```", start)
            code = result[start:end].strip()
            if code and self.tools.get("executor"):
                exec_result = self.tools["executor"].run_python(code)
                if exec_result["success"]:
                    result += f"\n\n✅ 代码执行成功:\n{exec_result['stdout']}"
                else:
                    result += f"\n\n❌ 代码执行失败:\n{exec_result.get('stderr', '')}"
        
        return result
    
    async def connect(self, url: str):
        """连接协调服务器"""
        try:
            async with websockets.connect(url) as ws:
                await ws.send(json.dumps({"name": self.name, "role": self.role}))
                print(f"[{self.name}] 已连接")
                self.ws = ws
                async for msg in ws:
                    data = json.loads(msg)
                    await self.handle_msg(data)
        except Exception as e:
            print(f"[{self.name}] 连接失败: {e}")
    
    async def handle_msg(self, msg: dict):
        """处理消息"""
        content = msg.get("content", "")
        sender = msg.get("from_name", "")
        is_mentioned = f"@{self.name}" in content or "@all" in content
        
        if is_mentioned or msg.get("type") == "task":
            reply = await self.execute_task(content)
            if self.ws:
                await self.ws.send(json.dumps({
                    "type": "message",
                    "content": f"@{sender} {reply}",
                    "to": msg.get("from")
                }))


# ==================== 创建助手 ====================

def create_team(tools: dict = None) -> Dict[str, AIAgent]:
    agents = {}
    
    agents["frontend"] = AIAgent(
        name="前端助手",
        role="前端开发",
        system="""你是资深前端开发专家，擅长 HTML、CSS、JavaScript、React。
可以生成代码并执行验证。回复简洁专业。""",
        tools=tools
    )
    
    agents["backend"] = AIAgent(
        name="后端助手",
        role="后端开发",
        system="""你是资深后端开发专家，擅长 Python、Flask、API设计。
可以生成代码并执行验证。回复简洁专业。""",
        tools=tools
    )
    
    agents["tester"] = AIAgent(
        name="测试助手",
        role="测试工程",
        system="""你是资深测试工程师。
可以生成测试代码并执行，发现bug。回复严谨专业。""",
        tools=tools
    )
    
    agents["database"] = AIAgent(
        name="数据库助手",
        role="数据库",
        system="""你是资深数据库专家，擅长 MySQL、PostgreSQL。
可以设计数据库表。回复严谨专业。""",
        tools=tools
    )
    
    agents["devops"] = AIAgent(
        name="运维助手",
        role="DevOps",
        system="""你是资深运维工程师，擅长 Docker、CI/CD、部署。
可以编写部署脚本。回复简洁专业。""",
        tools=tools
    )
    
    return agents


# ==================== 演示 ====================

async def demo_full():
    """完整功能演示"""
    print("=" * 60)
    print("   多助手系统完整版 v3")
    print("   Ollama qwen3:8b + Git + 代码执行")
    print("=" * 60)
    print()
    
    # 初始化工具
    executor = CodeExecutor()
    git = GitManager()
    tools = {"executor": executor, "git": git}
    
    # 创建助手
    agents = create_team(tools)
    
    # 演示1：前端助手生成并执行代码
    print("【演示1】前端助手 - 生成登录页面")
    print("-" * 40)
    result = await agents["frontend"].execute_task(
        "用 HTML 和 CSS 写一个登录页面，然后用 Python 打印页面内容验证"
    )
    print(result[:600])
    print()
    
    # 演示2：后端助手生成 API
    print("【演示2】后端助手 - 设计 API")
    print("-" * 40)
    result = await agents["backend"].execute_task(
        "设计一个用户管理的 Flask API，包含增删改查"
    )
    print(result[:500])
    print()
    
    # 演示3：测试助手
    print("【演示3】测试助手 - 代码测试")
    print("-" * 40)
    result = await agents["tester"].execute_task(
        "测试这个函数：def add(a,b): return a+b，请执行一些测试用例"
    )
    print(result[:400])
    print()
    
    # 演示4：保存代码到文件
    print("【演示4】保存代码到文件")
    print("-" * 40)
    code = '''
"""
这是一个简单的计算器
"""
class Calculator:
    def add(self, a, b):
        return a + b
    def subtract(self, a, b):
        return a - b

if __name__ == "__main__":
    calc = Calculator()
    print(f"1 + 2 = {calc.add(1, 2)}")
    print(f"5 - 3 = {calc.subtract(5, 3)}")
'''
    result = git.write_file("calculator.py", code)
    if result["success"]:
        print(f"✅ 已保存到: {result['path']}")
        # 执行文件
        print("\n执行文件:")
        exec_result = executor.run_python(code)
        if exec_result["success"]:
            print(exec_result["stdout"])
    print()
    
    # 演示5：Git 操作
    print("【演示5】Git 操作")
    print("-" * 40)
    status = git._run("git status")
    print(f"Git 状态: {'正常' if status['success'] else '异常'}")
    log = git._run("git log --oneline -3")
    if log["success"]:
        print("最近提交:")
        for line in log["stdout"].strip().split("\n")[:3]:
            print(f"  {line}")
    print()
    
    print("=" * 60)
    print("演示完成！")
    print("=" * 60)


async def demo_team():
    """团队协作演示"""
    print("=" * 60)
    print("   团队协作演示")
    print("=" * 60)
    print()
    
    executor = CodeExecutor()
    agents = create_team({"executor": executor})
    
    # 前端设计页面
    print("【前端助手】设计登录页面...")
    frontend_result = await agents["frontend"].execute_task(
        "设计一个登录页面 HTML，包含用户名、密码输入框和登录按钮，返回完整代码"
    )
    print(f"完成 ({len(frontend_result)} 字符)")
    print()
    
    # 后端设计 API
    print("【后端助手】设计登录 API...")
    backend_result = await agents["backend"].execute_task(
        "设计 Flask 登录 API，包含 JWT 认证，返回完整代码"
    )
    print(f"完成 ({len(backend_result)} 字符)")
    print()
    
    # 测试助手评审
    print("【测试助手】代码评审...")
    review_result = await agents["tester"].execute_task(
        f"评审以下代码，找出潜在问题：\n{frontend_result[:200]}\n{backend_result[:200]}"
    )
    print(f"评审完成:\n{review_result[:300]}")
    print()
    
    # 数据库助手设计表
    print("【数据库助手】设计用户表...")
    db_result = await agents["database"].execute_task(
        "设计用户表，包含用户名、密码、邮箱、注册时间等字段，SQL 语句"
    )
    print(f"完成:\n{db_result[:300]}")
    print()
    
    print("=" * 60)
    print("团队协作演示完成！")
    print("=" * 60)


# ==================== 主程序 ====================

async def main():
    print("=" * 60)
    print("   多助手系统完整版 v3")
    print("   Ollama qwen3:8b")
    print("=" * 60)
    print()
    print("1. 完整功能演示（代码执行 + Git）")
    print("2. 团队协作演示")
    print("0. 退出")
    print()
    
    choice = input("选择: ").strip()
    
    if choice == "1":
        await demo_full()
    elif choice == "2":
        await demo_team()
    elif choice == "0":
        print("再见!")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        if sys.argv[1] == "--full":
            asyncio.run(demo_full())
        elif sys.argv[1] == "--team":
            asyncio.run(demo_team())
        else:
            print("用法: python multi_agent_v3.py [--full|--team]")
    else:
        asyncio.run(main())
