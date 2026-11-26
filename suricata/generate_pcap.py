from scapy.all import IP, UDP, ICMP, DNS, DNSQR, wrpcap

packets = []

for i in range(10):
    packets.append(
        IP(src="192.0.2.50", dst="192.0.2.10") /
        UDP(sport=53000+i, dport=53) /
        DNS(rd=1, qd=DNSQR(qname="suspicious-login.example"))
    )

for i in range(5):
    packets.append(
        IP(src="198.51.100.25", dst="192.0.2.10") /
        ICMP(type=8, seq=i)
    )

wrpcap("suricata/pcap/soc-traffic.pcap", packets)
print(f"PCAP generated: {len(packets)} packets")
