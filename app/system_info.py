import socket
import platform
import psutil
from datetime import datetime


def get_system_info():

    return {

        "hostname": socket.gethostname(),

        "ip_address": socket.gethostbyname(socket.gethostname()),

        "operating_system": platform.system(),

        "os_version": platform.release(),

        "cpu_usage": psutil.cpu_percent(interval=1),

        "memory_usage": psutil.virtual_memory().percent,

        "disk_usage": psutil.disk_usage("/").percent,

        "boot_time": psutil.boot_time(),

        "last_seen": datetime.utcnow().isoformat(),

        "agent_version": "1.0.0"

    }