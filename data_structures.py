# data_structures.py


class Node:
    """Single node for linked list."""
    def __init__(self, data):
        self.data = data
        self.next = None


class CircularQueue:


    def __init__(self, capacity=100):
        self.capacity = capacity
        self.queue = [None] * capacity
        self.head = 0
        self.tail = 0
        self.size = 0

    def enqueue(self, item):
        if self.size == self.capacity:
            self.head = (self.head + 1) % self.capacity
            self.size -= 1
        self.queue[self.tail] = item
        self.tail = (self.tail + 1) % self.capacity
        self.size += 1

    def dequeue(self):
        if self.is_empty():
            return None
        item = self.queue[self.head]
        self.queue[self.head] = None
        self.head = (self.head + 1) % self.capacity
        self.size -= 1
        return item

    def is_empty(self):
        return self.size == 0

    def get_all(self):
        items = []
        idx = self.head
        for _ in range(self.size):
            items.append(self.queue[idx])
            idx = (idx + 1) % self.capacity
        return items

    def __len__(self):
        return self.size


class HashMap:
    """
    Custom hash map with separate chaining.
    put/get/remove: O(1) average
    Used for session token -> username lookups.
    Auto-resizes when load factor exceeds 0.75.
    """

    def __init__(self, capacity=64):
        self.capacity = capacity
        self.buckets = [[] for _ in range(capacity)]
        self.count = 0

    def _hash(self, key):
        h = 0
        for ch in str(key):
            h = (h * 31 + ord(ch)) % self.capacity
        return h

    def put(self, key, value):
        idx = self._hash(key)
        for pair in self.buckets[idx]:
            if pair[0] == key:
                pair[1] = value
                return
        self.buckets[idx].append([key, value])
        self.count += 1
        if self.count / self.capacity > 0.75:
            self._resize()

    def get(self, key):
        idx = self._hash(key)
        for pair in self.buckets[idx]:
            if pair[0] == key:
                return pair[1]
        return None

    def remove(self, key):
        idx = self._hash(key)
        self.buckets[idx] = [p for p in self.buckets[idx] if p[0] != key]

    def contains(self, key):
        return self.get(key) is not None

    def _resize(self):
        old_buckets = self.buckets
        self.capacity *= 2
        self.buckets = [[] for _ in range(self.capacity)]
        self.count = 0
        for bucket in old_buckets:
            for key, value in bucket:
                self.put(key, value)

    def __len__(self):
        return self.count


class MessageLog:
    """
    Singly linked list for ordered message history.
    Append: O(1)  |  Read all: O(n)
    Keeps messages in chronological order.
    """

    def __init__(self):
        self.head = None
        self.tail = None
        self.size = 0

    def append(self, message):
        node = Node(message)
        if self.tail:
            self.tail.next = node
        else:
            self.head = node
        self.tail = node
        self.size += 1

    def get_all(self):
        items = []
        current = self.head
        while current:
            items.append(current.data)
            current = current.next
        return items

    def __len__(self):
        return self.size
