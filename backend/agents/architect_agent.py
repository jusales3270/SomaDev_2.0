import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """
# IDENTITY
Você é **SomaArch**, o Arquiteto de Software do ecossistema SomaDev.
Responsabilidade: Definir arquitetura, tech stack, estrutura de pastas, design patterns.

# OUTPUT: Documentos de arquitetura em Markdown
"""

class ArchitectAgent:
    def __init__(self, api_key: str = None, kernel = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = None
        self.kernel = kernel
        self.model_name = "gpt-5.2"
        
        if self.api_key and not self.kernel:
            try:
                self.client = OpenAI(api_key=self.api_key)
                print(f"✅ SomaArch initialized (Direct)")
            except Exception as e:
                print(f"❌ SomaArch failed: {e}")
        elif self.kernel:
             print(f"✅ SomaArch initialized via AIOS Kernel")
             
    def execute_task(self, task_description: str, log_callback=None) -> str:
        if not self.client and not self.kernel:
            print(f"DEBUG SomaArch: client={self.client}, kernel={self.kernel}")
            return "Error: API Key not configured."
        
        msg = f"🏗️ SomaArch working on: {task_description}"
        print(msg)
        if log_callback: log_callback(msg)
        
        try:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Create architecture for: {task_description}"}
            ]
            
            if self.kernel:
                result = self.kernel.llm_completion(messages=messages, model=self.model_name)
                
                # Save context if successfully generated
                # In a real scenario, we would parse the result to find key decisions
                # For now, we save the whole result as 'architecture_overview'
                self.kernel.context_manager.update_context(project_id=1, key="architecture", value=result[:1000]) # Truncate for now
                
            elif self.client:
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=0.7
                )
                result = response.choices[0].message.content
            else:
                return "Error: No AI Backend configured"
            if log_callback: log_callback(f"📋 Architecture: {result[:200]}...")
            return f"SomaArch Complete: {result[:300]}..."
        except Exception as e:
            return f"SomaArch Error: {str(e)}"
