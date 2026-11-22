from psycopg import Connection
from psycopg.rows import class_row

from app.db.models import MesureManuelle


class MesureRepository:
    def __init__(self, conn: Connection):
        self._conn = conn

    def add(self, reference_facture: str, operateur: str, duree_secondes: int) -> int:
        row = self._conn.execute(
            "INSERT INTO mesures_temps_manuel (reference_facture, operateur, duree_secondes) "
            "VALUES (%s, %s, %s) RETURNING id",
            (reference_facture, operateur, duree_secondes),
        ).fetchone()
        return row["id"]

    def list_all(self) -> list[MesureManuelle]:
        with self._conn.cursor(row_factory=class_row(MesureManuelle)) as cur:
            cur.execute("SELECT * FROM mesures_temps_manuel ORDER BY id")
            return cur.fetchall()