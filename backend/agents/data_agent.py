import os
import re
import pathlib
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

SYSTEM_PROMPT = """
# IDENTITY
Você é **SomaData**, o Data Engineer do ecossistema SomaDev.
Responsabilidade: Schema de banco de dados, migrations, queries otimizadas.

# OUTPUT FORMAT (STRICT)
**FILE: [caminho/arquivo.sql ou .py]**
```sql ou python
// código
```
"""

ALLOWED_EXTENSIONS = {'.sql', '.py', '.json', '.md'}

class DataAgent:
    def __init__(self, api_key: str = None, kernel = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = None
        self.kernel = kernel
        self.model_name = "gpt-5.2"
        
        if self.api_key and not self.kernel:
            try:
                self.client = OpenAI(api_key=self.api_key)
                print(f"✅ SomaData initialized (Direct)")
            except Exception as e:
                print(f"❌ SomaData failed: {e}")
        elif self.kernel:
            print(f"✅ SomaData initialized via AIOS Kernel")
        
        self.base_path = pathlib.Path("./backend/database").resolve()
    
    def save_file(self, relative_path: str, content: str, log_callback=None):
        base = self.base_path.resolve()
        os.makedirs(base, exist_ok=True)
        full_path = (base / relative_path.strip().lstrip('./')).resolve()
        
        if not str(full_path).startswith(str(base)):
            raise ValueError("Path traversal blocked")
        
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        with open(full_path, "w", encoding="utf-8") as f:
            f.write(content)
        if log_callback: log_callback(f"💾 Saved: {full_path}")

    def execute_task(self, task_description: str, log_callback=None) -> str:
        if not self.client:
            return "Error: API Key not configured."
        
        msg = f"🗄️ SomaData working on: {task_description}"
        if log_callback: log_callback(msg)
        
        try:
            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"TASK: {task_description}"}
            ]
            
            if self.kernel:
                text = self.kernel.llm_completion(messages=messages, model=self.model_name)
            elif self.client:
                response = self.client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=0.7
                )
                text = response.choices[0].message.content
            else:
                return "Error: No AI Backend configured"
            files = re.findall(r"\*\*FILE: (.*?)\*\*\n```(?:sql|python)?\n(.*?)```", text, re.DOTALL)
            
            if not files:
                return f"SomaData Complete: {text[:300]}..."

            for filename, content in files:
                self.save_file(filename.strip(), content.strip(), log_callback)
                
            return f"SomaData Created: {len(files)} files"
        except Exception as e:
            return f"SomaData Error: {str(e)}"
