import os
from dotenv import load_dotenv

# Load environment variables from a .env file if it exists
load_dotenv()

# The URL of the MrSphere Sentinel Backend
# Default to localhost if not specified in environment
SERVER = os.getenv("MRS_SERVER_URL", "http://127.0.0.1:8000").rstrip('/')

# Authentication Token for the Agent
TOKEN = os.getenv("MRS_AGENT_TOKEN", "")

# Interval in seconds for sending heartbeats to the server
HEARTBEAT_INTERVAL = int(os.getenv("MRS_HEARTBEAT_INTERVAL", "5"))
