from app.common.enums import RoleName
from app.core.security import hash_password
from app.models.auth.roles import Role
from app.models.auth.users import User
from app.repos.users.users_repo import users_repo
from app.seeders.auth_seed import get_seed_user_by_email
from sqlalchemy.ext.asyncio import AsyncSession

MANAGERS = [
    (
        "Karim Benjelloun",
        "karim.benjelloun@veriplay.ma",
        "+212620300101",
        "Californie, Casablanca",
        True,
    ),
    ("Hicham El Amrani", "hicham.elamrani@veriplay.ma", "+212620300102", "Hay Riad, Rabat", True),
    ("Nadia Bennis", "nadia.bennis@veriplay.ma", "+212620300103", "Champ de Course, Fès", True),
    ("Othmane Alaoui", "othmane.alaoui@veriplay.ma", "+212620300104", "Iberia, Tanger", True),
    ("Samira El Fassi", "samira.elfassi@veriplay.ma", "+212620300105", "Talborjt, Agadir", True),
    ("Mehdi Tazi", "mehdi.tazi@veriplay.ma", "+212620300106", "Guéliz, Marrakech", True),
    ("Imane Chraibi", "imane.chraibi@veriplay.ma", "+212620300107", "Agdal, Rabat", True),
    (
        "Youssef Idrissi",
        "youssef.idrissi@veriplay.ma",
        "+212620300108",
        "Val Fleuri, Casablanca",
        True,
    ),
    ("Salma Bennani", "salma.bennani@veriplay.ma", "+212620300109", "Hamria, Meknès", True),
    ("Anas Lahlou", "anas.lahlou@veriplay.ma", "+212620300110", "La Ville Haute, Kénitra", True),
    ("Meriem Sekkat", "meriem.sekkat@veriplay.ma", "+212620300111", "Hay Essalam, El Jadida", True),
    ("Rachid Berrada", "rachid.berrada@veriplay.ma", "+212620300112", "Centre-ville, Oujda", True),
    ("Soukaina Ziani", "soukaina.ziani@veriplay.ma", "+212620300113", "Médina, Tétouan", False),
    (
        "Ayoub El Khattabi",
        "ayoub.elkhattabi@veriplay.ma",
        "+212620300114",
        "Hay Al Qods, Berkane",
        True,
    ),
    ("Ghita Serghini", "ghita.serghini@veriplay.ma", "+212620300115", "Bettana, Salé", True),
]


async def seed_managers(
    session: AsyncSession,
    roles: dict[str, Role],
    created_by: User | None = None,
) -> list[User]:
    password_hash = hash_password("Manager12345!")
    managers: list[User] = []
    role_id = roles[RoleName.MANAGER.value].id

    for full_name, email, phone_number, address, is_active in MANAGERS:
        manager = await get_seed_user_by_email(session, email)
        if manager is None:
            manager = await users_repo.create(
                session,
                email=email,
                full_name=full_name,
                password_hash=password_hash,
                role_id=role_id,
                created_by_user_id=created_by.id if created_by else None,
                phone_number=phone_number,
                address=address,
                is_active=is_active,
            )
        else:
            manager.full_name = full_name
            manager.role_id = role_id
            manager.created_by_user_id = created_by.id if created_by else None
            manager.phone_number = phone_number
            manager.address = address
            manager.is_active = is_active
            manager.deleted_at = None
            manager.deleted_by_user_id = None
            manager.delete_reason = None
        managers.append(manager)

    await session.flush()
    return managers
