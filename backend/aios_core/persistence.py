import json
import logging
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from sqlalchemy import select, update, delete, func, text, desc, asc
from sqlalchemy.orm import Session
# Use absolute imports based on project structure
# Assuming 'backend' is in sys.path or we are running as module
import sys
import os

# Import database models — running from backend/ directory
try:
    from database import SessionLocal, engine
    from database.models import TaskQueue as TaskQueueModel
except ImportError:
    # Fallback: add parent dir to sys.path
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from database import SessionLocal, engine
    from database.models import TaskQueue as TaskQueueModel

logger = logging.getLogger(__name__)

class SQLQueue:
    """
    SQL-Backed Priority Queue for AIOS Scheduler.
    Replaces Redis logic with TaskQueue table.
    """
    def __init__(self):
        self._connected = True
        
    async def connect(self):
        """No-op for SQL (connection pool handles it)."""
        pass

    async def close(self):
        """No-op (pool managed globally)."""
        pass

    async def push(self, task: Dict[str, Any], priority: int) -> None:
        """Add task to queue."""
        session = SessionLocal()
        try:
            # Check for existing to be safe (idempotency)
            # Use task_id from the dict
            task_id = task.get('id')
            existing = session.query(TaskQueueModel).filter(TaskQueueModel.task_id == task_id).first()
            
            if existing:
                # If it was in DLQ or FAILED, we might be re-queuing it
                existing.status = "QUEUED"
                existing.priority = priority
                existing.payload = json.dumps(task)
                session.commit()
                return

            new_item = TaskQueueModel(
                task_id=task_id,
                priority=priority,
                status="QUEUED",
                payload=json.dumps(task),
                retries=task.get('retries', 0),
                created_at=datetime.utcnow()
            )
            session.add(new_item)
            session.commit()
        except Exception as e:
            session.rollback()
            print(f"❌ SQLQueue Push Error: {e}")
            raise e
        finally:
            session.close()

    async def pop(self) -> Optional[Dict[str, Any]]:
        """
        Pop highest priority task.
        Atomically marks as PROCESSING.
        """
        session = SessionLocal()
        try:
            # Detect DB Type for Locking Strategy
            is_sqlite = "sqlite" in str(engine.url)
            
            if is_sqlite:
                # SQLite: No SKIP LOCKED, standard logic
                item = session.query(TaskQueueModel).filter(
                    TaskQueueModel.status == 'QUEUED'
                ).order_by(
                    TaskQueueModel.priority.asc(), 
                    TaskQueueModel.created_at.asc()
                ).first()
                
                if item:
                    item.status = 'PROCESSING'
                    session.commit()
                    session.refresh(item)
                    return json.loads(item.payload)
                return None
            else:
                # Postgres: Robust Queue Logic
                stmt = select(TaskQueueModel).where(
                    TaskQueueModel.status == 'QUEUED'
                ).order_by(
                    TaskQueueModel.priority.asc(),
                    TaskQueueModel.created_at.asc()
                ).limit(1).with_for_update(skip_locked=True)
                
                result = session.execute(stmt)
                item = result.scalars().first()
                
                if item:
                    item.status = 'PROCESSING'
                    session.commit()
                    return json.loads(item.payload)
                
                session.commit()
                return None

        except Exception as e:
            session.rollback()
            print(f"❌ SQLQueue Pop Error: {e}")
            return None
        finally:
            session.close()

    async def peek(self) -> Optional[Tuple[Dict[str, Any], float]]:
        """Peek at the next task."""
        session = SessionLocal()
        try:
            item = session.query(TaskQueueModel).filter(
                TaskQueueModel.status == 'QUEUED'
            ).order_by(
                TaskQueueModel.priority.asc(), 
                TaskQueueModel.created_at.asc()
            ).first()
            
            if item:
                # Score is abstract here, return priority as score
                return json.loads(item.payload), float(item.priority)
            return None
        finally:
            session.close()

    async def complete(self, task_id: str):
        """Remove task from queue (finished)."""
        session = SessionLocal()
        try:
            # We can DELETE or move to DONE. 
            # Per PRD/User preference for queue, we can just delete from queue table 
            # since history is likely tracked in 'tasks' table or logs.
            # But let's delete to keep queue small.
            session.query(TaskQueueModel).filter(TaskQueueModel.task_id == task_id).delete()
            session.commit()
        except Exception as e:
            print(f"❌ SQLQueue Complete Error: {e}")
        finally:
            session.close()

    async def add_to_dlq(self, task: Dict[str, Any], reason: str = "max_retries_exceeded"):
        """Move task to DLQ status."""
        session = SessionLocal()
        try:
            task_id = task.get('id')
            item = session.query(TaskQueueModel).filter(TaskQueueModel.task_id == task_id).first()
            
            # Update payload to include reason/timestamp
            task['dlq_reason'] = reason
            task['dlq_timestamp'] = datetime.utcnow().isoformat()
            
            if item:
                item.status = 'DLQ'
                item.dlq_reason = reason
                item.payload = json.dumps(task)
                session.commit()
            else:
                # Insert if missing
                new_item = TaskQueueModel(
                    task_id=task_id,
                    status='DLQ',
                    payload=json.dumps(task),
                    dlq_reason=reason
                )
                session.add(new_item)
                session.commit()
        except Exception as e:
            print(f"❌ SQLQueue DLQ Error: {e}")
        finally:
            session.close()

    async def get_dlq(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get tasks from DLQ."""
        session = SessionLocal()
        try:
            items = session.query(TaskQueueModel).filter(
                TaskQueueModel.status == 'DLQ'
            ).order_by(desc(TaskQueueModel.created_at)).limit(limit).all()
            return [json.loads(i.payload) for i in items]
        finally:
            session.close()
    
    async def get_dlq_len(self) -> int:
        session = SessionLocal()
        try:
            return session.query(TaskQueueModel).filter(TaskQueueModel.status == 'DLQ').count()
        finally:
            session.close()

    async def get_len(self) -> int:
        session = SessionLocal()
        try:
            return session.query(TaskQueueModel).filter(TaskQueueModel.status == 'QUEUED').count()
        finally:
            session.close()

    async def recover_state(self):
        """Reset stuck PROCESSING tasks to QUEUED on startup."""
        session = SessionLocal()
        try:
            # We could be more sophisticated and check updated_at, but global reset on startup is the spec.
            count = session.query(TaskQueueModel).filter(TaskQueueModel.status == 'PROCESSING').update(
                {"status": "QUEUED"}
            )
            session.commit()
            if count > 0:
                print(f"🚑 SQL Recovery: Reset {count} interrupted tasks to QUEUED.")
        except Exception as e:
            print(f"❌ SQL Recovery Error: {e}")
            session.rollback()
        finally:
            session.close()
