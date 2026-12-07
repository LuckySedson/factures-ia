from datetime import date, datetime
from decimal import Decimal

from app.db.models import Facture
from app.services.labels import duplicate_message, duplicate_reason, invoice_label


def make_facture(numero, invoice_id=987654):
    return Facture(
        id=invoice_id,
        document_id=invoice_id,
        fournisseur_id=1,
        numero_facture=numero,
        date_facture=date(2026, 11, 15),
        montant_ht=Decimal("1000.00"),
        tva=Decimal("200.00"),
        montant_ttc=Decimal("1200.00"),
        devise="MGA",
        statut="validee_auto",
        score_confiance=0.9,
        duree_traitement_ms=None,
        created_at=datetime(2026, 11, 15, 10, 0),
        validated_at=None,
    )


def test_message_uses_number_and_file_name_not_database_id():
    message = duplicate_message(
        make_facture("FAC-001", 5), make_facture("FAC-001", 987654), "F03.pdf"
    )
    assert message == "Même fournisseur et même numéro que la facture FAC-001 (fichier F03.pdf)"
    assert "987654" not in message


def test_label_falls_back_to_file_name():
    other = make_facture(None)
    assert invoice_label(other, "F03.pdf") == "du fichier F03.pdf"
    assert invoice_label(other, None) == "sans numéro"


def test_reason_depends_on_the_matching_fields():
    same = duplicate_reason(make_facture("fac-001"), make_facture("FAC-001"))
    other = duplicate_reason(make_facture("FAC-001"), make_facture("FAC-002"))
    assert same == "Même fournisseur et même numéro"
    assert other == "Même fournisseur, même montant TTC et même date"