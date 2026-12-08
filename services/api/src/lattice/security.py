import base64
import hashlib
import hmac
import ipaddress
import json
import os
import re
import socket
from urllib.parse import urlsplit

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .errors import AppError
from .schemas import validate_public_url


def digest(value: str | bytes) -> str:
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


class SecretBox:
    def __init__(self, key: str):
        self.key = hashlib.sha256(key.encode()).digest()

    def encrypt(self, value: dict, context: str) -> bytes:
        nonce = os.urandom(12)
        return b"v1:" + nonce + AESGCM(self.key).encrypt(nonce, json.dumps(value).encode(), context.encode())

    def decrypt(self, value: bytes, context: str) -> dict:
        if not value.startswith(b"v1:"):
            raise ValueError("Unsupported key envelope version")
        return json.loads(AESGCM(self.key).decrypt(value[3:15], value[15:], context.encode()))


def password_hash(password: str) -> str:
    salt = os.urandom(16)
    hashed = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1, dklen=64)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(hashed).decode()


def password_matches(password: str, encoded: str) -> bool:
    _, salt, expected = encoded.split("$")
    hashed = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=16384, r=8, p=1, dklen=64)
    return hmac.compare_digest(hashed, base64.b64decode(expected))


def csrf_token(secret: str, token: str) -> str:
    return hmac.new(secret.encode(), f"csrf:{token}".encode(), hashlib.sha256).hexdigest()


def redact(value):
    if isinstance(value, dict):
        return {
            key: "[REDACTED]"
            if re.search(r"password|secret|authorization|cookie|token|api.?key|database.?url", key, re.I)
            else redact(item)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item) for item in value]
    return value


async def resolve_public_target(url: str) -> tuple[str, tuple[str, ...]]:
    """SDK validation only; no crawler is enabled. A future fetcher must pin these IPs and recheck every redirect/subresource."""
    import asyncio

    try:
        validate_public_url(url)
        parsed = urlsplit(url)
        infos = await asyncio.to_thread(
            socket.getaddrinfo, parsed.hostname, parsed.port or 443, 0, socket.SOCK_STREAM
        )
        addresses = tuple(sorted({info[4][0] for info in infos}))
        if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
            raise ValueError("Non-public DNS answer")
        return parsed.hostname or "", addresses
    except (ValueError, OSError) as exc:
        raise AppError(
            "SOURCE_BLOCKED", "The source URL does not satisfy public-network policy", 422
        ) from exc
