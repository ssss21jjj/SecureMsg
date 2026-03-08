# models.py
import time
import uuid


class User:
    """Represents a registered user."""

    def __init__(self, username, password_hash, salt):
        self.username = username
        self.password_hash = password_hash
        self.salt = salt
        self.created_at = time.time()

    def to_dict(self):
        return {
            "username": self.username,
            "password_hash": self.password_hash,
            "salt": self.salt,
            "created_at": self.created_at,
        }


class Message:
    """Represents a single message between two users."""

    def __init__(self, sender, recipient, content, nonce=None, timestamp=None):
        self.id = str(uuid.uuid4())
        self.sender = sender
        self.recipient = recipient
        self.content = content
        self.nonce = nonce or str(uuid.uuid4())
        self.timestamp = timestamp or time.time()
        self.is_read = False

    def to_dict(self):
        return {
            "id": self.id,
            "sender": self.sender,
            "recipient": self.recipient,
            "content": self.content,
            "nonce": self.nonce,
            "timestamp": self.timestamp,
            "is_read": self.is_read,
        }

    @classmethod
    def from_dict(cls, data):
        msg = cls(
            data["sender"],
            data["recipient"],
            data["content"],
            data.get("nonce"),
            data.get("timestamp"),
        )
        msg.id = data.get("id", msg.id)
        msg.is_read = data.get("is_read", False)
        return msg
