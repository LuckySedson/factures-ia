import pytest

from app.db.repositories.anomalies import AnomalieRepository
from app.db.repositories.factures import FactureRepository
from app.db.repositories.logs import LogRepository
from app.services.control_service import ControlService
from app.services.errors import (
    DocumentNotFoundError,
    DuplicateValidatedError,
    FactureLockedError,
    ValidationIncompleteError,
)
from app.services.validation_service import ValidationService


@pytest.fixture
def validation(fake_db):
    return ValidationService(fake_db)


@pytest.fixture
def controls(fake_db):
    return ControlService(fake_db)


def test_validate_marks_validated_and_resolves_anomalies(
    validation, controls, make_invoice, sample_scan_text, conn
):
    received = make_invoice(sample_scan_text)
    controls.run(received.document_id)

    outcome = validation.decide(received.document_id, "valider", "contrôlé")

    assert outcome.statut == "validee_manuelle"
    facture = FactureRepository(conn).get_by_id(received.facture_id)
    assert facture.statut == "validee_manuelle"
    assert facture.validated_at is not None
    anomalies = AnomalieRepository(conn).list_by_facture(received.facture_id)
    assert anomalies and all(item.resolue for item in anomalies)
    last_log = LogRepository(conn).list_by_facture(received.facture_id)[-1]
    assert last_log.etape == "VALIDATION_MANUELLE"
    assert "contrôlé" in last_log.details


def test_validate_requires_essential_fields(validation, make_invoice):
    received = make_invoice("Bonjour, simple message sans facture.")
    with pytest.raises(ValidationIncompleteError):
        validation.decide(received.document_id, "valider")


def test_reject_sets_rejected_status(validation, controls, make_invoice, sample_pdf_text, conn):
    received = make_invoice(sample_pdf_text)
    controls.run(received.document_id)
    outcome = validation.decide(received.document_id, "rejeter", "hors périmètre")
    assert outcome.statut == "rejetee"
    assert FactureRepository(conn).get_by_id(received.facture_id).validated_at is None


def test_decision_refused_on_closed_invoice(validation, make_invoice, sample_pdf_text):
    received = make_invoice(sample_pdf_text)
    validation.decide(received.document_id, "rejeter")
    with pytest.raises(FactureLockedError):
        validation.decide(received.document_id, "valider")


def test_validating_a_conflicting_invoice_is_refused(
    validation, controls, make_invoice, sample_pdf_text
):
    first = make_invoice(sample_pdf_text)
    second = make_invoice(sample_pdf_text)
    controls.run(first.document_id)
    controls.run(second.document_id)
    with pytest.raises(DuplicateValidatedError):
        validation.decide(second.document_id, "valider")


def test_decision_on_unknown_document(validation):
    with pytest.raises(DocumentNotFoundError):
        validation.decide(999999999, "valider")