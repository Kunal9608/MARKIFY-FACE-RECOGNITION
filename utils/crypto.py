import os
import hmac
import hashlib
import base64
from pathlib import Path
from dotenv import load_dotenv
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
_ENV_PATH = _PROJECT_ROOT / ".env"

_TEXT_PREFIX = "ENCv1:"
_BYTES_PREFIX = b"ENCB1:"


def _ensure_env_keys():
    """Load .env and auto-provision strong cryptographic keys if missing."""
    load_dotenv(_ENV_PATH)
    enc_key = os.getenv("DATA_ENCRYPTION_KEY")
    admin_secret = os.getenv("ADMIN_SECRET_KEY")

    updated = False
    lines = []
    if _ENV_PATH.exists():
        lines = _ENV_PATH.read_text(encoding="utf-8").splitlines()

    if not enc_key:
        enc_key = base64.urlsafe_b64encode(os.urandom(32)).decode("ascii")
        lines.append(f"DATA_ENCRYPTION_KEY={enc_key}")
        os.environ["DATA_ENCRYPTION_KEY"] = enc_key
        updated = True

    if not admin_secret:
        admin_secret = os.urandom(32).hex()
        lines.append(f"ADMIN_SECRET_KEY={admin_secret}")
        os.environ["ADMIN_SECRET_KEY"] = admin_secret
        updated = True

    if updated:
        _ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")

    return enc_key, admin_secret


def _get_master_key() -> bytes:
    enc_key, _ = _ensure_env_keys()
    try:
        raw = base64.urlsafe_b64decode(enc_key.encode("ascii"))
        if len(raw) == 32:
            return raw
    except Exception:
        pass
    return hashlib.sha256(enc_key.encode("utf-8")).digest()


def get_session_secret() -> str:
    _, admin_secret = _ensure_env_keys()
    return admin_secret


def _derive_subkey(purpose: bytes) -> bytes:
    return hmac.new(_get_master_key(), purpose, hashlib.sha256).digest()


def encrypt_text(plaintext) -> str:
    """Encrypt string/numeric field using AES-256-GCM with random 96-bit nonce."""
    if plaintext is None:
        return ""
    s = str(plaintext)
    if s == "" or s.startswith(_TEXT_PREFIX):
        return s
    key = _derive_subkey(b"staff-pii-aes-gcm-v1")
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, s.encode("utf-8"), None)
    return _TEXT_PREFIX + base64.b64encode(nonce + ct).decode("ascii")


def decrypt_text(ciphertext) -> str:
    """Decrypt AES-256-GCM field; returns legacy plaintext unchanged if unprefixed."""
    if ciphertext is None:
        return ""
    s = str(ciphertext)
    if not s.startswith(_TEXT_PREFIX):
        return s
    raw = base64.b64decode(s[len(_TEXT_PREFIX):].encode("ascii"))
    nonce, ct = raw[:12], raw[12:]
    key = _derive_subkey(b"staff-pii-aes-gcm-v1")
    return AESGCM(key).decrypt(nonce, ct, None).decode("utf-8")


def encrypt_bytes(raw_bytes: bytes) -> bytes:
    """Encrypt binary face encoding blob using AES-256-GCM."""
    if raw_bytes is None:
        return None
    if raw_bytes.startswith(_BYTES_PREFIX):
        return raw_bytes
    key = _derive_subkey(b"staff-face-aes-gcm-v1")
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, raw_bytes, None)
    return _BYTES_PREFIX + nonce + ct


def decrypt_bytes(blob: bytes) -> bytes:
    """Decrypt binary face encoding blob; returns legacy raw blob if unprefixed."""
    if blob is None:
        return None
    if not blob.startswith(_BYTES_PREFIX):
        return blob
    payload = blob[len(_BYTES_PREFIX):]
    nonce, ct = payload[:12], payload[12:]
    key = _derive_subkey(b"staff-face-aes-gcm-v1")
    return AESGCM(key).decrypt(nonce, ct, None)


def blind_index(value: str) -> str:
    """Compute keyed HMAC-SHA256 blind index for encrypted duplicate lookups."""
    if not value:
        return ""
    normalized = str(value).strip().lower().encode("utf-8")
    key = _derive_subkey(b"staff-blind-index-v1")
    return hmac.new(key, normalized, hashlib.sha256).hexdigest()


def generate_api_key() -> tuple[str, str, str]:
    """Generate a high-entropy API key: (raw_key, key_prefix, key_hash)."""
    import secrets
    token = secrets.token_urlsafe(32)
    raw_key = f"mk_live_{token}"
    key_prefix = raw_key[:16]
    key_hash = hash_api_key(raw_key)
    return raw_key, key_prefix, key_hash


def hash_api_key(raw_key: str) -> str:
    """Compute keyed HMAC-SHA256 digest for API key verification."""
    key = _derive_subkey(b"api-key-hmac-v1")
    return hmac.new(key, raw_key.strip().encode("utf-8"), hashlib.sha256).hexdigest()
