import asyncio
import os
import sys

# Force SQLite for local verification/testing
os.environ["DATABASE_URL"] = "sqlite:///./test_somadev.db"
os.environ["OPENAI_API_KEY"] = "sk-mock-key" # Mock key for testing

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))

# Init DB
from database.models import init_db, ProjectContext, SessionLocal
init_db()

from aios_core import AIOSKernel
from agents.architect_agent import ArchitectAgent
from agents.frontend_agent import FrontendAgent

async def test_context_injection():
    print("🧪 Testing Context Injection & Persistence...")
    
    # 0. Clean previous context
    db = SessionLocal()
    db.query(ProjectContext).delete()
    db.commit()
    db.close()
    
    # 1. Initialize Kernel
    kernel = AIOSKernel()
    
    # Mock Client for Kernel
    class MockClient:
        class chat:
            class completions:
                @staticmethod
                def create(*args, **kwargs):
                    class MockChoice:
                        message = type('obj', (object,), {'content': "Mock Architecture: Use TailwindCSS"})
                    class MockResponse:
                        choices = [MockChoice()]
                    return MockResponse()
    kernel.client = MockClient()
    
    await kernel.start()
    
    # 2. Register Agents
    soma_arch = ArchitectAgent(kernel=kernel)
    kernel.register_agent("SomaArch", soma_arch)
    
    soma_front = FrontendAgent(kernel=kernel)
    kernel.register_agent("SomaFront", soma_front)
    
    # 3. Architect sets the rules (Simulated)
    print("🏗️ SomaArch setting architectural rules...")
    # Manually injecting context for test speed (Agent usually does this via execute_task)
    kernel.context_manager.update_context(1, "tech_stack", "Use TailwindCSS + Shadcn/UI")
    kernel.context_manager.update_context(1, "design_token", "Primary Color: #FF5733")
    
    # 4. Verify Context Saved
    ctx = kernel.context_manager.retrieve_global_context(1)
    print(f"💾 Global Context Retrieved:\n{ctx}")
    if "TailwindCSS" not in ctx:
        print("❌ Context Saving Failed!")
        return

    # 5. Frontend Task (Mock LLM to verify prompt injection)
    # We will mock the client.chat.completions.create to inspect the messages
    original_create = kernel.client.chat.completions.create
    
    def mock_create(*args, **kwargs):
        messages = kwargs.get('messages', [])
        system_prompt = messages[0]['content']
        print(f"🔎 Inspecting System Prompt sent to LLM:\n{'-'*20}\n{system_prompt}\n{'-'*20}")
        
        if "TailwindCSS" in system_prompt:
             print("✅ TEST PASSED: Context successfully injected into prompt!")
        else:
             print("❌ TEST FAILED: Context NOT found in prompt!")

        # Call original to not break flow completely (or return dummy)
        class MockChoice:
             message = type('obj', (object,), {'content': "Mock Code Generated"})
        class MockResponse:
             choices = [MockChoice()]
        return MockResponse()

    kernel.client.chat.completions.create = mock_create
    
    print("🎨 SomaFront executing task...")
    await kernel.submit_task({
        "title": "Create Login",
        "description": "Create a login form",
        "agent": "SomaFront"
    }, agent_name="SomaFront")
    
    # Find the task and execute it (since scheduler is concurrent, we might need to wait or force run)
    # For this test, let's just use the agent directly with the kernel to save time waiting for scheduler loop
    # But wait, submit_task puts it in queue.
    # Let's wait a bit for scheduler to pick it up.
    await asyncio.sleep(2)
    
    await kernel.stop()

if __name__ == "__main__":
    asyncio.run(test_context_injection())
