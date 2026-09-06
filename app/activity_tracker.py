import ctypes
import os
import sys
import time
import psutil


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [
        ('cbSize', ctypes.c_uint),
        ('dwTime', ctypes.c_uint),
    ]


def get_idle_duration_seconds():
    """
    Returns the number of seconds since the user touched the keyboard or mouse on Windows.
    """
    if sys.platform != "win32":
        return 0

    try:
        last_input_info = LASTINPUTINFO()
        last_input_info.cbSize = ctypes.sizeof(LASTINPUTINFO)
        if ctypes.windll.user32.GetLastInputInfo(ctypes.byref(last_input_info)):
            millis = ctypes.windll.kernel32.GetTickCount() - last_input_info.dwTime
            return max(0, int(millis / 1000.0))
    except Exception:
        pass
    return 0


def get_active_window_info():
    """
    Captures the title of the active foreground window currently being viewed or typed into,
    along with its process ID and executable name.
    """
    window_info = {
        "title": "Desktop / Lock Screen",
        "process_name": "System",
        "pid": 0
    }

    if sys.platform != "win32":
        return window_info

    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd:
            # Extract window title text
            length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
            buff = ctypes.create_unicode_buffer(length + 1)
            ctypes.windll.user32.GetWindowTextW(hwnd, buff, length + 1)
            title = buff.value.strip()
            if title:
                window_info["title"] = title

            # Extract process ID associated with the foreground window
            pid = ctypes.c_ulong()
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value:
                window_info["pid"] = pid.value
                try:
                    proc = psutil.Process(pid.value)
                    window_info["process_name"] = proc.name()
                except Exception:
                    window_info["process_name"] = f"PID {pid.value}"
    except Exception:
        pass

    return window_info


def get_top_resource_consumers(limit=5):
    """
    Returns top active processes by CPU and Memory usage.
    """
    consumers = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
        try:
            info = proc.info
            consumers.append({
                "pid": info['pid'],
                "name": info['name'] or "Unknown",
                "cpu": round(info['cpu_percent'] or 0.0, 1),
                "ram": round(info['memory_percent'] or 0.0, 1)
            })
        except Exception:
            continue

    consumers.sort(key=lambda x: (x['cpu'] + x['ram']), reverse=True)
    return consumers[:limit]


def get_device_activity():
    """
    Synthesizes a comprehensive snapshot of what the device and user are doing right now.
    """
    idle_secs = get_idle_duration_seconds()
    win_info = get_active_window_info()
    top_apps = get_top_resource_consumers(5)

    # Determine user presence state
    if idle_secs < 60:
        user_state = "ACTIVE"
    elif idle_secs < 300:
        user_state = "IDLE"
    else:
        user_state = "AWAY"

    logged_in_user = os.environ.get("USERNAME") or os.environ.get("USER") or "Administrator"

    # Construct contextual activity summary
    app_label = win_info["process_name"].replace(".exe", "")
    if user_state == "ACTIVE":
        summary = f"User '{logged_in_user}' is actively working in {app_label} ('{win_info['title']}')."
    elif user_state == "IDLE":
        summary = f"User '{logged_in_user}' is idle ({idle_secs}s). Foreground application is {app_label}."
    else:
        summary = f"Host is unattended (away for {idle_secs // 60}m). Last active in {app_label}."

    return {
        "active_window_title": win_info["title"],
        "active_app_name": win_info["process_name"],
        "active_pid": win_info["pid"],
        "user_state": user_state,
        "idle_seconds": idle_secs,
        "logged_in_user": logged_in_user,
        "summary": summary,
        "top_active_apps": top_apps
    }
