"""Single-use approval gate for future Civil 3D write operations.

This module does NOT execute CAD commands. It binds an explicit human approval
to one immutable operation/payload snapshot and expires unused approvals.
Python 3.11+, standard library only.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import secrets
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
    """Issue and consume one-time approvals for an exact proposed write."""

    def __init__(self, ttl_seconds: float = 120.0,
                 clock: Callable[[], float] = time.monotonic) -> None:
        if not 1 <= ttl_seconds <= 600:
            raise ValueError("TTL deve estar entre 1 e 600 segundos")
        self._ttl = float(ttl_seconds)
        self._clock = clock
        self._pending: dict[str, PendingWrite] = {}

    @staticmethod
    def _canonical_payload(payload: Any) -> str:
        try:
            return json.dumps(payload, ensure_ascii=False, sort_keys=True,
                              separators=(",", ":"), allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError("Payload deve ser JSON válido e finito") from exc

    def propose(self, operation: str, payload: Any) -> PendingWrite:
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError("Operação inválida")
        snapshot = self._canonical_payload(payload)
        digest = hashlib.sha256(
            (operation.strip() + "\n" + snapshot).encode("utf-8")
        ).hexdigest()
        challenge = secrets.token_urlsafe(18)
        pending = PendingWrite(
            operation=operation.strip(),
            payload_json=snapshot,
            digest=digest,
            challenge=challenge,
            expires_at=self._clock() + self._ttl,
        )
        self._pending[challenge] = pending
        return pending

    def confirm(self, challenge: str, phrase: str) -> PendingWrite:
        """Consume approval; caller must still perform its own CAD validation."""
        pending = self._pending.pop(challenge, None)
        if pending is None:
            raise ValueError("Confirmação inexistente ou já utilizada")
        if self._clock() > pending.expires_at:
            raise ValueError("Confirmação expirada")
        if not secrets.compare_digest(phrase or "", "CONFIRMAR " + challenge):
            raise ValueError("Confirmação explícita não corresponde")
        # Recompute from the stored snapshot to detect accidental corruption.
        expected = hashlib.sha256(
            (pending.operation + "\n" + pending.payload_json).encode("utf-8")
        ).hexdigest()
        if not secrets.compare_digest(expected, pending.digest):
            raise ValueError("Proposta alterada; gere uma nova confirmação")
        return pending

    def discard(self, challenge: str) -> bool:
        return self._pending.pop(challenge, None) is not None
