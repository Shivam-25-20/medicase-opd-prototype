"""Sliding-window and progressive cooldown rate limiter for auth and visit-code endpoints."""

from collections import defaultdict, deque
from dataclasses import dataclass
import threading
import time


@dataclass
class RateLimitDecision:
    """Result of evaluating a rate-limit bucket."""

    allowed: bool
    retry_after_seconds: int = 0


class InMemoryRateLimiter:
    """Thread-safe progressive rate limiter keyed by IP and normalized account identifier."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._attempts: dict[str, deque[float]] = defaultdict(deque)
        self._failures: dict[str, int] = defaultdict(int)
        self._blocked_until: dict[str, float] = {}

    def reset(self) -> None:
        """Clear all rate-limit counters (used in automated tests)."""
        with self._lock:
            self._attempts.clear()
            self._failures.clear()
            self._blocked_until.clear()

    def check_sliding_window(self, key: str, *, max_requests: int, window_seconds: int) -> RateLimitDecision:
        """Allow up to max_requests inside a sliding window without permanent lockouts."""
        now = time.monotonic()
        with self._lock:
            bucket = self._attempts[key]
            cutoff = now - window_seconds
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()
            if len(bucket) >= max_requests:
                retry_after = max(1, int(bucket[0] + window_seconds - now) + 1)
                return RateLimitDecision(allowed=False, retry_after_seconds=retry_after)
            bucket.append(now)
            return RateLimitDecision(allowed=True)

    def check_login_allowed(self, ip_address: str, normalized_identifier: str) -> RateLimitDecision:
        """Check whether IP or account identifier is currently in temporary cooldown."""
        now = time.monotonic()
        with self._lock:
            for key in (f"ip:{ip_address}", f"acct:{normalized_identifier}"):
                until = self._blocked_until.get(key, 0.0)
                if until > now:
                    return RateLimitDecision(allowed=False, retry_after_seconds=max(1, int(until - now) + 1))
        return RateLimitDecision(allowed=True)

    def record_login_failure(self, ip_address: str, normalized_identifier: str) -> int:
        """Apply progressive temporary cooldown after repeated failures without permanent lockout."""
        now = time.monotonic()
        cooldown = 0
        with self._lock:
            for key in (f"ip:{ip_address}", f"acct:{normalized_identifier}"):
                self._failures[key] += 1
                count = self._failures[key]
                if count >= 5:
                    # Progressive cooldown capped at 120 seconds (never permanent lockout)
                    step = min(count - 5, 4)
                    key_cooldown = min(120, 5 * (2**step))
                    self._blocked_until[key] = max(self._blocked_until.get(key, 0.0), now + key_cooldown)
                    cooldown = max(cooldown, key_cooldown)
        return cooldown

    def record_login_success(self, ip_address: str, normalized_identifier: str) -> None:
        """Reset failure streaks upon successful authentication."""
        with self._lock:
            for key in (f"ip:{ip_address}", f"acct:{normalized_identifier}"):
                self._failures.pop(key, None)
                self._blocked_until.pop(key, None)


rate_limiter = InMemoryRateLimiter()
