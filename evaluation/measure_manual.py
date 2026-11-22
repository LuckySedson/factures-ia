import argparse
import json
import os
import random
import time
from pathlib import Path

from app.config import get_settings
from app.db.connection import Database
from app.db.repositories.mesures import MesureRepository

DATASET = Path("data/factures_fictives")
RESULTS = Path("evaluation/results/manual_entries.json")
SAMPLE_SEED = 14
PROMPTS = [
    ("fournisseur", "Fournisseur"),
    ("numero_facture", "N° de facture"),
    ("date_facture", "Date (JJ/MM/AAAA)"),
    ("montant_ht", "Montant HT (vide si absent)"),
    ("tva", "TVA (vide si absente)"),
    ("montant_ttc", "Montant TTC"),
]


def pick_sample(truth: list[dict], count: int) -> list[dict]:
    candidates = [entry for entry in truth if entry["type_doublon"] != "exact"]
    return random.Random(SAMPLE_SEED).sample(candidates, min(count, len(candidates)))


def load_entries() -> list[dict]:
    if RESULTS.exists():
        return json.loads(RESULTS.read_text(encoding="utf-8"))
    return []


def save_entries(entries: list[dict]) -> None:
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


def open_file(path: Path) -> None:
    if hasattr(os, "startfile"):
        os.startfile(path)
    else:
        print(f"Ouvrez le fichier : {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Chronomètre la saisie manuelle des factures")
    parser.add_argument("--operateur", required=True)
    parser.add_argument("--nombre", type=int, default=10)
    args = parser.parse_args()

    truth = json.loads((DATASET / "verite_terrain.json").read_text(encoding="utf-8"))["factures"]
    sample = pick_sample(truth, args.nombre)
    entries = load_entries()
    done = {e["fichier"] for e in entries if e["operateur"] == args.operateur}
    todo = [entry for entry in sample if entry["fichier"] not in done]
    if not todo:
        print("Toutes les factures de l'échantillon sont déjà saisies pour cet opérateur.")
        return

    db = Database(get_settings())
    db.open()
    try:
        for position, entry in enumerate(todo, start=1):
            path = DATASET / entry["fichier"]
            print(f"\n[{position}/{len(todo)}] {entry['fichier']}")
            open_file(path.resolve())
            input("Entrée pour démarrer le chronomètre (la facture est ouverte)… ")
            started = time.perf_counter()
            typed = {name: input(f"{label} : ") for name, label in PROMPTS}
            seconds = round(time.perf_counter() - started)
            print(f"-> {seconds} s")

            entries.append(
                {
                    "operateur": args.operateur,
                    "fichier": entry["fichier"],
                    "duree_secondes": seconds,
                    "saisie": typed,
                }
            )
            save_entries(entries)
            with db.connection() as conn:
                MesureRepository(conn).add(entry["fichier"], args.operateur, seconds)
    finally:
        db.close()

    mine = [e["duree_secondes"] for e in entries if e["operateur"] == args.operateur]
    print(f"\nTemps moyen de {args.operateur} : {sum(mine) / len(mine):.0f} s sur {len(mine)} facture(s)")


if __name__ == "__main__":
    main()