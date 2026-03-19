"""
Git 集成模块
让助手能够操作 Git 仓库
"""

import subprocess
import os
import shutil
from dataclasses import dataclass
from typing import Optional, List


@dataclass
class GitResult:
    """Git 操作结果"""
    success: bool
    stdout: str
    stderr: str
    returncode: int


class GitManager:
    """Git 管理器"""
    
    def __init__(self, work_dir: str = "git_workspace"):
        self.work_dir = work_dir
        os.makedirs(work_dir, exist_ok=True)
    
    def _run(self, command: str, cwd: str = None) -> GitResult:
        """执行 Git 命令"""
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=60,
                cwd=cwd or self.work_dir
            )
            return GitResult(
                success=result.returncode == 0,
                stdout=result.stdout,
                stderr=result.stderr,
                returncode=result.returncode
            )
        except subprocess.TimeoutExpired:
            return GitResult(False, "", "命令超时", -1)
        except Exception as e:
            return GitResult(False, "", str(e), -1)
    
    def clone(self, repo_url: str, local_name: str = None) -> GitResult:
        """克隆仓库"""
        if local_name is None:
            local_name = repo_url.split("/")[-1].replace(".git", "")
        
        local_path = os.path.join(self.work_dir, local_name)
        
        # 如果已存在，先删除
        if os.path.exists(local_path):
            shutil.rmtree(local_path)
        
        result = self._run(f"git clone {repo_url}", cwd=self.work_dir)
        
        if result.success:
            result.stdout = f"已克隆到: {local_path}"
        
        return result
    
    def pull(self, branch: str = "main") -> GitResult:
        """拉取最新代码"""
        return self._run(f"git pull origin {branch}")
    
    def checkout(self, branch: str, create: bool = False) -> GitResult:
        """切换分支"""
        cmd = f"git checkout {'-b' if create else ''} {branch}"
        return self._run(cmd)
    
    def status(self) -> GitResult:
        """查看状态"""
        return self._run("git status")
    
    def diff(self) -> GitResult:
        """查看变更"""
        return self._run("git diff")
    
    def add(self, files: str = ".") -> GitResult:
        """添加文件到暂存区"""
        return self._run(f"git add {files}")
    
    def commit(self, message: str) -> GitResult:
        """提交"""
        escaped_msg = message.replace('"', '\\"')
        return self._run(f'git commit -m "{escaped_msg}"')
    
    def push(self, branch: str = None, force: bool = False) -> GitResult:
        """推送"""
        cmd = "git push"
        if branch:
            cmd += f" origin {branch}"
        if force:
            cmd += " --force"
        return self._run(cmd)
    
    def branch_list(self) -> GitResult:
        """列出分支"""
        return self._run("git branch -a")
    
    def log(self, count: int = 10) -> GitResult:
        """查看提交历史"""
        return self._run(f"git log --oneline -{count}")
    
    def create_pr(self, title: str, body: str = "") -> GitResult:
        """创建 Pull Request（需要 gh CLI）"""
        cmd = f'gh pr create --title "{title}"'
        if body:
            cmd += f' --body "{body}"'
        return self._run(cmd)


class CodeWriter:
    """代码写入器"""
    
    def __init__(self, base_dir: str = "agent_workspace"):
        self.base_dir = base_dir
        os.makedirs(base_dir, exist_ok=True)
    
    def write_file(self, file_path: str, content: str) -> GitResult:
        """写入文件"""
        try:
            full_path = os.path.join(self.base_dir, file_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            
            with open(full_path, "w", encoding="utf-8") as f:
                f.write(content)
            
            return GitResult(True, f"已写入: {full_path}", "", 0)
        except Exception as e:
            return GitResult(False, "", str(e), -1)
    
    def read_file(self, file_path: str) -> Optional[str]:
        """读取文件"""
        try:
            full_path = os.path.join(self.base_dir, file_path)
            with open(full_path, "r", encoding="utf-8") as f:
                return f.read()
        except:
            return None
    
    def list_files(self, directory: str = "") -> List[str]:
        """列出文件"""
        dir_path = os.path.join(self.base_dir, directory)
        if not os.path.exists(dir_path):
            return []
        
        files = []
        for root, dirs, filenames in os.walk(dir_path):
            for filename in filenames:
                if not filename.startswith('.'):
                    rel_path = os.path.relpath(
                        os.path.join(root, filename),
                        self.base_dir
                    )
                    files.append(rel_path)
        return files


# ==================== 测试 ====================

def test_git():
    """测试 Git 功能"""
    print("=" * 60)
    print("测试 Git 集成")
    print("=" * 60)
    print()
    
    git = GitManager()
    
    # 测试克隆
    print("1. 克隆示例仓库...")
    result = git.clone("https://github.com/octocat/Hello-World.git", "test-repo")
    print(f"   {'✅ 成功' if result.success else '❌ 失败'}")
    if result.stdout:
        print(f"   {result.stdout}")
    if result.stderr and not result.success:
        print(f"   错误: {result.stderr}")
    print()
    
    if result.success:
        # 测试状态
        print("2. 查看状态...")
        result = git.status()
        print(f"   {'✅ 成功' if result.success else '❌ 失败'}")
        print(f"   {result.stdout[:200] if result.stdout else result.stderr}")
        print()
        
        # 查看文件
        print("3. 仓库文件:")
        test_dir = os.path.join(git.work_dir, "test-repo")
        for f in os.listdir(test_dir)[:5]:
            print(f"   - {f}")
        print()


def test_code_writer():
    """测试代码写入"""
    print("=" * 60)
    print("测试代码写入")
    print("=" * 60)
    print()
    
    writer = CodeWriter()
    
    # 写入测试文件
    print("1. 写入测试文件...")
    content = '''"""测试模块"""
import sys

def hello():
    """打招呼"""
    print("Hello from AI Assistant!")

if __name__ == "__main__":
    hello()
'''
    result = writer.write_file("test/hello.py", content)
    print(f"   {'✅ 成功' if result.success else '❌ 失败'}")
    print(f"   {result.stdout}")
    print()
    
    # 读取文件
    print("2. 读取文件...")
    content = writer.read_file("test/hello.py")
    if content:
        print(f"   ✅ 读取成功 ({len(content)} 字符)")
        print(f"   内容预览: {content[:50]}...")
    print()
    
    # 列出文件
    print("3. 列出文件:")
    files = writer.list_files()
    for f in files[:10]:
        print(f"   - {f}")


if __name__ == "__main__":
    test_git()
    print()
    test_code_writer()
