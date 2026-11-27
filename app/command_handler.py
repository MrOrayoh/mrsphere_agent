import base64
import ctypes
import json
import os
import shutil
import subprocess
from app.file_browser import list_directory
from app.security import (
    calculate_file_hash,
    isolate_host_network,
    list_running_processes,
    terminate_process,
    unisolate_host_network
)
from app.network import get_active_connections, get_network_interfaces, get_listening_ports


def normalize_path(path_str):
    """Normalize raw path string to handle relative shortcuts, Windows backslashes, and quotes."""
    if not path_str:
        return ""

    cleaned = str(path_str).strip().strip("\"'")
    user_profile = os.environ.get("USERPROFILE", "C:\\Users\\Default")
    lowered = cleaned.lower()

    # Expand common shortcuts and system folders
    if lowered in ["desktop", "office"]:
        cleaned = os.path.join(user_profile, "Desktop")
    elif lowered == "downloads":
        cleaned = os.path.join(user_profile, "Downloads")
    elif lowered == "documents":
        cleaned = os.path.join(user_profile, "Documents")
    elif lowered in ["c:\\user", "c:/user", "c:\\users", "c:/users"]:
        cleaned = "C:\\Users"

    return os.path.normpath(cleaned)


def download_file(path):
    try:
        target_path = normalize_path(path)
        if not os.path.exists(target_path):
            return {
                "success": False,
                "type": "download",
                "error": "File does not exist: " + target_path,
            }

        with open(target_path, "rb") as file:
            data = base64.b64encode(file.read()).decode()

        return {
            "success": True,
            "type": "download",
            "filename": os.path.basename(target_path),
            "data": data,
        }

    except Exception as e:
        return {"success": False, "type": "download", "error": str(e)}


def execute_command(command_payload):
    # Safe extraction whether command comes as string or dict object
    if isinstance(command_payload, dict):
        command = command_payload.get("command", "") or command_payload.get("action", "")
    else:
        command = str(command_payload)

    print("[AGENT EXECUTE] Received command:", repr(command))
    command = command.strip()

    if not command or command.lower() == "none":
        return {"success": False, "error": "No valid command provided."}
    if len(command) > 1024:
        return {"success": False, "error": "Command exceeds the maximum supported length."}

    # --- EDR Defense & Quarantine Commands ---
    if command in ["isolate", "quarantine"]:
        return isolate_host_network()

    elif command in ["unisolate", "unquarantine", "restore"]:
        return unisolate_host_network()

    # --- EDR Process & Network Telemetry Commands ---
    elif command in ["procs", "processes", "pslist"]:
        procs = list_running_processes()
        return {
            "success": True,
            "type": "processes",
            "count": len(procs),
            "data": procs
        }

    elif command in ["netconns", "sockets", "connections"]:
        conns = get_active_connections()
        return {
            "success": True,
            "type": "connections",
            "count": len(conns),
            "data": conns
        }

    elif command in ["listeners", "listening"]:
        listeners = get_listening_ports()
        return {
            "success": True,
            "type": "listeners",
            "count": len(listeners),
            "data": listeners
        }

    elif command in ["interfaces", "nics"]:
        nics = get_network_interfaces()
        return {
            "success": True,
            "type": "interfaces",
            "data": nics
        }

    # --- Forensic File Hashing ---
    elif command.startswith("hash "):
        path = normalize_path(command[5:])
        return calculate_file_hash(path)

    # --- Process Termination ---
    elif command.startswith("kill "):
        pid_or_name = command[5:].strip()
        res = terminate_process(pid_or_name)
        if isinstance(res, dict) and res.get("success"):
            return res["message"]
        return res.get("error", "Failed to terminate process.")

    # --- System Power & Lock Commands ---
    elif command == "lock":
        try:
            result = ctypes.windll.user32.LockWorkStation()
            if result != 0:
                return "Workstation locked successfully."
            subprocess.run(
                ["rundll32.exe", "user32.dll,LockWorkStation"],
                check=True,
                timeout=10,
            )
            return "Lock command dispatched via fallback execution."
        except Exception as e:
            return f"Failed to lock workstation: {str(e)}"

    elif command == "restart":
        subprocess.run(["shutdown", "/r", "/t", "0"], check=True, timeout=10)
        return "Restart command executed."

    elif command == "shutdown":
        subprocess.run(["shutdown", "/s", "/t", "0"], check=True, timeout=10)
        return "Shutdown command executed."

    # --- Remote File System Operations ---
    elif command.startswith("download "):
        path = command[9:].strip()
        return download_file(path)

    elif command.startswith("ls ") or command == "ls":
        raw_path = command[3:].strip() if len(command) > 2 else "."
        norm_path = normalize_path(raw_path)
        try:
            res = list_directory(norm_path)
            res["type"] = "file_listing"
            return res
        except Exception as e:
            return {"success": False, "type": "file_listing", "error": f"Error listing directory '{norm_path}': {str(e)}"}

    elif command.startswith("delete "):
        path = normalize_path(command[7:])
        try:
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            return f"Successfully deleted: {path}"
        except Exception as e:
            return f"Error deleting path: {str(e)}"

    elif command.startswith("mkdir "):
        path = normalize_path(command[6:])
        try:
            os.makedirs(path, exist_ok=True)
            return f"Folder created successfully: {path}"
        except Exception as e:
            return f"Error creating directory: {str(e)}"

    elif command.startswith("rename "):
        parts = command.split("|")
        if len(parts) >= 3:
            old = normalize_path(parts[1])
            new = normalize_path(parts[2])
            try:
                os.rename(old, new)
                return f"Renamed '{old}' to '{new}'"
            except Exception as e:
                return f"Error renaming file: {str(e)}"
        return "Error: Invalid rename command format. Expected: rename|old_path|new_path"

    # --- System Diagnostics Shortcuts ---
    elif command in ["whoami", "ipconfig", "ifconfig", "ps", "tasklist"]:
        diagnostic_commands = {
            "whoami": ["whoami"],
            "ipconfig": ["ipconfig", "/all"],
            "ifconfig": ["ipconfig", "/all"],
            "ps": ["tasklist"],
            "tasklist": ["tasklist"],
        }
        try:
            result = subprocess.run(
                diagnostic_commands[command],
                shell=False,
                capture_output=True,
                text=True,
                timeout=20
            )

            if result.stdout and result.stdout.strip():
                return result.stdout.strip()

            if result.stderr and result.stderr.strip():
                return result.stderr.strip()

            return "Command executed successfully (no stdout returned)."

        except subprocess.TimeoutExpired:
            return "Execution timed out after 20 seconds."
        except Exception as e:
            return f"Execution error: {str(e)}"

    # Never interpret an unknown server command as an operating-system shell command.
    return {
        "success": False,
        "error": "Unsupported command. Arbitrary shell execution is disabled.",
    }
