import socket
import psutil


def get_active_connections(limit=80):
    """
    Retrieves active host network sockets (TCP/UDP), local/remote addresses,
    connection states (ESTABLISHED, LISTEN, etc.), and associated process IDs.
    """
    connections = []
    try:
        net_conns = psutil.net_connections(kind="inet")
        for conn in net_conns:
            try:
                proc_name = "N/A"
                if conn.pid:
                    try:
                        proc_name = psutil.Process(conn.pid).name()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        proc_name = f"PID {conn.pid}"

                laddr = f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "0.0.0.0:0"
                raddr = f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "N/A"

                proto = "TCP" if conn.type == socket.SOCK_STREAM else "UDP"

                # Flag external or suspicious remote IPs
                is_external = False
                if conn.raddr and conn.raddr.ip not in ["127.0.0.1", "0.0.0.0", "::1", "::"]:
                    is_external = not (
                        conn.raddr.ip.startswith("192.168.") or
                        conn.raddr.ip.startswith("10.") or
                        conn.raddr.ip.startswith("172.16.")
                    )

                connections.append({
                    "fd": conn.fd,
                    "protocol": proto,
                    "local_address": laddr,
                    "remote_address": raddr,
                    "status": conn.status or "UDP_OPEN",
                    "pid": conn.pid,
                    "process_name": proc_name,
                    "is_external": is_external
                })
            except Exception:
                continue

        # Sort: ESTABLISHED first, then LISTEN
        status_priority = {"ESTABLISHED": 0, "LISTEN": 1, "SYN_SENT": 2, "TIME_WAIT": 3}
        connections.sort(key=lambda x: status_priority.get(x["status"], 4))
        return connections[:limit]

    except (psutil.AccessDenied, Exception) as e:
        return [{"error": str(e), "message": "Elevated agent permissions recommended for full socket inspection"}]


def get_network_interfaces():
    """
    Enumerates host network interfaces, MAC addresses, IPv4, IPv6, and packet statistics.
    """
    interfaces = []
    try:
        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        io_counters = psutil.net_io_counters(pernic=True)

        for nic_name, nic_addrs in addrs.items():
            ipv4 = "N/A"
            mac = "N/A"
            netmask = "N/A"

            for addr in nic_addrs:
                if addr.family == socket.AF_INET:
                    ipv4 = addr.address
                    netmask = addr.netmask
                elif getattr(psutil, "AF_LINK", None) and addr.family == psutil.AF_LINK:
                    mac = addr.address
                elif str(addr.family) in ["Family.AF_LINK", "17", "-1"]:
                    mac = addr.address

            nic_stat = stats.get(nic_name)
            nic_io = io_counters.get(nic_name)

            interfaces.append({
                "interface": nic_name,
                "ipv4": ipv4,
                "mac": mac,
                "netmask": netmask,
                "is_up": nic_stat.isup if nic_stat else False,
                "speed_mbps": nic_stat.speed if nic_stat else 0,
                "bytes_sent": nic_io.bytes_sent if nic_io else 0,
                "bytes_recv": nic_io.bytes_recv if nic_io else 0,
                "packets_sent": nic_io.packets_sent if nic_io else 0,
                "packets_recv": nic_io.packets_recv if nic_io else 0
            })
    except Exception as e:
        interfaces.append({"error": str(e)})

    return interfaces


def get_listening_ports():
    """
    Returns list of ports currently in LISTEN state with listening processes.
    """
    listeners = []
    try:
        for conn in psutil.net_connections(kind="inet"):
            if conn.status == psutil.CONN_LISTEN and conn.laddr:
                proc_name = "System/Unknown"
                if conn.pid:
                    try:
                        proc_name = psutil.Process(conn.pid).name()
                    except Exception:
                        pass
                listeners.append({
                    "port": conn.laddr.port,
                    "ip": conn.laddr.ip,
                    "pid": conn.pid,
                    "process": proc_name,
                    "protocol": "TCP" if conn.type == socket.SOCK_STREAM else "UDP"
                })
    except Exception:
        pass
    return sorted(listeners, key=lambda x: x["port"])
