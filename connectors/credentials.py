"""OMNIACT — Secure Credential & OAuth Token Storage.

Provides protected local storage for third-party connector credentials in
`.taskpilot_private/credentials/`.
Security guarantees:
1. Symmetric encryption-at-rest using AES-128-CBC + HMAC-SHA256 (Fernet) with a local key.
2. POSIX 0600 file permissions (read/write restricted exclusively to the process owner).
3. Secret masking: tokens are never leaked to the frontend, logged, or injected into prompts.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

from cryptography.fernet import Fernet

logger = logging.getLogger("omniact.connectors.credentials")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CREDENTIALS_DIR = PROJECT_ROOT / ".taskpilot_private" / "credentials"
DEFAULT_KEY_FILE = PROJECT_ROOT / ".taskpilot_private" / ".credential_master.key"

_CUSTOM_CREDENTIALS_DIR: Optional[Path] = None


def set_credentials_dir(path: Optional[Path]) -> None:
    """Set an isolated credentials directory (used by tests to prevent touching production credentials)."""
    global _CUSTOM_CREDENTIALS_DIR
    _CUSTOM_CREDENTIALS_DIR = path


def get_credentials_dir() -> Path:
    if _CUSTOM_CREDENTIALS_DIR is not None:
        return _CUSTOM_CREDENTIALS_DIR
    env_dir = os.environ.get("OMNIACT_CREDENTIALS_DIR")
    if env_dir:
        return Path(env_dir).resolve()
    return DEFAULT_CREDENTIALS_DIR


# Expose for backwards-compatibility
CREDENTIALS_DIR = DEFAULT_CREDENTIALS_DIR
KEY_FILE = DEFAULT_KEY_FILE


def _get_encryption_cipher() -> Fernet:
    """Retrieve or generate local machine-bound encryption key for credentials-at-rest."""
    key_file = KEY_FILE
    key_file.parent.mkdir(parents=True, exist_ok=True)
    if key_file.is_file():
        try:
            key = key_file.read_bytes().strip()
            if len(key) >= 32:
                return Fernet(key)
        except Exception:
            pass

    key = Fernet.generate_key()
    key_file.write_bytes(key)
    try:
        os.chmod(key_file, 0o600)
    except Exception:
        pass
    return Fernet(key)


def _ensure_dir() -> Path:
    folder = get_credentials_dir()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(folder, 0o700)
    except Exception:
        pass
    return folder


def _cred_file(provider: str) -> Path:
    safe_name = "".join(c for c in provider if c.isalnum() or c in ("_", "-")).lower()
    return _ensure_dir() / f"{safe_name}.json"


def save_credential(arg1: str, arg2: Any, arg3: Optional[Dict[str, Any]] = None) -> Path:
    """Safely write credential JSON with AES encryption and 0600 file permissions.
    
    Accepts either save_credential(provider, data) or save_credential(user_id, provider, data).
    Returns the Path to the written credential file.
    """
    if arg3 is not None:
        # Called as (user_id, provider, data)
        provider = arg2
        data = arg3
    else:
        # Called as (provider, data)
        provider = arg1
        data = arg2

    path = _cred_file(provider)
    tmp_path = path.with_suffix(".tmp")

    # Encrypt payload before persisting
    cipher = _get_encryption_cipher()
    raw_json = json.dumps(data, indent=2).encode("utf-8")
    encrypted_bytes = cipher.encrypt(raw_json)

    tmp_path.write_bytes(encrypted_bytes)
    try:
        os.chmod(tmp_path, 0o600)
    except Exception:
        pass
    tmp_path.replace(path)
    logger.info("Saved encrypted credentials for provider '%s'", provider)
    return path


def load_credential(arg1: str, arg2: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Load and decrypt credentials for provider, returning None if not found or unreadable.
    
    Accepts either load_credential(provider) or load_credential(user_id, provider).
    Gracefully migrates legacy plaintext files to encrypted storage.
    """
    provider = arg2 if arg2 is not None else arg1
    path = _cred_file(provider)
    if not path.is_file():
        return None
    try:
        content_bytes = path.read_bytes()
        cipher = _get_encryption_cipher()
        # Try decrypting
        try:
            decrypted = cipher.decrypt(content_bytes)
            return json.loads(decrypted.decode("utf-8"))
        except Exception:
            # Fallback: check if legacy plaintext JSON
            text = content_bytes.decode("utf-8")
            data = json.loads(text)
            # Seamlessly upgrade legacy plaintext to encrypted
            try:
                save_credential(provider, data)
            except Exception:
                pass
            return data
    except Exception as exc:
        logger.error("Failed to read credentials for '%s': %s", provider, exc)
        return None


get_credential = load_credential


def delete_credential(arg1: str, arg2: Optional[str] = None) -> bool:
    """Delete stored credentials for provider.
    
    Accepts either delete_credential(provider) or delete_credential(user_id, provider).
    """
    provider = arg2 if arg2 is not None else arg1
    path = _cred_file(provider)
    if path.is_file():
        try:
            path.unlink()
            logger.info("Deleted credentials for provider '%s'", provider)
            return True
        except Exception as exc:
            logger.error("Failed to delete credentials for '%s': %s", provider, exc)
            return False
    return False


def has_credential(arg1: str, arg2: Optional[str] = None) -> bool:
    """Check if credentials exist for provider."""
    provider = arg2 if arg2 is not None else arg1
    return _cred_file(provider).is_file()


def mask_secret(secret: Optional[str]) -> str:
    """Mask a secret token for safe UI display (e.g. 'github_pat_****cdef' or 'ghp_****cdef')."""
    if not secret:
        return ""
    s = str(secret).strip()
    if s.startswith("github_pat_"):
        return f"github_pat_****{s[-4:]}"
    if s.startswith("ghp_"):
        return f"ghp_****{s[-4:]}"
    if len(s) <= 8:
        return "********"
    return f"{s[:4]}****{s[-4:]}"

