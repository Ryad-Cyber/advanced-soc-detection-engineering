from stix2 import Indicator, Bundle, Identity
from pathlib import Path

identity = Identity(
    name="Advanced SOC",
    identity_class="organization"
)

indicators = []

for name, pattern in [
    ("Suspicious authentication IP", "[ipv4-addr:value = '192.0.2.50']"),
    ("Suspicious source IP", "[ipv4-addr:value = '198.51.100.25']"),
    ("Suspicious domain", "[domain-name:value = 'suspicious-login.example']")
]:
    indicators.append(Indicator(
        name=name,
        pattern=pattern,
        pattern_type="stix",
        created_by_ref=identity.id,
        confidence=80,
        labels=["synthetic-test"]
    ))

bundle = Bundle(identity, *indicators)

Path("threat-intel/stix-taxii/indicators.json").write_text(
    bundle.serialize(pretty=True), encoding="utf-8"
)

print("STIX 2.1 Bundle created")
print(f"Indicators: {len(indicators)}")
print(f"Objects: {len(bundle.objects)}")
