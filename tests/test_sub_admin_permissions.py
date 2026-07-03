from types import SimpleNamespace

import pytest
from app.common.enums import RoleName
from app.services.users.users_service import UserService
from fastapi import HTTPException


def test_sub_admin_cannot_manage_administrative_accounts() -> None:
    sub_admin = SimpleNamespace(
        role=SimpleNamespace(name=RoleName.SUB_ADMIN.value)
    )

    with pytest.raises(HTTPException) as error:
        UserService._ensure_role_is_manageable(
            sub_admin,  # type: ignore[arg-type]
            RoleName.SUB_ADMIN.value,
        )

    assert error.value.status_code == 403


def test_sub_admin_can_manage_operational_accounts() -> None:
    sub_admin = SimpleNamespace(
        role=SimpleNamespace(name=RoleName.SUB_ADMIN.value)
    )

    UserService._ensure_role_is_manageable(
        sub_admin,  # type: ignore[arg-type]
        RoleName.PLAYER.value,
    )


async def test_existing_user_cannot_be_promoted_to_primary_admin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = SimpleNamespace(
        id=10,
        role=SimpleNamespace(name=RoleName.SUB_ADMIN.value),
    )
    admin = SimpleNamespace(
        role=SimpleNamespace(name=RoleName.ADMIN.value),
    )

    async def get_by_id(_session: object, _user_id: int):
        return user

    monkeypatch.setattr(
        "app.services.users.users_service.users_repo.get_by_id",
        get_by_id,
    )

    with pytest.raises(HTTPException) as error:
        await UserService().update_user(
            object(),  # type: ignore[arg-type]
            user.id,
            SimpleNamespace(
                role_name=RoleName.ADMIN.value,
            ),  # type: ignore[arg-type]
            admin,  # type: ignore[arg-type]
        )

    assert error.value.status_code == 400
