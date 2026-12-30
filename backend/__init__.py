"""agentDOOM FastAPI backend package."""

from pathlib import Path
import sys

# Ensure repository root is importable when commands run from inside `backend/`.
_ROOT_DIR = str(Path(__file__).resolve().parent.parent)
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)
