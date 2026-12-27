
from scapy.all import AsyncSniffer

from parser import MAX_PACKETS, packet_to_row


class LiveCapture:
    def __init__(self):
        self.sniffer = None
        self.rows = []

    def _add(self, pkt):
        row = packet_to_row(pkt)
        if row and len(self.rows) < MAX_PACKETS:
            self.rows.append(row)

    def start(self):
        self.rows = []

        sniffer = AsyncSniffer(
            filter="ip or ip6",
            prn=self._add,
            store=False
        )

        sniffer.start()
        self.sniffer = sniffer

    def stop(self):
        if self.sniffer and self.sniffer.running:
            self.sniffer.stop()

        if self.sniffer:
            self.sniffer.join(timeout=1)

        self.sniffer = None

        rows, self.rows = self.rows, []
        return rows
