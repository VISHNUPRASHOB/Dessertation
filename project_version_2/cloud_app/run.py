import sys
import os
import argparse
from fastapi import FastAPI, Request
import uvicorn

# --- SYNC ---
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import (
    SERVER_CERT, SERVER_KEY, CA_CERT, DEFAULT_SERVER_HOST, IDENTITY_PORT as CONFIG_ID_PORT
)

app = FastAPI()

@app.get("/health")
def health(): return {"status": "ok"}

@app.post("/data")
async def receive_data(request: Request):
    try:
        # Accept real data payloads
        data = await request.json()
        return {"status": "success", "received": True}
    except:
        return {"status": "error", "message": "Invalid Transmission"}

def start_server(mode, port, host):
    ssl_config = {
        "ssl_keyfile": SERVER_KEY,
        "ssl_certfile": SERVER_CERT,
    }
    if mode == "mtls":
        ssl_config["ssl_ca_certs"] = CA_CERT
    
    # Use the host passed from the CLI
    uvicorn.run(app, host=host, port=port, **ssl_config)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", default="tls")
    parser.add_argument("--port", type=int, default=8443)
    parser.add_argument("--host", default=DEFAULT_SERVER_HOST)
    
    # Support both launcher.py and gui.py variables
    parser.add_argument("--identity-port", type=int, default=CONFIG_ID_PORT)
    parser.add_argument("--identity-host", default=DEFAULT_SERVER_HOST)
    
    args = parser.parse_args()
    # We pass args.host to bind correctly
    start_server(args.mode, args.port, args.host)
