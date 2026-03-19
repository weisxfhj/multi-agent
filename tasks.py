"""
任务系统
任务分配、状态跟踪、进度报告
"""

import uuid
from datetime import datetime
from typing import List, Optional, Dict
from enum import Enum
from dataclasses import dataclass, field, asdict
import json


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"      # 待处理
    IN_PROGRESS = "progress" # 进行中
    BLOCKED = "blocked"      # 阻塞
    REVIEW = "review"        # 待审核
    DONE = "done"           # 已完成
    CANCELLED = "cancelled" # 已取消


class TaskPriority(Enum):
    """优先级"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    URGENT = 4


@dataclass
class Task:
    """任务"""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    title: str = ""
    description: str = ""
    assignee: str = ""  # 分配给谁
    creator: str = ""   # 创建者
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    depends_on: List[str] = field(default_factory=list)  # 依赖的任务
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
    completed_at: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    subtasks: List[str] = field(default_factory=list)  # 子任务ID列表
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'assignee': self.assignee,
            'creator': self.creator,
            'status': self.status.value,
            'priority': self.priority.value,
            'depends_on': self.depends_on,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'completed_at': self.completed_at,
            'tags': self.tags,
            'subtasks': self.subtasks
        }
    
    @classmethod
    def from_dict(cls, data: dict):
        data = data.copy()
        data['status'] = TaskStatus(data.get('status', 'pending'))
        data['priority'] = TaskPriority(data.get('priority', 2))
        return cls(**data)


class TaskManager:
    """任务管理器"""
    
    def __init__(self):
        self.tasks: Dict[str, Task] = {}
        self.listeners: List[callable] = []
        
    def create_task(
        self,
        title: str,
        description: str = "",
        assignee: str = "",
        creator: str = "system",
        priority: TaskPriority = TaskPriority.MEDIUM,
        tags: List[str] = None
    ) -> Task:
        """创建任务"""
        task = Task(
            title=title,
            description=description,
            assignee=assignee,
            creator=creator,
            priority=priority,
            tags=tags or []
        )
        self.tasks[task.id] = task
        self._notify('create', task)
        return task
    
    def get_task(self, task_id: str) -> Optional[Task]:
        """获取任务"""
        return self.tasks.get(task_id)
    
    def update_task(self, task_id: str, **kwargs) -> Optional[Task]:
        """更新任务"""
        task = self.tasks.get(task_id)
        if not task:
            return None
        
        for key, value in kwargs.items():
            if hasattr(task, key):
                # 处理枚举类型
                if key == 'status' and isinstance(value, str):
                    setattr(task, key, TaskStatus(value))
                elif key == 'priority' and isinstance(value, int):
                    setattr(task, key, TaskPriority(value))
                else:
                    setattr(task, key, value)
        
        task.updated_at = datetime.now().isoformat()
        self._notify('update', task)
        return task
    
    def assign_task(self, task_id: str, assignee: str) -> Optional[Task]:
        """分配任务"""
        return self.update_task(task_id, assignee=assignee)
    
    def start_task(self, task_id: str) -> Optional[Task]:
        """开始任务"""
        return self.update_task(task_id, status=TaskStatus.IN_PROGRESS)
    
    def complete_task(self, task_id: str) -> Optional[Task]:
        """完成任务"""
        task = self.update_task(
            task_id, 
            status=TaskStatus.DONE,
            completed_at=datetime.now().isoformat()
        )
        # 检查依赖此任务的其他任务
        self._check_blocked_tasks(task_id)
        return task
    
    def block_task(self, task_id: str, reason: str = "") -> Optional[Task]:
        """阻塞任务"""
        return self.update_task(task_id, status=TaskStatus.BLOCKED)
    
    def cancel_task(self, task_id: str) -> Optional[Task]:
        """取消任务"""
        return self.update_task(task_id, status=TaskStatus.CANCELLED)
    
    def delete_task(self, task_id: str) -> bool:
        """删除任务"""
        if task_id in self.tasks:
            del self.tasks[task_id]
            self._notify('delete', {'id': task_id})
            return True
        return False
    
    def get_tasks_by_assignee(self, assignee: str) -> List[Task]:
        """获取某人的任务"""
        return [t for t in self.tasks.values() if t.assignee == assignee]
    
    def get_tasks_by_status(self, status: TaskStatus) -> List[Task]:
        """获取某状态的任务"""
        return [t for t in self.tasks.values() if t.status == status]
    
    def get_tasks_by_tag(self, tag: str) -> List[Task]:
        """获取某标签的任务"""
        return [t for t in self.tasks.values() if tag in t.tags]
    
    def get_pending_tasks(self) -> List[Task]:
        """获取待处理任务"""
        return self.get_tasks_by_status(TaskStatus.PENDING)
    
    def get_in_progress_tasks(self) -> List[Task]:
        """获取进行中任务"""
        return [t for t in self.tasks.values() if t.status == TaskStatus.IN_PROGRESS]
    
    def get_my_tasks(self, agent_id: str) -> List[Task]:
        """获取分配给我的任务"""
        return [t for t in self.tasks.values() 
                if t.assignee == agent_id and t.status != TaskStatus.DONE]
    
    def _check_blocked_tasks(self, completed_task_id: str):
        """检查被阻塞的任务"""
        for task in self.tasks.values():
            if completed_task_id in task.depends_on:
                # 检查是否还有其他阻塞任务
                blocked = False
                for dep_id in task.depends_on:
                    dep_task = self.tasks.get(dep_id)
                    if dep_task and dep_task.status != TaskStatus.DONE:
                        blocked = True
                        break
                
                if not blocked and task.status == TaskStatus.BLOCKED:
                    self.update_task(task.id, status=TaskStatus.PENDING)
    
    def on_change(self, listener: callable):
        """注册变更监听器"""
        self.listeners.append(listener)
    
    def _notify(self, event: str, task: Task):
        """通知变更"""
        for listener in self.listeners:
            try:
                listener(event, task)
            except:
                pass
    
    def to_json(self) -> str:
        """导出为JSON"""
        return json.dumps({
            'tasks': [t.to_dict() for t in self.tasks.values()]
        }, indent=2)
    
    def from_json(self, data: str):
        """从JSON导入"""
        obj = json.loads(data)
        for t_data in obj.get('tasks', []):
            task = Task.from_dict(t_data)
            self.tasks[task.id] = task
    
    def get_stats(self) -> dict:
        """获取统计"""
        stats = {
            'total': len(self.tasks),
            'pending': 0,
            'in_progress': 0,
            'blocked': 0,
            'review': 0,
            'done': 0,
            'by_assignee': {},
            'by_priority': {1: 0, 2: 0, 3: 0, 4: 0}
        }
        
        for task in self.tasks.values():
            status = task.status.value
            stats[status] = stats.get(status, 0) + 1
            stats['by_priority'][task.priority.value] += 1
            
            if task.assignee:
                stats['by_assignee'][task.assignee] = stats['by_assignee'].get(task.assignee, 0) + 1
        
        return stats


# 任务模板
TASK_TEMPLATES = {
    'feature': {
        'title': '新功能开发',
        'description': '实现一个新的功能模块',
        'tags': ['feature']
    },
    'bugfix': {
        'title': 'Bug修复',
        'description': '修复一个已知的bug',
        'tags': ['bug']
    },
    'refactor': {
        'title': '代码重构',
        'description': '重构现有代码，提高可维护性',
        'tags': ['refactor']
    },
    'test': {
        'title': '编写测试',
        'description': '为功能编写单元测试或集成测试',
        'tags': ['test']
    },
    'deploy': {
        'title': '部署发布',
        'description': '将代码部署到生产环境',
        'tags': ['deploy']
    }
}


# 使用示例
if __name__ == "__main__":
    tm = TaskManager()
    
    # 创建任务
    task1 = tm.create_task(
        title="实现用户登录功能",
        description="前端登录页面 + 后端API",
        assignee="frontend",
        creator="pm",
        priority=TaskPriority.HIGH,
        tags=["feature", "login"]
    )
    
    task2 = tm.create_task(
        title="设计用户表结构",
        description="创建用户相关的数据库表",
        assignee="database",
        creator="backend",
        priority=TaskPriority.HIGH,
        tags=["database"]
    )
    
    task3 = tm.create_task(
        title="开发登录API",
        description="实现登录接口",
        assignee="backend",
        creator="frontend",
        tags=["feature", "api"]
    )
    
    # 设置依赖
    task3 = tm.update_task(task3.id, depends_on=[task2.id])
    
    # 更新状态
    tm.start_task(task1.id)
    tm.complete_task(task2.id)
    
    # 查看统计
    print(json.dumps(tm.get_stats(), indent=2))
