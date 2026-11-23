import argparse
import json
from pathlib import Path

import pandas as pd

from app.services.extraction.base import FIELD_NAMES
from evaluation import exports
from evaluation import metrics as m

MODES = ("regles", "regles_llm")


def summarize(results: list[dict], truth_by_file: dict) -> dict:
    counts = m.field_counts(results, truth_by_file)
    rows = {row["champ"]: row for row in m.field_metrics(counts)}
    overall = rows["Global"]
    low, high = m.wilson_interval(overall["TP"] + overall["TN"], overall["N"])
    status = m.status_summary(results, truth_by_file)
    duplicates = m.duplicate_metrics(results, truth_by_file)
    timing = m.time_metrics(results)

    summary = {
        "exactitude_globale": overall["exactitude"],
        "IC95_bas": low,
        "IC95_haut": high,
    }
    for name in FIELD_NAMES:
        summary[f"exactitude_{name}"] = rows[name]["exactitude"]
    summary.update(
        {
            "auto_validees": status["auto_validees"],
            "faux_auto": status["faux_auto"],
            "revues_inutiles": status["revues_inutiles"],
            "anomalies_detectees": f"{status['anomalies_detectees']}/{status['anomalies_attendues']}",
            "doublons_metier_detectes": f"{duplicates['metier_detectes']}/{duplicates['metier_attendus']}",
            "temps_moyen_ms": round(timing["moyenne_ms"]) if timing else None,
            "revues_sans_erreur": status["revues_sans_erreur"],
        }
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare plusieurs exécutions du benchmark")
    parser.add_argument("--etape", action="append", required=True, help="nom=dossier")
    parser.add_argument("--dataset", default="data/factures_fictives")
    parser.add_argument("--out", default="evaluation/comparaison")
    args = parser.parse_args()

    payload = json.loads(Path(args.dataset, "verite_terrain.json").read_text(encoding="utf-8"))
    truth_by_file = {entry["fichier"]: entry for entry in payload["factures"]}

    rows = []
    for item in args.etape:
        name, _, folder = item.partition("=")
        for mode in MODES:
            path = Path(folder) / f"resultats_{mode}.json"
            if path.exists():
                results = json.loads(path.read_text(encoding="utf-8"))
                rows.append({"étape": name, "mode": mode, **summarize(results, truth_by_file)})

    exports.write_all(Path(args.out), {"comparaison_etapes": pd.DataFrame(rows)})
    print(f"Comparaison écrite dans {args.out} (comparaison_etapes.md)")


if __name__ == "__main__":
    main()