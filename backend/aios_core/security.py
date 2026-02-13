import os
import pathlib

# Base directory for all tenant worktrees
BASE_WORK_DIR = os.getenv("AIOS_WORK_DIR", os.path.abspath("./worktrees"))

class SecurityViolationError(Exception):
    """Raised when an agent attempts to access files outside its sandbox."""
    pass

class FileSystemJail:
    """
    Enforces file system isolation per tenant and project.
    All paths are resolved relative to: BASE_WORK_DIR / tenant_id / project_id
    """
    def __init__(self, tenant_id: str, project_id: str):
        self.tenant_id = tenant_id
        self.project_id = str(project_id)
        self.root = os.path.abspath(os.path.join(BASE_WORK_DIR, self.tenant_id, self.project_id))
        
        # Ensure root exists
        os.makedirs(self.root, exist_ok=True)

    def get_safe_path(self, relative_path: str) -> str:
        """
        Resolves a relative path to an absolute path within the jail.
        Raises SecurityViolationError if the resolved path tries to escape the jail.
        """
        # 1. Resolve absolute path
        # Join root + relative path
        target_path = os.path.abspath(os.path.join(self.root, relative_path))
        
        # 2. Check if target_path starts with self.root
        if not target_path.startswith(self.root):
            raise SecurityViolationError(
                f"Path Traversal Attempt Detected: {relative_path} resolves to {target_path}, which is outside {self.root}"
            )
            
        return target_path

    def read_file(self, relative_path: str) -> str:
        safe_path = self.get_safe_path(relative_path)
        if not os.path.exists(safe_path):
            raise FileNotFoundError(f"File not found: {relative_path}")
            
        with open(safe_path, 'r', encoding='utf-8') as f:
            return f.read()

    def write_file(self, relative_path: str, content: str):
        safe_path = self.get_safe_path(relative_path)
        
        # Ensure parent dirs exist
        os.makedirs(os.path.dirname(safe_path), exist_ok=True)
        
        with open(safe_path, 'w', encoding='utf-8') as f:
            f.write(content)
            
    def list_files(self, relative_path: str = ".") -> list:
        safe_path = self.get_safe_path(relative_path)
        if not os.path.exists(safe_path):
            return []
            
        results = []
        for root, dirs, files in os.walk(safe_path):
            for name in files:
                full_path = os.path.join(root, name)
                rel_path = os.path.relpath(full_path, self.root)
                results.append(rel_path)
        return results

# Global Helper
def get_jail(tenant_id: str, project_id: str) -> FileSystemJail:
    return FileSystemJail(tenant_id, project_id)
