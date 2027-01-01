"""Single-use approval gate for future Civil 3D write operations.

This module does NOT execute CAD commands. It binds explicit human approval
to one immutable operation/payload snapshot and expires unused approvals.
Python 3.11+, standard library only.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import secrets
import threading
import time
from typing import Any, Callable


@dataclass(frozen=True)
class PendingWrite:
    operation: str
    payload_json: str
    digest: str
    challenge: str
    expires_at: float


class WriteConfirmationGate:
    """Issue and atomically consume one-time approvals for an exact write."""

    MAX_PENDING = 256

    def __init__(self, ttl_seconds: float = 120.0,
                 clock: Callable[[], float] = time.monotonic) -> None:
        if not 1 <= ttl_seconds <= 600:
            raise ValueError("TTL deve estar entre 1 e 600 segundos")
        self._ttl = float(ttl_seconds)
        self._clock = clock
        self._pending: dict[str, PendingWrite] = {}
        # Confirmation requests can arrive from concurrent MCP sessions.
        # Guard all mutations so a challenge can never be consumed twice.
        self._lock = threading.RLock()

    @staticmethod
    def _canonical_payload(payload: Any) -> str:
        try:
            return json.dumps(payload, ensure_ascii=False, sort_keys=True,
                              separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError("Payload deve ser JSON válido e finito") from exc

    def _prune_expired(self, now: float) -> None:
        self._pending = {
            key: item for key, item in self._pending.items()
            if now < item.expires_at
        }

    def propose(self, operation: str, payload: Any) -> PendingWrite:
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError("Operação inválida")
        snapshot = self._canonical_payload(payload)
        operation = operation.strip()
        digest = hashlib.sha256(
            (operation + "\n" + snapshot).encode("utf-8")
        ).hexdigest()
        with self._lock:
            now = self._clock()
            self._prune_expired(now)
            if len(self._pending) >= self.MAX_PENDING:
                raise RuntimeError("Limite de confirmações pendentes atingido")
            challenge = secrets.token_urlsafe(18)
            pending = PendingWrite(operation, snapshot, digest, challenge,
                                   now + self._ttl)
            self._pending[challenge] = pending
            return pending

    def confirm(self, challenge: str, phrase: str) -> PendingWrite:
        """Atomically consume approval; caller must still validate and execute CAD."""
        if not isinstance(challenge, str) or not challenge.isascii():
            raise ValueError("Código de confirmação inválido")
        with self._lock:
            pending = self._pending.pop(challenge, None)
            if pending is None:
                raise ValueError("Confirmação inexistente ou já utilizada")
            if self._clock() >= pending.expires_at:
                raise ValueError("Confirmação expirada")
            expected_phrase = "CONFIRMAR " + challenge
            if (not isinstance(phrase, str) or not phrase.isascii()
                    or not secrets.compare_digest(phrase, expected_phrase)):
                raise ValueError("Confirmação explícita não corresponde")
            expected = hashlib.sha256(
                (pending.operation + "\n" + pending.payload_json).encode("utf-8")
            ).hexdigest()
            if not secrets.compare_digest(expected, pending.digest):
                raise ValueError("Proposta alterada; gere uma nova confirmação")
            return pending

    def discard(self, challenge: str) -> bool:
        if not isinstance(challenge, str) or not challenge.isascii():
            return False
        with self._lock:
            return self._pending.pop(challenge, None) is not None
