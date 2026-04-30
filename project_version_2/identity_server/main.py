"""
Identity Server — Root of Trust for mTLS Mutual Validation.

Responsibilities:
  1. Issue JWT tokens to authenticated edge devices (via mTLS)
  2. Register and validate cloud servers (via mTLS)
  3. Provide health/status endpoint

All connections to this server REQUIRE mutual TLS (client certificate).
"""

import sys
import os

# Add project root to path for config imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, Request
from datetime import datetime, timedelta, timezone
import jwt as pyjwt
import time

from config import JWT_SECRET_KEY, JWT_ALGORITHM, JWT_EXPIRY_MINUTES

app = FastAPI(
    title="Identity Server (Root of Trust)",
    description="mTLS-secured JWT issuer for edge-cloud mutual validation",
    version="2.0",
)

# ─── In-memory registry ────────────────────────────────────────────────────
registered_servers = {}
registered_clients = {}


@app.get("/token")
async def get_token(request: Request):
    """
    Issue a JWT token to an authenticated edge device.
    The client must present a valid certificate (enforced at TLS layer).
    """
    client_host = request.client.host if request.client else "unknown"

    device_id = f"edge-{client_host}"

    # Record this client
    registered_clients[device_id] = {
        "last_seen": time.time(),
        "ip": client_host,
    }

    expire = datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRY_MINUTES)
    payload = {
        "sub": device_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "iss": "identity-server-v2",
        "type": "edge_device",
    }

    token = pyjwt.encode(payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

    return {
        "access_token": token,
        "token_type": "bearer",
        "device_id": device_id,
        "expires_in": JWT_EXPIRY_MINUTES * 60,
    }


@app.post("/register/server")
async def register_server(request: Request):
    """
    Register a cloud server. Requires mTLS client cert.
    """
    client_host = request.client.host if request.client else "unknown"
    server_id = f"cloud-{client_host}"

    registered_servers[server_id] = {
        "registered_at": time.time(),
        "ip": client_host,
    }

    print(f"[IDENTITY] Server registered: {server_id} from {client_host}")

    return {
        "status": "registered",
        "server_id": server_id,
        "issued_at": time.time(),
        "message": "Cloud Server Identity Verified by Root",
    }


@app.get("/status")
async def status():
    """Return current registry status."""
    return {
        "servers": len(registered_servers),
        "clients": len(registered_clients),
        "registered_servers": list(registered_servers.keys()),
        "registered_clients": list(registered_clients.keys()),
        "uptime": "active",
    }


@app.get("/health")
async def health():
    return {"status": "ok", "server": "identity-v2"}
