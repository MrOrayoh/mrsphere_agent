import os
import platform
import datetime


def format_bytes(bytes_count):
    """
    Format byte counts into human-readable strings (KB, MB, GB, TB).
    """
    if not bytes_count:
        return "0 B"
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(bytes_count) < 1024.0:
            return f"{bytes_count:.2f} {unit}"
        bytes_count /= 1024.0
    return f"{bytes_count:.2f} PB"


def get_platform_details():
    """
    Returns granular OS platform and hardware environment metadata.
    """
    return {
        "system": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python_version": platform.python_version()
    }


def get_current_timestamp():
    """
    Returns ISO 8601 UTC timestamp string.
    """
    return datetime.datetime.utcnow().isoformat() + "Z"
