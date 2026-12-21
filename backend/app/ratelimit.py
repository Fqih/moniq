import time
from collections import defaultdict, deque


class LoginLimiter:
    """Batas percobaan login gagal per kunci (IP), di memori (A-13). Hilang saat restart (S-04)."""

    def __init__(self, max_attempts: int, window_seconds: int, clock=time.monotonic):
        self.max, self.window, self.clock = max_attempts, window_seconds, clock
        self._fails: dict[str, deque[float]] = defaultdict(deque)

    def _prune(self, key: str) -> deque[float]:
        q = self._fails[key]
        cutoff = self.clock() - self.window
        while q and q[0] <= cutoff:
            q.popleft()
        if not q:
            self._fails.pop(key, None)
        return q

    def blocked(self, key: str) -> bool:
        return len(self._prune(key)) >= self.max

    def fail(self, key: str) -> None:
        self._prune(key)
        self._fails[key].append(self.clock())

    def clear(self, key: str) -> None:
        self._fails.pop(key, None)
