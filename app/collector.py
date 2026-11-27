import socket
import platform
import uuid
import psutil
import datetime
import os
from app.security import get_quarantine_status
from app.geolocation import get_device_location
from app.activity_tracker import get_device_activity


def collect_system_information():
    """
    Gathers comprehensive endpoint telemetry for EDR monitoring, physical geolocation tracking,
    and live user/system activity surveillance.
    """
    try:
        hostname = socket.gethostname()
        try:
            ip_address = socket.gethostbyname(hostname)
        except Exception:
            ip_address = "127.0.0.1"

        # Memory telemetry
        vmem = psutil.virtual_memory()
        # Disk telemetry
        disk_root = "C:\\" if platform.system() == "Windows" else "/"
        try:
            disk = psutil.disk_usage(disk_root)
            disk_percent = disk.percent
        except Exception:
            disk_percent = 0.0

        # Boot time & uptime
        boot_timestamp = psutil.boot_time()
        uptime_seconds = int(datetime.datetime.utcnow().timestamp() - boot_timestamp)

        # Process & Network count
        try:
            process_count = len(psutil.pids())
        except Exception:
            process_count = 0

        try:
            connection_count = len(psutil.net_connections(kind="inet"))
        except Exception:
            connection_count = 0

        # MAC address extraction
        mac_addr = ':'.join(['{:02x}'.format((uuid.getnode() >> ele) & 0xff) for ele in range(0, 48, 8)][::-1])

        # Sensitive location and user activity telemetry are opt-in.
        collect_location = os.getenv("MRS_COLLECT_GEOLOCATION", "false").strip().lower() in {"1", "true", "yes"}
        collect_activity = os.getenv("MRS_COLLECT_USER_ACTIVITY", "false").strip().lower() in {"1", "true", "yes"}
        location = get_device_location() if collect_location else {
            "latitude": None, "longitude": None, "city": None, "region": None,
            "country": None, "country_code": None, "public_ip": None,
            "isp": None, "wifi": {},
        }
        activity = get_device_activity() if collect_activity else {}

        return {
            "device_id": str(uuid.getnode()),
            "mac_address": mac_addr,
            "hostname": hostname,
            "ip_address": ip_address,
            "operating_system": platform.system(),
            "os_version": platform.release(),
            "os_build": platform.version(),
            "architecture": platform.machine(),
            "cpu_usage": round(psutil.cpu_percent(interval=0.3), 1),
            "cpu_cores": psutil.cpu_count(logical=True),
            "memory_usage": round(vmem.percent, 1),
            "memory_total_gb": round(vmem.total / (1024 ** 3), 2),
            "memory_used_gb": round(vmem.used / (1024 ** 3), 2),
            "disk_usage": round(disk_percent, 1),
            "uptime_seconds": uptime_seconds,
            "boot_time": boot_timestamp,
            "process_count": process_count,
            "connection_count": connection_count,
            "is_isolated": get_quarantine_status(),
            "agent_version": "2.5.0-EDR-PRO",
            "last_seen": datetime.datetime.utcnow().isoformat() + "Z",
            
            # Geolocation telemetry
            "location": location,
            "latitude": location.get("latitude"),
            "longitude": location.get("longitude"),
            "city": location.get("city"),
            "region": location.get("region"),
            "country": location.get("country"),
            "public_ip": location.get("public_ip"),
            "isp": location.get("isp"),
            "wifi_ssid": location.get("wifi", {}).get("ssid"),
            "wifi_bssid": location.get("wifi", {}).get("bssid"),
            "wifi_signal": location.get("wifi", {}).get("signal"),

            # Live User Activity telemetry
            "activity": activity,
            "active_window_title": activity.get("active_window_title"),
            "active_app_name": activity.get("active_app_name"),
            "user_state": activity.get("user_state"),
            "idle_seconds": activity.get("idle_seconds"),
            "logged_in_user": activity.get("logged_in_user"),
            "activity_summary": activity.get("summary")
        }
    except Exception as e:
        return {
            "hostname": "UNKNOWN",
            "ip_address": "127.0.0.1",
            "operating_system": platform.system(),
            "cpu_usage": 0,
            "memory_usage": 0,
            "disk_usage": 0,
            "error": str(e)
        }
