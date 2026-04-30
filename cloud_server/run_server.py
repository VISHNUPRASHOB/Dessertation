import uvicorn
import ssl
import sys
import os

# Ensure the current directory is in the path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

import main

CERT_DIR = r"E:\2026\Dessertation\Dessertation\certs"

def run_server(mode="tls", port=8443):
    """
    mode: 'tls' for standard TLS (server side only) or 'mtls' for mutual TLS
    """
    print(f"Starting server in {mode.upper()} mode on port {port}...")
    
    server_cert = os.path.join(CERT_DIR, "server_cert.pem")
    server_key = os.path.join(CERT_DIR, "server_key.pem")
    ca_cert = os.path.join(CERT_DIR, "ca_cert.pem")
    
    # Create SSL Context
    ssl_config = {
        "ssl_keyfile": server_key,
        "ssl_certfile": server_cert,
        "ssl_version": ssl.PROTOCOL_TLS_SERVER
    }
    
    if mode == "mtls":
        ssl_config["ssl_ca_certs"] = ca_cert
        ssl_config["ssl_cert_reqs"] = ssl.CERT_REQUIRED
    else:
        # Standard TLS, no client cert required
        ssl_config["ssl_cert_reqs"] = ssl.CERT_NONE

    uvicorn.run(main.app, host="0.0.0.0", port=port, **ssl_config)

if __name__ == "__main__":
    mode = "tls"
    port = 8443
    
    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
    if len(sys.argv) > 2:
        try:
            port = int(sys.argv[2])
        except ValueError:
            pass
    
    if mode not in ["tls", "mtls"]:
        print("Invalid mode. Use 'tls' or 'mtls'.")
        sys.exit(1)
        
    run_server(mode, port=port)
