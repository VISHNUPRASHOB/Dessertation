import datetime
import os
import ipaddress
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

CERT_DIR = r"E:\2026\Dessertation\Dessertation\certs"

def generate_ca():
    print("Generating CA...")
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, u"UK"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, u"Glamorgan"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, u"Cardiff"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, u"Cardiff Met"),
        x509.NameAttribute(NameOID.COMMON_NAME, u"Dissertation CA"),
    ])
    builder = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        issuer
    ).public_key(
        key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.datetime.now(datetime.UTC)
    ).not_valid_after(
        datetime.datetime.now(datetime.UTC) + datetime.timedelta(days=365)
    ).add_extension(
        x509.BasicConstraints(ca=True, path_length=None), critical=True,
    ).add_extension(
        x509.KeyUsage(
            digital_signature=True,
            content_commitment=False,
            key_encipherment=False,
            data_encipherment=False,
            key_agreement=False,
            key_cert_sign=True,
            crl_sign=True,
            encipher_only=False,
            decipher_only=False,
        ),
        critical=True,
    ).add_extension(
        x509.SubjectKeyIdentifier.from_public_key(key.public_key()),
        critical=False,
    )
    
    cert = builder.sign(key, hashes.SHA256())

    with open(os.path.join(CERT_DIR, "ca_key.pem"), "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        ))
    with open(os.path.join(CERT_DIR, "ca_cert.pem"), "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))
    
    return key, cert

def generate_cert(name, ca_key, ca_cert, common_name, is_server=True):
    print(f"Generating {name} cert...")
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    
    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, u"UK"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, u"Glamorgan"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, u"Cardiff"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, u"Cardiff Met"),
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
    ])
    
    builder = x509.CertificateBuilder().subject_name(
        subject
    ).issuer_name(
        ca_cert.subject
    ).public_key(
        key.public_key()
    ).serial_number(
        x509.random_serial_number()
    ).not_valid_before(
        datetime.datetime.now(datetime.UTC)
    ).not_valid_after(
        datetime.datetime.now(datetime.UTC) + datetime.timedelta(days=365)
    ).add_extension(
        x509.SubjectKeyIdentifier.from_public_key(key.public_key()),
        critical=False,
    ).add_extension(
        x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_cert.public_key()),
        critical=False,
    ).add_extension(
        x509.KeyUsage(
            digital_signature=True,
            content_commitment=False,
            key_encipherment=True,
            data_encipherment=False,
            key_agreement=False,
            key_cert_sign=False,
            crl_sign=False,
            encipher_only=False,
            decipher_only=False,
        ),
        critical=True,
    ).add_extension(
        x509.ExtendedKeyUsage([
            x509.oid.ExtendedKeyUsageOID.SERVER_AUTH if is_server else x509.oid.ExtendedKeyUsageOID.CLIENT_AUTH
        ]),
        critical=False,
    )
    
    if is_server:
        builder = builder.add_extension(
            x509.SubjectAlternativeName([x509.DNSName(u"localhost"), x509.DNSName(u"127.0.0.1"), x509.IPAddress(ipaddress.IPv4Address("127.0.0.1"))]),
            critical=False,
        )
    
    cert = builder.sign(ca_key, hashes.SHA256())

    with open(os.path.join(CERT_DIR, f"{name}_key.pem"), "wb") as f:
        f.write(key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption()
        ))
    with open(os.path.join(CERT_DIR, f"{name}_cert.pem"), "wb") as f:
        f.write(cert.public_bytes(serialization.Encoding.PEM))

if __name__ == "__main__":
    if not os.path.exists(CERT_DIR):
        os.makedirs(CERT_DIR)
        
    ca_key, ca_cert = generate_ca()
    generate_cert("server", ca_key, ca_cert, u"localhost")
    generate_cert("identity", ca_key, ca_cert, u"localhost")
    generate_cert("client", ca_key, ca_cert, u"edge-device-1", is_server=False)
    print("All certificates generated in: " + CERT_DIR)
