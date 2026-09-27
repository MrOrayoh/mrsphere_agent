# MrSphere Agent

MrSphere Agent reports endpoint health telemetry to a MrSphere Sentinel server and polls for operator tasks. Install it only on devices your organization owns or is authorized to monitor.

## Connect an endpoint

1. Install the agent dependencies in the agent directory with `python -m pip install -r requirements.txt`.
2. Set `MRS_SERVER_URL` to the reachable Sentinel backend URL, for example `https://sentinel.example.com`.
3. Start the agent with `python run.py`. It sends a heartbeat and checks for queued work on each interval.

Configuration can be supplied as environment variables or in a `.env` file beside the agent:

| Variable | Default | Purpose |
| --- | --- | --- |
| `MRS_SERVER_URL` | `http://127.0.0.1:8000` | Sentinel backend base URL |
| `MRS_AGENT_TOKEN` | empty | Shared agent credential; must match Sentinel's `MRS_AGENT_TOKEN` setting |
| `MRS_HEARTBEAT_INTERVAL` | `5` seconds | Delay between health reports and command polls |

Set the same long, random `MRS_AGENT_TOKEN` value on the Sentinel backend and the agent before starting it. Sentinel rejects heartbeat and command-poll requests when the credential is missing or incorrect. Keep the agent running as a managed service for continuous reporting. The host appears in Sentinel after its first successful heartbeat. Use HTTPS whenever the agent communicates across a network you do not fully trust.

## Build a Windows executable

Run `python build_agent.py` in this directory. The build script creates the distributable under `dist/`.
