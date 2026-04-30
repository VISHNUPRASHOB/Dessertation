import requests
import json
import time
import os
import sys

# --- SYNC ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import (
    CLIENT_CERT, CLIENT_KEY, CA_CERT, IDENTITY_PORT
)

def get_identity_token(host="127.0.0.1", port=5515):
    """Fetch JWT token from Identity Server."""
    try:
        url = f"https://{host}:{port}/token?device_id=EdgeNode_01"
        # Verify=False to avoid CA trust issues on local dev
        response = requests.get(url, verify=False, timeout=5)
        if response.status_code == 200:
            # FIX: Identity Server returns "access_token", not "token"
            return response.json().get("access_token")
        else:
            return None
    except Exception as e:
        return None

def send_data(host, port, mode="tls", identity_host="127.0.0.1", identity_port=5515):
    """Transmit data and measure latency."""
    token = get_identity_token(identity_host, identity_port)
    if not token: 
        return {"status": "error", "message": "Identity Auth Failed (Token Key Mismatch or Connection)"}

    payload = {"token": token, "data": "Benchmark_Packet_2026"}
    url = f"https://{host}:{port}/data"
    start_time = time.perf_counter()
    
    try:
        # Use simple POST to measure handshake + upload
        if mode == "mtls":
            response = requests.post(url, json=payload, cert=(CLIENT_CERT, CLIENT_KEY), verify=False, timeout=5)
        else:
            response = requests.post(url, json=payload, verify=False, timeout=5)
        
        latency = (time.perf_counter() - start_time) * 1000
        if response.status_code == 200:
            return {"status": "success", "latency_ms": latency}
        else:
            return {"status": "error", "message": f"Cloud Refused ({response.status_code})"}
    except Exception as e:
        return {"status": "error", "message": f"Network Error: {str(e)}"}
