import json
from taxii2client.v21 import Server

with open("threat-intel/stix-taxii/medallion/soc-config.json") as f:
    config = json.load(f)

server = Server(
    "http://127.0.0.1:5002/taxii2/",
    user="admin",
    password=config["users"]["admin"]
)

print("TAXII Server:", server.title)

for root in server.api_roots:
    print("API Root:", root.title)
    for collection in root.collections:
        print(collection.id, collection.title, "Writable:", collection.can_write)
