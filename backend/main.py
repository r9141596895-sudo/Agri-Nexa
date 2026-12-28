"""
Vercel & ASGI unified entrypoint for the FarmBridge AI FastAPI backend.

Supports both repository-root execution (e.g. `uvicorn backend.main:app`) and
Vercel Services execution when `backend/` is the service root (`entrypoint: main:app`).
"""

import sys
import types
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
REPO_DIR = BACKEND_DIR.parent

if (REPO_DIR / "backend").is_dir() and BACKEND_DIR.name == "backend":
    if str(REPO_DIR) not in sys.path:
        sys.path.insert(0, str(REPO_DIR))
elif "backend" not in sys.modules:
    pkg = types.ModuleType("backend")
    pkg.__path__ = [str(BACKEND_DIR)]
    pkg.__file__ = str(BACKEND_DIR / "__init__.py")
    sys.modules["backend"] = pkg
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))

from backend.app.main import app  # noqa: E402, F401
