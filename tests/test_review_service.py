from app.services.corrections import FormValues, parse_form
from app.services.extraction.base import FIELD_NAMES
from app.services.review_service import ReviewService
from app.services.control_service import ControlService


def test_load_returns_everything(make_invoice, sample_pdf_text, fake_db):
    received = make_invoice(sample_pdf_text)
    data = ReviewService(fake_db).load(received.facture_id)

    assert data.facture.numero_facture == "FAC-2026-001"
    assert "tech" in data.fournisseur.lower()
    assert set(data.champs) == set(FIELD_NAMES)
    assert data.document.texte_ocr == sample_pdf_text


def test_live_check_reflects_edited_values(make_invoice, sample_scan_text, fake_db):
    received = make_invoice(sample_scan_text)
    service = ReviewService(fake_db)

    incomplete, _ = parse_form(
        FormValues("Librairie Universitaire", "FAC-2026-002", "16/11/2026", "", "", "5")
    )
    kinds = {a.type_anomalie for a in service.live_check(received.facture_id, incomplete).anomalies}
    assert "champ_manquant" in kinds

    complete, _ = parse_form(
        FormValues(
            "Librairie Universitaire", "FAC-2026-002", "16/11/2026", "50 000", "0", "50 000"
        )
    )
    kinds = {a.type_anomalie for a in service.live_check(received.facture_id, complete).anomalies}
    assert "champ_manquant" not in kinds
    assert "incoherence_montant" not in kinds

def test_duplicate_message_names_the_invoice_not_the_database_id(
    make_invoice, sample_pdf_text, fake_db
):
    first = make_invoice(sample_pdf_text)
    second = make_invoice(sample_pdf_text)
    controls = ControlService(fake_db)
    controls.run(first.document_id)
    controls.run(second.document_id)

    data = ReviewService(fake_db).load(second.facture_id)
    messages = list(data.duplicate_messages.values())
    assert len(messages) == 1
    assert "FAC-2026-001" in messages[0]
    assert "scan.jpg" in messages[0]