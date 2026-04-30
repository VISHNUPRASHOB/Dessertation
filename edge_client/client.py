import requests
import time
import sys
import os

CERT_DIR = r"E:\2026\Dessertation\Dessertation\certs"
IDENTITY_TOKEN_URL = "https://localhost:5505/token"
SERVER_DATA_URL = "https://localhost:8443/data"
SERVER_UPLOAD_URL = "https://localhost:8443/upload"


def get_token():
    """
    Fetches a JWT token from the Identity Server using mTLS.
    """
    ca_cert = os.path.join(CERT_DIR, "ca_cert.pem")
    client_cert = os.path.join(CERT_DIR, "client_cert.pem")
    client_key = os.path.join(CERT_DIR, "client_key.pem")
    
    try:
        # We always use mTLS for the Identity Server for "better validation"
        response = requests.get(
            IDENTITY_TOKEN_URL,
            verify=ca_cert,
            cert=(client_cert, client_key),
            timeout=5
        )
        if response.status_code == 200:
            return response.json().get("access_token")
        else:
            print(f"[AUTH] Failed to get token: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"[AUTH] Error connecting to Identity Server: {e}")
        return None


def test_connection(
    mode: str = "tls",
    payload_type: str = "json",
    file_path: str | None = None,
    device_id: str = "edge-device-1",
    port: int = 8443,
):
    """
    mode: 'tls' for standard TLS (server side only) or 'mtls' for mutual TLS
    payload_type: 'json' for small sensor payload, 'file' for upload benchmark
    file_path: path to file to upload when payload_type == 'file'
    device_id: identifier used in payload / form data
    port: server port to connect to
    """
    mode = mode.lower()
    payload_type = payload_type.lower()
    if mode not in ("tls", "mtls"):
        print("Invalid mode. Use 'tls' or 'mtls'.")
        return None

    if payload_type not in ("json", "file"):
        print("Invalid payload_type. Use 'json' or 'file'.")
        return None

    ca_cert = os.path.join(CERT_DIR, "ca_cert.pem")
    client_cert = os.path.join(CERT_DIR, "client_cert.pem")
    client_key = os.path.join(CERT_DIR, "client_key.pem")

    verify_arg = ca_cert
    cert_arg = (client_cert, client_key) if mode == "mtls" else None

    # Step 1: Get Token from Identity Server
    print(f"Connecting to Identity Server for validation...")
    token = get_token()
    if not token:
        print("[AUTH] Aborting: Could not obtain valid token from Identity Server.")
        return None
    
    headers = {"Authorization": f"Bearer {token}"}

    # Construct URLs with specific port
    data_url = f"https://localhost:{port}/data"
    upload_url = f"https://localhost:{port}/upload"

    print(
        f"Testing {mode.upper()} performance on port {port} "
        f"with payload_type={payload_type}, device_id={device_id}..."
    )

    start_time = time.perf_counter()
    try:
        if payload_type == "json":
            payload = {
                "device_id": device_id,
                "timestamp": time.time(),
                "data": {"sensor_id": "TEMP-001", "value": 22.5},
            }
            response = requests.post(
                data_url,
                json=payload,
                headers=headers,
                verify=verify_arg,
                cert=cert_arg,
                timeout=10
            )
            file_size = 0
        else:
            if not file_path or not os.path.isfile(file_path):
                print(f"File not found for upload benchmark: {file_path}")
                return None

            file_size = os.path.getsize(file_path)
            with open(file_path, "rb") as f:
                files = {"file": (os.path.basename(file_path), f, "application/octet-stream")}
                data = {"device_id": device_id}
                response = requests.post(
                    upload_url,
                    data=data,
                    files=files,
                    headers=headers,
                    verify=verify_arg,
                    cert=cert_arg,
                    timeout=30
                )

        end_time = time.perf_counter()
        latency_ms = (end_time - start_time) * 1000.0

        if response.status_code == 200:
            extra = ""
            if payload_type == "file" and file_size > 0:
                throughput_kbps = (file_size / 1024.0) / (latency_ms / 1000.0)
                extra = f" | Size: {file_size} bytes | Throughput: {throughput_kbps:.2f} KB/s"
            print(f"[{mode.upper()}] Success. Latency: {latency_ms:.2f} ms{extra}")
            return latency_ms
        else:
            print(
                f"[{mode.upper()}] Failed with status {response.status_code}: {response.text}"
            )
            return None
    except Exception as e:
        print(f"[{mode.upper()}] Error: {str(e)}")
        return None


if __name__ == "__main__":
    # CLI usage:
    # python client.py <mode> [payload_type] [file_path_if_file] [device_id] [port]
    mode = "tls"
    payload_type = "json"
    file_path = None
    device_id = "edge-device-1"
    port = 8443

    if len(sys.argv) > 1:
        mode = sys.argv[1].lower()
    if len(sys.argv) > 2:
        payload_type = sys.argv[2].lower()
    
    # Simple logic to handle optional arguments
    args = sys.argv[1:]
    # Re-parse more robustly if needed, but for now:
    if payload_type == "file":
        if len(sys.argv) > 3: file_path = sys.argv[3]
        if len(sys.argv) > 4: device_id = sys.argv[4]
        if len(sys.argv) > 5: port = int(sys.argv[5])
    else:
        if len(sys.argv) > 3: device_id = sys.argv[3]
        if len(sys.argv) > 4: port = int(sys.argv[4])

    test_connection(mode, payload_type=payload_type, file_path=file_path, device_id=device_id, port=port)
