# Project Version 2 — mTLS Edge-Cloud Secure Communication System

## Architecture

```
┌──────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│   Edge Device    │────▶│  Identity Server │◀────│   Cloud Server   │
│  (Raspberry Pi)  │     │  (mTLS + JWT)    │     │    (Laptop)      │
│                  │────────────────────────────▶│                  │
└──────────────────┘     └──────────────────┘     └──────────────────┘
      edge_app/             identity_server/         cloud_app/
   CLI + PyQt5 GUI          Headless service       CLI + PyQt5 GUI
```

## Components

| Component | Location | Role | Runs On |
|---|---|---|---|
| Identity Server | `identity_server/` | mTLS PKI root, JWT issuer | Either device |
| Cloud Server | `cloud_app/` | Data ingest, file upload, API | Laptop |
| Edge Client | `edge_app/` | Sensor data sender, benchmarking | Raspberry Pi |
| Certificates | `certs/` | Auto-generated PKI chain | Shared |

## Quick Start

### 1. Generate Certificates
```bash
python certs/generate_certs.py
```

### 2. Start Identity Server
```bash
python identity_server/run.py --host 0.0.0.0 --port 5505
```

### 3. Start Cloud Server (Laptop)
```bash
# CLI mode
python cloud_app/run.py --mode mtls --host 0.0.0.0 --port 8443

# GUI mode
python cloud_app/gui.py
```

### 4. Start Edge Client (Raspberry Pi)
```bash
# CLI mode
python edge_app/run.py --server-ip 192.168.1.100 --mode mtls --iterations 10

# GUI mode
python edge_app/gui.py
```

## Configuration

All IP addresses are configurable via CLI arguments or the GUI interface.
No hardcoded localhost — works across LAN with real devices.

## Security Flow

1. Edge device requests JWT from Identity Server (mTLS validated)
2. Cloud server registers with Identity Server (mTLS validated)
3. Edge sends data to Cloud with Bearer JWT + optional mTLS
4. Cloud verifies JWT signature before processing

## Requirements
```
pip install -r requirements.txt
```
