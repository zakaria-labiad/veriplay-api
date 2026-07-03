from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Lock

from app.common.enums import Checkpoint
from app.core.security import hash_token


@dataclass(frozen=True)
class ActiveQrToken:
    match_id: int
    manager_id: int
    checkpoint: Checkpoint
    expires_at: datetime


_active_tokens: dict[str, ActiveQrToken] = {}
_lock = Lock()


def register_qr_token(
    token: str,
    *,
    match_id: int,
    manager_id: int,
    checkpoint: Checkpoint,
    expires_at: datetime,
) -> None:
    token_hash = hash_token(token)
    with _lock:
        _remove_expired_locked()
        for existing_hash, existing in list(_active_tokens.items()):
            if (
                existing.match_id == match_id
                and existing.manager_id == manager_id
                and existing.checkpoint == checkpoint
            ):
                _active_tokens.pop(existing_hash, None)
        _active_tokens[token_hash] = ActiveQrToken(
            match_id=match_id,
            manager_id=manager_id,
            checkpoint=checkpoint,
            expires_at=expires_at,
        )


def revoke_qr_token(token: str) -> None:
    with _lock:
        _active_tokens.pop(hash_token(token), None)


def is_qr_token_active(token: str, *, match_id: int, checkpoint: Checkpoint) -> bool:
    token_hash = hash_token(token)
    with _lock:
        _remove_expired_locked()
        active = _active_tokens.get(token_hash)
        return (
            active is not None
            and active.match_id == match_id
            and active.checkpoint == checkpoint
            and active.expires_at > datetime.now(UTC)
        )


def _remove_expired_locked() -> None:
    now = datetime.now(UTC)
    for token_hash, active in list(_active_tokens.items()):
        if active.expires_at <= now:
            _active_tokens.pop(token_hash, None)
