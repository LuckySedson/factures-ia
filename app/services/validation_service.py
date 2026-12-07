from dataclasses import dataclass

from psycopg.errors import UniqueViolation

from app.db.connection import Database
from app.db.repositories.anomalies import AnomalieRepository
from app.db.repositories.documents import DocumentRepository
from app.db.repositories.factures import FactureRepository
from app.db.repositories.logs import LogRepository
from app.services.labels import invoice_label, status_name
from app.services.errors import (
    DocumentNotFoundError,
    DuplicateValidatedError,
    FactureLockedError,
    ValidationIncompleteError,
)

VALIDATE_FROM = ("en_attente", "a_verifier", "doublon_suspect")
REJECT_FROM = VALIDATE_FROM + ("validee_auto",)


@dataclass(frozen=True)
class ValidationOutcome:
    document_id: int
    facture_id: int
    statut: str


class ValidationService:
    def __init__(self, db: Database):
        self._db = db

    def decide(
        self, document_id: int, decision: str, commentaire: str | None = None
    ) -> ValidationOutcome:
        if decision not in ("valider", "rejeter"):
            raise ValueError(f"Décision inconnue : {decision}")

        try:
            with self._db.connection() as conn:
                document = DocumentRepository(conn).get_by_id(document_id)
                if document is None:
                    raise DocumentNotFoundError(f"Document {document_id} introuvable")
                factures = FactureRepository(conn)
                facture = factures.get_by_document_id(document_id)
                if facture is None:
                    raise DocumentNotFoundError(
                        f"Aucune facture pour le document {document_id}"
                    )

                allowed = VALIDATE_FROM if decision == "valider" else REJECT_FROM
                if facture.statut not in allowed:
                    label = invoice_label(facture, document.nom_fichier_original)
                    raise FactureLockedError(
                        f"La facture {label} ne peut plus recevoir cette décision "
                        f"(statut : {status_name(facture.statut)})."
                    )

                if decision == "valider":
                    required = {
                        "fournisseur": facture.fournisseur_id,
                        "numéro de facture": facture.numero_facture,
                        "date": facture.date_facture,
                        "montant TTC": facture.montant_ttc,
                    }
                    missing = [name for name, value in required.items() if value is None]
                    if missing:
                        raise ValidationIncompleteError(
                            "Champs obligatoires absents : " + ", ".join(missing)
                        )

                new_status = "validee_manuelle" if decision == "valider" else "rejetee"
                factures.update_status(facture.id, new_status)
                AnomalieRepository(conn).resolve_open(facture.id)

                details = f"decision={decision}"
                if commentaire and commentaire.strip():
                    details += f"; commentaire={commentaire.strip()[:300]}"
                LogRepository(conn).add(
                    "VALIDATION_MANUELLE",
                    "succes",
                    facture_id=facture.id,
                    details=details,
                )
        except UniqueViolation as exc:
            raise DuplicateValidatedError(
                "Une facture validée porte déjà ce numéro pour ce fournisseur"
            ) from exc

        return ValidationOutcome(document_id, facture.id, new_status)