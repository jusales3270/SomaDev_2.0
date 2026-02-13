import asyncio
import os
import sys
import shutil

# Force SQLite for testing
os.environ["DATABASE_URL"] = "sqlite:///./test_security.db"
os.environ["DEFAULT_TENANT_ID"] = "tenant-a"

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from backend.database import init_db, engine, Base, TaskRepository, SessionLocal, Project
from backend.middleware.tenant import _current_tenant
from backend.aios_core.security import FileSystemJail, SecurityViolationError

def test_db_isolation():
    print("Example 1: Database Tenant Isolation")
    
    # Reset DB
    Base.metadata.drop_all(bind=engine)
    init_db()
    
    session = SessionLocal()
    repo = TaskRepository(session) # Uses DEFAULT_TENANT_ID="tenant-a"
    
    # 1. Create Project as Tenant A
    print("   [Tenant A] Creating 'Secret Project A'...")
    _current_tenant.set("tenant-a")
    repo.tenant_id = "tenant-a" # Force update manually as middleware does usually
    proj_a = repo.create_project("Secret Project A")
    
    # 2. Switch to Tenant B
    print("   [Tenant B] Switching context...")
    _current_tenant.set("tenant-b")
    repo.tenant_id = "tenant-b"
    
    # 3. Try to fetch Project A (Should Fail)
    print("   [Tenant B] Trying to fetch Tenant A's project...")
    fetched = repo.get_project(proj_a.id)
    
    if fetched:
        print("❌ FAIL: Tenant B could see Tenant A's project!")
    else:
        print("✅ PASS: Tenant B cannot see Tenant A's project.")
        
    # 4. Create Project B
    proj_b = repo.create_project("Public Project B")
    print("   [Tenant B] Created 'Public Project B'.")
    
    # 5. Switch back to A
    print("   [Tenant A] Switching back...")
    _current_tenant.set("tenant-a")
    repo.tenant_id = "tenant-a"
    
    # 6. Verify A can see A but not B
    fetch_a = repo.get_project(proj_a.id)
    fetch_b = repo.get_project(proj_b.id)
    
    if fetch_a and not fetch_b:
        print("✅ PASS: Tenant A sees A but not B.")
    else:
        print(f"❌ FAIL: Visibility leak. A:{fetch_a}, B:{fetch_b}")
        
    session.close()

def test_fs_jail():
    print("\nExample 2: File System Jail (Sandbox)")
    
    tenant = "hack-corp"
    project = "exploit-app"
    jail = FileSystemJail(tenant, project)
    
    print(f"   Jail Root: {jail.root}")
    
    # 1. Safe Write
    print("   Trying safe write 'config.json'...")
    try:
        jail.write_file("config.json", "{}")
        print("✅ PASS: Safe write allowed.")
    except Exception as e:
        print(f"❌ FAIL: Safe write failed: {e}")
        
    # 2. Path Traversal Write
    print("   Trying malicious write '../../system.conf'...")
    try:
        jail.write_file("../../system.conf", "hacked")
        print("❌ FAIL: Jailbreak successful (Bad!)")
    except SecurityViolationError:
        print("✅ PASS: Jailbreak blocked (SecurityViolationError).")
    except Exception as e:
        print(f"⚠️ Unexpected error: {e}")

    # Cleanup
    if os.path.exists("./worktrees"):
        try:
            shutil.rmtree("./worktrees")
        except:
            pass

if __name__ == "__main__":
    try:
        test_db_isolation()
        test_fs_jail()
    finally:
        # Clean DB file
        engine.dispose()
        try:
            if os.path.exists("./test_security.db"):
                os.remove("./test_security.db")
        except:
            pass
