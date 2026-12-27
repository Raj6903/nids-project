from scapy.all import conf, sniff

print("Network interfaces found:")
print(conf.ifaces)
print("\nCapturing on:", conf.iface.description)
print("Open a website now...\n")

packets = sniff(count=10, filter="ip", timeout=20,
                prn=lambda p: p.summary())

print(f"\nCaptured {len(packets)} packets")