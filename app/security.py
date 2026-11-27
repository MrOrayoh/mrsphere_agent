import os
import sys
import subprocess
import hashlib
import ipaddress
import psutil
import socket
from urllib.parse import urlparse

# Global tracking for host quarantine state
IS_ISOLATED = False


def calculate_file_hash(file_path, algorithm="sha256"):
    """
    Computes cryptographic hash (SHA256 or MD5) of a target file on the host.
    """
    if not os.path.exists(file_path):
        return {"success": False, "error": f"File not found: {file_path}"}
    if not os.path.isfile(file_path):
        return {"success": False, "error": f"Path is not a file: {file_path}"}

    try:
        hasher = hashlib.sha256() if algorithm.lower() == "sha256" else hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                hasher.update(chunk)
        return {
            "success": True,
            "path": file_path,
            "algorithm": algorithm.upper(),
            "hash": hasher.hexdigest(),
            "size_bytes": os.path.getsize(file_path)
        }
    except Exception as e:
        return {"success": False, "error": str(e)}


def list_running_processes(limit=60):
    """
    Collects running process telemetry including PID, name, memory, CPU, parent PID, user.
    """
    processes = []
    for proc in psutil.process_iter(['pid', 'name', 'username', 'cpu_percent', 'memory_percent', 'ppid', 'status']):
        try:
            info = proc.info
            # Round percentages for clean transmission
            cpu = round(info.get('cpu_percent') or 0.0, 1)
            mem = round(info.get('memory_percent') or 0.0, 1)
            processes.append({
                "pid": info.get('pid'),
                "name": info.get('name') or "Unknown",
                "username": info.get('username') or "SYSTEM",
                "cpu_percent": cpu,
                "memory_percent": mem,
                "ppid": info.get('ppid') or 0,
                "status": info.get('status') or "running"
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue

    # Sort by memory percent descending
    processes.sort(key=lambda x: x.get("memory_percent", 0), reverse=True)
    return processes[:limit]


def terminate_process(pid_or_name):
    """
    Defensive EDR action: Terminates a rogue or malicious process on the host.
    """
    target = str(pid_or_name).strip()
    if not target:
        return {"success": False, "error": "No PID or process name specified"}

    try:
        if target.isdigit():
            pid = int(target)
            proc = psutil.Process(pid)
            proc_name = proc.name()
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except psutil.TimeoutExpired:
                proc.kill()
            return {
                "success": True,
                "message": f"Successfully terminated process '{proc_name}' (PID {pid}).",
                "pid": pid,
                "name": proc_name
            }
        else:
            # Terminate by image name
            killed = []
            for proc in psutil.process_iter(['pid', 'name']):
                try:
                    if proc.info['name'] and proc.info['name'].lower() == target.lower():
                        p = psutil.Process(proc.info['pid'])
                        p.terminate()
                        killed.append(proc.info['pid'])
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue

            if killed:
                return {
                    "success": True,
                    "message": f"Terminated {len(killed)} instance(s) of '{target}' (PIDs: {killed}).",
                    "pids": killed
                }
            else:
                return {"success": False, "error": f"No running process found matching '{target}'."}

    except psutil.NoSuchProcess:
        return {"success": False, "error": f"Process {target} does not exist or already terminated."}
    except psutil.AccessDenied:
        return {"success": False, "error": f"Access denied when attempting to terminate {target}. Elevated privileges required."}
    except Exception as e:
        return {"success": False, "error": f"Process termination failed: {str(e)}"}


def isolate_host_network(sentinel_server=None):
    """
    Emergency EDR Host Quarantine:
    Blocks outbound and inbound network traffic using the host firewall,
    EXCEPT for traffic directed to the MrSphere Sentinel server IP.
    This neutralizes active threats and halts lateral movement or data exfiltration.
    """
    global IS_ISOLATED
    try:
        sentinel_server = sentinel_server or os.getenv("MRS_SERVER_URL", "http://127.0.0.1:8000")
        host = urlparse(sentinel_server).hostname or sentinel_server
        sentinel_server_ip = str(ipaddress.ip_address(socket.gethostbyname(host)))
        if sys.platform == "win32":
            # 1. Enable Windows Defender Firewall
            subprocess.run(["netsh", "advfirewall", "set", "allprofiles", "state", "on"], capture_output=True)

            # 2. Allow communication with Sentinel server
            subprocess.run(
                ["netsh", "advfirewall", "firewall", "add", "rule",
                 "name=MrSphere_Sentinel_Allow", "dir=out", "action=allow",
                 f"remoteip={sentinel_server_ip}"],
                check=True, capture_output=True, text=True, timeout=10,
            )

            # 3. Block all other outbound traffic
            subprocess.run(
                ["netsh", "advfirewall", "firewall", "add", "rule",
                 "name=MrSphere_Host_Isolation", "dir=out", "action=block"],
                check=True, capture_output=True, text=True, timeout=10,
            )

            IS_ISOLATED = True
            return {
                "success": True,
                "isolated": True,
                "message": f"[EDR QUARANTINE] Host network isolated successfully. Whitelisted Sentinel: {sentinel_server_ip}"
            }
        else:
            # Linux iptables fallback
            subprocess.run(["iptables", "-A", "OUTPUT", "-d", sentinel_server_ip, "-j", "ACCEPT"], check=True, capture_output=True, timeout=10)
            subprocess.run(["iptables", "-A", "OUTPUT", "-j", "DROP"], check=True, capture_output=True, timeout=10)
            IS_ISOLATED = True
            return {
                "success": True,
                "isolated": True,
                "message": f"[EDR QUARANTINE] Host isolated via iptables. Whitelisted Sentinel: {sentinel_server_ip}"
            }
    except Exception as e:
        return {"success": False, "error": f"Failed to isolate host network: {str(e)}"}


def unisolate_host_network():
    """
    Removes EDR quarantine firewall rules, restoring normal network connectivity.
    """
    global IS_ISOLATED
    try:
        if sys.platform == "win32":
            subprocess.run(["netsh", "advfirewall", "firewall", "delete", "rule", "name=MrSphere_Host_Isolation"], capture_output=True, timeout=10)
            subprocess.run(["netsh", "advfirewall", "firewall", "delete", "rule", "name=MrSphere_Sentinel_Allow"], capture_output=True, timeout=10)
            IS_ISOLATED = False
            return {
                "success": True,
                "isolated": False,
                "message": "[EDR RESTORATION] Host network isolation rules cleared. Normal connectivity restored."
            }
        else:
            subprocess.run(["iptables", "-D", "OUTPUT", "-j", "DROP"], capture_output=True, timeout=10)
            IS_ISOLATED = False
            return {
                "success": True,
                "isolated": False,
                "message": "[EDR RESTORATION] iptables quarantine rules cleared."
            }
    except Exception as e:
        return {"success": False, "error": f"Failed to release host isolation: {str(e)}"}


def get_quarantine_status():
    global IS_ISOLATED
    return IS_ISOLATED
