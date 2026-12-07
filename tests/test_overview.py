import uuid
from decimal import Decimal

from app.db.repositories.documents import DocumentRepository
from app.db.repositories.factures import FactureRepository
from app.db.repositories.overview import OverviewRepository
from datetime import datetime, timedelta, timezone
from app.db.repositories.champs import ChampRepository
from app.db.repositories.logs import LogRepository


def make_listed_invoice(conn, statut, numero):
    token = uuid.uuid4().hex
    document = DocumentRepository(conn).create(
        f"{numero}.pdf", f"{token * 2}.pdf", "pdf_texte", token * 2
    )
    factures = FactureRepository(conn)
    facture = factures.create_pending(document.id)
    factures.update_extraction(
        facture.id, None, numero, None, None, None, Decimal("1000.00"), 0.9
    )
    factures.update_status(facture.id, statut)
    return facture


def test_list_filters_by_status_and_search(conn):
    numero = "T" + uuid.uuid4().hex[:10]
    facture = make_listed_invoice(conn, "a_verifier", numero)
    overview = OverviewRepository(conn)

    found = overview.list_invoices(["a_verifier"], numero)
    assert [row.facture_id for row in found] == [facture.id]
    assert found[0].montant_ttc == Decimal("1000.00")
    assert overview.list_invoices(["rejetee"], numero) == []
    assert [row.facture_id for row in overview.list_invoices(None, numero.lower())] == [facture.id]


def test_status_counts_and_kpis(conn):
    overview = OverviewRepository(conn)
    before = overview.status_counts().get("doublon_suspect", 0)
    make_listed_invoice(conn, "doublon_suspect", "T" + uuid.uuid4().hex[:10])

    counts = overview.status_counts()
    assert counts["doublon_suspect"] == before + 1
    assert overview.kpis().total == sum(counts.values())

def test_batch_progress_reports_pipeline_state(conn):
    since = datetime.now(timezone.utc) - timedelta(minutes=1)
    token = uuid.uuid4().hex
    name = f"{token}.pdf"
    document = DocumentRepository(conn).create(name, f"{token * 2}.pdf", "pdf_texte", token * 2)
    factures = FactureRepository(conn)
    facture = factures.create_pending(document.id)
    overview = OverviewRepository(conn)

    first = overview.batch_progress([name], since)[0]
    assert (first.ocr_fait, first.extraite, first.statut) == (False, False, "en_attente")

    DocumentRepository(conn).update_texte_ocr(document.id, "texte")
    ChampRepository(conn).upsert(facture.id, "tva", None, 0.0, "regex")
    factures.update_status(facture.id, "a_verifier")
    second = overview.batch_progress([name], since)[0]
    assert (second.ocr_fait, second.extraite, second.statut) == (True, True, "a_verifier")
    assert overview.batch_progress(["autre.pdf"], since) == []

def test_activity_and_step_queries(conn):
    since = datetime.now(timezone.utc) - timedelta(minutes=1)
    facture = make_listed_invoice(conn, "a_verifier", "T" + uuid.uuid4().hex[:10])
    LogRepository(conn).add("OCR", "succes", facture_id=facture.id, temps_execution_ms=1234)
    overview = OverviewRepository(conn)

    assert any(statut == "a_verifier" for _, statut in overview.recent_activity(since))
    ocr = [row for row in overview.step_durations() if row["etape"] == "OCR"]
    assert ocr and float(ocr[0]["moyenne"]) > 0