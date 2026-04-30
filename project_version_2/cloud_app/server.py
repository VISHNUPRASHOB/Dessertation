"""
Cloud Server — FastAPI application for receiving edge device data.

Endpoints:
  POST /data   — Receive JSON sensor payloads
  POST /upload — Receive file uploads
  GET  /health — Readiness probe
  GET  /stats  — Connection statistics

All data endpoints require Bearer JWT (issued by Identity Server).
TLS/mTLS is configured at the transport layer by the runner.
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Form, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import time
import jwt as pyjwt
import requests as http_requests

from config import (
    JWT_SECRET_KEY, JWT_ALGORITHM,
    SERVER_CERT, SERVER_KEY, CA_CERT,
    DEFAULT_IDENTITY_HOST, DEFAULT_IDENTITY_PORT,
)

app = FastAPI(
    title="Cloud Server (Edge-Cloud mTLS System)",
    description="Secure data ingestion server for edge devices",
    version="2.0",
)

# ─── Statistics ─────────────────────────────────────────────────────────────
stats = {
    "total_requests": 0,
    "total_json": 0,
    "total_files": 0,
    "total_bytes": 0,
    "devices_seen": set(),
    "started_at": time.time(),
}

# ─── JWT Auth ───────────────────────────────────────────────────────────────
security = HTTPBearer()


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify the JWT token issued by the Identity Server."""
    token = credentials.credentials
    try:
        payload = pyjwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except pyjwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except pyjwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ─── Registration with Identity Server ─────────────────────────────────────
def register_with_identity(identity_host: str, identity_port: int):
    """Register this cloud server with the Identity Server (mTLS)."""
    url = f"https://{identity_host}:{identity_port}/register/server"
    print(f"[CLOUD] Registering with Identity Server at {url}...")
    try:
        response = http_requests.post(
            url,
            verify=CA_CERT,
            cert=(SERVER_CERT, SERVER_KEY),
            timeout=5,
        )
        if response.status_code == 200:
            data = response.json()
            print(f"[CLOUD] OK - Registration successful: {data.get('message')}")
            return True
        else:
            print(f"[CLOUD] FAIL - Registration failed: {response.status_code}")
    except Exception as e:
        print(f"[CLOUD] FAIL - Cannot reach Identity Server: {e}")
    return False


# ─── Data Models ────────────────────────────────────────────────────────────
class SensorPayload(BaseModel):
    device_id: str
    timestamp: float
    data: dict


# ─── Endpoints ──────────────────────────────────────────────────────────────
@app.post("/data")
async def receive_data(
    payload: SensorPayload,
    request: Request,
    token_data: dict = Depends(verify_token),
):
    """Receive JSON sensor data from edge devices."""
    stats["total_requests"] += 1
    stats["total_json"] += 1
    stats["devices_seen"].add(payload.device_id)

    return {
        "status": "success",
        "received_at": time.time(),
        "device": payload.device_id,
        "token_subject": token_data.get("sub"),
        "mode": "json",
    }


@app.post("/upload")
async def upload_file(
    request: Request,
    device_id: str = Form(...),
    file: UploadFile = File(...),
    token_data: dict = Depends(verify_token),
):
    """Receive file uploads from edge devices for transfer benchmarking."""
    start_ts = time.time()
    content = await file.read()
    size_bytes = len(content)
    end_ts = time.time()

    stats["total_requests"] += 1
    stats["total_files"] += 1
    stats["total_bytes"] += size_bytes
    stats["devices_seen"].add(device_id)

    return {
        "status": "success",
        "received_at": end_ts,
        "device": device_id,
        "token_subject": token_data.get("sub"),
        "filename": file.filename,
        "size_bytes": size_bytes,
        "transfer_time_s": end_ts - start_ts,
        "mode": "file",
    }


@app.get("/health")
async def health():
    return {"status": "ok", "server": "cloud-v2"}


@app.get("/stats")
async def get_stats():
    return {
        "total_requests": stats["total_requests"],
        "total_json": stats["total_json"],
        "total_files": stats["total_files"],
        "total_bytes_received": stats["total_bytes"],
        "unique_devices": len(stats["devices_seen"]),
        "uptime_seconds": time.time() - stats["started_at"],
    }
