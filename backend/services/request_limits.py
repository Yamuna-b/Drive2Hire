"""Single-process burst protection. Multi-worker deployments need a shared store."""
from collections import OrderedDict, deque
from threading import Lock
from time import monotonic


class BurstLimiter:
    def __init__(self, capacity=4096):
        self.buckets = OrderedDict()
        self.capacity = capacity
        self.lock = Lock()

    def allow(self, identity, limit, window=60, now=None):
        now = monotonic() if now is None else now
        with self.lock:
            bucket = self.buckets.pop(identity, deque())
            while bucket and bucket[0] <= now-window:
                bucket.popleft()
            allowed = len(bucket) < limit
            if allowed:
                bucket.append(now)
            self.buckets[identity] = bucket
            while len(self.buckets) > self.capacity:
                self.buckets.popitem(last=False)
            retry = max(1, int(window-(now-bucket[0]))+1) if bucket else 1
            return allowed, retry
