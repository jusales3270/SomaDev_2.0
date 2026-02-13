import asyncio
import os
import sys
import json
import time

# Force SQLite for testing (Local Verification)
os.environ["DATABASE_URL"] = "sqlite:///./test_sql_persistence.db"

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from backend.aios_core.persistence import SQLQueue
from backend.aios_core.scheduler import AIOS_Scheduler, AIOSTask
from backend.aios_core.kernel import AIOSKernel
from backend.database import init_db, engine, Base

async def test_persistence():
    print("🧪 Testing SQL Persistence & DLQ...")
    
    # 0. Init DB Logic
    Base.metadata.drop_all(bind=engine) # Clean slate
    init_db()

    # 1. Setup
    kernel = AIOSKernel() 
    # Use scheduler's internal queue
    queue = kernel.scheduler.queue 
    
    # 2. Test Recovery Logic
    print("\n[1] Testing Crash Recovery...")
    # Simulate a crashed task directly in DB
    from backend.database import SessionLocal
    from backend.database.models import TaskQueue
    
    session = SessionLocal()
    task_payload = {
        "id": "crashed-sql-1",
        "priority": 1,
        "content": {"message": "I was interrupted"},
        "agent_id": "SARA",
        "retries": 0,
        "status": "PROCESSING" # Stuck in processing
    }
    
    crashed = TaskQueue(
        task_id="crashed-sql-1",
        priority=1,
        status="PROCESSING",
        payload=json.dumps(task_payload)
    )
    session.add(crashed)
    session.commit()
    session.close()
    
    print("   Created 'crashed' task in DB. Starting Scheduler...")

    # Start Scheduler (should recover task -> QUEUED)
    # The kernel.scheduler.start() calls recover_state()
    await kernel.scheduler.start()
    
    # Check if task is back in queue (QUEUED status and in queue.peek())
    # Wait a bit for async logic if any (recovery is sync on start)
    
    queued = await queue.peek()
    if queued and queued[0]['id'] == "crashed-sql-1":
        print("✅ Recovery: Crashed task restored to Queue.")
    else:
        print(f"❌ Recovery Failed. Queue content: {queued}")

    # 3. Test Retries & DLQ
    print("\n[2] Testing Retries & DLQ...")
    
    class FailingAgent:
        def execute_task(self, instruction):
            raise ValueError("Simulated SQL Agent Failure")

    kernel.register_agent("FAILBOT", FailingAgent(), priority=1)
    
    # Submit task for FailBot
    # Note: Previous recovery logic already pushes the crashed task to queue.
    # We submit a NEW task.
    task_id = await kernel.scheduler.submit_task(
        {"message": "Fail me SQL"}, 
        priority=1, 
        agent_id="FAILBOT"
    )
    
    print("⏳ Waiting for retries (this might take ~5-10s)...")
    
    # Monitor loop
    for i in range(15):
        dlq_len = await queue.get_dlq_len()
        if dlq_len > 0:
            print("✅ DLQ: Task moved to Dead Letter Queue.")
            messages = await queue.get_dlq()
            print(f"   DLQ Reason: {messages[0].get('dlq_reason')}")
            break
        
        await asyncio.sleep(1)
    else:
        print("❌ DLQ Test Timed Out.")

    # Cleanup
    await kernel.stop()
    
    # Close DB resources
    engine.dispose()
    
    # Remove SQLite db file
    try:
        if os.path.exists("./test_sql_persistence.db"):
            os.remove("./test_sql_persistence.db")
    except:
        pass

if __name__ == "__main__":
    asyncio.run(test_persistence())
