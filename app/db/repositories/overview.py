from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from psycopg import Connection
from psycopg.rows import class_row


@dataclass(frozen=True)
class InvoiceRow:
    facture_id: int
    document_id: int
    nom_fichier: str
    fournisseur: str | None
    numero_facture: str | None
    date_facture: date | None
    montant_ttc: Decimal | None
    devise: str
    statut: str
    score_confiance: float | None
    nb_anomalies: int
    created_at: datetime


@dataclass(frozen=True)
class Kpis:
    total: int
    avg_duration_ms: float | None
    avg_score: float | None

@dataclass(frozen=True)
class BatchRow:
    nom_fichier: str
    ocr_fait: bool
    extraite: bool
    statut: str
    en_erreur: bool

class OverviewRepository:
    def __init__(self, conn: Connection):
        self._conn = conn

    def list_invoices(
        self,
        statuts: Sequence[str] | None = None,
        search: str | None = None,
        oldest_first: bool = False,
        limit: int = 200,
    ) -> list[InvoiceRow]:
        order = "ASC" if oldest_first else "DESC"
        pattern = f"%{search.strip()}%" if search and search.strip() else None
        statut_list = list(statuts) if statuts is not None else None
        query = (
            "SELECT f.id AS facture_id, f.document_id, "
            "d.nom_fichier_original AS nom_fichier, s.nom AS fournisseur, "
            "f.numero_facture, f.date_facture, f.montant_ttc, f.devise, f.statut, "
            "f.score_confiance, "
            "(SELECT count(*) FROM anomalies a "
            " WHERE a.facture_id = f.id AND a.resolue = FALSE) AS nb_anomalies, "
            "f.created_at "
            "FROM factures f "
            "JOIN documents d ON d.id = f.document_id "
            "LEFT JOIN fournisseurs s ON s.id = f.fournisseur_id "
            "WHERE (%s::text[] IS NULL OR f.statut = ANY(%s::text[])) "
            "AND (%s::text IS NULL OR (f.numero_facture ILIKE %s "
            "OR s.nom ILIKE %s OR d.nom_fichier_original ILIKE %s)) "
            f"ORDER BY f.created_at {order}, f.id {order} LIMIT %s"
        )
        params = (
            statut_list,
            statut_list,
            pattern,
            pattern,
            pattern,
            pattern,
            limit,
        )
        with self._conn.cursor(row_factory=class_row(InvoiceRow)) as cur:
            cur.execute(query, params)
            return cur.fetchall()

    def status_counts(self) -> dict[str, int]:
        rows = self._conn.execute(
            "SELECT statut, count(*) AS n FROM factures GROUP BY statut"
        ).fetchall()
        return {row["statut"]: int(row["n"]) for row in rows}

    def kpis(self) -> Kpis:
        row = self._conn.execute(
            "SELECT count(*) AS total, avg(duree_traitement_ms) AS avg_ms, "
            "avg(score_confiance) AS avg_score FROM factures"
        ).fetchone()
        return Kpis(
            total=int(row["total"]),
            avg_duration_ms=float(row["avg_ms"]) if row["avg_ms"] is not None else None,
            avg_score=float(row["avg_score"]) if row["avg_score"] is not None else None,
        )

    def avg_confidence_by_field(self) -> dict[str, float]:
        rows = self._conn.execute(
            "SELECT nom_champ, avg(confiance) AS avg_conf FROM champs_extraits "
            "WHERE confiance IS NOT NULL GROUP BY nom_champ"
        ).fetchall()
        return {row["nom_champ"]: float(row["avg_conf"]) for row in rows}

    def batch_progress(self, names: Sequence[str], since: datetime) -> list[BatchRow]:
        with self._conn.cursor(row_factory=class_row(BatchRow)) as cur:
            cur.execute(
                "SELECT d.nom_fichier_original AS nom_fichier, "
                "(d.texte_ocr IS NOT NULL) AS ocr_fait, "
                "EXISTS (SELECT 1 FROM champs_extraits c WHERE c.facture_id = f.id) AS extraite, "
                "f.statut, "
                "EXISTS (SELECT 1 FROM logs_traitement l WHERE l.facture_id = f.id "
                "AND l.statut_execution = 'erreur') AS en_erreur "
                "FROM documents d JOIN factures f ON f.document_id = d.id "
                "WHERE d.nom_fichier_original = ANY(%s::text[]) AND d.created_at >= %s "
                "ORDER BY d.id",
                (list(names), since),
            )
            return cur.fetchall()

    def recent_activity(self, since: datetime) -> list[tuple[datetime, str]]:
        rows = self._conn.execute(
            "SELECT created_at, statut FROM factures WHERE created_at >= %s ORDER BY created_at",
            (since,),
        ).fetchall()
        return [(row["created_at"], row["statut"]) for row in rows]

    def step_durations(self) -> list[dict]:
        return self._conn.execute(
            "SELECT etape, avg(temps_execution_ms) AS moyenne, count(*) AS n "
            "FROM logs_traitement WHERE temps_execution_ms IS NOT NULL "
            "AND statut_execution = 'succes' GROUP BY etape"
        ).fetchall()