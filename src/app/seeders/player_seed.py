from app.common.enums import RoleName
from app.core.security import hash_password
from app.models.auth.roles import Role
from app.models.auth.users import User
from app.repos.users.users_repo import users_repo
from app.seeders.auth_seed import get_seed_user_by_email
from sqlalchemy.ext.asyncio import AsyncSession

PLAYERS = [
    (
        "Amine El Haddadi",
        "amine.elhaddadi@veriplay.ma",
        "+212610200301",
        "Maârif, Casablanca",
        True,
    ),
    ("Achraf Mourabit", "achraf.mourabit@veriplay.ma", "+212610200302", "Agdal, Rabat", True),
    ("Bilal Lamsiah", "bilal.lamsiah@veriplay.ma", "+212610200303", "Hay Al Qods, Oujda", True),
    ("Hamza Ait Baha", "hamza.aitbaha@veriplay.ma", "+212610200304", "Dakhla, Agadir", True),
    (
        "Ilyas El Gharbi",
        "ilyas.elgharbi@veriplay.ma",
        "+212610200305",
        "Route de Sefrou, Fès",
        True,
    ),
    ("Marouane Bakkali", "marouane.bakkali@veriplay.ma", "+212610200306", "Malabata, Tanger", True),
    ("Nabil Ouazzani", "nabil.ouazzani@veriplay.ma", "+212610200307", "Hamria, Meknès", True),
    ("Reda El Khatib", "reda.elkhatib@veriplay.ma", "+212610200308", "Guéliz, Marrakech", True),
    (
        "Sofiane Chafik",
        "sofiane.chafik@veriplay.ma",
        "+212610200309",
        "Bourgogne, Casablanca",
        True,
    ),
    ("Yassir Bouziane", "yassir.bouziane@veriplay.ma", "+212610200310", "Hay Riad, Rabat", True),
    ("Adil El Malki", "adil.elmalki@veriplay.ma", "+212610200311", "Médina, Tétouan", True),
    ("Omar Raji", "omar.raji@veriplay.ma", "+212610200312", "Quartier Saâda, Safi", True),
    ("Anouar Sbai", "anouar.sbai@veriplay.ma", "+212610200313", "Hay Essalam, El Jadida", True),
    (
        "Mounir El Hachimi",
        "mounir.elhachimi@veriplay.ma",
        "+212610200314",
        "Al Qods, Mohammédia",
        True,
    ),
    (
        "Zakaria Bentaleb",
        "zakaria.bentaleb@veriplay.ma",
        "+212610200315",
        "Hay Al Farah, Khouribga",
        True,
    ),
    (
        "Khalid Boussaid",
        "khalid.boussaid@veriplay.ma",
        "+212610200316",
        "Centre-ville, Berkane",
        True,
    ),
    (
        "Ismail El Bahri",
        "ismail.elbahri@veriplay.ma",
        "+212610200317",
        "Kénitra Maamora, Kénitra",
        True,
    ),
    ("Mehdi Amrabat", "mehdi.amrabat@veriplay.ma", "+212610200318", "Océan, Rabat", True),
    (
        "Ayoub El Ouardi",
        "ayoub.elouardi@veriplay.ma",
        "+212610200319",
        "Sidi Maarouf, Casablanca",
        True,
    ),
    ("Rayan Idrissi", "rayan.idrissi@veriplay.ma", "+212610200320", "Hay Mohammadi, Agadir", True),
    ("Tarik Mansouri", "tarik.mansouri@veriplay.ma", "+212610200321", "Narjiss, Fès", True),
    ("Walid Cherradi", "walid.cherradi@veriplay.ma", "+212610200322", "Mesnana, Tanger", False),
    ("Saad Jaafari", "saad.jaafari@veriplay.ma", "+212610200323", "Hay Salam, Salé", True),
    (
        "Younes Berrabeh",
        "younes.berrabeh@veriplay.ma",
        "+212610200324",
        "Daoudiate, Marrakech",
        True,
    ),
    (
        "Fouad El Majdoub",
        "fouad.elmajdoub@veriplay.ma",
        "+212610200325",
        "Hay Al Matar, Nador",
        True,
    ),
    ("Riad Azzouzi", "riad.azzouzi@veriplay.ma", "+212610200326", "Ouislane, Meknès", True),
]


async def seed_players(
    session: AsyncSession,
    roles: dict[str, Role],
    created_by: User | None = None,
) -> list[User]:
    password_hash = hash_password("Player12345!")
    players: list[User] = []
    role_id = roles[RoleName.PLAYER.value].id

    for full_name, email, phone_number, address, is_active in PLAYERS:
        player = await get_seed_user_by_email(session, email)
        if player is None:
            player = await users_repo.create(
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
            player.full_name = full_name
            player.role_id = role_id
            player.created_by_user_id = created_by.id if created_by else None
            player.phone_number = phone_number
            player.address = address
            player.is_active = is_active
            player.deleted_at = None
            player.deleted_by_user_id = None
            player.delete_reason = None
        players.append(player)

    await session.flush()
    return players
