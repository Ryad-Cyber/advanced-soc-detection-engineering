from scapy.all import IP, TCP, Raw, wrpcap

c = "192.0.2.50"
s = "192.0.2.10"
request = b"GET /soc-test HTTP/1.1\r\nHost: test.example\r\n\r\n"

packets = [
    IP(src=c,dst=s)/TCP(sport=51000,dport=80,flags="S",seq=100),
    IP(src=s,dst=c)/TCP(sport=80,dport=51000,flags="SA",seq=200,ack=101),
    IP(src=c,dst=s)/TCP(sport=51000,dport=80,flags="A",seq=101,ack=201),
    IP(src=c,dst=s)/TCP(sport=51000,dport=80,flags="PA",seq=101,ack=201)/Raw(request),
    IP(src=s,dst=c)/TCP(sport=80,dport=51000,flags="A",seq=201,ack=101+len(request))
]

wrpcap("suricata/pcap/http-test.pcap", packets)
