# MrSphere Agent

MrSphere Agent reports endpoint health telemetry to a MrSphere Sentinel server and polls for operator tasks. Install it only on devices your organization owns or is authorized to monitor.

## Build a portable Windows agent

Build on Windows from this directory with:

```powershell
.\.venv\Scripts\python.exe build_agent.py
```

If PyInstaller is not installed in the build environment, install it with `python -m pip install pyinstaller` first. The package is created in `dist/MrSphereAgent/` and contains a windowless executable, `.env.example`, start/stop scripts, and this guide. Copy that whole folder to a writable location on the test laptop, such as `Documents\MrSphereAgent`. This starts a normal background process; it does not install a service or configure automatic startup.

## Connect another laptop to Sentinel

The laptop owner should be present and agree to the test. The agent reports device and system health and can receive administrator-approved response commands from Sentinel.

1. Make Sentinel reachable from the other laptop. For a same-Wi-Fi LAN test, find the Sentinel computer's private IPv4 address with `ipconfig`, then start the backend from the Sentinel project root:

   ```powershell
   .\backend\run_local.ps1 -BindHost 0.0.0.0
   ```

   This uses the local SQLite database. If Windows Firewall blocks the connection, allow inbound TCP port 8000 on the **Private** profile only. For a temporary test, run PowerShell as Administrator and use:

   ```powershell
   New-NetFirewallRule -DisplayName "MrSphere Sentinel LAN Test" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8000 -Profile Private
   ```

2. On the agent laptop, copy `.env.example` to `.env`. Set `MRS_SERVER_URL` to `http://<Sentinel-private-IP>:8000`, and set `MRS_AGENT_ENROLLMENT_KEY` to the same enrollment key configured in Sentinel. For this isolated LAN-only HTTP test, also set `MRS_ALLOW_INSECURE_HTTP=true`.
3. Run `Start-MrSphereAgent.ps1` to start it without a window. On first run it enrolls and saves a unique device credential under the current user's `%LOCALAPPDATA%\MrSphere\Agent`; later runs reuse that credential. The device should appear online in the Sentinel dashboard while the agent is running.
4. To stop it, run `Stop-MrSphereAgent.ps1`. Check `%LOCALAPPDATA%\MrSphere\Agent\agent.log` if it does not connect. The process remains visible in Windows Task Manager while running.

Do not use the LAN HTTP exception over the public internet. For a laptop outside the same private network, use a reachable HTTPS deployment or a private VPN connection to Sentinel. Do not expose the development server directly with router port forwarding.

Configuration can be supplied as environment variables or in a `.env` file beside the agent executable (or beside `run.py` when running from source):

| Variable | Default | Purpose |
| --- | --- | --- |
| `MRS_SERVER_URL` | `http://127.0.0.1:8000` | Sentinel backend base URL |
| `MRS_AGENT_ENROLLMENT_KEY` | empty | One-time/bootstrap key used to enroll this endpoint |
| `MRS_ALLOW_INSECURE_HTTP` | `false` | Explicit exception for isolated LAN testing only; remote HTTP is rejected by default |
| `MRS_HEARTBEAT_INTERVAL` | `15` seconds | Delay between health reports and command polls |
| `MRS_COLLECT_GEOLOCATION` | `false` | Opt-in collection of public IP, approximate location, and Wi-Fi details |
| `MRS_COLLECT_USER_ACTIVITY` | `false` | Opt-in collection of active window, logged-in username, and foreground applications |

Set the same high-entropy `MRS_AGENT_ENROLLMENT_KEY` on Sentinel and the agent. On first run, Sentinel issues a unique credential for that device. The agent saves it in the current Windows user's `%LOCALAPPDATA%\MrSphere\Agent\agent-credential.json`; ongoing requests use that per-device credential, and Sentinel stores only its hash. Status output is appended to `%LOCALAPPDATA%\MrSphere\Agent\agent.log`. The credential stays outside the portable package. Keep `.env` private. To revoke an endpoint, clear its credential in the Sentinel database; re-enrollment requires the bootstrap key.

Remote agent traffic must use HTTPS. For an isolated LAN test only, HTTP can be enabled explicitly with `MRS_ALLOW_INSECURE_HTTP=true` on the agent. Never use that exception over the public internet. Install the agent only on devices the organization owns or is authorized to monitor. User activity and device telemetry can contain sensitive information; obtain consent and define retention/access rules before deployment.

Geolocation and user-activity collection are disabled unless their corresponding `MRS_COLLECT_*` setting is explicitly enabled. Leave them disabled unless they are necessary, approved, and disclosed to affected users.

