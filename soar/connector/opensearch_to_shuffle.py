import json
import time
import ipaddress
import requests
from pathlib import Path
from getpass import getpass

BASE = "http://localhost:9200"
DETECTOR = "5AbFGKIBmrIclNiHW6D4"
API = f"{BASE}/_plugins/_security_analytics"
WEBHOOK = getpass("URL webhook Shuffle : ")

STATE = Path(__file__).with_name("processed.json")
processed = set(json.loads(STATE.read_text())) if STATE.exists() else set()

def get(url):
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.json()

def process():
    alerts = get(f"{API}/alerts?detector_id={DETECTOR}")["alerts"]
    findings = get(f"{API}/findings/_search?detector_id={DETECTOR}")["findings"]
    lookup = {f["id"]: f for f in findings}

    for alert in alerts:
        if alert["state"] != "ACTIVE":
            continue

        for reference in alert.get("related_doc_ids", []):
            doc_id, index = reference.split("|", 1)
            incident_id = f'{alert["id"]}-{doc_id}'

            if incident_id in processed:
                continue

            if index != "soc-windows-security":
                continue

            event = get(f"{BASE}/{index}/_doc/{doc_id}")["_source"]

            if event.get("Computer") != "SOC-TEST-WIN01":
                continue

            if event.get("EventID") != 4625:
                continue

            try:
                ip = str(ipaddress.ip_address(event.get("IpAddress", "")))
            except ValueError:
                continue

            if ip not in {"192.0.2.50", "203.0.113.99", "198.51.100.25"}:
                continue

            rules = [
                q for fid in alert["finding_ids"]
                for q in lookup.get(fid, {}).get("queries", [])
            ]

            rule = next(
                (q for q in rules
                 if q["name"] == "SOC Windows Failed Authentication"),
                None
            )

            if not rule or not event.get("@timestamp"):
                continue

            payload = {
                "alert_id": incident_id,
                "rule_name": rule["name"],
                "severity": "Medium",
                "source_ip": ip,
                "username": "test-user",
                "event_id": event["EventID"],
                "mitre_technique": "T1110",
                "timestamp": event["@timestamp"]
            }

            response = requests.post(WEBHOOK, json=payload, timeout=30)
            response.raise_for_status()

            if response.json().get("success") is not True:
                raise RuntimeError("Webhook rejected")

            processed.add(incident_id)
            STATE.write_text(json.dumps(sorted(processed)))
            print(f"[FORWARDED] {incident_id} | {ip}", flush=True)

print("[STARTED] OpenSearch -> Shuffle", flush=True)

while True:
    try:
        process()
    except Exception as error:
        print(f"[ERROR] {type(error).__name__}", flush=True)
    time.sleep(15)