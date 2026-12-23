from collections import Counter, defaultdict
from datetime import timedelta

# Thresholds you can tune: (limit, window in seconds)
RULES = {
    "port_scan": (15, 60),        # different ports tried
    "repeated_conn": (20, 60),    # attempts on one port
    "high_rate": (100, 10),       # packets from one source
    "udp_icmp_flood": (50, 10),   # UDP or ICMP packets
}


def peak_in_window(events, seconds):
    """Most distinct values seen inside any time window."""
    events.sort(key=lambda e: e[0])
    seen, left, best, best_time = Counter(), 0, 0, None
    for time, value in events:
        seen[value] += 1
        while time - events[left][0] > timedelta(seconds=seconds):
            old = events[left][1]
            seen[old] -= 1
            if seen[old] == 0:
                del seen[old]
            left += 1
        if len(seen) > best:
            best, best_time = len(seen), time
    return best, best_time


def detect(rows):
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        t, src, dst = r["timestamp"], r["source_ip"], r["destination_ip"]
        flags = r["tcp_flags"] or ""
        # SYN without ACK means "I want to open a connection"
        if "S" in flags and "A" not in flags:
            port = r["destination_port"]
            groups["port_scan", src, dst].append((t, port))
            groups["repeated_conn", src, dst].append((t, i, port))
        groups["high_rate", src, None].append((t, i))
        if r["protocol"] in ("UDP", "ICMP"):
            groups["udp_icmp_flood", src, None].append((t, i))

    # Split connection attempts by destination port
    for key in [k for k in groups if k[0] == "repeated_conn"]:
        for t, i, port in groups.pop(key):
            groups["repeated_port", key[1], key[2], port].append((t, i))

    names = {
        "port_scan": "Possible port scanning",
        "repeated_conn": "Repeated connection attempts",
        "high_rate": "Unusual traffic volume",
        "udp_icmp_flood": "Unusual UDP/ICMP activity",
    }
    alerts = []
    for key, events in groups.items():
        rule = "repeated_conn" if key[0] == "repeated_port" else key[0]
        limit, seconds = RULES[rule]
        count, when = peak_in_window(events, seconds)
        if count < limit:
            continue
        unit = "different ports" if rule == "port_scan" else "packets"
        if key[0] == "repeated_port":
            unit = f"attempts on port {key[3]}"
        alerts.append({
            "alert_type": names[rule],
            "source_ip": key[1],
            "destination_ip": key[2],
            "severity": "High" if count >= limit * 2 else "Medium",
            "reason": f"{count} {unit} within {seconds}s (limit {limit})",
            "event_time": when,
        })
    return alerts