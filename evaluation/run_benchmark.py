import argparse
import hashlib
import json
import tempfile
import time
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

import httpx

from app.config import get_settings
from app.db.connection import Database
from app.db.repositories.documents import DocumentRepository
from app.db.repositories.logs import LogRepository
from app.db.repositories.mesures import MesureRepository
from app.services.control_service import ControlService
from app.services.controls import InvoiceChecker
from app.services.documents import DocumentService
from app.services.errors import OcrError
from app.services.extraction.base import FIELD_NAMES
from app.services.extraction.llm_extractor import LlmExtractor
from app.services.extraction.pipeline import ExtractionPipeline
from app.services.extraction.regex_extractor import RegexExtractor
from app.services.extraction_service import ExtractionService
from app.services.ocr.factory import build_ocr_engine
from app.services.storage import StorageService
from evaluation import exports, metrics

STEP_OF = {"RECEPTION": "reception", "OCR": "ocr", "VERIFICATION_METIER": "controles"}


class SharedConnection:
    def __init__(self, conn):
        self._conn = conn

    @contextmanager
    def connection(self, timeout=10.0):
        yield self._conn

LEGACY_PROFILES = {"body": "docling-body", "furniture": "docling-furniture"}

def load_ocr(truth: list[dict], dataset_dir: Path, cache_path: Path, refresh: bool, settings) -> dict:
    furniture = "furniture" if settings.ocr_include_furniture else "body"
    profile = f"{settings.ocr_mode}-{furniture}"
    cache: dict = {}
    if cache_path.exists() and not refresh:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    engine = None
    for entry in truth:
        if entry["type_doublon"] == "exact":
            continue
        path = dataset_dir / entry["fichier"]
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        cached = cache.get(entry["fichier"])
        cached_profile = None
        if cached:
            raw_profile = cached.get("profil", "body")
            cached_profile = LEGACY_PROFILES.get(raw_profile, raw_profile)
        if cached and cached.get("sha256") == digest and cached_profile == profile:
            continue
        if engine is None:
            engine = build_ocr_engine(settings)
            started = time.perf_counter()
            if hasattr(engine, "warm_up"):
                engine.warm_up()
            print(f"Moteur OCR prêt en {time.perf_counter() - started:.1f} s (profil {profile})")
        print(f"OCR {entry['fichier']} ...", end=" ", flush=True)
        try:
            result = engine.extract(path)
            cache[entry["fichier"]] = {
                "sha256": digest,
                "profil": profile,
                "text": result.text,
                "duration_ms": result.duration_ms,
                "engine": result.engine,
            }
            print(f"{result.engine} {result.duration_ms} ms")
        except OcrError as exc:
            cache[entry["fichier"]] = {
                "sha256": digest,
                "profil": profile,
                "text": None,
                "duration_ms": 0,
                "error": str(exc),
            }
            print("échec")
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")
    return cache


def build_pipeline(mode: str, settings) -> ExtractionPipeline:
    if mode == "regles":
        return ExtractionPipeline(RegexExtractor())
    llm = LlmExtractor(settings.ollama_base_url, settings.ollama_model, settings.ollama_timeout_s)
    llm.extract("Facture de test N° 1")
    return ExtractionPipeline(RegexExtractor(), [llm])


def step_durations(conn, facture_id: int) -> dict[str, int]:
    steps = {"reception": 0, "ocr": 0, "extraction": 0, "controles": 0}
    for log in LogRepository(conn).list_by_facture(facture_id):
        step = "extraction" if log.etape.startswith("EXTRACTION") else STEP_OF.get(log.etape)
        if step:
            steps[step] += log.temps_execution_ms or 0
    steps["total"] = sum(steps.values())
    return steps


def empty_record(name: str, reception: str, statut: str, ms: int, doublon_de=None) -> dict:
    return {
        "fichier": name,
        "reception": reception,
        "statut": statut,
        "champs": {field: None for field in FIELD_NAMES},
        "confiances": {field: 0.0 for field in FIELD_NAMES},
        "methodes": {field: "regex" for field in FIELD_NAMES},
        "anomalies": [],
        "doublon_de": doublon_de,
        "duree_ms": {"reception": ms, "ocr": 0, "extraction": 0, "controles": 0, "total": ms},
    }


def run_mode(db, mode: str, truth: list[dict], dataset_dir: Path, ocr_cache: dict, settings) -> list[dict]:
    results: list[dict] = []
    with db.connection() as conn:
        shared = SharedConnection(conn)
        with tempfile.TemporaryDirectory() as tmp:
            storage = StorageService(Path(tmp), max_bytes=settings.max_upload_bytes)
            documents = DocumentService(shared, storage)
            extraction = ExtractionService(shared, build_pipeline(mode, settings))
            checker = InvoiceChecker(
                settings.validation_threshold, Decimal(str(settings.amount_tolerance))
            )
            controls = ControlService(shared, checker)
            file_by_facture: dict[int, str] = {}

            for position, entry in enumerate(truth, start=1):
                name = entry["fichier"]
                content = (dataset_dir / name).read_bytes()
                started = time.perf_counter()
                received = documents.receive(content, name)
                reception_ms = int((time.perf_counter() - started) * 1000)

                if received.statut == "doublon_exact":
                    original = file_by_facture.get(received.facture_id)
                    results.append(empty_record(name, "doublon_exact", "doublon_exact", reception_ms, original))
                    print(f"[{mode}] {position:02d} {name}: doublon exact de {original}")
                    continue

                file_by_facture[received.facture_id] = name
                cached = ocr_cache.get(name, {})
                text = cached.get("text")
                if not text or not text.strip():
                    results.append(empty_record(name, "recu", "erreur_ocr", reception_ms))
                    print(f"[{mode}] {position:02d} {name}: erreur OCR")
                    continue

                DocumentRepository(conn).update_texte_ocr(received.document_id, text)
                LogRepository(conn).add(
                    "OCR",
                    "succes",
                    facture_id=received.facture_id,
                    temps_execution_ms=cached["duration_ms"],
                    details="moteur=docling (cache d'évaluation)",
                )
                outcome = extraction.run(received.document_id)
                control = controls.run(received.document_id)

                doublon_de = None
                for anomaly in control.anomalies:
                    if anomaly.type_anomalie == "doublon_metier":
                        doublon_de = file_by_facture.get(anomaly.facture_liee_id)
                results.append(
                    {
                        "fichier": name,
                        "reception": "recu",
                        "statut": control.statut,
                        "champs": {field: outcome.champs[field].valeur for field in FIELD_NAMES},
                        "confiances": {field: outcome.champs[field].confiance for field in FIELD_NAMES},
                        "methodes": {field: outcome.champs[field].methode for field in FIELD_NAMES},
                        "anomalies": [anomaly.type_anomalie for anomaly in control.anomalies],
                        "doublon_de": doublon_de,
                        "duree_ms": step_durations(conn, received.facture_id),
                    }
                )
                print(f"[{mode}] {position:02d} {name}: {control.statut}")
        conn.rollback()
    return results


def load_manual_entries(path: Path, db) -> list[dict]:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    with db.connection() as conn:
        return [
            {
                "operateur": mesure.operateur,
                "fichier": mesure.reference_facture,
                "duree_secondes": mesure.duree_secondes,
            }
            for mesure in MesureRepository(conn).list_all()
        ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark règles seules / règles + LLM")
    parser.add_argument("--dataset", default="data/factures_fictives")
    parser.add_argument("--out", default="evaluation/results")
    parser.add_argument("--ocr-cache")
    parser.add_argument("--manual", default="evaluation/manual_entries.json")
    parser.add_argument("--no-llm", action="store_true")
    parser.add_argument("--refresh-ocr", action="store_true")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()

    settings = get_settings()
    dataset_dir, out_dir = Path(args.dataset), Path(args.out)
    cache_path = Path(args.ocr_cache) if args.ocr_cache else out_dir / "ocr_cache.json"
    payload = json.loads((dataset_dir / "verite_terrain.json").read_text(encoding="utf-8"))
    truth = payload["factures"][: args.limit] if args.limit else payload["factures"]

    db = Database(settings)
    db.open()
    try:
        with db.connection() as conn:
            existing = conn.execute("SELECT count(*) AS n FROM documents").fetchone()["n"]
        if existing and not args.force:
            print(f"La base contient déjà {existing} document(s). Videz-la (voir le guide) ou utilisez --force.")
            return 1

        modes = ["regles"]
        if not args.no_llm:
            try:
                httpx.get(settings.ollama_base_url, timeout=3)
                modes.append("regles_llm")
            except httpx.HTTPError:
                print("Ollama est injoignable : mode regles_llm ignoré.")

        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "configuration.json").write_text(
            json.dumps(
                {
                    "validation_threshold": settings.validation_threshold,
                    "amount_tolerance": settings.amount_tolerance,
                    "ocr_include_furniture": settings.ocr_include_furniture,
                    "ollama_model": settings.ollama_model,
                    "modes": modes,
                    "ocr_mode": settings.ocr_mode,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        ocr_cache = load_ocr(truth, dataset_dir, cache_path, args.refresh_ocr, settings)
        ocr_texts = {name: (entry.get("text") or "") for name, entry in ocr_cache.items()}

        results_by_mode = {}
        for mode in modes:
            print(f"\n=== Mode {mode} ===")
            results_by_mode[mode] = run_mode(db, mode, truth, dataset_dir, ocr_cache, settings)
            (out_dir / f"resultats_{mode}.json").write_text(
                json.dumps(results_by_mode[mode], ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

        manual_entries = load_manual_entries(Path(args.manual), db)
        tables = exports.build_tables(results_by_mode, truth, manual_entries, ocr_texts)
        exports.write_all(out_dir, tables)
    finally:
        db.close()

    print(f"\nTableaux écrits dans {out_dir} (ouvrir resultats.md)")
    truth_by_file = {entry["fichier"]: entry for entry in truth}
    for mode in results_by_mode:
        summary = metrics.status_summary(results_by_mode[mode], truth_by_file)
        print(
            f"{mode}: auto-validées {summary['auto_validees']}/{summary['total']}, "
            f"dont {summary['faux_auto']} erronée(s) ; "
            f"anomalies détectées {summary['anomalies_detectees']}/{summary['anomalies_attendues']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())