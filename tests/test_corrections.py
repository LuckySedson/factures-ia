from datetime import date
from decimal import Decimal

import pytest

from app.db.repositories.champs import ChampRepository
from app.db.repositories.factures import FactureRepository
from app.services.corrections import CorrectionService, FormValues, parse_form
from app.services.errors import CorrectionError, FactureLockedError


def values(**overrides):
    base = {
        "fournisseur": "Tech Solutions SARL",
        "numero_facture": "FAC-2026-001",
        "date_facture": "15/11/2026",
        "montant_ht": "3 650 000",
        "tva": "730 000",
        "montant_ttc": "4 380 000",
    }
    base.update(overrides)
    return FormValues(**base)


def corrected(conn, facture_id):
    return {
        champ.nom_champ: champ.valeur_corrigee
        for champ in ChampRepository(conn).list_by_facture(facture_id)
    }


def test_parse_form_accepts_clean_values():
    parsed, errors = parse_form(values())
    assert errors == {}
    assert parsed.date_facture == date(2026, 11, 15)
    assert parsed.montant_ttc == Decimal("4380000.00")
    assert parsed.fournisseur == "Tech Solutions SARL"


def test_parse_form_reports_invalid_values():
    _, errors = parse_form(values(date_facture="demain", montant_ht="abc"))
    assert set(errors) == {"date_facture", "montant_ht"}


def test_parse_form_treats_blank_as_missing():
    parsed, errors = parse_form(values(tva="  ", numero_facture=""))
    assert errors == {}
    assert parsed.tva is None
    assert parsed.numero_facture is None


def test_save_updates_facture_and_marks_corrected_fields(
    make_invoice, sample_scan_text, fake_db, conn
):
    received = make_invoice(sample_scan_text)
    CorrectionService(fake_db).save(
        received.facture_id,
        values(
            fournisseur="Librairie Universitaire",
            numero_facture="FAC-2026-002",
            date_facture="16/11/2026",
            montant_ht="50 000",
            tva="0",
            montant_ttc="50 000",
        ),
    )

    facture = FactureRepository(conn).get_by_id(received.facture_id)
    assert facture.montant_ttc == Decimal("50000.00")
    assert facture.montant_ht == Decimal("50000.00")
    assert facture.tva == Decimal("0.00")
    assert facture.score_confiance == pytest.approx(0.6, abs=1e-6)

    flags = corrected(conn, received.facture_id)
    assert flags["montant_ttc"] == "50000.00"
    assert flags["montant_ht"] == "50000.00"
    assert flags["tva"] == "0.00"
    assert flags["fournisseur"] is None
    assert flags["date_facture"] is None
    assert flags["numero_facture"] is None


def test_save_same_value_clears_correction(make_invoice, sample_pdf_text, fake_db, conn):
    received = make_invoice(sample_pdf_text)
    service = CorrectionService(fake_db)

    service.save(received.facture_id, values(montant_ttc="4 400 000"))
    assert corrected(conn, received.facture_id)["montant_ttc"] == "4400000.00"

    service.save(received.facture_id, values())
    assert corrected(conn, received.facture_id)["montant_ttc"] is None


def test_save_rejects_invalid_values(make_invoice, sample_pdf_text, fake_db):
    received = make_invoice(sample_pdf_text)
    with pytest.raises(CorrectionError) as error:
        CorrectionService(fake_db).save(received.facture_id, values(montant_ttc="abc"))
    assert "montant_ttc" in error.value.errors


def test_save_refused_on_closed_invoice(make_invoice, sample_pdf_text, fake_db, conn):
    received = make_invoice(sample_pdf_text)
    conn.execute(
        "UPDATE factures SET statut = 'rejetee' WHERE id = %s", (received.facture_id,)
    )
    with pytest.raises(FactureLockedError):
        CorrectionService(fake_db).save(received.facture_id, values())