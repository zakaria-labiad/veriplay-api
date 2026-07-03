from datetime import date, datetime


def parse_date_input(value: date | datetime | str) -> date:
    """Parse API-safe ISO dates and explicit DD/MM/YYYY user input."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value

    normalized = value.strip()
    if not normalized:
        raise ValueError("Date is required")

    try:
        return datetime.strptime(normalized, "%d/%m/%Y").date()
    except ValueError:
        pass

    try:
        return date.fromisoformat(normalized)
    except ValueError:
        pass

    try:
        return datetime.fromisoformat(normalized.replace("Z", "+00:00")).date()
    except ValueError as error:
        raise ValueError("Date must use DD/MM/YYYY or YYYY-MM-DD") from error
