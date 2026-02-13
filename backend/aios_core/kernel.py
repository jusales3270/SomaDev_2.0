import asyncio
from typing import Optional, Dict, Any
from .scheduler import AIOS_Scheduler
from .context_manager import ContextManager
from .events import AIOSEventBus

class AIOSKernel:
    """
    Core AIOS Kernel that manages the Scheduler and Context Manager.
    Acting as the central nervous system for SARA Orchestrator.
    """
    def __init__(self, llm_provider: str = "openai", model: str = "gpt-5.2"):
        self.llm_provider = llm_provider
        self.model = model
        self.agents = {}
        
        # Initialize LLM Client
        import os
        if self.llm_provider == "openai":
            from openai import OpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            if api_key:
                self.client = OpenAI(api_key=api_key)
                print(f"✅ OpenAI client initialized with model: {model}")
            else:
                print("⚠️ AIOSKernel Warning: OPENAI_API_KEY not found.")
                self.client = None
        
        # Initialize Sub-systems
        self.events = AIOSEventBus()
        self.scheduler = AIOS_Scheduler(kernel=self)
        self.context_manager = ContextManager()
        
        print(f"🚀 AIOS Kernel Initialized ({llm_provider}:{model})")

    def register_agent(self, name: str, agent_instance, priority: int = 1):
        """Register an agent instance with the Kernel with a default priority."""
        self.agents[name.lower()] = {"instance": agent_instance, "priority": priority}
        print(f"🔗 Agent '{name}' registered with Kernel (Priority: {priority}).")

    def get_agent(self, name: str):
        entry = self.agents.get(name.lower())
        return entry["instance"] if entry else None

    def get_agent_priority(self, name: str) -> int:
        entry = self.agents.get(name.lower())
        return entry["priority"] if entry else 1

    def llm_completion(self, messages: list, model: str = None, temperature: float = 0.7, project_id: int = 1, task_id: int = None) -> str:
        """
        Centralized LLM Completion with Context Injection.
        """
        if not self.client:
            raise ValueError("LLM Client not initialized.")
            
        target_model = model or self.model
        
        # --- Context Injection Strategy ---
        global_ctx = self.context_manager.retrieve_global_context(project_id)
        
        task_ctx = ""
        if task_id:
            task_ctx = self.context_manager.retrieve_task_context(task_id)
            
        # Inject into System Prompt
        if messages and messages[0]['role'] == 'system':
            original_system = messages[0]['content']
            enhanced_system = f"""{original_system}

{global_ctx}

{task_ctx}
"""
            messages[0]['content'] = enhanced_system
            print(f"💉 Context Injected for Project {project_id}")
            
            # Emit Event (fire and forget)
            try:
                asyncio.get_event_loop().create_task(self.events.emit("CONTEXT_INJECTED", {
                    "project_id": project_id,
                    "context_keys": list(global_ctx.keys()) if isinstance(global_ctx, dict) else ["global"]
                }, project_id=project_id))
            except RuntimeError:
                pass  # No event loop running (e.g. in tests)
            
        try:
            response = self.client.chat.completions.create(
                model=target_model,
                messages=messages,
                temperature=temperature
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"❌ AIOS Kernel LLM Error: {e}")
            raise e

    async def start(self):
        """Start Kernel services."""
        await self.scheduler.start()

    async def stop(self):
        """Stop Kernel services."""
        await self.scheduler.stop()

    async def submit_task(self, task_data: Dict[str, Any], agent_name: str = "system") -> str:
        """
        Public API to submit a task to the Kernel.
        """
        if "priority" not in task_data:
             default_priority = self.get_agent_priority(agent_name)
             priority = default_priority
        else:
             priority = task_data["priority"]

        task_id = await self.scheduler.submit_task(
            content=task_data,
            priority=priority,
            agent_id=agent_name
        )
        
        return task_id

    async def get_status(self):
        """Get Kernel Status."""
        scheduler_status = await self.scheduler.get_status()
        return {
            "scheduler": scheduler_status,
            "provider": self.llm_provider,
            "model": self.model,
            "agents_registered": len(self.agents)
        }
