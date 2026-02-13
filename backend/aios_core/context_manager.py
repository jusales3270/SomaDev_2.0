from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from database import SessionLocal, ProjectContext, ChatMessage, Task

# Import tenant context
try:
    from middleware.tenant import get_current_tenant
except ImportError:
    def get_current_tenant():
        return "default-tenant"


class ContextManager:
    """
    Manages context and memory for agents within the AIOS Kernel.
    Integrates with SQLAlchemy for persistence.
    H6 FIX: All queries now filter by tenant_id for multi-tenant isolation.
    """
    def __init__(self):
        pass

    def get_db(self):
        return SessionLocal()

    def retrieve_global_context(self, project_id: int) -> str:
        """Fetch all architectural rules and project context (tenant-filtered)."""
        db = self.get_db()
        tenant_id = get_current_tenant()
        try:
            contexts = db.query(ProjectContext).filter(
                ProjectContext.project_id == project_id,
                ProjectContext.tenant_id == tenant_id
            ).all()
            if not contexts:
                return "No global context defined."
            
            context_str = "=== PROJECT RULES & CONTEXT ===\n"
            for ctx in contexts:
                context_str += f"- [{ctx.key}]: {ctx.content}\n"
            return context_str
        finally:
            db.close()

    def retrieve_task_context(self, task_id: int, limit: int = 5) -> str:
        """Fetch task history and relevant info (tenant-filtered)."""
        db = self.get_db()
        tenant_id = get_current_tenant()
        try:
            task = db.query(Task).filter(
                Task.id == task_id,
                Task.tenant_id == tenant_id
            ).first()
            if not task:
                return ""
            
            context_str = f"=== CURRENT TASK CONTEXT ===\nTask: {task.title}\nDescription: {task.description or 'N/A'}\n"
            return context_str
        finally:
            db.close()

    def update_context(self, project_id: int, key: str, value: str) -> ProjectContext:
        """Update or create a specific key in the project context (tenant-filtered)."""
        db = self.get_db()
        tenant_id = get_current_tenant()
        try:
            existing = db.query(ProjectContext).filter(
                ProjectContext.project_id == project_id,
                ProjectContext.key == key,
                ProjectContext.tenant_id == tenant_id
            ).first()
            
            if existing:
                existing.content = value
                db.commit()
                db.refresh(existing)
                return existing
            
            new_ctx = ProjectContext(
                project_id=project_id,
                key=key,
                content=value,
                tenant_id=tenant_id
            )
            db.add(new_ctx)
            db.commit()
            db.refresh(new_ctx)
            return new_ctx
        finally:
            db.close()

    def get_agent_context(self, agent_id: str) -> Dict[str, Any]:
        """Legacy method for in-memory session (kept for compatibility)."""
        return {"history": [], "active_tasks": []}
