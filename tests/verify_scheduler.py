import asyncio
import os
import sys
import time
import random

# Force SQLite if needed or mock env
os.environ["DATABASE_URL"] = "sqlite:///./test_scheduler.db"
os.environ["AIOS_RPM_LIMIT"] = "600"   # High RPM
os.environ["AIOS_TPM_LIMIT"] = "500"   # Low TPM to force queueing
os.environ["AIOS_RATE_WINDOW"] = "5.0" # Short window

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))

from aios_core import AIOSKernel

# Mock Agent that simulates work
class MockAgent:
    def __init__(self, name, kernel=None):
        self.name = name
        self.kernel = kernel
        
    def execute_task(self, instruction: str):
        # Simulate processing time
        duration = random.uniform(0.1, 0.3)
        time.sleep(duration) 
        return f"{self.name} executed: {instruction}"

async def test_scheduler_stress():
    print("🧪 Testing Scheduler Concurrency & Rate Limiting...")
    
    # 1. Init Kernel
    kernel = AIOSKernel()
    
    # Mock Client
    class MockClient: 
        pass
    kernel.client = MockClient()
    
    # 2. Register Mock Agents
    agent_crit = MockAgent("CriticalBot")
    agent_norm = MockAgent("NormalBot")
    
    kernel.register_agent("CriticalBot", agent_crit, priority=0)
    kernel.register_agent("NormalBot", agent_norm, priority=1)
    
    await kernel.start()
    
    print("\n🚀 Submitting 20 mixed tasks...")
    start_time = time.time()
    
    tasks = []
    
    # Submit Normal Tasks first (Cost 100 each. Total 1000. Limit 500 -> 5 run, 5 queued)
    submission_tasks = []
    for i in range(10):
        submission_tasks.append(kernel.submit_task({
            "description": f"Normal Task {i}",
            "priority": 1,
            "estimated_tokens": 100
        }, agent_name="NormalBot"))
        
    # Submit Critical Tasks AFTER (Cost 100 each. Total 500. Limit exceeded -> Queued)
    # They should jump ahead of Normal 5..9
    for i in range(5):
        submission_tasks.append(kernel.submit_task({
            "description": f"CRITICAL Task {i}",
            "priority": 0,
            "estimated_tokens": 100
        }, agent_name="CriticalBot"))
        
    # Wait for submission
    await asyncio.gather(*submission_tasks)
    
    print("⏳ Tasks submitted. Waiting for execution...")
    
    # Poll for completion
    while True:
        stats = kernel.scheduler.get_status()
        print(f"Status: {stats}")
        if stats["active_tasks"] == 0 and stats["queued_tasks"] == 0:
            break
        await asyncio.sleep(1)
    
    end_time = time.time()
    duration = end_time - start_time
    
    print(f"\n✅ All tasks completed in {duration:.2f}s")
    
    # Stats
    stats = kernel.scheduler.get_status()
    print(f"📊 Scheduler Stats: {stats}")
    
    await kernel.stop()

if __name__ == "__main__":
    asyncio.run(test_scheduler_stress())
