from pathlib import Path

import pandas as pd

from evaluation import metrics as m

THRESHOLDS = [0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9]
PERCENT_COLUMNS = {
    "précision",
    "rappel",
    "F1",
    "exactitude",
    "taux_exact",
    "taux_metier",
    "taux_automatisation",
    "taux_faux_auto",
    "taux_detection_anomalies",
}
TITLES = {
    "precision_par_champ": "Précision d'extraction par champ",
    "exactitude_par_critere": "Exactitude selon le type de document, le modèle et la dégradation",
    "doublons": "Détection des doublons",
    "statuts": "Répartition des statuts",
    "matrice_confusion": "Statut attendu et statut obtenu",
    "qualite_statuts": "Qualité des décisions automatiques",
    "seuils": "Calibrage du seuil de validation automatique",
    "temps_automatise": "Temps de traitement automatisé",
    "temps_manuel": "Temps de saisie manuelle",
    "precision_manuelle": "Précision de la saisie manuelle",
    "comparaison_temps": "Temps manuel contre automatisé",
    "erreurs_extraction": "Erreurs d'extraction détaillées",
    "causes_erreurs": "Causes des erreurs d'extraction",
    "comparaison_etapes": "Évolution des résultats par étape d'amélioration",
}


def _manual_rows(entries: list[dict]) -> list[dict]:
    rows = []
    operators = sorted({entry["operateur"] for entry in entries})
    for label, subset in [(name, [e for e in entries if e["operateur"] == name]) for name in operators] + [
        ("Tous", entries)
    ]:
        stats = m.manual_time_stats(subset)
        if stats:
            rows.append({"opérateur": label, **{k: round(v, 1) for k, v in stats.items()}})
    return rows


def build_tables(results_by_mode: dict,truth: list[dict],manual_entries: list[dict],ocr_texts: dict | None = None,) -> dict:
    truth_by_file = {entry["fichier"]: entry for entry in truth}
    field_rows, group_rows, duplicate_rows = [], [], []
    status_rows, confusion_rows, quality_rows = [], [], []
    sweep_rows, time_rows, error_rows = [], [], []
    summaries, times = {}, {}

    for mode, results in results_by_mode.items():
        counts = m.field_counts(results, truth_by_file)
        field_rows += [{"mode": mode, **row} for row in m.field_metrics(counts)]
        for key in ("type", "modele", "degradation"):
            group_rows += [{"mode": mode, **row} for row in m.group_accuracy(results, truth_by_file, key)]
        duplicate_rows.append({"mode": mode, **m.duplicate_metrics(results, truth_by_file)})

        summary = m.status_summary(results, truth_by_file)
        summaries[mode] = summary
        status_rows.append({"mode": mode, **summary["distribution"]})
        confusion_rows += [{"mode": mode, **row} for row in summary["confusion"]]
        quality_rows.append(
            {"mode": mode, **{k: v for k, v in summary.items() if k not in ("distribution", "confusion")}}
        )
        sweep_rows += [{"mode": mode, **row} for row in m.threshold_sweep(results, truth_by_file, THRESHOLDS)]

        stats = m.time_metrics(results)
        times[mode] = stats
        if stats:
            time_rows.append(
                {
                    "mode": mode,
                    "n": stats["n"],
                    "moyenne_ms": round(stats["moyenne_ms"]),
                    "mediane_ms": round(stats["mediane_ms"]),
                    "p90_ms": round(stats["p90_ms"]),
                    **{f"{step}_ms": round(value) for step, value in stats["etapes_moyennes_ms"].items()},
                }
            )
        error_rows += [
            {"mode": mode, **row}
            for row in m.extraction_errors(results, truth_by_file, ocr_texts)
        ]

    statuses = pd.DataFrame(status_rows).fillna(0)
    for column in statuses.columns[1:]:
        statuses[column] = statuses[column].astype(int)

    tables = {
        "precision_par_champ": pd.DataFrame(field_rows),
        "exactitude_par_critere": pd.DataFrame(group_rows),
        "doublons": pd.DataFrame(duplicate_rows),
        "statuts": statuses,
        "matrice_confusion": pd.DataFrame(confusion_rows),
        "qualite_statuts": pd.DataFrame(quality_rows),
        "seuils": pd.DataFrame(sweep_rows),
        "temps_automatise": pd.DataFrame(time_rows),
        "erreurs_extraction": pd.DataFrame(error_rows),
    }

    errors = tables["erreurs_extraction"]
    if not errors.empty and "cause" in errors.columns:
        tables["causes_erreurs"] = (
            errors.groupby(["mode", "champ", "cause"]).size().reset_index(name="n")
        )

    manual_stats = m.manual_time_stats(manual_entries)
    if manual_stats:
        tables["temps_manuel"] = pd.DataFrame(_manual_rows(manual_entries))
        accuracy = m.manual_accuracy(manual_entries, truth_by_file)
        if accuracy[-1]["total"]:
            tables["precision_manuelle"] = pd.DataFrame(accuracy)
        tables["comparaison_temps"] = pd.DataFrame(m.time_comparison(manual_stats, times, summaries))
    return tables


def _markdown(frame: pd.DataFrame) -> str:
    display = frame.astype(object).where(frame.notna(), "—")
    for column in display.columns:
        if column in PERCENT_COLUMNS or column.startswith(("exactitude", "IC95", "taux_")):
            display[column] = display[column].map(lambda v: f"{v:.1%}" if isinstance(v, float) else v)
    return display.to_markdown(index=False)


def write_all(out_dir: Path, tables: dict) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    sections = []
    for name, frame in tables.items():
        if frame.empty:
            continue
        frame.round(4).to_csv(out_dir / f"{name}.csv", index=False, encoding="utf-8-sig")
        markdown = _markdown(frame)
        (out_dir / f"{name}.md").write_text(markdown, encoding="utf-8")
        sections.append(f"## {TITLES.get(name, name)}\n\n{markdown}\n")
    (out_dir / "resultats.md").write_text(
        "# Résultats de l'évaluation\n\n" + "\n".join(sections), encoding="utf-8"
    )