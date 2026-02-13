"""
Deploy API Routes
Manage Hostinger VPS, DNS, and SSL via SomaHost Agent
"""
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import Optional, Dict

# Authorization
from main import verify_api_key

# Agents
from agents.soma_host import SomaHostAgent

# Initialize Agent
host_agent = SomaHostAgent()

router = APIRouter(prefix="/api/deploy", tags=["deploy"])


class DeployRequest(BaseModel):
    project_id: str
    domain: Optional[str] = None
    plan: Optional[str] = "premium"


class DeployResponse(BaseModel):
    status: str
    url: Optional[str] = None
    ip: Optional[str] = None
    message: Optional[str] = None
    details: Optional[Dict] = None


@router.post("/vps/provision", response_model=DeployResponse)
async def provision_vps(
    request: DeployRequest, 
    api_key: str = Depends(verify_api_key)
):
    """
    Provision a new VPS instance on Hostinger
    """
    try:
        # Construct instruction for SomaHost
        instruction = f"provision vps plan {request.plan} for project {request.project_id}"
        
        # Execute via Agent
        # In production this should be async/background task
        result_json = host_agent.execute_task(instruction)
        
        # Parse result (Agent returns JSON string)
        import json
        result = json.loads(result_json)
        
        return DeployResponse(
            status="success",
            ip=result.get("ip"),
            details=result
        )

    except Exception as e:
        raise HTTPException(500, f"VPS Provisioning Failed: {str(e)}")


@router.post("/dns/setup", response_model=DeployResponse)
async def setup_dns(
    request: DeployRequest, 
    api_key: str = Depends(verify_api_key)
):
    """
    Configure DNS records for the domain
    """
    if not request.domain:
        raise HTTPException(400, "Domain is required for DNS setup")

    try:
        instruction = f"setup dns for {request.domain}"
        result_json = host_agent.execute_task(instruction)
        import json
        result = json.loads(result_json)
        
        return DeployResponse(
            status="success",
            message=f"DNS configured for {request.domain}",
            details=result
        )

    except Exception as e:
        raise HTTPException(500, f"DNS Setup Failed: {str(e)}")


@router.post("/ssl/generate", response_model=DeployResponse)
async def generate_ssl(
    request: DeployRequest, 
    api_key: str = Depends(verify_api_key)
):
    """
    Generate and install SSL certificate
    """
    if not request.domain:
        raise HTTPException(400, "Domain is required for SSL generation")

    try:
        instruction = f"setup ssl for {request.domain}"
        result_json = host_agent.execute_task(instruction)
        import json
        result = json.loads(result_json)
        
        return DeployResponse(
            status="success",
            message=f"SSL active for {request.domain}",
            details=result
        )

    except Exception as e:
        raise HTTPException(500, f"SSL Generation Failed: {str(e)}")


@router.post("/production/launch", response_model=DeployResponse)
async def launch_production(
    request: DeployRequest, 
    api_key: str = Depends(verify_api_key)
):
    """
    Full deploy pipeline: Push code to VPS and restart services
    """
    try:
        instruction = f"deploy to production project {request.project_id}"
        result_json = host_agent.execute_task(instruction)
        import json
        result = json.loads(result_json)
        
        return DeployResponse(
            status="deployed",
            url=result.get("url"),
            message="Project successfully deployed to production",
            details=result
        )

    except Exception as e:
        raise HTTPException(500, f"Production Launch Failed: {str(e)}")
