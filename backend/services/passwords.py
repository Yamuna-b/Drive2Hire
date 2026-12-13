"""Salted scrypt password hashes; no plaintext credentials are persisted."""
import hashlib
import hmac
import secrets

def hash_password(password):
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**17, r=8, p=1, maxmem=256*1024*1024)
    return "scrypt$131072$8$1$" + salt.hex() + "$" + digest.hex()

def verify_password(password, encoded):
    try:
        kind,n,r,p,salt,digest = encoded.split("$")
        if (kind,n,r,p) != ("scrypt","131072","8","1"): return False
        actual = hashlib.scrypt(password.encode("utf-8"), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), maxmem=256*1024*1024)
        return hmac.compare_digest(actual.hex(),digest)
    except (ValueError, TypeError): return False
