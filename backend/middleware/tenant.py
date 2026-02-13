from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware
from contextvars import ContextVar
import os

# Context Variable to store the current tenant ID
_current_tenant = ContextVar("current_tenant", default="default-tenant")

def get_current_tenant() -> str:
    """Retrieve the current tenant ID from context."""
    return _current_tenant.get()

class TenantMiddleware(BaseHTTPMiddleware):
    """
    Middleware to extract Tenant ID from headers or auth token.
    Injects it into contextvars for global access.
    """
    async def dispatch(self, request: Request, call_next):
        # 1. Try to get tenant from Header
        tenant_id = request.headers.get("X-Tenant-ID")
        
        # 2. Try to get from Query Param (handy for debugging)
        if not tenant_id:
            tenant_id = request.query_params.get("tenant_id")
            
        # 3. Default (Dev Environment)
        # In Prod, we might enforce this to exist
        if not tenant_id:
            tenant_id = os.getenv("DEFAULT_TENANT_ID", "default-tenant")
            
        # 4. Set Context
        token = _current_tenant.set(tenant_id)
        
        try:
            response = await call_next(request)
            
            # Optional: Inject Tenant ID in response header for tracing
            response.headers["X-Tenant-ID"] = tenant_id
            return response
        finally:
            # 5. Reset Context
            _current_tenant.reset(token)
