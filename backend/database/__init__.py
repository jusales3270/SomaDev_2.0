from .models import (
    Base, engine, SessionLocal, get_db, init_db,
    Project, Task, ChatMessage, GeneratedFile, ExecutionLog,
    TaskStatus, TaskRepository as _TaskRepository_Base, 
    ProjectContext, CanvasState, TaskQueue
)
import sys
import os
from datetime import datetime

# Import get_current_tenant
# Fix import path if needed
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from middleware.tenant import get_current_tenant

__all__ = [
    "Base", "engine", "SessionLocal", "get_db", "init_db",
    "Project", "Task", "ChatMessage", "GeneratedFile", "ExecutionLog",
    "TaskStatus", "TaskRepository", "ProjectContext", "CanvasState", "TaskQueue"
]

# Override TaskRepository to be Tenant Aware
class TaskRepository:
    def __init__(self, db):
        self.db = db
        self.tenant_id = get_current_tenant()
    
    def create_project(self, name: str, description: str = None) -> Project:
        project = Project(
            name=name, 
            description=description, 
            tenant_id=self.tenant_id
        )
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return project
    
    def get_project(self, project_id: int) -> Project:
        return self.db.query(Project).filter(
            Project.id == project_id,
            Project.tenant_id == self.tenant_id
        ).first()
    
    def get_or_create_default_project(self) -> Project:
        project = self.db.query(Project).filter(
            Project.tenant_id == self.tenant_id
        ).first()
        
        if not project:
            project = self.create_project("Default Project", f"Auto-created project for {self.tenant_id}")
        return project
    
    def create_task(self, project_id: int, title: str, agent: str, description: str = None) -> Task:
        # Verify Project belongs to Tenant
        project = self.get_project(project_id)
        if not project:
            raise ValueError("Project not found or access denied.")

        # Get max order_index for this project
        max_order = self.db.query(Task).filter(
            Task.project_id == project_id,
            Task.tenant_id == self.tenant_id
        ).count()
        
        task = Task(
            project_id=project_id,
            title=title,
            agent=agent,
            description=description,
            order_index=max_order,
            tenant_id=self.tenant_id
        )
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        return task
    
    def get_tasks(self, project_id: int = None):
        query = self.db.query(Task).filter(Task.tenant_id == self.tenant_id)
        if project_id:
            query = query.filter(Task.project_id == project_id)
        return query.order_by(Task.order_index).all()
    
    def get_task(self, task_id: int) -> Task:
        return self.db.query(Task).filter(
            Task.id == task_id,
            Task.tenant_id == self.tenant_id
        ).first()
    
    def update_task_status(self, task_id: int, status: str, result: str = None, error: str = None) -> Task:
        task = self.get_task(task_id)
        if task:
            task.status = status
            task.updated_at = datetime.utcnow()
            if status == TaskStatus.IN_PROGRESS.value:
                task.started_at = datetime.utcnow()
            elif status in [TaskStatus.DONE.value, TaskStatus.FAILED.value]:
                task.completed_at = datetime.utcnow()
            if result:
                task.result = result
            if error:
                task.error = error
            self.db.commit()
            self.db.refresh(task)
        return task
    
    def update_task(self, task_id: int, title: str = None, description: str = None) -> Task:
        task = self.get_task(task_id)
        if task:
            if title:
                task.title = title
            if description:
                task.description = description
            task.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(task)
        return task
    
    def reorder_task(self, task_id: int, new_status: str, new_index: int) -> Task:
        """Handle drag & drop reordering"""
        task = self.get_task(task_id)
        if task:
            # Update status
            task.status = new_status
            task.order_index = new_index
            task.updated_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(task)
        return task
    
    def delete_task(self, task_id: int) -> bool:
        task = self.get_task(task_id)
        if task:
            self.db.delete(task)
            self.db.commit()
            return True
        return False
    
    def save_generated_file(self, task_id: int, file_path: str, content: str) -> GeneratedFile:
        # Ensure task belongs to tenant
        task = self.get_task(task_id)
        if not task:
             raise ValueError("Task not found or access denied")

        # Check if file already exists for this task
        existing = self.db.query(GeneratedFile).filter(
            GeneratedFile.task_id == task_id,
            GeneratedFile.file_path == file_path,
            GeneratedFile.tenant_id == self.tenant_id
        ).first()
        
        if existing:
            existing.content = content
            existing.version += 1
            self.db.commit()
            self.db.refresh(existing)
            return existing
        
        gen_file = GeneratedFile(
            task_id=task_id, 
            file_path=file_path, 
            content=content,
            tenant_id=self.tenant_id
        )
        self.db.add(gen_file)
        self.db.commit()
        self.db.refresh(gen_file)
        return gen_file
    
    def get_file_history(self, file_path: str):
        return self.db.query(GeneratedFile).filter(
            GeneratedFile.file_path == file_path,
            GeneratedFile.tenant_id == self.tenant_id
        ).order_by(GeneratedFile.version.desc()).all()
    
    def add_chat_message(self, project_id: int, role: str, content: str) -> ChatMessage:
        # Verify Project
        project = self.get_project(project_id)
        if not project:
             raise ValueError("Project not found")
             
        msg = ChatMessage(
            project_id=project_id, 
            role=role, 
            content=content,
            tenant_id=self.tenant_id
        )
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg
    
    def get_chat_history(self, project_id: int):
        # Implicitly checked by get_project call usually, but lets filter explicitly
        return self.db.query(ChatMessage).filter(
            ChatMessage.project_id == project_id,
            ChatMessage.tenant_id == self.tenant_id
        ).order_by(ChatMessage.created_at).all()
    
    def log_execution(self, agent: str, message: str, level: str = "info"):
        log = ExecutionLog(
            agent=agent, 
            message=message, 
            level=level,
            tenant_id=self.tenant_id
        )
        self.db.add(log)
        self.db.commit()
        return log
    
    def get_logs(self, limit: int = 100):
        return self.db.query(ExecutionLog).filter(
            ExecutionLog.tenant_id == self.tenant_id
        ).order_by(
            ExecutionLog.timestamp.desc()
        ).limit(limit).all()
