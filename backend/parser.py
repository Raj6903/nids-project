from datetime import datetime
from io import BytesIO

from scapy.layers.inet import ICMP, IP, TCP, UDP
from scapy.layers.inet6 import IPv6
from scapy.utils import PcapReader

MAX_PACKETS = 20000


def parse_pcap(data: bytes) -> list[dict]:
    records = []
    with PcapReader(BytesIO(data)) as reader:
        for number, pkt in enumerate(reader):
            if number >= MAX_PACKETS:
                break
            if IP in pkt:
                ip = pkt[IP]
            elif IPv6 in pkt:
                ip = pkt[IPv6]
            else:
                continue  # skip non-IP traffic such as ARP

            row = {
                "timestamp": datetime.fromtimestamp(float(pkt.time)),
                "source_ip": ip.src,
                "destination_ip": ip.dst,
                "protocol": "OTHER",
                "source_port": None,
                "destination_port": None,
                "packet_length": len(pkt),
                "tcp_flags": None,
            }
            if TCP in pkt:
                row.update(protocol="TCP", source_port=pkt[TCP].sport,
                           destination_port=pkt[TCP].dport,
                           tcp_flags=str(pkt[TCP].flags))
            elif UDP in pkt:
                row.update(protocol="UDP", source_port=pkt[UDP].sport,
                           destination_port=pkt[UDP].dport)
            elif ICMP in pkt:
                row["protocol"] = "ICMP"
            records.append(row)
    return records