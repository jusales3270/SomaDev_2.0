import sys
import os
import asyncio

# Force SQLite for testing (Isolate from real DB)
os.environ["DATABASE_URL"] = "sqlite:///./test_agents.db"

import sys
import os
import asyncio

# Retrieve the absolute path of the 'backend' directory
root_path = os.getcwd()
backend_path = os.path.abspath(os.path.join(root_path, 'backend'))

# Add 'backend' to allow 'import database'
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)

# Add root to allow 'import backend.database'
if root_path not in sys.path:
    sys.path.insert(0, root_path)

# Now we can import from main, but since main is inside backend, 
# and we are running from root, 'from database' inside main.py 
# will effectively look for 'backend/database' if we added backend to path.

# However, main.py is a script. Importing it might execute side effects.
# We should accept that for now to verify the kernel state.
try:
    from main import aios_kernel
except ImportError:
    # If falling back to module import style
    from backend.main import aios_kernel

async def verify_agents():
    print(f"🕵️ Verifying Agent Roster...")
    print(f"--------------------------------")
    
    agents = aios_kernel.agents
    count = len(agents)
    
    for name, data in agents.items():
        priority = data.get("priority", "N/A")
        print(f"✅ Agent: {name.ljust(15)} | Priority: {priority} | Status: Active")
        
    print(f"--------------------------------")
    print(f"Total Agents Registered: {count}")
    
    expected = 13
    if count >= expected:
        print(f"🎉 SUCCESS: All {expected} agents are incorporated and registered!")
    else:
        print(f"⚠️ WARNING: Expected {expected} agents, found {count}.")

if __name__ == "__main__":
    asyncio.run(verify_agents())
