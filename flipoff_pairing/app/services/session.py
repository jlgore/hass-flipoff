from dataclasses import dataclass
from secrets import choice, token_urlsafe
from threading import Lock
from time import time
from typing import Literal


PAIRING_CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"
DEFAULT_TTL_SECONDS = 300


@dataclass
class PairingSession:
    code: str
    created_at: float
    expires_at: float
    status: Literal["pending", "authorized", "complete", "expired"]
    state: str
    token: str | None
    entity_id: str
    ha_url: str

    @property
    def is_expired(self) -> bool:
        return self.status == "expired" or time() >= self.expires_at


class PairingSessionStore:
    def __init__(self, ttl_seconds: int = DEFAULT_TTL_SECONDS):
        self.ttl_seconds = ttl_seconds
        self._sessions: dict[str, PairingSession] = {}
        self._active_code: str | None = None
        self._lock = Lock()

    def create_session(self, *, ha_url: str, entity_id: str) -> PairingSession:
        with self._lock:
            self._expire_stale_sessions_locked()
            self._invalidate_active_locked()

            code = self._generate_code_locked()
            now = time()
            session = PairingSession(
                code=code,
                created_at=now,
                expires_at=now + self.ttl_seconds,
                status="pending",
                state=token_urlsafe(24),
                token=None,
                entity_id=entity_id,
                ha_url=ha_url,
            )
            self._sessions[code] = session
            self._active_code = code
            return session

    def get_session(self, code: str) -> PairingSession | None:
        normalized_code = code.strip().upper()

        with self._lock:
            self._expire_stale_sessions_locked()
            session = self._sessions.get(normalized_code)

            if session is None:
                return None

            if session.is_expired:
                session.status = "expired"
                return session

            return session

    def get_session_by_state(self, state: str) -> PairingSession | None:
        normalized_state = state.strip()

        with self._lock:
            self._expire_stale_sessions_locked()

            for session in self._sessions.values():
                if session.state != normalized_state:
                    continue

                if session.is_expired:
                    session.status = "expired"
                    return session

                return session

            return None

    def authorize_session(self, *, state: str) -> PairingSession | None:
        session = self.get_session_by_state(state)

        if session is None or session.is_expired:
            return None

        with self._lock:
            session.status = "authorized"
            return session

    def complete_session(self, *, code: str, token: str) -> PairingSession | None:
        normalized_code = code.strip().upper()

        with self._lock:
            self._expire_stale_sessions_locked()
            session = self._sessions.get(normalized_code)

            if session is None or session.is_expired:
                return None

            session.token = token
            session.status = "complete"
            return session

    def reset(self) -> None:
        with self._lock:
            self._sessions = {}
            self._active_code = None

    def _generate_code_locked(self) -> str:
        while True:
            code = "".join(choice(PAIRING_CODE_ALPHABET) for _ in range(6))
            if code not in self._sessions:
                return code

    def _invalidate_active_locked(self) -> None:
        if self._active_code is None:
            return

        active_session = self._sessions.get(self._active_code)
        if active_session is not None and active_session.status == "pending":
            active_session.status = "expired"

        self._active_code = None

    def _expire_stale_sessions_locked(self) -> None:
        now = time()
        for code, session in self._sessions.items():
            if session.status != "expired" and now >= session.expires_at:
                session.status = "expired"
                if self._active_code == code:
                    self._active_code = None


session_store = PairingSessionStore()
