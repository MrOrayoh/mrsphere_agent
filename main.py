import os
import sys
from pathlib import Path


# A windowless build still needs a readable place for enrollment and heartbeat
# diagnostics. Write only to the current user's application data directory.
if getattr(sys, "frozen", False) and sys.stdout is None:
    log_dir = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "MrSphere" / "Agent"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = open(log_dir / "agent.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = log_file
    sys.stderr = log_file

from app.agent import start_agent


if __name__ == "__main__":
    start_agent()
