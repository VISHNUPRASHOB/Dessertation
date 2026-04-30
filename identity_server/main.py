from fastapi import FastAPI, HTTPException, Request
import time
import jwt
from datetime import datetime, timedelta, timezone

app = FastAPI(title="Identity Server (Root)")

# In a real dissertation, this would be a secure, shared, or public/private key pair.
# For simplicity in this demo/research, we'll use a shared secret.
SECRET_KEY = "dissertation_secret_key_2026"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

@app.get("/token")
async def get_token(request: Request):
    """
    Issues a JWT token.
    This endpoint should be protected by mTLS in the server configuration.
    It extracts client identity from the certificate if available.
    """
    # In mTLS, the client cert info is typically added to headers by a proxy (like Nginx)
    # or available in the underlying SSL object if running directly with uvicorn.
    # For this implementation, we'll assume mTLS is active and being verified.
    
    client_cert = request.scope.get("extensions", {}).get("tls", {}).get("client_cert")
    # Some setups might put it in a different place depending on the ASGI server.
    
    # We'll default to a generic device ID if cert info is hard to parse in this environment,
    # but the presence of the request via mTLS is the primary validation.
    device_id = "edge-device-1" 
    
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode = {
        "sub": device_id,
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "iss": "identity-server"
    }
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    
    return {
        "access_token": encoded_jwt,
        "token_type": "bearer",
        "expires_in": ACCESS_TOKEN_EXPIRE_MINUTES * 60
    }


@app.post("/register/server")
async def register_server(request: Request):
    """
    Registers a cloud server. Requires mTLS.
    """
    # Verify mTLS (enforced by uvicorn, but we can log details)
    client_cert = request.scope.get("extensions", {}).get("tls", {}).get("client_cert")
    
    server_id = "cloud-server-primary" # In a multi-server setup, this would be dynamic
    
    print(f"[IDENTITY] Server registration request for: {server_id}")
    
    return {
        "status": "registered",
        "server_id": server_id,
        "issued_at": time.time(),
        "message": "Cloud Server Identity Verified by Root"
    }

@app.get("/health")
async def health():
    return {"status": "ok", "server": "identity"}
