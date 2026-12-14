import threading
import time
from collections import defaultdict, deque

MAX_ATTEMPTS = 5          # failed logins allowed ...
WINDOW_SECONDS = 600      # ... within this many seconds
MAX_TRACKED = 10000       # safety limit on remembered email+IP pairs

_failures = defaultdict(deque)
_lock = threading.Lock()


def _key(email, ip):
    return f"{email.lower()}|{ip}"


def _prune(queue, now):
    while queue and now - queue[0] > WINDOW_SECONDS:
        queue.popleft()


def is_blocked(email, ip, now=None):
    now = time.time() if now is None else now
    key = _key(email, ip)
    with _lock:
        queue = _failures.get(key)
        if queue is None:
            return False
        _prune(queue, now)
        if not queue:
            _failures.pop(key, None)
            return False
        return len(queue) >= MAX_ATTEMPTS


def record_failure(email, ip, now=None):
    now = time.time() if now is None else now
    with _lock:
        if len(_failures) > MAX_TRACKED:  # drop expired entries so memory cannot grow forever
            for old_key in list(_failures):
                _prune(_failures[old_key], now)
                if not _failures[old_key]:
                    del _failures[old_key]
        _failures[_key(email, ip)].append(now)


def reset(email, ip):
    with _lock:
        _failures.pop(_key(email, ip), None)


def clear_all():
    with _lock:
        _failures.clear()