import json
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

from dotenv import load_dotenv

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BASE_DIR / ".env")

SERVER = os.getenv("MRS_SERVER_URL", "http://127.0.0.1:8000").rstrip("/")
HEARTBEAT_INTERVAL = max(5, int(os.getenv("MRS_HEARTBEAT_INTERVAL", "15")))
ENROLLMENT_KEY = os.getenv("MRS_AGENT_ENROLLMENT_KEY", "") or os.getenv("MRS_AGENT_TOKEN", "")
if os.name == "nt":
    STATE_DIR = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "MrSphere" / "Agent"
else:
    STATE_DIR = Path.home() / ".local" / "share" / "mrsphere-agent"
CREDENTIAL_FILE = STATE_DIR / "agent-credential.json"
LEGACY_CREDENTIAL_FILE = BASE_DIR / ".agent-credential"


def _validate_server_url():
    parsed = urlparse(SERVER)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise RuntimeError("MRS_SERVER_URL must be an absolute http:// or https:// URL.")
    is_loopback = parsed.hostname.lower() in {"localhost", "127.0.0.1", "::1"}
    allow_lab_http = os.getenv("MRS_ALLOW_INSECURE_HTTP", "false").strip().lower() in {"1", "true", "yes"}
    if parsed.scheme == "http" and not is_loopback and not allow_lab_http:
        raise RuntimeError("HTTPS is required for remote Sentinel URLs. For isolated LAN testing only, set MRS_ALLOW_INSECURE_HTTP=true.")


_validate_server_url()


def load_agent_credentials():
    for credential_file in (CREDENTIAL_FILE, LEGACY_CREDENTIAL_FILE):
        try:
            stored = json.loads(credential_file.read_text(encoding="utf-8"))
            if stored.get("agent_id") and stored.get("agent_token"):
                return str(stored["agent_id"]), str(stored["agent_token"])
        except (OSError, ValueError, TypeError):
            continue
    return "", ""


AGENT_ID, TOKEN = load_agent_credentials()


def save_agent_credentials(agent_id: str, token: str):
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    temporary_file = CREDENTIAL_FILE.with_suffix(".tmp")
    temporary_file.write_text(
        json.dumps({"agent_id": agent_id, "agent_token": token}),
        encoding="utf-8",
    )
    temporary_file.replace(CREDENTIAL_FILE)

    global AGENT_ID, TOKEN
    AGENT_ID, TOKEN = agent_id, token


def agent_headers():
    return {"X-Agent-ID": AGENT_ID, "X-Agent-Token": TOKEN} if AGENT_ID and TOKEN else {}
