from dataclasses import dataclass, replace

from app.db.connection import Database
from app.db.models import Anomalie, ChampExtrait, Document, Facture
from app.db.repositories.anomalies import AnomalieRepository
from app.db.repositories.champs import ChampRepository
from app.db.repositories.documents import DocumentRepository
from app.db.repositories.factures import FactureRepository
from app.db.repositories.fournisseurs import FournisseurRepository
from app.services.control_service import ControlService
from app.services.controls import ControlDecision, InvoiceChecker
from app.services.corrections import ParsedForm, canonical_values
from app.services.errors import DocumentNotFoundError
from app.services.extraction.normalizers import normalize_supplier
from app.services.labels import duplicate_message


@dataclass(frozen=True)
class ReviewData:
    facture: Facture
    document: Document
    fournisseur: str | None
    champs: dict[str, ChampExtrait]
    anomalies: list[Anomalie]
    linked: dict[int, Facture]
    duplicate_messages: dict[int, str]


class ReviewService:
    def __init__(self, db: Database, checker: InvoiceChecker | None = None):
        self._db = db
        self._checker = checker or InvoiceChecker()

    def load(self, facture_id: int) -> ReviewData:
        with self._db.connection() as conn:
            factures = FactureRepository(conn)
            facture = factures.get_by_id(facture_id)
            if facture is None:
                raise DocumentNotFoundError(f"Facture {facture_id} introuvable")
            document = DocumentRepository(conn).get_by_id(facture.document_id)
            fournisseur = (
                FournisseurRepository(conn).get_name(facture.fournisseur_id)
                if facture.fournisseur_id is not None
                else None
            )
            champs = {c.nom_champ: c for c in ChampRepository(conn).list_by_facture(facture_id)}
            anomalies = AnomalieRepository(conn).list_by_facture(facture_id)
            linked: dict[int, Facture] = {}
            for anomaly in anomalies:
                other_id = anomaly.facture_liee_id
                if other_id is not None and other_id not in linked:
                    other = factures.get_by_id(other_id)
                    if other is not None:
                        linked[other_id] = other
            duplicate_messages: dict[int, str] = {}
            for anomaly in anomalies:
                other = linked.get(anomaly.facture_liee_id)
                if anomaly.type_anomalie == "doublon_metier" and other is not None:
                    duplicate_messages[anomaly.id] = duplicate_message(
                        facture, other, factures.document_name(other.id)
                    )
        return ReviewData(
            facture, document, fournisseur, champs, anomalies, linked, duplicate_messages
        )

    def live_check(self, facture_id: int, parsed: ParsedForm) -> ControlDecision:
        canonical = canonical_values(parsed)
        with self._db.connection() as conn:
            factures = FactureRepository(conn)
            facture = factures.get_by_id(facture_id)
            if facture is None:
                raise DocumentNotFoundError(f"Facture {facture_id} introuvable")
            champs = ChampRepository(conn).list_by_facture(facture_id)

            fournisseur_id = None
            if parsed.fournisseur:
                known = FournisseurRepository(conn).find_id(
                    normalize_supplier(parsed.fournisseur)
                )
                fournisseur_id = known if known is not None else 0

            candidate = replace(
                facture,
                fournisseur_id=fournisseur_id,
                numero_facture=parsed.numero_facture,
                date_facture=parsed.date_facture,
                montant_ht=parsed.montant_ht,
                tva=parsed.tva,
                montant_ttc=parsed.montant_ttc,
            )
            effective = []
            for champ in champs:
                new_value = canonical.get(champ.nom_champ)
                if new_value == champ.valeur_extraite:
                    effective.append(replace(champ, valeur_corrigee=None))
                else:
                    effective.append(
                        replace(champ, valeur_corrigee="" if new_value is None else new_value)
                    )
            duplicate = ControlService.find_duplicate(factures, candidate)
        return self._checker.check(candidate, effective, duplicate)