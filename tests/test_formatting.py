from datetime import date
from decimal import Decimal

from app.services.extraction.normalizers import parse_amount
from app.services.formatting import format_amount, format_date, format_number
from datetime import datetime, timezone
from app.services.formatting import format_datetime, to_local


def test_amount_and_date_formatting():
    assert format_amount(Decimal("3650000.00"), "MGA").replace("\u00a0", " ") == "3 650 000 Ar"
    assert format_amount(Decimal("1250000.50")).replace("\u00a0", " ") == "1 250 000,50 Ar"
    assert format_amount(None) == "—"
    assert format_number(Decimal("-5.00")) == "-5"
    assert format_date(date(2026, 11, 5)) == "05/11/2026"
    assert format_date(None) == ""
    assert parse_amount(format_number(Decimal("1250000.50"))) == Decimal("1250000.50")

def test_utc_is_converted_to_the_configured_timezone():
    utc = datetime(2026, 11, 24, 7, 30, tzinfo=timezone.utc)
    assert format_datetime(utc, "Indian/Antananarivo", "%H:%M") == "10:30"
    naive = datetime(2026, 11, 24, 7, 30)
    assert format_datetime(naive, "Indian/Antananarivo", "%d/%m %H:%M") == "24/11 10:30"
    assert format_datetime(None) == ""
    assert to_local(utc, "local").tzinfo is not None