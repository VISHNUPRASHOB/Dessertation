import os
import datetime
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.backends import default_backend

# --- SYNC WITH PROJECT CONFIG ---
import sys
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import (
    CERTS_DIR, CA_CERT, CA_KEY,
    SERVER_CERT, SERVER_KEY,
    CLIENT_CERT, CLIENT_KEY,
    ID_CERT, ID_KEY
)

def generate_key():
    return rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
        backend=default_backend()
    )

def save_key(key, path):
    with open(path, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        ))

def save_cert(cert, path):
    with open(path, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

def generate_pki():
    print("--- STARTING PKI GENERATION ---")
    os.makedirs(CERTS_DIR, exist_ok=True)
    
    # Modern UTC time (removes warning)
    now = datetime.datetime.now(datetime.timezone.utc)
    expiry = now + datetime.timedelta(days=365)

    # 1. ROOT CA
    print("[1/4] Generating Root CA...")
    ca_key = generate_key()
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COMMON_NAME, u"Dissertation Root CA"),
    ])
    ca_cert = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        ca_key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        now
    ).not_valid_after(
        expiry
    ).add_extension(
        x509.BasicConstraints(ca=True, path_length=None), critical=True,  # Fixed 'urgent' -> 'critical'
    ).sign(ca_key, hashes.SHA256(), default_backend())

    save_key(ca_key, CA_KEY)
    save_cert(ca_cert, CA_CERT)

    # 2. GENERATE SIGNED CERTS (Server, Client, Identity)
    cert_configs = [
        ("Identity Server", ID_CERT, ID_KEY),
        ("Cloud Server", SERVER_CERT, SERVER_KEY),
        ("Edge Client", CLIENT_CERT, CLIENT_KEY)
    ]

    for name, cert_path, key_path in cert_configs:
        print(f"[*] Generating {name}...")
        key = generate_key()
        subject = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, name),
        ])
        cert = x509.CertificateBuilder().subject_name(
            subject
        ).issuer_name(
            ca_cert.subject
        ).public_key(
            key.public_key()
        ).serial_number(
            x509.random_serial_number()
        ).not_valid_before(
            now
        ).not_valid_after(
            expiry
        ).add_extension(
            x509.SubjectAlternativeName([x509.DNSName(u"localhost"), x509.DNSName(u"127.0.0.1")]),
            critical=False,
        ).sign(ca_key, hashes.SHA256(), default_backend())
        
        save_key(key, key_path)
        save_cert(cert, cert_path)

    print("\n[SUCCESS] PKI Infrastructure Ready!")

if __name__ == "__main__":
    generate_pki()
