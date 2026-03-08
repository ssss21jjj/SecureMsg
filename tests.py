# tests.py
import unittest
import time
import threading

from models import User, Message
from security import AuthManager, EncryptionManager, ReplayProtector, RateLimiter
from storage import StorageManager
from data_structures import CircularQueue, HashMap, MessageLog


# ── Model Tests ───────────────────────────────────────────────────────────

class TestUser(unittest.TestCase):

    def test_user_creation(self):
        u = User("alice", "hash123", "salt123")
        self.assertEqual(u.username, "alice")
        self.assertEqual(u.password_hash, "hash123")

    def test_user_to_dict(self):
        u = User("bob", "hashX", "saltX")
        d = u.to_dict()
        self.assertIn("username", d)
        self.assertEqual(d["username"], "bob")


class TestMessage(unittest.TestCase):

    def test_message_creation(self):
        m = Message("alice", "bob", "Hello!")
        self.assertEqual(m.sender, "alice")
        self.assertEqual(m.recipient, "bob")
        self.assertEqual(m.content, "Hello!")
        self.assertFalse(m.is_read)

    def test_message_to_dict(self):
        m = Message("alice", "bob", "Hi")
        d = m.to_dict()
        self.assertIn("id", d)
        self.assertIn("nonce", d)

    def test_message_from_dict(self):
        m = Message("alice", "bob", "Hello")
        d = m.to_dict()
        m2 = Message.from_dict(d)
        self.assertEqual(m.id, m2.id)
        self.assertEqual(m.content, m2.content)


# ── Auth Tests ────────────────────────────────────────────────────────────

class TestAuthManager(unittest.TestCase):

    def setUp(self):
        self.auth = AuthManager()

    def test_password_hash_is_deterministic(self):
        salt = self.auth.generate_salt()
        h1 = self.auth.hash_password("secret123", salt)
        h2 = self.auth.hash_password("secret123", salt)
        self.assertEqual(h1, h2)

    def test_different_salts_give_different_hashes(self):
        salt1 = self.auth.generate_salt()
        salt2 = self.auth.generate_salt()
        h1 = self.auth.hash_password("password", salt1)
        h2 = self.auth.hash_password("password", salt2)
        self.assertNotEqual(h1, h2)

    def test_verify_correct_password(self):
        salt = self.auth.generate_salt()
        h = self.auth.hash_password("mypassword", salt)
        self.assertTrue(self.auth.verify_password("mypassword", h, salt))

    def test_verify_wrong_password(self):
        salt = self.auth.generate_salt()
        h = self.auth.hash_password("correct", salt)
        self.assertFalse(self.auth.verify_password("wrong", h, salt))

    def test_session_token_unique(self):
        t1 = self.auth.generate_session_token()
        t2 = self.auth.generate_session_token()
        self.assertNotEqual(t1, t2)
        self.assertGreater(len(t1), 30)


# ── Encryption Tests ──────────────────────────────────────────────────────

class TestEncryptionManager(unittest.TestCase):

    def setUp(self):
        self.enc = EncryptionManager()

    def test_encrypt_decrypt_string(self):
        plain = "Hello, SecureMsg!"
        cipher = self.enc.encrypt(plain)
        self.assertNotEqual(cipher, plain)
        result = self.enc.decrypt(cipher)
        self.assertEqual(result, plain)

    def test_encrypt_decrypt_dict(self):
        data = {"action": "login", "username": "alice"}
        encrypted = self.enc.encrypt_dict(data)
        result = self.enc.decrypt_to_dict(encrypted)
        self.assertEqual(result["username"], "alice")

    def test_different_encryptions_of_same_plaintext(self):
        """Fernet adds random IV — same plaintext gives different ciphertext each time."""
        c1 = self.enc.encrypt("hello")
        c2 = self.enc.encrypt("hello")
        self.assertNotEqual(c1, c2)


# ── Replay Protector Tests ────────────────────────────────────────────────

class TestReplayProtector(unittest.TestCase):

    def setUp(self):
        self.rp = ReplayProtector()

    def test_valid_request(self):
        nonce = self.rp.generate_nonce()
        valid, msg = self.rp.validate(nonce, time.time())
        self.assertTrue(valid)
        self.assertEqual(msg, "OK")

    def test_replay_detected(self):
        nonce = self.rp.generate_nonce()
        ts = time.time()
        self.rp.validate(nonce, ts)
        valid, msg = self.rp.validate(nonce, ts)
        self.assertFalse(valid)
        self.assertIn("Replay", msg)

    def test_expired_timestamp(self):
        nonce = self.rp.generate_nonce()
        old_time = time.time() - 60  # 60 seconds ago
        valid, msg = self.rp.validate(nonce, old_time)
        self.assertFalse(valid)
        self.assertIn("expired", msg)


# ── Rate Limiter Tests ────────────────────────────────────────────────────

class TestRateLimiter(unittest.TestCase):

    def test_allows_within_limit(self):
        rl = RateLimiter(max_requests=5, window_seconds=60)
        for _ in range(5):
            self.assertTrue(rl.is_allowed("client1"))

    def test_blocks_when_limit_exceeded(self):
        rl = RateLimiter(max_requests=3, window_seconds=60)
        for _ in range(3):
            rl.is_allowed("client1")
        self.assertFalse(rl.is_allowed("client1"))

    def test_different_clients_independent(self):
        rl = RateLimiter(max_requests=2, window_seconds=60)
        rl.is_allowed("client1")
        rl.is_allowed("client1")
        self.assertFalse(rl.is_allowed("client1"))
        self.assertTrue(rl.is_allowed("client2"))


# ── CircularQueue Tests ───────────────────────────────────────────────────

class TestCircularQueue(unittest.TestCase):

    def test_enqueue_dequeue(self):
        q = CircularQueue(capacity=3)
        q.enqueue("a")
        q.enqueue("b")
        self.assertEqual(q.dequeue(), "a")
        self.assertEqual(len(q), 1)

    def test_overwrite_when_full(self):
        q = CircularQueue(capacity=2)
        q.enqueue("a")
        q.enqueue("b")
        q.enqueue("c")  # "a" should be overwritten
        items = q.get_all()
        self.assertNotIn("a", items)
        self.assertIn("c", items)

    def test_is_empty(self):
        q = CircularQueue()
        self.assertTrue(q.is_empty())
        q.enqueue("x")
        self.assertFalse(q.is_empty())


# ── HashMap Tests ─────────────────────────────────────────────────────────

class TestHashMap(unittest.TestCase):

    def test_put_and_get(self):
        hm = HashMap()
        hm.put("token123", "alice")
        self.assertEqual(hm.get("token123"), "alice")

    def test_missing_key_returns_none(self):
        hm = HashMap()
        self.assertIsNone(hm.get("nonexistent"))

    def test_remove(self):
        hm = HashMap()
        hm.put("k", "v")
        hm.remove("k")
        self.assertIsNone(hm.get("k"))

    def test_update_existing_key(self):
        hm = HashMap()
        hm.put("key", "old")
        hm.put("key", "new")
        self.assertEqual(hm.get("key"), "new")

    def test_resize_on_high_load(self):
        hm = HashMap(capacity=4)
        for i in range(10):
            hm.put(f"key{i}", f"val{i}")
        for i in range(10):
            self.assertEqual(hm.get(f"key{i}"), f"val{i}")


# ── MessageLog Tests ──────────────────────────────────────────────────────

class TestMessageLog(unittest.TestCase):

    def test_append_and_get_all(self):
        log = MessageLog()
        log.append("msg1")
        log.append("msg2")
        items = log.get_all()
        self.assertEqual(items, ["msg1", "msg2"])

    def test_order_preserved(self):
        log = MessageLog()
        for i in range(5):
            log.append(i)
        self.assertEqual(log.get_all(), [0, 1, 2, 3, 4])

    def test_length(self):
        log = MessageLog()
        log.append("a")
        log.append("b")
        self.assertEqual(len(log), 2)


# ── Storage Tests ─────────────────────────────────────────────────────────

class TestStorageManager(unittest.TestCase):

    def setUp(self):
        # Use in-memory DB for testing
        self.db = StorageManager(db_path=":memory:")

    def test_save_and_get_user(self):
        u = User("testuser", "hash", "salt")
        self.db.save_user(u)
        fetched = self.db.get_user("testuser")
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.username, "testuser")

    def test_user_exists(self):
        u = User("alice", "h", "s")
        self.db.save_user(u)
        self.assertTrue(self.db.user_exists("alice"))
        self.assertFalse(self.db.user_exists("nobody"))

    def test_save_and_get_messages(self):
        self.db.save_user(User("alice", "h", "s"))
        self.db.save_user(User("bob", "h", "s"))
        m = Message("alice", "bob", "Hello Bob")
        self.db.save_message(m)
        msgs = self.db.get_messages_for("alice")
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0].content, "Hello Bob")

    def test_get_all_users(self):
        self.db.save_user(User("charlie", "h", "s"))
        self.db.save_user(User("diana", "h", "s"))
        users = self.db.get_all_users()
        self.assertIn("charlie", users)
        self.assertIn("diana", users)


if __name__ == "__main__":
    unittest.main(verbosity=2)
