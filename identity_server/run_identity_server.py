import uvicorn
import os
import ssl

CERT_DIR = r"E:\2026\Dessertation\Dessertation\certs"

if __name__ == "__main__":
    # Ensure dependencies are installed (optional but helpful)
    # os.system("pip install PyJWT")

    # SSL Configuration for mTLS
    ssl_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ssl_context.load_cert_chain(
        certfile=os.path.join(CERT_DIR, "identity_cert.pem"),
        keyfile=os.path.join(CERT_DIR, "identity_key.pem")
    )
    ssl_context.load_verify_locations(cafile=os.path.join(CERT_DIR, "ca_cert.pem"))
    ssl_context.verify_mode = ssl.CERT_REQUIRED  # Enforce mTLS

    print("Starting Identity Server on https://localhost:5505 (mTLS REQUIRED)")
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=5505,
        ssl_keyfile=os.path.join(CERT_DIR, "identity_key.pem"),
        ssl_certfile=os.path.join(CERT_DIR, "identity_cert.pem"),
        ssl_ca_certs=os.path.join(CERT_DIR, "ca_cert.pem"),
        ssl_cert_reqs=ssl.CERT_REQUIRED # This is the key for mTLS in uvicorn
    )
