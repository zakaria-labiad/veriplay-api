from datetime import UTC, datetime, timedelta

from app.common.enums import Checkpoint
from app.core.qr_tokens import is_qr_token_active, register_qr_token, revoke_qr_token


def test_qr_token_is_inactive_after_revoke() -> None:
    token = "revoke-me"

    register_qr_token(
        token,
        match_id=11,
        manager_id=3,
        checkpoint=Checkpoint.START,
        expires_at=datetime.now(UTC) + timedelta(minutes=1),
    )

    assert is_qr_token_active(token, match_id=11, checkpoint=Checkpoint.START)

    revoke_qr_token(token)

    assert not is_qr_token_active(token, match_id=11, checkpoint=Checkpoint.START)


def test_registering_new_qr_replaces_previous_code_for_same_context() -> None:
    old_token = "old-token"
    new_token = "new-token"

    register_qr_token(
        old_token,
        match_id=12,
        manager_id=4,
        checkpoint=Checkpoint.MIDDLE,
        expires_at=datetime.now(UTC) + timedelta(minutes=1),
    )
    register_qr_token(
        new_token,
        match_id=12,
        manager_id=4,
        checkpoint=Checkpoint.MIDDLE,
        expires_at=datetime.now(UTC) + timedelta(minutes=1),
    )

    assert not is_qr_token_active(old_token, match_id=12, checkpoint=Checkpoint.MIDDLE)
    assert is_qr_token_active(new_token, match_id=12, checkpoint=Checkpoint.MIDDLE)
