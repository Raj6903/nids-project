import time
from pathlib import Path

from scapy.layers.inet import ICMP, IP, TCP, UDP
from scapy.layers.l2 import Ether
from scapy.utils import wrpcap

packets = []
start = time.time()


def add(src, layer, offset):
    pkt = (Ether(src="02:00:00:00:00:01", dst="02:00:00:00:00:02")
           / IP(src=src, dst="192.168.1.20") / layer)
    pkt.time = start + offset
    packets.append(pkt)


for i in range(20):  # normal web traffic
    add("192.168.1.10", TCP(sport=50000, dport=80, flags="PA"), i)
for i in range(50):  # port scan pattern
    add("192.168.1.50", TCP(sport=40000, dport=20 + i, flags="S"), 20 + i * 0.1)
for i in range(30):  # repeated connection attempts
    add("192.168.1.60", TCP(sport=41000 + i, dport=22, flags="S"), 30 + i * 0.2)
for i in range(5):
    add("192.168.1.10", UDP(sport=50001, dport=53), 40 + i)
for i in range(3):
    add("192.168.1.10", ICMP(), 50 + i)

out = Path(__file__).parent.parent / "data" / "sample.pcap"
out.parent.mkdir(exist_ok=True)
wrpcap(str(out), packets)
print(f"Wrote {len(packets)} packets to {out}")