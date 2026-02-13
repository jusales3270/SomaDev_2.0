"""
Preview Manager v3.0 - Docker Sandboxing via MCP
Replaces local subprocesses with remote Docker containers managed by SomaHost Agent.
"""
import os
import asyncio
import json
import secrets
from typing import Dict, Optional
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

from agents.soma_host import SomaHostAgent

class PreviewStatus(Enum):
    STARTING = "starting"
    RUNNING = "running"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class PreviewInstance:
    project_id: str
    container_id: str
    port: int
    status: PreviewStatus
    workspace_path: Path
    subdomain: str
    url: str


class PreviewManager:
    """
    Manages project previews using remote Docker containers via Hostinger MCP.
    """
    
    def __init__(self, workspace_base: Path = None):
        self.workspace_base = workspace_base or Path(os.getenv(
            "SOMADEV_WORKSPACE_PATH", 
            "./backend/workspace"
        )).resolve()
        
        self.active_previews: Dict[str, PreviewInstance] = {}
        self.host_agent = SomaHostAgent()
        
        # Base URLs for remote preview
        self.base_domain = os.getenv("PREVIEW_DOMAIN", "preview.somadev.me")
    
    def _detect_stack(self, project_path: Path) -> str:
        """Detects project stack to select appropriate Docker image"""
        if (project_path / "package.json").exists():
            try:
                pkg = json.loads((project_path / "package.json").read_text())
                deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
                
                if "next" in deps:
                    return "nextjs"
                elif "vite" in deps:
                    return "vite"
                else:
                    return "node"
            except:
                return "node"
        elif (project_path / "requirements.txt").exists():
            return "python"
        else:
            return "static"

    async def create_preview(self, project_id: str) -> Dict:
        """
        Creates a Docker sandbox for the project via MCP
        """
        # Check if already running
        if project_id in self.active_previews:
            preview = self.active_previews[project_id]
            if preview.status == PreviewStatus.RUNNING:
                return {
                    'url': preview.url,
                    'status': 'running',
                    'container_id': preview.container_id,
                    'subdomain': preview.subdomain
                }
        
        # Find project path
        project_path = self.workspace_base / project_id
        if not project_path.exists():
            project_path.mkdir(parents=True, exist_ok=True)
            return {'status': 'no_project', 'message': 'Project created empty'}
        
        stack = self._detect_stack(project_path)
        subdomain = f"{project_id}-{secrets.token_hex(4)}"
        
        # Prepare instruction for SomaHost
        instruction = f"run container for project {project_id} stack {stack} subdomain {subdomain} limit 256mb"
        
        try:
            # Execute via SomaHost (in reality this would be async or delegated)
            # For now we use the method synchronously as our agent is simple
            print(f"🚀 Requesting container for {project_id}...")
            
            # Using a simplified synchronous call for the prototype
            # In produciton use run_agent_task.delay()
            response_json = self.host_agent.manage_docker(instruction, print)
            result = json.loads(response_json)
            
            if result.get("status") == "success":
                url = f"https://{subdomain}.{self.base_domain}"
                container_id = result.get("container_id", "unknown")
                
                preview = PreviewInstance(
                    project_id=project_id,
                    container_id=container_id,
                    port=80, # Remote proxy handles port
                    status=PreviewStatus.RUNNING,
                    workspace_path=project_path,
                    subdomain=subdomain,
                    url=url
                )
                
                self.active_previews[project_id] = preview
                
                return {
                    'url': url,
                    'status': 'running',
                    'container_id': container_id,
                    'subdomain': subdomain,
                    'stack': stack
                }
            else:
                return {'status': 'error', 'error': 'Container launch failed'}

        except Exception as e:
            return {'status': 'error', 'error': str(e)}
    
    async def destroy_preview(self, project_id: str) -> Dict:
        if project_id not in self.active_previews:
            return {'status': 'not_found'}
        
        preview = self.active_previews[project_id]
        
        # Stop container via Agent
        try:
            instruction = f"stop container {preview.container_id}"
            self.host_agent.manage_docker(instruction, print)
        except Exception as e:
            print(f"Error stopping container: {e}")
            
        del self.active_previews[project_id]
        return {'status': 'destroyed'}
    
    async def restart_preview(self, project_id: str) -> Dict:
        await self.destroy_preview(project_id)
        return await self.create_preview(project_id)
    
    def get_status(self, project_id: str) -> Dict:
        if project_id not in self.active_previews:
            return {'status': 'not_running'}
        
        preview = self.active_previews[project_id]
        return {
            'status': preview.status.value,
            'url': preview.url,
            'container_id': preview.container_id
        }
    
    def list_previews(self) -> list:
        return [
            {
                'project_id': pid,
                'status': p.status.value,
                'url': p.url,
                'container_id': p.container_id
            }
            for pid, p in self.active_previews.items()
        ]


# Singleton
_preview_manager: Optional[PreviewManager] = None

def get_preview_manager() -> PreviewManager:
    global _preview_manager
    if _preview_manager is None:
        _preview_manager = PreviewManager()
    return _preview_manager
