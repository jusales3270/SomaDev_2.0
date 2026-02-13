import asyncio
import time
import os
import json
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field, asdict
from datetime import datetime
import uuid
from .persistence import SQLQueue

@dataclass(order=True)
class AIOSTask:
    priority: int
    id: str = field(compare=False)
    content: Dict[str, Any] = field(compare=False)
    status: str = field(default="PENDING", compare=False)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat(), compare=False)
    agent_id: Optional[str] = field(default=None, compare=False)
    estimated_tokens: int = field(default=500, compare=False) 
    retries: int = field(default=0, compare=False) # Failure tracking

    def to_dict(self):
        return asdict(self)
    
    @staticmethod
    def from_dict(data: Dict[str, Any]):
        return AIOSTask(**data)

class AIOS_Scheduler:
    """
    Manages task scheduling and execution concurrency for AIOS agents.
    Uses Token Bucket for Rate Limiting and SQL-backed Priority Queue.
    """
    def __init__(self, kernel, max_concurrent_tasks: int = 10):
        self.kernel = kernel
        # Persistence: SQL Queue
        self.queue = SQLQueue()
        
        self.active_tasks: Dict[str, AIOSTask] = {}
        self.max_concurrent_tasks = max_concurrent_tasks
        
        # Rate Limiting Config
        self.rpm_limit = int(os.getenv("AIOS_RPM_LIMIT", 60))
        self.tpm_limit = int(os.getenv("AIOS_TPM_LIMIT", 10000))
        self.rate_window = float(os.getenv("AIOS_RATE_WINDOW", 60.0))
        
        # Rate Limiting State
        self.request_timestamps: List[float] = [] 
        self.token_usage: List[Tuple[float, int]] = [] 
        
        self.running = False
        self.worker_task = None
        
        self.max_retries = 5

    async def start(self):
        """Start the scheduler worker loop."""
        if self.running:
            return
            
        # Recovery
        await self.queue.recover_state()
        
        self.running = True
        self.worker_task = asyncio.create_task(self._process_queue())
        print(f"✅ AIOS Scheduler started (SQL-Backed, RPM: {self.rpm_limit}, TPM: {self.tpm_limit})")

    async def stop(self):
        """Stop the scheduler."""
        self.running = False
        if self.worker_task:
            self.worker_task.cancel()
            try:
                await self.worker_task
            except asyncio.CancelledError:
                pass
        
        await self.queue.close()
        print("🛑 AIOS Scheduler stopped.")

    async def submit_task(self, content: Dict[str, Any], priority: int = 1, agent_id: str = None) -> str:
        """Submit a new task to the scheduler persistence layer."""
        task_id = str(uuid.uuid4())
        estimate = content.get("estimated_tokens", 500)
        task = AIOSTask(priority=priority, id=task_id, content=content, agent_id=agent_id, estimated_tokens=estimate)
        
        await self.queue.push(task.to_dict(), priority)
        
        print(f"📥 Task {task_id} submitted to Queue (Priority: {priority}, Agent: {agent_id})")
        
        start_stats = await self.get_status()
        await self.kernel.events.emit("TASK_QUEUED", {
            "task_id": task_id,
            "priority": priority,
            "agent_id": agent_id,
            "stats": start_stats
        })
        
        return task_id

    def _check_rate_limit(self, estimated_tokens: int = 0) -> bool:
        """Check if we can execute a request based on RPM and TPM."""
        now = time.time()
        window = self.rate_window
        
        self.request_timestamps = [t for t in self.request_timestamps if now - t < window]
        self.token_usage = [(t, k) for t, k in self.token_usage if now - t < window]
        
        if len(self.request_timestamps) >= self.rpm_limit:
            return False
            
        current_tokens = sum(k for t, k in self.token_usage)
        if current_tokens + estimated_tokens > self.tpm_limit:
            return False
            
        return True

    def _consume_quota(self, estimated_tokens: int):
        """Record usage after decision to execute."""
        now = time.time()
        self.request_timestamps.append(now)
        self.token_usage.append((now, estimated_tokens))

    async def _process_queue(self):
        """Internal loop to process tasks from the queue."""
        while self.running:
            try:
                # Flow:
                # 1. Peek to see if we have tasks (optional, but saves DB locking queries if empty) (SQLQueue.peek matches usage)
                # 2. Check Rate Limits
                # 3. Pop (Atomically Lock & Set PROCESSING)
                
                # Check Concurrency Limit first
                if len(self.active_tasks) >= self.max_concurrent_tasks:
                    await asyncio.sleep(0.5)
                    continue
                
                # Peek first (optimization)
                peek_result = await self.queue.peek()
                if not peek_result:
                    await asyncio.sleep(0.5) 
                    continue
                
                task_data, score = peek_result
                task = AIOSTask.from_dict(task_data)

                if not self._check_rate_limit(task.estimated_tokens):
                    await self.kernel.events.emit("TOKEN_THROTTLE", {
                        "wait_time": 1.0,
                        "reason": "RPM_OR_TPM_LIMIT"
                    })
                    await asyncio.sleep(1.0)
                    continue
                
                # POP NOW (This creates the lock/state change)
                popped_data = await self.queue.pop()
                if not popped_data:
                    # Could happen if another process stole it between peek and pop
                    continue 

                task = AIOSTask.from_dict(popped_data)
                
                self._consume_quota(task.estimated_tokens)
                
                asyncio.create_task(self._run_task(task))
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"⚠️ Scheduler Error: {e}")
                await asyncio.sleep(1)

    async def _run_task(self, task: AIOSTask):
        """Execute a single task using the registered agent."""
        try:
            self.active_tasks[task.id] = task
            task.status = "IN_PROGRESS"
            
            agent_name = task.agent_id
            print(f"▶️ Executing Task {task.id} (Retry: {task.retries}) for Agent {agent_name}...")
            
            await self.kernel.events.emit("TASK_STARTED", {
                "task_id": task.id,
                "agent_id": agent_name,
                "content_preview": str(task.content)[:50],
                "retries": task.retries
            })
            
            agent = self.kernel.get_agent(agent_name)
            if not agent:
                raise ValueError(f"Agent '{agent_name}' not registered in Kernel.")
                
            instruction = task.content.get("description") or task.content.get("message") or str(task.content)
            
            loop = asyncio.get_running_loop()
            result = await loop.run_in_executor(None, agent.execute_task, instruction)
            
            task.status = "COMPLETED"
            print(f"✅ Task {task.id} Completed: {result[:50]}...")
            
            # Remove from Persistence (Done)
            await self.queue.complete(task.id)
            
            await self.kernel.events.emit("TASK_COMPLETED", {
                "task_id": task.id,
                "result_preview": result[:50]
            })

        except Exception as e:
            task.status = "FAILED"
            print(f"❌ Task {task.id} Failed: {e}")
            
            # Retry Logic / DLQ
            task.retries += 1
            if task.retries <= self.max_retries:
                print(f"🔄 Requeuing Task {task.id} (Retry {task.retries}/{self.max_retries})")
                
                # Push back to queue with updated retries
                # This will "unlock" it from PROCESSING to QUEUED
                await self.queue.push(task.to_dict(), task.priority)
            else:
                 print(f"💀 Task {task.id} moved to DLQ (Max Retries Exceeded)")
                 await self.queue.add_to_dlq(task.to_dict(), reason=str(e))
                 # Remove from processing (old state) - technically add_to_dlq updates it in place
                 # but we should ensure it's not "stuck"
                 # add_to_dlq handles the update.

        finally:
            self.active_tasks.pop(task.id, None)

    async def get_status(self):
        """Async status including Queue length"""
        q_len = await self.queue.get_len()
        dlq_len = await self.queue.get_dlq_len()
        return {
            "active_tasks": len(self.active_tasks),
            "queued_tasks": q_len,
            "dlq_tasks": dlq_len,
            "rpm_usage": len(self.request_timestamps),
            "max_concurrent": self.max_concurrent_tasks
        }
