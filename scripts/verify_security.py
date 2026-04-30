import requests
import os
import time

CERT_DIR = r"E:\2026\Dessertation\Dessertation\certs"
ca_cert = os.path.join(CERT_DIR, "ca_cert.pem")
client_cert = os.path.join(CERT_DIR, "client_cert.pem")
client_key = os.path.join(CERT_DIR, "client_key.pem")

def test_identity_server():
    print("Testing Identity Server mTLS...")
    try:
        # 1. Test without client cert (should fail if uvicorn enforces it at TLS level)
        try:
            r = requests.get("https://localhost:5505/health", verify=ca_cert, timeout=2)
            print(f"  Request without cert: Status {r.status_code} (Unexpected if mTLS is enforced)")
        except Exception as e:
            print(f"  Request without cert failed as expected: {e}")

        # 2. Test with client cert
        r = requests.get("https://localhost:5505/token", verify=ca_cert, cert=(client_cert, client_key), timeout=5)
        if r.status_code == 200:
            token = r.json().get("access_token")
            print(f"  Got Token: {token[:20]}...")
            return token
        else:
            print(f"  Failed to get token: {r.status_code} - {r.text}")
    except Exception as e:
        print(f"  Identity Server test error: {e}")
    return None

def test_cloud_server(token):
    print("Testing Cloud Server with Token...")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        payload = {"device_id": "test-device", "timestamp": time.time(), "data": {}}
        
        # Test with token
        r = requests.post("https://localhost:8443/data", json=payload, headers=headers, verify=False, timeout=5)
        print(f"  Request with token: {r.status_code} - {r.json().get('status')}")
        
        # Test without token
        r = requests.post("https://localhost:8443/data", json=payload, verify=False, timeout=5)
        print(f"  Request without token: {r.status_code} (Expected 401)")
    except Exception as e:
        print(f"  Cloud Server test error: {e}")

if __name__ == "__main__":
    # This script assumes servers are running. 
    # Since I'm in an agent environment, I'll just check if certs are valid first.
    print(f"Certs existing: {os.path.exists(ca_cert)}")
