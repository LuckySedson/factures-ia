import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.db.connection import Database
from app.db.repositories.champs import ChampRepository
from app.db.repositories.factures import FactureRepository
from app.db.repositories.fournisseurs import FournisseurRepository
from app.services.control_service import LOCKED_STATUSES
from app.services.labels import invoice_label, status_name
from app.services.errors import (
    CorrectionError,
    DocumentNotFoundError,
    FactureLockedError,
)
from app.services.extraction.base import FIELD_NAMES
from app.services.extraction.normalizers import (
    normalize_supplier,
    parse_amount,
    parse_date,
)

CURRENCY_NOISE = re.compile(r"[^\d.,\s\u00a0\u202f-]")


@dataclass(frozen=True)
class FormValues:
    fournisseur: str = ""
    numero_facture: str = ""
    date_facture: str = ""
    montant_ht: str = ""
    tva: str = ""
    montant_ttc: str = ""


@dataclass(frozen=True)
class ParsedForm:
    fournisseur: str | None
    numero_facture: str | None
    date_facture: date | None
    montant_ht: Decimal | None
    tva: Decimal | None
    montant_ttc: Decimal | None


def parse_form(values: FormValues) -> tuple[ParsedForm, dict[str, str]]:
    errors: dict[str, str] = {}

    def text(raw: str) -> str | None:
        return raw.strip() or None

    def amount(name: str, raw: str) -> Decimal | None:
        cleaned = raw.strip()
        if not cleaned:
            return None
        negative = cleaned.startswith("-")
        parsed = parse_amount(CURRENCY_NOISE.sub("", cleaned).replace("-", ""))
        if parsed is None:
            errors[name] = "montant invalide"
            return None
        return -parsed if negative else parsed

    parsed_date = None
    if values.date_facture.strip():
        parsed_date = parse_date(values.date_facture)
        if parsed_date is None:
            errors["date_facture"] = "date invalide (JJ/MM/AAAA)"

    parsed = ParsedForm(
        fournisseur=text(values.fournisseur),
        numero_facture=text(values.numero_facture),
        date_facture=parsed_date,
        montant_ht=amount("montant_ht", values.montant_ht),
        tva=amount("tva", values.tva),
        montant_ttc=amount("montant_ttc", values.montant_ttc),
    )
    return parsed, errors


def canonical_values(parsed: ParsedForm) -> dict[str, str | None]:
    def money(value: Decimal | None) -> str | None:
        return str(value) if value is not None else None

    return {
        "fournisseur": parsed.fournisseur,
        "numero_facture": parsed.numero_facture,
        "date_facture": parsed.date_facture.isoformat() if parsed.date_facture else None,
        "montant_ht": money(parsed.montant_ht),
        "tva": money(parsed.tva),
        "montant_ttc": money(parsed.montant_ttc),
    }


class CorrectionService:
    def __init__(self, db: Database):
        self._db = db

    def save(self, facture_id: int, values: FormValues) -> ParsedForm:
        parsed, errors = parse_form(values)
        if errors:
            raise CorrectionError(errors)
        canonical = canonical_values(parsed)

        with self._db.connection() as conn:
            factures = FactureRepository(conn)
            facture = factures.get_by_id(facture_id)
            if facture is None:
                raise DocumentNotFoundError(f"Facture {facture_id} introuvable")
            if facture.statut in LOCKED_STATUSES:
                label = invoice_label(facture, factures.document_name(facture_id))
                raise FactureLockedError(
                    f"La facture {label} est déjà traitée ({status_name(facture.statut)})."
                )

            champs = ChampRepository(conn)
            existing = {c.nom_champ: c for c in champs.list_by_facture(facture_id)}

            fournisseur_id = None
            if parsed.fournisseur:
                normalized = normalize_supplier(parsed.fournisseur)
                if normalized:
                    fournisseur_id = FournisseurRepository(conn).get_or_create(
                        parsed.fournisseur, normalized
                    )

            scores: list[float] = []
            for name in FIELD_NAMES:
                champ = existing.get(name)
                if champ is None:
                    continue
                new_value = canonical[name]
                if new_value == champ.valeur_extraite:
                    correction = None
                elif new_value is None:
                    correction = ""
                else:
                    correction = new_value
                champs.set_correction(facture_id, name, correction)
                scores.append(1.0 if correction is not None else (champ.confiance or 0.0))

            factures.update_extraction(
                facture_id=facture_id,
                fournisseur_id=fournisseur_id,
                numero_facture=parsed.numero_facture,
                date_facture=parsed.date_facture,
                montant_ht=parsed.montant_ht,
                tva=parsed.tva,
                montant_ttc=parsed.montant_ttc,
                score_confiance=min(scores) if scores else (facture.score_confiance or 0.0),
            )
        return parsed