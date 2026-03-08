# storage.py
import sqlite3
from models import User, Message


class StorageManager:
    """
    Handles all SQLite database operations.
    Message content is stored encrypted (encrypted by server before calling save_message).
    """

    def __init__(self, db_path="messages.db"):
        self.db_path = db_path
        self._init_db()

    def _connect(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def _init_db(self):
        conn = self._connect()
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                username      TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                salt          TEXT NOT NULL,
                created_at    REAL NOT NULL
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id        TEXT PRIMARY KEY,
                sender    TEXT NOT NULL,
                recipient TEXT NOT NULL,
                content   TEXT NOT NULL,
                nonce     TEXT NOT NULL,
                timestamp REAL NOT NULL,
                is_read   INTEGER DEFAULT 0
            )
        """)
        conn.commit()
        conn.close()

    # ── Users ─────────────────────────────────────────────────────────────

    def save_user(self, user):
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            "INSERT OR REPLACE INTO users VALUES (?, ?, ?, ?)",
            (user.username, user.password_hash, user.salt, user.created_at),
        )
        conn.commit()
        conn.close()

    def get_user(self, username):
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            "SELECT username, password_hash, salt FROM users WHERE username = ?",
            (username,),
        )
        row = c.fetchone()
        conn.close()
        return User(row[0], row[1], row[2]) if row else None

    def user_exists(self, username):
        return self.get_user(username) is not None

    def get_all_users(self):
        conn = self._connect()
        c = conn.cursor()
        c.execute("SELECT username FROM users ORDER BY username")
        rows = c.fetchall()
        conn.close()
        return [r[0] for r in rows]

    # ── Messages ──────────────────────────────────────────────────────────

    def save_message(self, message):
        conn = self._connect()
        c = conn.cursor()
        c.execute(
            "INSERT INTO messages VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                message.id,
                message.sender,
                message.recipient,
                message.content,
                message.nonce,
                message.timestamp,
                int(message.is_read),
            ),
        )
        conn.commit()
        conn.close()

    def get_messages_for(self, username):
        """Return all messages where user is sender or recipient, ordered by time."""
        conn = self._connect()
        c = conn.cursor()
        c.execute("""
            SELECT id, sender, recipient, content, nonce, timestamp, is_read
            FROM messages
            WHERE sender = ? OR recipient = ?
            ORDER BY timestamp ASC
        """, (username, username))
        rows = c.fetchall()
        conn.close()
        result = []
        for row in rows:
            msg = Message(row[1], row[2], row[3], row[4], row[5])
            msg.id = row[0]
            msg.is_read = bool(row[6])
            result.append(msg)
        return result
