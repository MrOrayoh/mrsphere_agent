import socket
import platform
import uuid
import psutil


def collect_system_information():

    return {

        "device_id": str(uuid.getnode()),

        "hostname": socket.gethostname(),

        "ip_address": socket.gethostbyname(
            socket.gethostname()
        ),

        "operating_system": platform.system(),

        "os_version": platform.release(),

        "cpu_usage": psutil.cpu_percent(interval=1),

        "memory_usage": psutil.virtual_memory().percent,

        "disk_usage": psutil.disk_usage("/").percent
    }