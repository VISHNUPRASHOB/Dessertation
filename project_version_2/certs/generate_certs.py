"""
Automated X.509 Certificate Chain Generator for mTLS.

Generates:
  1. Root CA (Certificate Authority)
  2. Server certificate (for Cloud Server)
  3. Client certificate (for Edge Device)
  4. Identity Server certificate

All signed by the same CA for mutual validation.
Includes the machine's IP addresses as SANs so cross-device TLS works.
"""

import os
import sys
import socket
import ipaddress
from datetime import datetime, timedelta, timezone

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

# Resolve project root
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
CERT_DIR = SCRIPT_DIR  # Certs go into the certs/ folder itself


def get_local_ips():
    """Detect all local IP addresses for SAN inclusion."""
    ips = {"127.0.0.1"}
    try:
        hostname = socket.gethostname()
        for info in socket.getaddrinfo(hostname, None):
            addr = info[4][0]
            if ":" not in addr:  # skip IPv6 for simplicity
                ips.add(addr)
    except Exception:
        pass
    # Also try the outbound IP trick
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.add(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    return list(ips)


def generate_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


def save_key(key, path):
    with open(path, "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ))
    print(f"  [OK] Key saved: {path}")


def save_cert(cert, path):
    with open(path, "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    print(f"  [OK] Cert saved: {path}")


def build_san_extension(dns_names, ip_strings):
    """Build a SubjectAlternativeName extension with DNS names + IP addresses."""
    names = [x509.DNSName(n) for n in dns_names]
    for ip_str in ip_strings:
        try:
            names.append(x509.IPAddress(ipaddress.ip_address(ip_str)))
        except ValueError:
            pass
    return x509.SubjectAlternativeName(names)


def generate_ca():
    print("\n[1/4] Generating Root CA...")
    key = generate_key()
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "GB"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Wales"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Dissertation PKI"),
        x509.NameAttribute(NameOID.COMMON_NAME, "Dissertation Root CA"),
    ])

    ski = x509.SubjectKeyIdentifier.from_public_key(key.public_key())

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(timezone.utc))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=3650))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                key_cert_sign=True,
                crl_sign=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(ski, critical=False)
        .sign(key, hashes.SHA256())
    )

    save_key(key, os.path.join(CERT_DIR, "ca_key.pem"))
    save_cert(cert, os.path.join(CERT_DIR, "ca_cert.pem"))
    return key, cert


def generate_signed_cert(ca_key, ca_cert, cn, filename_prefix, local_ips):
    key = generate_key()
    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "GB"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "Wales"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Dissertation PKI"),
        x509.NameAttribute(NameOID.COMMON_NAME, cn),
    ])

    san = build_san_extension(
        dns_names=["localhost", cn.lower().replace(" ", "-")],
        ip_strings=local_ips,
    )

    # Authority Key Identifier links this cert back to the CA
    aki = x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key())
    ski = x509.SubjectKeyIdentifier.from_public_key(key.public_key())

    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(ca_cert.subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(timezone.utc))
        .not_valid_after(datetime.now(timezone.utc) + timedelta(days=365))
        .add_extension(san, critical=False)
        .add_extension(aki, critical=False)
        .add_extension(ski, critical=False)
        .sign(ca_key, hashes.SHA256())
    )

    save_key(key, os.path.join(CERT_DIR, f"{filename_prefix}_key.pem"))
    save_cert(cert, os.path.join(CERT_DIR, f"{filename_prefix}_cert.pem"))
    return key, cert


def main():
    os.makedirs(CERT_DIR, exist_ok=True)
    local_ips = get_local_ips()
    print(f"Detected local IPs for SAN: {local_ips}")

    ca_key, ca_cert = generate_ca()

    print("\n[2/4] Generating Cloud Server certificate...")
    generate_signed_cert(ca_key, ca_cert, "Cloud Server", "server", local_ips)

    print("\n[3/4] Generating Edge Client certificate...")
    generate_signed_cert(ca_key, ca_cert, "Edge Client", "client", local_ips)

    print("\n[4/4] Generating Identity Server certificate...")
    generate_signed_cert(ca_key, ca_cert, "Identity Server", "identity", local_ips)

    print("\n" + "=" * 60)
    print("  Certificate chain generated successfully!")
    print(f"  Location: {CERT_DIR}")
    print("  Files: ca_cert/key, server_cert/key, client_cert/key, identity_cert/key")
    print("=" * 60)


if __name__ == "__main__":
    main()
