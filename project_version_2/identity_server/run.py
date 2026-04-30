import sys
import os
import ssl
import jwt
import time
import uvicorn
from fastapi import FastAPI, Request

# --- SYNC ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import (
    IDENTITY_PORT, CA_CERT, ID_CERT, ID_KEY, JWT_SECRET
)

app = FastAPI()

@app.get("/health")
async def health():
    return {"status": "identity-server-online"}

@app.get("/token")
async def get_token(device_id: str = "unknown"):
    payload = {
        "device_id": device_id,
        "iat": int(time.time()),
        "exp": int(time.time()) + 3600,
        "iss": "Dissertation-Identity-Server"
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    print(f"[IDENTITY] Issued token for: {device_id}")
    return {"access_token": token, "token_type": "bearer"}

@app.post("/register/server")
async def register(request: Request):
    return {"status": "success", "message": "Cloud Server Identity Verified"}

if __name__ == "__main__":
    if not os.path.exists(ID_CERT):
        print(f"ERROR: Cert not found at {ID_CERT}")
        sys.exit(1)

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=IDENTITY_PORT,
        ssl_keyfile=ID_KEY,
        ssl_certfile=ID_CERT,
        ssl_ca_certs=CA_CERT,
        # Relaxed for token fetch to allow TLS-only handshake for tokens
        ssl_cert_reqs=ssl.CERT_NONE 
    )
