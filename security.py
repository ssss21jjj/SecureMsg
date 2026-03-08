# security.py
import hashlib
import hmac
import os
import time
import uuid
import json
import base64
from cryptography.fernet import Fernet


class AuthManager:
    """
    Handles password hashing and session tokens.
    Uses PBKDF2-HMAC-SHA256 with 260,000 iterations.
    """

    ITERATIONS = 260_000
    HASH_NAME = "sha256"
    SALT_SIZE = 32

    @staticmethod
    def generate_salt():
        return base64.b64encode(os.urandom(AuthManager.SALT_SIZE)).decode()

    @staticmethod
    def hash_password(password, salt):
        salt_bytes = base64.b64decode(salt.encode())
        dk = hashlib.pbkdf2_hmac(
            AuthManager.HASH_NAME,
            password.encode("utf-8"),
            salt_bytes,
            AuthManager.ITERATIONS,
        )
        return base64.b64encode(dk).decode()

    @staticmethod
    def verify_password(password, stored_hash, salt):
        """Constant-time comparison to prevent timing attacks."""
        computed = AuthManager.hash_password(password, salt)
        return hmac.compare_digest(computed, stored_hash)

    @staticmethod
    def generate_session_token():
        return str(uuid.uuid4()) + str(uuid.uuid4())


class EncryptionManager:
    """
    Symmetric encryption using Fernet (AES-128-CBC + HMAC-SHA256).
    Key is auto-generated on first run and saved to secret.key.
    Both server and client load the same key file.
    """

    KEY_FILE = "secret.key"

    def __init__(self):
        self.key = self._load_or_generate_key()
        self.fernet = Fernet(self.key)

    def _load_or_generate_key(self):
        if os.path.exists(self.KEY_FILE):
            with open(self.KEY_FILE, "rb") as f:
                return f.read()
        key = Fernet.generate_key()
        with open(self.KEY_FILE, "wb") as f:
            f.write(key)
        return key

    def encrypt(self, plaintext):
        if isinstance(plaintext, str):
            plaintext = plaintext.encode("utf-8")
        return self.fernet.encrypt(plaintext).decode()

    def decrypt(self, ciphertext):
        if isinstance(ciphertext, str):
            ciphertext = ciphertext.encode("utf-8")
        return self.fernet.decrypt(ciphertext).decode("utf-8")

    def encrypt_dict(self, data):
        return self.encrypt(json.dumps(data))

    def decrypt_to_dict(self, encrypted):
        return json.loads(self.decrypt(encrypted))


class ReplayProtector:
    """
    Prevents replay attacks using nonce + 30-second timestamp window.
    Nonce lookup: O(1) using a set.
    """

    WINDOW_SECONDS = 30

    def __init__(self):
        self._seen_nonces = set()

    def validate(self, nonce, timestamp):
        now = time.time()
        if abs(now - float(timestamp)) > self.WINDOW_SECONDS:
            return False, "Message timestamp expired — possible replay attack"
        if nonce in self._seen_nonces:
            return False, "Replay detected: nonce already used"
        self._seen_nonces.add(nonce)
        if len(self._seen_nonces) > 50_000:
            self._seen_nonces.clear()
        return True, "OK"

    @staticmethod
    def generate_nonce():
        return str(uuid.uuid4())


class RateLimiter:
    """
    Sliding window rate limiter per client IP for basic DoS mitigation.
    Allows max_requests per window_seconds per client.
    Check: O(n) where n = requests in current window.
    """

    def __init__(self, max_requests=20, window_seconds=60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests = {}  # {client_ip: [timestamps]}

    def is_allowed(self, client_id):
        now = time.time()
        if client_id not in self._requests:
            self._requests[client_id] = []
        # Remove expired timestamps
        self._requests[client_id] = [
            t for t in self._requests[client_id]
            if now - t < self.window_seconds
        ]
        if len(self._requests[client_id]) >= self.max_requests:
            return False
        self._requests[client_id].append(now)
        return True
