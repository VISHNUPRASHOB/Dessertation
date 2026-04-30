import os

# --- DIRECTORIES ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CERTS_DIR = os.path.join(BASE_DIR, "certs")
RESULTS_DIR = os.path.join(BASE_DIR, "results")
LOG_DIR = os.path.join(BASE_DIR, "logs")

# --- PORTS ---
IDENTITY_PORT = 5515
CLOUD_TLS_PORT = 8443
CLOUD_MTLS_PORT = 8444

# --- SECURITY ---
JWT_SECRET = "RESEARCH_SECRET_2026"
DEFAULT_SERVER_HOST = "127.0.0.1"

# --- CERT FILE PATHS ---
CA_CERT = os.path.join(CERTS_DIR, "ca_cert.pem")
CA_KEY = os.path.join(CERTS_DIR, "ca_key.pem") # Added missing CA_KEY
SERVER_CERT = os.path.join(CERTS_DIR, "server_cert.pem")
SERVER_KEY = os.path.join(CERTS_DIR, "server_key.pem")
CLIENT_CERT = os.path.join(CERTS_DIR, "client_cert.pem")
CLIENT_KEY = os.path.join(CERTS_DIR, "client_key.pem")
ID_CERT = os.path.join(CERTS_DIR, "id_cert.pem")
ID_KEY = os.path.join(CERTS_DIR, "id_key.pem")

# Ensure folders exist
for d in [CERTS_DIR, RESULTS_DIR, LOG_DIR]:
    os.makedirs(d, exist_ok=True)
