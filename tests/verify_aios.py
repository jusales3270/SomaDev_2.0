import asyncio
import os
import sys

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))

from aios_core import AIOSKernel
from agents.frontend_agent import FrontendAgent

async def test_aios_integration():
    print("🧪 Testing AIOS Integration...")
    
    # 1. Initialize Kernel
    kernel = AIOSKernel()
    await kernel.start()
    
    # 2. Register Agent
    frontend_agent = FrontendAgent(kernel=kernel)
    kernel.register_agent("SomaFront", frontend_agent)
    
    # 3. Submit Task
    task_payload = {
        "title": "Test Task",
        "description": "Create a simple Hello World component",
        "agent": "SomaFront"
    }
    
    print("📤 Submitting task...")
    task_id = await kernel.submit_task(task_payload, agent_name="SomaFront")
    print(f"✅ Task submitted with ID: {task_id}")
    
    # 4. Wait for execution (mock)
    print("⏳ Waiting for execution...")
    await asyncio.sleep(3)
    
    status = kernel.scheduler.get_status()
    print(f"📊 Scheduler Status: {status}")
    
    await kernel.stop()
    print("✅ Test Complete")

if __name__ == "__main__":
    asyncio.run(test_aios_integration())
