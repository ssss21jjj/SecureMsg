# server.py
import socket
import threading
import json
import logging

from models import User, Message
from security import AuthManager, EncryptionManager, ReplayProtector, RateLimiter
from storage import StorageManager
from data_structures import HashMap, CircularQueue

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)


class MessageServer:
    """
    TCP socket server.
    Each client connection is handled in a separate daemon thread.
    Action routing uses a dictionary dispatch table — O(1) lookup.
    """

    HOST = "127.0.0.1"
    PORT = 65432
    BUFFER = 8192

    def __init__(self):
        self.auth = AuthManager()
        self.encryption = EncryptionManager()
        self.replay = ReplayProtector()
        self.rate_limiter = RateLimiter(max_requests=20, window_seconds=60)
        self.storage = StorageManager()
        self.sessions = HashMap(capacity=128)   # token → username
        self.msg_buffer = CircularQueue(capacity=500)
        self._lock = threading.Lock()
        self.running = False

    def start(self):
        self.running = True
        srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind((self.HOST, self.PORT))
        srv.listen(20)
        logging.info(f"SecureMsg server listening on {self.HOST}:{self.PORT}")
        try:
            while self.running:
                conn, addr = srv.accept()
                t = threading.Thread(
                    target=self._handle_client,
                    args=(conn, addr),
                    daemon=True,
                )
                t.start()
        finally:
            srv.close()

    def _handle_client(self, conn, addr):
        client_id = f"{addr[0]}:{addr[1]}"
        logging.info(f"[+] Connected: {client_id}")
        try:
            while True:
                raw = conn.recv(self.BUFFER)
                if not raw:
                    break
                if not self.rate_limiter.is_allowed(addr[0]):
                    self._respond(conn, {"status": "error", "message": "Rate limit exceeded"})
                    continue
                try:
                    decrypted = self.encryption.decrypt(raw.decode("utf-8"))
                    request = json.loads(decrypted)
                except Exception:
                    self._respond(conn, {"status": "error", "message": "Bad request"})
                    continue
                action = request.get("action", "")
                response = self._dispatch(action, request, addr)
                self._respond(conn, response)
        except Exception as e:
            logging.warning(f"Client error [{client_id}]: {e}")
        finally:
            conn.close()
            logging.info(f"[-] Disconnected: {client_id}")

    def _dispatch(self, action, req, addr):
        """Dictionary dispatch — avoids long if/elif chains. O(1) lookup."""
        routes = {
            "register":     self._register,
            "login":        self._login,
            "send_message": self._send_message,
            "get_messages": self._get_messages,
            "get_users":    self._get_users,
            "logout":       self._logout,
        }
        handler = routes.get(action)
        if not handler:
            return {"status": "error", "message": f"Unknown action: {action}"}
        return handler(req, addr)

    def _respond(self, conn, data):
        try:
            encrypted = self.encryption.encrypt(json.dumps(data))
            conn.sendall(encrypted.encode("utf-8"))
        except Exception as e:
            logging.error(f"Send error: {e}")

    # ── Route handlers ────────────────────────────────────────────────────

    def _register(self, req, addr):
        username = req.get("username", "").strip()
        password = req.get("password", "")
        if not username or not password:
            return {"status": "error", "message": "Username and password required"}
        if len(username) < 3:
            return {"status": "error", "message": "Username must be at least 3 characters"}
        if len(password) < 6:
            return {"status": "error", "message": "Password must be at least 6 characters"}
        if self.storage.user_exists(username):
            return {"status": "error", "message": "Username already taken"}
        salt = self.auth.generate_salt()
        pw_hash = self.auth.hash_password(password, salt)
        self.storage.save_user(User(username, pw_hash, salt))
        logging.info(f"Registered new user: {username}")
        return {"status": "success", "message": "Account created successfully"}

    def _login(self, req, addr):
        nonce = req.get("nonce")
        timestamp = req.get("timestamp")
        valid, reason = self.replay.validate(nonce, timestamp)
        if not valid:
            return {"status": "error", "message": reason}
        username = req.get("username", "")
        password = req.get("password", "")
        user = self.storage.get_user(username)
        if not user or not self.auth.verify_password(password, user.password_hash, user.salt):
            return {"status": "error", "message": "Invalid username or password"}
        token = self.auth.generate_session_token()
        with self._lock:
            self.sessions.put(token, username)
        logging.info(f"Login: {username} from {addr[0]}")
        return {"status": "success", "token": token, "username": username}

    def _send_message(self, req, addr):
        token = req.get("token")
        sender = self.sessions.get(token)
        if not sender:
            return {"status": "error", "message": "Unauthorised — please log in first"}
        nonce = req.get("nonce")
        timestamp = req.get("timestamp")
        valid, reason = self.replay.validate(nonce, timestamp)
        if not valid:
            return {"status": "error", "message": reason}
        recipient = req.get("recipient", "")
        content = req.get("content", "").strip()
        if not content:
            return {"status": "error", "message": "Message cannot be empty"}
        if not self.storage.user_exists(recipient):
            return {"status": "error", "message": "Recipient does not exist"}
        # Encrypt content before saving to DB (data at rest)
        encrypted_content = self.encryption.encrypt(content)
        msg = Message(sender, recipient, encrypted_content, nonce, timestamp)
        with self._lock:
            self.storage.save_message(msg)
            self.msg_buffer.enqueue(msg)
        logging.info(f"Message: {sender} → {recipient}")
        return {"status": "success", "message": "Message sent"}

    def _get_messages(self, req, addr):
        token = req.get("token")
        username = self.sessions.get(token)
        if not username:
            return {"status": "error", "message": "Unauthorised"}
        messages = self.storage.get_messages_for(username)
        result = []
        for msg in messages:
            try:
                plain = self.encryption.decrypt(msg.content)
            except Exception:
                plain = "[Unable to decrypt]"
            result.append({
                "id":        msg.id,
                "sender":    msg.sender,
                "recipient": msg.recipient,
                "content":   plain,
                "timestamp": msg.timestamp,
                "is_read":   msg.is_read,
            })
        return {"status": "success", "messages": result}

    def _get_users(self, req, addr):
        if not self.sessions.get(req.get("token")):
            return {"status": "error", "message": "Unauthorised"}
        return {"status": "success", "users": self.storage.get_all_users()}

    def _logout(self, req, addr):
        with self._lock:
            self.sessions.remove(req.get("token"))
        return {"status": "success", "message": "Logged out"}
