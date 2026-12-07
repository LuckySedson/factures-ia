from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo
from decimal import Decimal

NBSP = "\u00a0"


def format_number(amount: Decimal | None) -> str:
    if amount is None:
        return ""
    whole, _, fraction = f"{abs(amount):.2f}".partition(".")
    grouped = f"{int(whole):,}".replace(",", NBSP)
    text = grouped if fraction == "00" else f"{grouped},{fraction}"
    return f"-{text}" if amount < 0 else text


def format_amount(amount: Decimal | None, devise: str = "MGA") -> str:
    if amount is None:
        return "—"
    unit = "Ar" if devise == "MGA" else devise
    return f"{format_number(amount)} {unit}"


def format_date(value: date | None) -> str:
    return value.strftime("%d/%m/%Y") if value else ""

def to_local(value: datetime | None, tz_name: str = "Indian/Antananarivo") -> datetime | None:
    if value is None:
        return None
    aware = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    if tz_name.lower() == "local":
        return aware.astimezone()
    return aware.astimezone(ZoneInfo(tz_name))


def format_datetime(
    value: datetime | None,
    tz_name: str = "Indian/Antananarivo",
    pattern: str = "%d/%m/%Y %H:%M",
) -> str:
    local = to_local(value, tz_name)
    return local.strftime(pattern) if local else ""