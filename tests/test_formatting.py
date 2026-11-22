from datetime import date
from decimal import Decimal

from app.services.extraction.normalizers import parse_amount
from app.services.formatting import format_amount, format_date, format_number


def test_amount_and_date_formatting():
    assert format_amount(Decimal("3650000.00"), "MGA").replace("\u00a0", " ") == "3 650 000 Ar"
    assert format_amount(Decimal("1250000.50")).replace("\u00a0", " ") == "1 250 000,50 Ar"
    assert format_amount(None) == "—"
    assert format_number(Decimal("-5.00")) == "-5"
    assert format_date(date(2026, 11, 5)) == "05/11/2026"
    assert format_date(None) == ""
    assert parse_amount(format_number(Decimal("1250000.50"))) == Decimal("1250000.50")