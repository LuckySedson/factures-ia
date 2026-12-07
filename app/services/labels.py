from app.db.models import Facture

STATUS_NAMES = {
    "en_attente": "en attente",
    "a_verifier": "à vérifier",
    "doublon_suspect": "doublon suspect",
    "validee_auto": "validée automatiquement",
    "validee_manuelle": "validée",
    "rejetee": "rejetée",
}


def status_name(statut: str) -> str:
    return STATUS_NAMES.get(statut, statut)


def invoice_label(facture: Facture, filename: str | None) -> str:
    number = (facture.numero_facture or "").strip()
    if number and filename:
        return f"{number} (fichier {filename})"
    if number:
        return number
    if filename:
        return f"du fichier {filename}"
    return "sans numéro"


def duplicate_reason(current: Facture, other: Facture) -> str:
    first = (current.numero_facture or "").strip().upper()
    second = (other.numero_facture or "").strip().upper()
    if first and first == second:
        return "Même fournisseur et même numéro"
    return "Même fournisseur, même montant TTC et même date"


def duplicate_message(current: Facture, other: Facture, filename: str | None) -> str:
    return f"{duplicate_reason(current, other)} que la facture {invoice_label(other, filename)}"