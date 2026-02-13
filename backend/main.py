import os
import traceback
import pathlib
from datetime import datetime
from fastapi import FastAPI, HTTPException, Request, Depends, Header, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from pydantic import BaseModel
from typing import List, Optional
import time

# Database and Middleware
from database import get_db, TaskRepository, init_db
from middleware import RateLimitMiddleware
from middleware.tenant import TenantMiddleware, get_current_tenant
# Safe Prometheus import (optional dependency)
try:
    from prometheus_fastapi_instrumentator import Instrumentator
    _prometheus_available = True
except ImportError:
    _prometheus_available = False
# Legacy Celery import (safe fallback — AIOS Scheduler is the primary executor now)
try:
    from tasks import run_agent_task
except ImportError:
    run_agent_task = None
    print("⚠️ Celery tasks not available. Using AIOS Scheduler only.")
from contextlib import asynccontextmanager
from aios_core import AIOSKernel

# Initialize AIOS Kernel
aios_kernel = AIOSKernel()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize WS and Start AIOS Kernel
    ws_manager = init_ws_manager(app)
    ws_manager.subscribe_to_kernel(aios_kernel)
    
    await aios_kernel.start()
    yield
    # Shutdown: Stop AIOS Kernel
    await aios_kernel.stop()

app = FastAPI(title="SomaDev Orchestrator", version="2.0.0", lifespan=lifespan)

# =====================================
# Middleware Stack (order matters)
# =====================================

# 1. Security Headers
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

app.add_middleware(SecurityHeadersMiddleware)

# 2. Tenant Isolation (C4 FIX — was never registered before)
app.add_middleware(TenantMiddleware)

# 3. Observability (if Prometheus available)
if _prometheus_available:
    Instrumentator().instrument(app).expose(app)

# 4. Rate Limiting
app.add_middleware(RateLimitMiddleware, requests_per_minute=60, burst_size=10)

# 5. CORS (M8 FIX — added X-Tenant-ID to allowed headers)
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key", "X-Tenant-ID"],
)

# =====================================
# API Key Authentication
# =====================================
SOMADEV_API_KEY = os.getenv("SOMADEV_API_KEY")

async def verify_api_key(x_api_key: str = Header(None)):
    """Verify API key if SOMADEV_API_KEY is configured."""
    if SOMADEV_API_KEY and x_api_key != SOMADEV_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API Key")
    return x_api_key

# =====================================
# Request/Response Models
# =====================================
class ChatRequest(BaseModel):
    message: str
    history: Optional[List[dict]] = []

class Task(BaseModel):
    id: int
    title: str
    status: str
    agent: str

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None

class TaskReorder(BaseModel):
    status: str
    order_index: int

# =====================================
# Initialize Agents
# =====================================
from agents.orchestrator import OrchestratorAgent
from agents.frontend_agent import FrontendAgent
from agents.backend_agent import BackendAgent
from agents.qa_agent import QAAgent
from agents.devops_agent import DevOpsAgent
from agents.design_agent import DesignAgent
from agents.architect_agent import ArchitectAgent
from agents.lead_agent import LeadAgent
from agents.mobile_agent import MobileAgent
from agents.data_agent import DataAgent
from agents.security_agent import SecurityAgent
from agents.docs_agent import DocsAgent
from agents.soma_host import SomaHostAgent

# Visual Layer v2.5 - Import routes
from api.routes.preview import router as preview_router
from api.routes.deploy import router as deploy_router
from services.preview.file_watcher import init_file_watcher, get_file_watcher
from services.preview.preview_manager import get_preview_manager
from services.websocket_manager import init_ws_manager

# -----------------------------------------------------
# 🧠 Core & Orchestration (Priority 0 - Critical)
# -----------------------------------------------------
orchestrator = OrchestratorAgent(kernel=aios_kernel)
aios_kernel.register_agent("SARA", orchestrator, priority=0)

soma_lead = LeadAgent()
aios_kernel.register_agent("SomaLead", soma_lead, priority=0)

soma_arch = ArchitectAgent(kernel=aios_kernel)
aios_kernel.register_agent("SomaArch", soma_arch, priority=0)

# -----------------------------------------------------
# 🏗️ Engineering (Priority 1 - High)
# -----------------------------------------------------
soma_front = FrontendAgent(kernel=aios_kernel)
aios_kernel.register_agent("SomaFront", soma_front, priority=1)

soma_back = BackendAgent(kernel=aios_kernel)
aios_kernel.register_agent("SomaBack", soma_back, priority=1)

soma_data = DataAgent(kernel=aios_kernel)
aios_kernel.register_agent("SomaData", soma_data, priority=1)

soma_mobile = MobileAgent()
aios_kernel.register_agent("SomaMobile", soma_mobile, priority=1)

# -----------------------------------------------------
# 🛡️ Quality & Operations (Priority 2 - Normal)
# -----------------------------------------------------
soma_qa = QAAgent()
aios_kernel.register_agent("SomaQA", soma_qa, priority=2)

soma_sec = SecurityAgent()
aios_kernel.register_agent("SomaSec", soma_sec, priority=2)

soma_ops = DevOpsAgent()
aios_kernel.register_agent("SomaOps", soma_ops, priority=2)

soma_host = SomaHostAgent()
aios_kernel.register_agent("SomaHost", soma_host, priority=2)

# -----------------------------------------------------
# 🎨 Design & Docs (Priority 2 - Normal)
# -----------------------------------------------------
soma_design = DesignAgent()
aios_kernel.register_agent("SomaDesign", soma_design, priority=2)

soma_docs = DocsAgent()
aios_kernel.register_agent("SomaDocs", soma_docs, priority=2)

print(f"✅ AIOS Swarm Active: {len(aios_kernel.agents)} Agents Integrated.")

# Visual Layer v2.5 - Register routers
app.include_router(preview_router)
app.include_router(deploy_router)

# Initialize file watcher
_file_watcher = init_file_watcher()

# =====================================
# ROUTES
# =====================================

@app.get("/")
def read_root():
    return {"status": "SomaDev Orchestrator Running", "version": "2.0.0"}

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "2.0.0",
        "agents_loaded": len(aios_kernel.agents),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/chat/history")
def get_main_chat_history(db=Depends(get_db)):
    repo = TaskRepository(db)
    return repo.get_chat_history(project_id=1)

@app.post("/chat")
async def chat_endpoint(request: ChatRequest, api_key: str = Depends(verify_api_key), db=Depends(get_db)):
    try:
        msg_preview = request.message[:50] + "..." if len(request.message) > 50 else request.message
        print(f"Received message: {msg_preview}")
        
        result = await orchestrator.process_message(request.message)
        
        # Save to DB
        repo = TaskRepository(db)
        repo.add_chat_message(project_id=1, role="user", content=request.message)
        
        response_text = result.get("text", "") if isinstance(result, dict) else str(result)
        repo.add_chat_message(project_id=1, role="assistant", content=response_text)
        
        # Handle Structured Data (Kanban Updates)
        if isinstance(result, dict):
            response_text = result.get("text", "")
            kanban_data = result.get("kanban_data")
            
            if kanban_data and "kanban_tasks" in kanban_data:
                print(f"♻️ Updating Kanban Board with {len(kanban_data['kanban_tasks'])} tasks.")
                for task in kanban_data['kanban_tasks']:
                    repo.create_task(
                        project_id=1,
                        title=task.get("title", "Untitled"),
                        agent=task.get("agent", "SomaBot"),
                        description=task.get("description", "")
                    )
            
            return {"response": response_text}
            
        return {"response": str(result)}

    except Exception as e:
        print("CRITICAL ERROR IN /chat ENDPOINT:")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="An internal error occurred. Please try again later.")

@app.get("/tasks")
def get_tasks(db=Depends(get_db)):
    repo = TaskRepository(db)
    return repo.get_tasks(project_id=1)

@app.get("/logs")
def get_logs(db=Depends(get_db)):
    repo = TaskRepository(db)
    return repo.get_logs()

@app.post("/execute/{task_id}")
async def execute_task(task_id: int, api_key: str = Depends(verify_api_key), db=Depends(get_db)):
    repo = TaskRepository(db)
    task = repo.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    repo.update_task_status(task_id, "Queued")
    
    task_payload = {
        "id": task.id,
        "title": task.title,
        "status": task.status,
        "agent": task.agent,
        "description": getattr(task, "description", "")
    }
    
    aios_task_id = await aios_kernel.submit_task(
        task_data=task_payload,
        agent_name=task.agent
    )
    
    return {
        "status": "queued",
        "message": "Task queued via AIOS Kernel",
        "aios_task_id": aios_task_id
    }

# =====================================
# AIOS Rules Endpoint (H5 FIX — fixed typo somaqA → somaqa)
# =====================================
AGENT_RULES_MAP = {
    "sara": "pm.md",
    "somaarch": "architect.md",
    "somalead": "dev.md",
    "somafront": "dev.md",
    "somaback": "dev.md",
    "somamobile": "dev.md",
    "somadata": "data-engineer.md",
    "somaqa": "qa.md",
    "somaops": "devops.md",
    "somadesign": "ux-design-expert.md",
    "somasec": "devops.md",
    "somadocs": "pm.md",
    "somahost": "devops.md"
}

@app.get("/rules/{agent_name}")
def get_agent_rules(agent_name: str):
    """Retrieve AIOS rules for a specific agent."""
    agent_key = agent_name.lower()
    
    if agent_key not in AGENT_RULES_MAP:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")
    
    rule_file = AGENT_RULES_MAP[agent_key]
    rules_path = pathlib.Path(__file__).parent / "core_engine" / ".cursor" / "rules" / "agents" / rule_file
    
    if not rules_path.exists():
        raise HTTPException(status_code=404, detail=f"Rule file not found: {rule_file}")
    
    try:
        with open(rules_path, "r", encoding="utf-8") as f:
            content = f.read()
        return {"agent": agent_name, "rule_file": rule_file, "content": content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error reading rules: {str(e)}")

@app.get("/rules")
def list_available_rules():
    """List all available agent rules."""
    return {"agents": list(AGENT_RULES_MAP.keys()), "total": len(AGENT_RULES_MAP)}

# =====================================
# Task CRUD
# =====================================

@app.patch("/tasks/{task_id}")
async def update_task(task_id: int, update: TaskUpdate, api_key: str = Depends(verify_api_key), db=Depends(get_db)):
    repo = TaskRepository(db)
    task = repo.update_task(task_id, title=update.title, description=update.description)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@app.patch("/tasks/{task_id}/reorder")
async def reorder_task(task_id: int, reorder: TaskReorder, api_key: str = Depends(verify_api_key), db=Depends(get_db)):
    status_map = {
        "todo": "To Do",
        "in_progress": "In Progress", 
        "done": "Done",
        "failed": "Failed"
    }
    new_status = status_map.get(reorder.status, reorder.status)
    
    repo = TaskRepository(db)
    task = repo.reorder_task(task_id, new_status, reorder.order_index)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task

@app.delete("/tasks/{task_id}")
async def delete_task(task_id: int, api_key: str = Depends(verify_api_key), db=Depends(get_db)):
    repo = TaskRepository(db)
    success = repo.delete_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"message": f"Task {task_id} deleted"}

# =====================================
# Queue Status (H9 FIX — uses AIOS Scheduler instead of Celery)
# =====================================

@app.get("/queue/status")
async def get_queue_status():
    """Get current task queue status from AIOS Kernel."""
    try:
        status = await aios_kernel.get_status()
        return {
            "status": "active",
            "backend": "AIOS_SQLQueue",
            **status.get("scheduler", {})
        }
    except Exception as e:
        return {"status": "error", "detail": str(e)}

@app.post("/queue/cancel/{task_id}")
async def cancel_queued_task(task_id: int, api_key: str = Depends(verify_api_key)):
    return {"message": "Not implemented yet"}

@app.get("/ideation/history")
def get_ideation_history():
    return []
