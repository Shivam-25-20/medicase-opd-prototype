from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import Dict, List


class LoginRateLimiter:
    """In-memory brute-force protection for authentication attempts.

    Locks an (email, ip) pair for 15 minutes after 5 consecutive failed logins.
    """

    def __init__(self, max_attempts: int = 5, lockout_minutes: int = 15):
        self.max_attempts = max_attempts
        self.lockout_delta = timedelta(minutes=lockout_minutes)
        self._failures: Dict[str, List[datetime]] = {}
        self._locked_until: Dict[str, datetime] = {}
        self._lock = Lock()

    @staticmethod
    def _key(email: str, client_ip: str) -> str:
        return f"{email.strip().lower()}::{client_ip or 'unknown'}"

    def check_blocked(self, email: str, client_ip: str) -> int:
        """Return remaining lockout seconds if blocked, else 0."""
        key = self._key(email, client_ip)
        now = datetime.now(timezone.utc)
        with self._lock:
            until = self._locked_until.get(key)
            if until and until > now:
                return max(1, int((until - now).total_seconds()))
            if until and until <= now:
                self._locked_until.pop(key, None)
                self._failures.pop(key, None)
        return 0

    def record_failure(self, email: str, client_ip: str) -> int:
        """Record failed attempt and return remaining attempts before lockout."""
        key = self._key(email, client_ip)
        now = datetime.now(timezone.utc)
        cutoff = now - self.lockout_delta
        with self._lock:
            attempts = [ts for ts in self._failures.get(key, []) if ts > cutoff]
            attempts.append(now)
            self._failures[key] = attempts
            if len(attempts) >= self.max_attempts:
                self._locked_until[key] = now + self.lockout_delta
                return 0
            return self.max_attempts - len(attempts)

    def reset(self, email: str, client_ip: str) -> None:
        key = self._key(email, client_ip)
        with self._lock:
            self._failures.pop(key, None)
            self._locked_until.pop(key, None)

    def clear_all(self) -> None:
        with self._lock:
            self._failures.clear()
            self._locked_until.clear()


login_rate_limiter = LoginRateLimiter()
