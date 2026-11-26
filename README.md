# Advanced SOC — Detection Engineering, SOAR & Cloud-Native Observability

Personal project: a modern, interconnected SOC stack built end-to-end in a
local, controlled environment, with no cloud spend. It combines SIEM
engineering, detection engineering, cloud-native observability, security
automation (SOAR), and cyber threat intelligence into a single working
pipeline, validated from alert generation to analyst notification.

This is a completed project, not a tool-by-tool installation exercise: the
individual pieces are wired together into real, tested data flows.

## Architecture

Five complementary chains, sharing OpenSearch as the common backend.

**Observability**
`Flask (advanced-soc-api, advanced-soc-backend) → OpenTelemetry SDK → OTLP → OpenTelemetry Collector Contrib → Data Prepper → OpenSearch → OpenSearch Dashboards`

**Detection Engineering & SOAR**
`Windows security events → OpenSearch Security Analytics (Sigma) → Findings / Alerts → Python connector → Shuffle (SOAR) → MISP → Classification → OpenSearch → Mailpit`

**Network Security Monitoring**
`Synthetic traffic → PCAP → Suricata → EVE JSON → OpenSearch`

**File Threat Detection**
`Test files → YARA (yara-python) → SHA-256 → OpenSearch`

**Threat Intelligence Sharing**
`MISP indicators → STIX 2.1 bundle → Medallion TAXII server → TAXII client → verification`

## Environment

| Component | Detail |
|---|---|
| Host | Windows 11, WSL2, Docker Desktop |
| Orchestration | Docker Compose + Docker Swarm (for Shuffle's workflow engine) |
| Result | 23 Docker containers running simultaneously, single-node architecture with index replicas tuned accordingly |

## 1. SIEM core — OpenSearch

OpenSearch 2.19.3, OpenSearch Dashboards, Security Analytics, Alerting,
Notifications and Observability plugins. Index mappings, REST API usage and
service interconnection were configured by hand for a single-node cluster
(replica counts tuned down accordingly, with persistent volumes).

**Result**: 27 active primary shards, project indices in `GREEN` status, 856
documents indexed across the project's own indices.

## 2. Cloud-native observability — OpenTelemetry

Two instrumented Flask microservices — **advanced-soc-api** and
**advanced-soc-backend** — emit distributed traces (HTTP requests,
inter-service calls, simulated DB operations, errors, slow operations),
application logs and custom metrics (`soc.http.requests`,
`soc.http.errors`, `soc.http.duration`) via the OpenTelemetry SDK.

Dedicated Data Prepper pipelines ([`otel/pipelines.yml`](otel/pipelines.yml))
handle trace reception, span processing, Service Map construction, log
processing and metric processing. OpenSearch Observability then provides
distributed tracing, APM, a service map, dependency/latency/error-rate
analysis and log/metric visualisation.

![Distributed trace: HTTP request spans across advanced-soc-api](screenshots/02-opentelemetry-distributed-tracing.png)

![Service performance: latency and error-rate trends](screenshots/03-opentelemetry-service-performance.png)

![Service map: advanced-soc-api and advanced-soc-backend dependency graph](screenshots/04-opentelemetry-microservices-service-map.png)

**Results**: 692 indexed spans, 60 application logs, 72 metric documents, 6
Service Map documents — 830 telemetry documents in total, across both
instrumented microservices. An earlier validation run had also produced 155
spans across 55 traces, with an average observed latency of 246.43 ms.

## 3. Detection Engineering — Sigma & OpenSearch Security Analytics

Dedicated index `soc-windows-security` and detector
`SOC-Windows-Threat-Detection`, using OpenSearch's built-in Sigma rule set
(mappings, trigger thresholds by severity, Security Findings, MITRE ATT&CK
classification, Sigma export to YAML).

**1,581 active Sigma rules** in total (built-in rules plus one custom rule).
Rules exercised include *Sysmon Configuration Change*, *Security Event Log
Cleared*, *Failed Logon From Public IP*, *Account Tampering — Suspicious
Failed Logon Reasons*, and *Multiple Users Remotely Failing To Authenticate
From Single Source* — validated against a synthetic Sysmon Event ID 16.

**Custom rule**: [`sigma/windows-failed-authentication.yml`](sigma/windows-failed-authentication.yml)
— *SOC Windows Failed Authentication*, detecting Windows Event ID 4625,
severity Medium, MITRE ATT&CK Credential Access / T1110 (Brute Force), with
documented false-positive scope. A synthetic failed-authentication event
triggered three Sigma rules, including this custom one.

![Sigma detection: Sysmon Configuration Change finding with MITRE ATT&CK classification](screenshots/14-opensearch-sigma-threat-detection.png)

![Custom Sigma rule triggered: SOC Windows Failed Authentication](screenshots/15-opensearch-custom-sigma-rule-detection.png)

## 4. SOAR — Shuffle

Shuffle SOAR deployed with Docker and Docker Swarm. Workflow **SOC Automated
Incident Triage**:

1. Receive an alert via webhook.
2. Parse the alert.
3. Extract indicators.
4. Query MISP.
5. Enrich with threat intelligence.
6. Classify automatically.
7. Assign a priority.
8. Generate a structured incident report.
9. Index it in OpenSearch.
10. Notify the SOC analyst.

![Shuffle: webhook alert received and parsed](screenshots/07-shuffle-webhook-alert-processing.png)

![Shuffle: automated indicator extraction](screenshots/08-shuffle-automated-indicator-extraction.png)

## 5. Cyber Threat Intelligence — MISP

MISP (Core, Nginx, MariaDB, Redis/Valkey, MISP Modules, mail) hosts a threat
intelligence event, *SOC - Suspicious Authentication Activity - Synthetic
Test*, with three synthetic indicators (`192.0.2.50`, `198.51.100.25`,
`suspicious-login.example` — RFC 5737/standard documentation
addresses, not real attacker infrastructure), tagged TLP:AMBER+STRICT and
linked to the MITRE ATT&CK Galaxy (T1110). A dedicated read-only API key
feeds Shuffle's MISP integration for automatic alert enrichment.

![MISP event: three synthetic IOCs, TLP:AMBER+STRICT, MITRE ATT&CK T1110](screenshots/09-misp-threat-intelligence-ioc.png)

![Shuffle: MISP enrichment via REST API](screenshots/10-shuffle-misp-threat-intelligence-enrichment.png)

Two scenarios were validated end-to-end:

- **Known indicator** → MISP match → `KNOWN_IOC_MATCH` → priority **P1** →
  enrichment HTTP 200 → report generated → incident indexed → notification
  sent.
- **Unknown indicator** → no MISP match → `NO_IOC_MATCH` → priority **P2** →
  enrichment HTTP 200 → report generated → incident indexed → notification
  sent.

An `ENRICHMENT_FAILED` / priority `REVIEW` branch was also built to handle
enrichment errors.

![Shuffle: automated incident classification, priority P2](screenshots/11-shuffle-automated-incident-classification.png)

## 6. Incident management & notifications

Dedicated index `soc-soar-incidents`; each incident report carries 11
structured fields (ID, rule name, source IP, username, severity, MITRE
technique, classification, priority, MISP HTTP status, timestamp, incident
status), with a dedicated OpenSearch Dashboards view. Mailpit handles
automated analyst notifications, validated for both P1 and P2 incidents.

![OpenSearch: centralized SOAR incidents](screenshots/12-opensearch-soar-incident-centralization.png)

![Shuffle: automated P1/P2 notifications delivered to Mailpit](screenshots/13-soar-automated-incident-notifications.png)

## 7. SIEM–SOAR–Threat Intelligence integration

One of the project's central pieces: a custom Python connector
([`soar/connector/opensearch_to_shuffle.py`](soar/connector/opensearch_to_shuffle.py))
bridging OpenSearch Security Analytics and Shuffle. It polls OpenSearch every
15 seconds for active alerts, resolves their Security Findings, source
events and Sigma/MITRE context, and forwards new ones to a Shuffle webhook —
tracking already-forwarded alerts locally to avoid re-sending them.

**Validated end-to-end chain**:
`Synthetic Windows event → OpenSearch → Sigma detection → Security Finding → Security Alert → Python connector → Shuffle → MISP → Enrichment → Classification → Incident report → OpenSearch → Mailpit notification`

Run with a Windows Event ID 4625 tied to a known MISP indicator: automatic
detection → automatic forwarding to Shuffle → successful MISP enrichment →
`KNOWN_IOC_MATCH` / P1 → structured incident report → indexing (HTTP 201) →
notification (HTTP 200). The Shuffle workflow completed in **25 seconds**,
with roughly **65 seconds** between event generation and the final
notification. These are observed timings from one validation run, not
averages from a benchmarking campaign.

![End-to-end SIEM–SOAR–CTI integration, from OpenSearch alert to Shuffle/MISP workflow](screenshots/16-opensearch-shuffle-end-to-end-integration.png)

## 8. Network Security Monitoring — Suricata

Suricata IDS 8.0.8 (Docker), with 3 custom rules
([`suricata/rules/soc.rules`](suricata/rules/soc.rules)): *SOC - Synthetic
HTTP Security Event*, *SOC - Synthetic Threat Intelligence Domain*, *SOC -
ICMP Echo Request*. Synthetic PCAP traffic (HTTP, DNS, ICMP, TCP, UDP) was
generated with Python/Scapy ([`suricata/generate_pcap.py`](suricata/generate_pcap.py),
[`suricata/generate_http.py`](suricata/generate_http.py)), analysed by
Suricata, and the resulting EVE JSON alerts shipped into OpenSearch
(index `soc-suricata-alerts`) for visualisation by signature, protocol, IP
and severity.

![Suricata alerts centralized in OpenSearch: signatures, protocols and severities](screenshots/17-suricata-ids-opensearch-integration.png)

**Results**: 3 custom rules, 20 packets analysed, 10 DNS alerts, 5 ICMP
alerts, 1 HTTP alert — 16 IDS alerts indexed in OpenSearch.

## 9. File Threat Detection — YARA

YARA via `yara-python`, with 3 custom rules
([`threat-intel/yara/rules/soc.yar`](threat-intel/yara/rules/soc.yar)):
`SOC_Suspicious_File_Marker`, `SOC_Threat_Intelligence_Domain`,
`SOC_Sensitive_Data_Marker`. Python scripts compile the rules, scan files,
compute SHA-256 hashes and ship structured results to OpenSearch (index
`soc-yara-alerts`). Test files are controlled samples, not real malware.

![YARA detections indexed in OpenSearch, with SHA-256 hashes](screenshots/18-yara-file-detection-opensearch.png)

**Results**: 3 custom rules, 4 files scanned, 3 test files correctly
flagged, 1 legitimate file correctly left unflagged — 4/4 expected outcomes,
3 detections indexed.

## 10. Threat Intelligence Sharing — STIX/TAXII

The three MISP indicators are represented in **STIX 2.1** (`python-stix2`)
as a bundle (one Identity object, three Indicator objects, normalised
patterns, confidence metadata, indicator provenance) and pushed to a local
**Medallion TAXII 2.1 server** (authentication, API roots and collections
configured), then discovered, transferred and verified back with
`taxii2-client` ([`threat-intel/stix-taxii/`](threat-intel/stix-taxii/)).

![STIX/TAXII exchange: objects transferred, retrieved and verified](screenshots/19-stix-taxii-threat-intelligence-exchange.png)

**Results**: 4 STIX objects transferred, 4 retrieved, 3 indicators verified,
0 transfer failures — TAXII status `Complete`, 100% success on this
transfer test.

## Key results

| Indicator | Result |
|---|---|
| Documents indexed (project indices) | 856 |
| Telemetry documents (traces + logs + metrics + service map) | 830 |
| OpenTelemetry spans | 692 |
| Application logs | 60 |
| Metric documents | 72 |
| Service Map documents | 6 |
| Instrumented microservices | 2 |
| Active Sigma rules | 1,581 (incl. 1 custom) |
| Windows events indexed | 4 |
| SOAR incidents centralized | 3 |
| Custom Suricata rules | 3 |
| Suricata alerts indexed | 16 |
| Custom YARA rules | 3 |
| Files scanned (YARA) | 4 |
| YARA detections indexed | 3 |
| MISP indicators (IOCs) | 3 |
| STIX objects transferred / retrieved | 4 / 4, 0 failures |
| Observed SOAR workflow duration | 25 s |
| Observed event-to-notification delay | ~65 s |
| Simultaneous Docker containers | 23 |
| Active primary shards | 27 |

## Scope & limitations

- Built and run entirely in a local, controlled environment — not a
  production SOC platform.
- The 1,581 Sigma rules are the active rule set (built-in + 1 custom), not
  1,581 personally authored rules.
- Windows events and network traffic used for validation are synthetic;
  Suricata analysed PCAP files, not continuous monitoring of a live
  corporate network.
- YARA test files are controlled samples, not real malware.
- The 25 s / 65 s timings are from one observed validation run, not a
  benchmarking average.
- The five chains above are complementary; they are not all wired into a
  single, unified SOAR workflow.
- `ENRICHMENT_FAILED` / `REVIEW` handling was implemented but has no further
  experimental results attached to it beyond its implementation.
- Microsoft Sentinel, Azure Logic Apps, QRadar, VirusTotal and Atomic Red
  Team are not part of this project.

## Repository layout

```
app/                        Instrumented Flask microservices (advanced-soc-api, advanced-soc-backend)
opensearch/                 Index mappings (Windows security, SOAR incidents)
otel/                       OpenTelemetry Collector + Data Prepper pipeline configs
scripts/                    OpenTelemetry synthetic telemetry generator
sigma/                      Custom Sigma rule + exported built-in rules exercised
soar/connector/             Custom OpenSearch → Shuffle Python connector
suricata/                   Custom IDS rules, PCAP generators, sample PCAP/EVE evidence
threat-intel/yara/          Custom YARA rules, controlled test samples, scan scripts
threat-intel/stix-taxii/    STIX 2.1 export + TAXII discovery/exchange scripts
docker-compose.yml          OpenSearch + Dashboards
docker-compose.override.yml Data Prepper + OpenTelemetry Collector
```

Shuffle, MISP and the Medallion TAXII server were deployed from their own
official upstream Docker setups and are not republished here.

## Reproducing the lab

1. `docker compose up -d` — starts OpenSearch, OpenSearch Dashboards, the
   OpenTelemetry Collector and Data Prepper.
2. Apply the index mappings in `opensearch/` via the OpenSearch REST API.
3. Run the instrumented services in `app/` and generate traffic/telemetry
   with `scripts/generate_telemetry.py`.
4. Load the custom Sigma rule in `sigma/` into OpenSearch Security Analytics
   alongside the built-in rule set, and configure a detector on your
   Windows security index.
5. Deploy Shuffle (official Docker Swarm setup) and import a workflow
   matching the **SOC Automated Incident Triage** steps described above.
6. Deploy MISP (official `misp-docker` setup), create a threat intel event
   and a read-only API key, and connect it to the Shuffle workflow.
7. Run `soar/connector/opensearch_to_shuffle.py` to bridge OpenSearch alerts
   into the Shuffle webhook.
8. Run Suricata against PCAPs generated with `suricata/generate_pcap.py` /
   `generate_http.py`, and ship EVE JSON alerts into OpenSearch.
9. Run `threat-intel/yara/scan_and_index.py` against the sample files to
   produce YARA detections in OpenSearch.
10. Deploy a Medallion TAXII server and run the scripts in
    `threat-intel/stix-taxii/` to export, push, discover and verify the
    STIX bundle.

Credentials, API keys and local config files (`soc-config.json`, MISP API
keys, Shuffle webhook URLs) are never committed — scripts prompt for them
interactively or read them from a local, gitignored config file.

## Portfolio

Full write-up and context: [ryad-cyber.github.io](https://ryad-cyber.github.io/#p-advanced-soc)
