import os
import sys

# Make `backend/` importable and keep tests offline / deterministic.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
os.environ.setdefault("GROQ_API_KEY", "test-key")
os.environ.setdefault("CHECKPOINTER", "memory")
