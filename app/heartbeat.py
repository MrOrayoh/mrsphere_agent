import requests
from app.config import SERVER


def send_heartbeat(data):
    try:
        response = requests.post(
            f"{SERVER}/agent/heartbeat",
            json=data,
            timeout=10
        )
        print(f"[HEARTBEAT STATUS]: {response.status_code}")
        
        if response.status_code == 200:
            return response.json()
        return {"command": None}
        
    except Exception as e:
        print(f"[HEARTBEAT ERROR]: {e}")
        return {"command": None}


def send_command_result(device_ip, command, output):
    """Sends terminal command execution output back to the server."""
    try:
        payload = {
            "device_ip": device_ip,
            "command": command,
            "output": output
        }
        response = requests.post(
            f"{SERVER}/agent/result",
            json=payload,
            timeout=10
        )
        print(f"[RESULT POST STATUS]: {response.status_code}")
        return response.status_code == 200
    except Exception as e:
        print(f"[RESULT POST ERROR]: {e}")
        return False