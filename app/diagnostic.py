import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import httpx

from app.config import Settings, get_settings
from app.db.connection import Database

REQUIRED_TABLES = {
    "fournisseurs",
    "documents",
    "factures",
    "champs_extraits",
    "anomalies",
    "logs_traitement",
    "mesures_temps_manuel",
}
DATASET = Path("data/factures_fictives/verite_terrain.json")


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    detail: str


def check_python() -> Check:
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    if (3, 11) <= sys.version_info[:2] <= (3, 13):
        return Check("Python", "OK", version)
    return Check("Python", "ATTENTION", f"{version} (3.12 recommandé)")


def check_folders(settings: Settings) -> Check:
    folders = [
        settings.storage_path,
        settings.inbox_path,
        settings.processed_path,
        settings.duplicates_path,
        settings.errors_path,
    ]
    try:
        for folder in folders:
            folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return Check("Dossiers de travail", "ERREUR", str(exc))
    return Check("Dossiers de travail", "OK", "storage, inbox, processed, doublons, errors")


def check_database(settings: Settings) -> Check:
    try:
        database = Database(settings)
        database.open()
        try:
            with database.connection() as conn:
                rows = conn.execute(
                    "SELECT table_name FROM information_schema.tables "
                    "WHERE table_schema = 'public'"
                ).fetchall()
        finally:
            database.close()
    except Exception as exc:
        return Check(
            "PostgreSQL",
            "ERREUR",
            f"connexion impossible ({type(exc).__name__}) : docker compose up -d ?",
        )
    missing = REQUIRED_TABLES - {row["table_name"] for row in rows}
    if missing:
        return Check("PostgreSQL", "ERREUR", "tables absentes : " + ", ".join(sorted(missing)))
    return Check("PostgreSQL", "OK", f"{len(REQUIRED_TABLES)} tables présentes")


def check_ollama(settings: Settings, client: httpx.Client | None = None) -> Check:
    if not settings.llm_enabled:
        return Check("Ollama", "OK", "repli LLM désactivé (FACTURES_LLM_ENABLED=false)")
    http = client or httpx.Client(timeout=3)
    try:
        response = http.get(settings.ollama_base_url.rstrip("/") + "/api/tags")
        response.raise_for_status()
        names = {model["name"] for model in response.json().get("models", [])}
    except (httpx.HTTPError, ValueError, KeyError):
        return Check("Ollama", "ATTENTION", "injoignable : le repli LLM sera ignoré (lancer Ollama)")
    wanted = settings.ollama_model
    if wanted in names or f"{wanted}:latest" in names:
        return Check("Ollama", "OK", f"modèle {wanted} disponible")
    return Check("Ollama", "ATTENTION", f"modèle {wanted} absent : ollama pull {wanted}")


def check_n8n(settings: Settings, client: httpx.Client | None = None) -> Check:
    parts = urlparse(settings.n8n_webhook_url)
    url = f"{parts.scheme}://{parts.netloc}/healthz"
    http = client or httpx.Client(timeout=3)
    try:
        http.get(url).raise_for_status()
    except httpx.HTTPError:
        return Check("n8n", "ATTENTION", "injoignable : docker compose up -d ?")
    return Check("n8n", "OK", parts.netloc)


def check_docling() -> Check:
    if importlib.util.find_spec("docling") is None:
        return Check("Docling", "ERREUR", "paquet absent : pip install -r requirements.txt")
    return Check("Docling", "OK", "paquet installé (modèles téléchargés au premier usage)")


def check_dataset() -> Check:
    if DATASET.exists():
        return Check("Jeu d'évaluation", "OK", str(DATASET))
    return Check(
        "Jeu d'évaluation",
        "ATTENTION",
        "absent : python -m evaluation.generate_dataset --out data/factures_fictives",
    )


def run_checks(settings: Settings) -> list[Check]:
    return [
        check_python(),
        check_folders(settings),
        check_database(settings),
        check_ollama(settings),
        check_n8n(settings),
        check_docling(),
        check_dataset(),
    ]


def main() -> int:
    checks = run_checks(get_settings())
    for check in checks:
        print(f"[{check.status:9}] {check.name:20} {check.detail}")
    return 1 if any(check.status == "ERREUR" for check in checks) else 0


if __name__ == "__main__":
    raise SystemExit(main())