import argparse
import json
from pathlib import Path

from app.services.extraction.base import FIELD_NAMES
from evaluation import metrics as m


def main() -> None:
    parser = argparse.ArgumentParser(description="Texte OCR d'une facture et présence des valeurs attendues")
    parser.add_argument("fichier")
    parser.add_argument("--cache", default="evaluation/results_v1/ocr_cache.json")
    parser.add_argument("--dataset", default="data/factures_fictives")
    args = parser.parse_args()

    cache = json.loads(Path(args.cache).read_text(encoding="utf-8"))
    payload = json.loads(Path(args.dataset, "verite_terrain.json").read_text(encoding="utf-8"))
    truth = {entry["fichier"]: entry for entry in payload["factures"]}

    text = (cache.get(args.fichier) or {}).get("text") or ""
    print(f"--- Texte OCR de {args.fichier} ---")
    print(text)
    print("\n--- Valeurs attendues ---")
    for name in FIELD_NAMES:
        expected = truth[args.fichier]["champs"][name]
        if expected is None:
            state = "(absent de la facture)"
        else:
            state = "présent" if m.value_in_text(name, expected, text) else "ABSENT du texte"
        print(f"{name:15} {str(expected):28} {state}")


if __name__ == "__main__":
    main()