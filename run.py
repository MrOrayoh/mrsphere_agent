import json
import time
import requests

from app.collector import collect_system_information
from app.command_handler import execute_command
from app import config

SERVER = config.SERVER
HEARTBEAT_INTERVAL = config.HEARTBEAT_INTERVAL
AGENT_HEADERS = config.agent_headers()


def enroll_agent(device_info):
    if not config.ENROLLMENT_KEY:
        print("[ENROLLMENT ERROR] Configure MRS_AGENT_ENROLLMENT_KEY on Sentinel and this agent.")
        return False
    try:
        response = requests.post(
            f"{SERVER}/agent/enroll",
            json=device_info,
            headers={"X-Agent-Enrollment-Key": config.ENROLLMENT_KEY},
            timeout=10,
        )
        response.raise_for_status()
        credentials = response.json().get("data") or {}
        agent_id = credentials.get("agent_id")
        agent_token = credentials.get("agent_token")
        if not agent_id or not agent_token:
            raise ValueError("Sentinel returned an incomplete enrollment response.")
        config.save_agent_credentials(str(agent_id), str(agent_token))
        print(f"[ENROLLMENT] Agent {agent_id} enrolled with its own device credential.")
        return True
    except Exception as error:
        print(f"[ENROLLMENT ERROR] {error}")
        return False


def run_agent_loop():
    print("=" * 50)
    print("  MrSphere EDR Sentinel Agent v2.5.0 Initiated")
    print(f"  Target Server: {SERVER}")
    if config.TOKEN:
        print(f"  Agent ID: {config.AGENT_ID}")
    elif config.ENROLLMENT_KEY:
        print("  Enrollment required; Sentinel will issue a unique device credential.")
    else:
        print("  ERROR: MRS_AGENT_ENROLLMENT_KEY is not configured.")
    print("=" * 50)

    while True:
        try:
            # 1. Collect and dispatch high-fidelity telemetry heartbeat
            info = collect_system_information()
            ip_addr = info.get("ip_address", "127.0.0.1")

            if not config.TOKEN:
                if not enroll_agent(info):
                    time.sleep(HEARTBEAT_INTERVAL)
                    continue
                AGENT_HEADERS.update(config.agent_headers())

            try:
                hb_res = requests.post(
                    f"{SERVER}/agent/heartbeat",
                    json=info,
                    headers=AGENT_HEADERS,
                    timeout=5
                )
                if hb_res.ok:
                    print(f"[HEARTBEAT] Accepted by Sentinel (HTTP {hb_res.status_code})")
                else:
                    print(f"[HEARTBEAT] Rejected by Sentinel (HTTP {hb_res.status_code}): {hb_res.text[:240]}")
            except Exception as e:
                print(f"[HEARTBEAT] Connection failed: {e}")

            # 2. Poll server for pending operator commands
            try:
                poll_res = requests.get(
                    f"{SERVER}/commands/poll/{ip_addr}",
                    headers=AGENT_HEADERS,
                    timeout=5
                )
                poll_res.raise_for_status()
                poll_data = poll_res.json()
                command_id = poll_data.get("id")
                command = poll_data.get("command")

                if command:
                    print(f"\n[COMMAND QUEUE] Received Task ID #{command_id}: '{command}'")
                    output = execute_command(command)

                    # 3. Route output according to result type
                    if isinstance(output, dict) and output.get("type") == "download" and output.get("success"):
                        # Send base64 file download to terminal file handler
                        requests.post(
                            f"{SERVER}/terminal/file-output",
                            headers=AGENT_HEADERS,
                            json={
                                "id": command_id,
                                "filename": output.get("filename", "file.bin"),
                                "data": output.get("data", "")
                            },
                            timeout=15
                        )
                        print(f"[COMMAND DONE] File '{output.get('filename')}' uploaded to Sentinel.")

                    elif isinstance(output, dict) and output.get("type") == "file_listing":
                        # Send to file explorer results
                        requests.post(
                            f"{SERVER}/files/result",
                            headers=AGENT_HEADERS,
                            json={
                                "ip_address": ip_addr,
                                "path": output.get("path", ""),
                                "items": output.get("items", [])
                            },
                            timeout=10
                        )
                        # Also complete terminal command record
                        requests.post(
                            f"{SERVER}/terminal/output",
                            headers=AGENT_HEADERS,
                            json={
                                "id": command_id,
                                "output": f"Indexed {len(output.get('items', []))} items in '{output.get('path')}'."
                            },
                            timeout=10
                        )
                        print(f"[COMMAND DONE] Directory listing for '{output.get('path')}' saved.")

                    elif isinstance(output, dict) and output.get("type") in ["processes", "connections", "listeners"]:
                        # Formatted telemetry table
                        requests.post(
                            f"{SERVER}/terminal/output",
                            headers=AGENT_HEADERS,
                            json={
                                "id": command_id,
                                "output": json.dumps(output, indent=2)
                            },
                            timeout=10
                        )
                        print(f"[COMMAND DONE] EDR telemetry dispatched ({output.get('type')}).")

                    else:
                        # Standard string output
                        output_str = json.dumps(output) if isinstance(output, dict) else str(output)
                        requests.post(
                            f"{SERVER}/terminal/output",
                            headers=AGENT_HEADERS,
                            json={
                                "id": command_id,
                                "output": output_str
                            },
                            timeout=10
                        )
                        print("[COMMAND DONE] Terminal output returned to Sentinel.")

            except Exception as e:
                print(f"[POLL ERROR]: {e}")

        except Exception as e:
            print(f"[MAIN LOOP EXCEPTION]: {e}")

        time.sleep(HEARTBEAT_INTERVAL)


if __name__ == "__main__":
    run_agent_loop()
