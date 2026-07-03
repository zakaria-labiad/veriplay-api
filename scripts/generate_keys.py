#!/usr/bin/env python
"""
generate_keys.py – one‑time RSA key pair creator for JWT RS256.
Creates:
    veriplay-api/keys/private.pem   (PKCS8, 2048‑bit)
    veriplay-api/keys/public.pem    (PEM, PKCS8 SubjectPublicKeyInfo)
"""

from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

KEY_DIR = Path(__file__).resolve().parents[1] / "keys"
PRIVATE_PATH = KEY_DIR / "private.pem"
PUBLIC_PATH = KEY_DIR / "public.pem"


def main() -> None:
    KEY_DIR.mkdir(parents=True, exist_ok=True)

    # 2048‑bit RSA key (minimum for production)
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    # Private key – PKCS8, no encryption (environment‑protected file permissions)
    private_bytes = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    PRIVATE_PATH.write_bytes(private_bytes)
    PRIVATE_PATH.chmod(0o600)

    # Public key – PEM SubjectPublicKeyInfo
    public_key = private_key.public_key()
    public_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    PUBLIC_PATH.write_bytes(public_bytes)
    PUBLIC_PATH.chmod(0o644)

    print(f"RSA key pair generated in {KEY_DIR}")


if __name__ == "__main__":
    main()
