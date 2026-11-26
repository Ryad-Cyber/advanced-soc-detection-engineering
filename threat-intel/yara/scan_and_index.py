import yara
import requests
import hashlib
from pathlib import Path
from datetime import datetime, timezone

rules = yara.compile(filepath="threat-intel/yara/rules/soc.yar")

for file in Path("threat-intel/yara/samples").glob("*.txt"):
    for match in rules.match(str(file)):
        event = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "filename": file.name,
            "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
            "rule": match.rule,
            "severity": match.meta.get("severity"),
            "engine": "YARA",
            "status": "MATCH"
        }

        response = requests.post(
            "http://localhost:9200/soc-yara-alerts/_doc",
            json=event,
            timeout=10
        )
        response.raise_for_status()
        print(f"{file.name}: {match.rule} | HTTP {response.status_code}")
