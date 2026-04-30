from fastapi import FastAPI, HTTPException, Request, UploadFile, File, Form, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import time
import jwt
import requests
import os

app = FastAPI(title="Edge-Cloud Dissertation Server")

# Paths for mTLS
CERT_DIR = r"E:\2026\Dessertation\Dessertation\certs"
ca_cert = os.path.join(CERT_DIR, "ca_cert.pem")
server_cert = os.path.join(CERT_DIR, "server_cert.pem")
server_key = os.path.join(CERT_DIR, "server_key.pem")

def register_with_identity():
    print("[CLOUD] Registering with Root Identity Server...")
    try:
        # Cloud server uses its own cert to authenticate with Root
        # We'll use verify=False for convenience in this local dev environment,
        # but in production we'd use ca_cert.
        response = requests.post(
            "https://localhost:5505/register/server",
            verify=False,
            cert=(server_cert, server_key),
            timeout=5
        )
        if response.status_code == 200:
            data = response.json()
            print(f"[CLOUD] Registration Successful: {data.get('message')}")
            return True
        else:
            print(f"[CLOUD] Registration Failed: {response.status_code}")
    except Exception as e:
        print(f"[CLOUD] Error connecting to Identity Server: {e}")
    return False

# Register on module load (or we could use lifespan)
# This step is critical for mTLS as both client AND server validate with Root.
if os.environ.get("APP_MODE") == "mtls":
    register_with_identity()
else:
    print("[CLOUD] Standard TLS mode: Skipping Root registration.")

# Shared secret with Identity Server
SECRET_KEY = "dissertation_secret_key_2026"
ALGORITHM = "HS256"

security = HTTPBearer()

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )

class Payload(BaseModel):
    device_id: str
    timestamp: float
    data: dict


@app.post("/data")
async def receive_data(payload: Payload, request: Request, token_data: dict = Depends(verify_token)):
    # Simple JSON payload endpoint used for control-plane style latency tests
    return {
        "status": "success",
        "received_at": time.time(),
        "device": payload.device_id,
        "token_subject": token_data.get("sub"),
        "latency_sim": 0.001,
        "mode": "json",
    }


@app.post("/upload")
async def upload_file(
    request: Request,
    device_id: str = Form(...),
    file: UploadFile = File(...),
    token_data: dict = Depends(verify_token),
):
    """
    Endpoint for secure file-transfer benchmarks.

    The TLS/mTLS configuration is enforced by the underlying server (uvicorn + ssl),
    this endpoint just receives the bytes and reports basic telemetry.
    """
    start_ts = time.time()
    content = await file.read()
    size_bytes = len(content)
    end_ts = time.time()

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
    # Lightweight readiness endpoint used by runners/GUI to wait for server start
    return {"status": "ok"}
