import json
from taxii2client.v21 import Server

base = "threat-intel/stix-taxii"

with open(f"{base}/medallion/soc-config.json") as f:
    config = json.load(f)

with open(f"{base}/indicators.json") as f:
    bundle = json.load(f)

server = Server(
    "http://127.0.0.1:5002/taxii2/",
    user="admin",
    password=config["users"]["admin"]
)

collection = next(
    c for root in server.api_roots
    for c in root.collections
    if c.id == "91a7b528-80eb-42ed-a74d-c6fbd5a26116"
)

print("TAXII 2.1 - Advanced SOC")
print("Collection:", collection.title)

status = collection.add_objects({"objects": bundle["objects"]})

print("Transfer status:", status.status)
print("Successful objects:", status.success_count)
print("Failed objects:", status.failure_count)

received = collection.get_objects()["objects"]
expected = {obj["id"] for obj in bundle["objects"]}
matched = [obj for obj in received if obj["id"] in expected]

print("\nRetrieved SOC objects:", len(matched))

for obj in matched:
    if obj["type"] == "indicator":
        print("[VERIFIED]", obj["pattern"])
