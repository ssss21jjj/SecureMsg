# client.py
import socket
import json
import time

from security import EncryptionManager, ReplayProtector


class MessageClient:
    """
    Handles all TCP communication with the server.
    Each request opens a fresh socket connection.
    Encryption and nonce generation are done transparently here.
    """

    HOST = "127.0.0.1"
    PORT = 65432
    BUFFER = 16384

    def __init__(self):
        self.encryption = EncryptionManager()
        self.replay = ReplayProtector()
        self.token = None
        self.username = None

    def _request(self, data):
        """Encrypt, send, receive, decrypt — returns response dict."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((self.HOST, self.PORT))
            payload = self.encryption.encrypt(json.dumps(data))
            sock.sendall(payload.encode("utf-8"))
            raw = sock.recv(self.BUFFER)
            return json.loads(self.encryption.decrypt(raw.decode("utf-8")))
        except ConnectionRefusedError:
            return {"status": "error", "message": "Cannot connect to server. Is it running?"}
        except Exception as e:
            return {"status": "error", "message": str(e)}
        finally:
            try:
                sock.close()
            except Exception:
                pass

    def register(self, username, password):
        return self._request({
            "action":   "register",
            "username": username,
            "password": password,
        })

    def login(self, username, password):
        resp = self._request({
            "action":    "login",
            "username":  username,
            "password":  password,
            "nonce":     self.replay.generate_nonce(),
            "timestamp": time.time(),
        })
        if resp.get("status") == "success":
            self.token    = resp["token"]
            self.username = resp["username"]
        return resp

    def send_message(self, recipient, content):
        return self._request({
            "action":    "send_message",
            "token":     self.token,
            "recipient": recipient,
            "content":   content,
            "nonce":     self.replay.generate_nonce(),
            "timestamp": time.time(),
        })

    def get_messages(self):
        return self._request({"action": "get_messages", "token": self.token})

    def get_users(self):
        return self._request({"action": "get_users", "token": self.token})

    def logout(self):
        if self.token:
            resp = self._request({"action": "logout", "token": self.token})
            self.token    = None
            self.username = None
            return resp
        return {"status": "success"}

    def is_logged_in(self):
        return self.token is not None
