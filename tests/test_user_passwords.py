from types import SimpleNamespace

import pytest
from app.schemas.users.users_dto import UserPasswordResetDto, UserUpdateDto
from app.services.users import users_service as users_service_module
from app.services.users.users_service import UserService
from pydantic import ValidationError


def test_user_update_rejects_password_changes() -> None:
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        UserUpdateDto.model_validate({"password": "Changed123!"})


async def test_reset_password_hashes_password_revokes_refresh_tokens_and_commits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = SimpleNamespace(id=7, password_hash="old-hash")

    async def get_by_id(_session: object, user_id: int) -> SimpleNamespace:
        assert user_id == user.id
        return user

    class FakeSession:
        def __init__(self) -> None:
            self.executed = 0
            self.committed = False

        async def execute(self, _statement: object) -> None:
            self.executed += 1

        async def commit(self) -> None:
            self.committed = True

    monkeypatch.setattr(users_service_module.users_repo, "get_by_id", get_by_id)
    monkeypatch.setattr(
        users_service_module, "hash_password", lambda password: f"hashed::{password}"
    )
    session = FakeSession()
    payload = UserPasswordResetDto(password="Random123!Secure")

    await UserService().reset_password(session, user.id, payload)  # type: ignore[arg-type]

    assert user.password_hash == "hashed::Random123!Secure"
    assert session.executed == 1
    assert session.committed is True
