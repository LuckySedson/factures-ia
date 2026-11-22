import uuid
from decimal import Decimal

from app.db.repositories.documents import DocumentRepository
from app.db.repositories.factures import FactureRepository
from app.db.repositories.overview import OverviewRepository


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