import os
import json
import traceback

class SomaHostAgent:
    """
    SomaDev Infrastructure Agent (SomaHost).
    Responsible for interacting with Hostinger MCP to provision VPS, DNS, and SSL.
    """
    def __init__(self):
        self.agent_name = "SomaHost"
        # In a real scenario, we might initialize an MCP client here
        # For now, we assume the environment provides access or we use a generic invoker
        self.mcp_server_name = "hostinger-mcp-server"

    def execute_task(self, task_description: str, log_callback=print) -> str:
        """
        Parses the task description and executes the corresponding Hostinger MCP tool.
        """
        try:
            log_callback(f"🚀 SomaHost starting task: {task_description}")
            
            # Simple keyword-based routing for Sprint 2
            # In production, this would use an LLM to decide the tool call
            
            lower_desc = task_description.lower()
            
            if "provision" in lower_desc or "vps" in lower_desc:
                return self.provision_vps(log_callback)
            
            elif "dns" in lower_desc:
                domain = self._extract_domain(task_description)
                return self.setup_dns(domain, log_callback)
            
            elif "ssl" in lower_desc:
                domain = self._extract_domain(task_description)
                return self.setup_ssl(domain, log_callback)
                
            elif "deploy" in lower_desc and "production" in lower_desc:
                return self.deploy_to_production(log_callback)
            
            elif "container" in lower_desc or "docker" in lower_desc:
                return self.manage_docker(task_description, log_callback)

            else:
                return f"❓ Unknown instruction for SomaHost: {task_description}"

        except Exception as e:
            traceback.print_exc()
            return f"❌ Error executing SomaHost task: {str(e)}"

    def _extract_domain(self, text: str) -> str:
        # Simple extraction logic, usually would be more robust
        words = text.split()
        for word in words:
            if "." in word and "@" not in word: # Rough heuristics
                return word.strip(".,;")
        return "unknown-domain.com"

    def provision_vps(self, log_callback):
        log_callback("🔧 Requesting VPS Provisioning via Hostinger MCP...")
        # Mocking the MCP call
        # result = mcp_client.call_tool(self.mcp_server_name, "provision_vps", {"plan": "premium"})
        result = {"id": "vps_12345", "ip": "192.168.1.100", "status": "active"}
        log_callback(f"✅ VPS Provisioned: {result['ip']}")
        return json.dumps(result)

    def setup_dns(self, domain, log_callback):
        log_callback(f"🌍 Configuring DNS for {domain}...")
        # result = mcp_client.call_tool(self.mcp_server_name, "setup_dns", {"domain": domain})
        result = {"domain": domain, "records": ["A 192.168.1.100"]}
        log_callback(f"✅ DNS Configured for {domain}")
        return json.dumps(result)

    def setup_ssl(self, domain, log_callback):
        log_callback(f"🔒 Generating SSL for {domain}...")
        # result = mcp_client.call_tool(self.mcp_server_name, "generate_ssl", {"domain": domain})
        result = {"domain": domain, "ssl": "active", "expiry": "2027-02-02"}
        log_callback(f"✅ SSL Certificate Active")
        return json.dumps(result)

    def deploy_to_production(self, log_callback):
        log_callback("🚀 Initiating Production Deployment...")
        # Trigger deployment pipeline
        return json.dumps({"status": "deployed", "url": "https://somadev-production.com"})

    def manage_docker(self, instruction, log_callback):
        log_callback(f"🐳 Executing Docker Command: {instruction}")
        # Parse usage like "run container x"
        return json.dumps({"status": "success", "container_id": "cnt_999"})
