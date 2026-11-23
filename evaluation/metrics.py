import math
import statistics
from collections import Counter
from datetime import date, datetime
from decimal import Decimal

from app.db.models import ChampExtrait, Facture
from app.services.controls import InvoiceChecker
from app.services.corrections import FormValues, canonical_values, parse_form
from app.services.extraction.base import FIELD_NAMES
from app.services.extraction.grounding import (
    amount_candidates,
    date_candidates,
    is_text_grounded,
)
from app.services.extraction.normalizers import same_field_value

STEPS = ("reception", "ocr", "extraction", "controles")
AMOUNT_FIELDS = ("montant_ht", "tva", "montant_ttc")


def same_value(field: str, extracted: str | None, expected: str | None) -> bool:
    return same_field_value(field, extracted, expected)


def _ratio(numerator: float, denominator: float) -> float | None:
    return numerator / denominator if denominator else None


def percentile(values: list[float], q: float) -> float | None:
    ordered = sorted(values)
    if not ordered:
        return None
    position = (len(ordered) - 1) * q
    lower, upper = math.floor(position), math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def field_counts(results: list[dict], truth_by_file: dict) -> dict[str, dict[str, int]]:
    counts = {name: {"TP": 0, "FP": 0, "FN": 0, "TN": 0, "N": 0} for name in FIELD_NAMES}
    for result in results:
        if result["reception"] != "recu":
            continue
        expected_fields = truth_by_file[result["fichier"]]["champs"]
        for name in FIELD_NAMES:
            extracted, expected = result["champs"].get(name), expected_fields.get(name)
            bucket = counts[name]
            bucket["N"] += 1
            if extracted is None and expected is None:
                bucket["TN"] += 1
            elif extracted is None:
                bucket["FN"] += 1
            elif expected is not None and same_value(name, extracted, expected):
                bucket["TP"] += 1
            elif expected is None:
                bucket["FP"] += 1
            else:
                bucket["FP"] += 1
                bucket["FN"] += 1
    return counts


def _metric_row(name: str, c: dict[str, int]) -> dict:
    precision = _ratio(c["TP"], c["TP"] + c["FP"])
    recall = _ratio(c["TP"], c["TP"] + c["FN"])
    f1 = None
    if precision is not None and recall is not None and precision + recall > 0:
        f1 = 2 * precision * recall / (precision + recall)
    return {
        "champ": name,
        "N": c["N"],
        "TP": c["TP"],
        "FP": c["FP"],
        "FN": c["FN"],
        "TN": c["TN"],
        "précision": precision,
        "rappel": recall,
        "F1": f1,
        "exactitude": _ratio(c["TP"] + c["TN"], c["N"]),
    }


def field_metrics(counts: dict[str, dict[str, int]]) -> list[dict]:
    rows = [_metric_row(name, c) for name, c in counts.items()]
    total = {key: sum(c[key] for c in counts.values()) for key in ("TP", "FP", "FN", "TN", "N")}
    rows.append(_metric_row("Global", total))
    return rows


def group_accuracy(results: list[dict], truth_by_file: dict, key: str) -> list[dict]:
    groups: dict[str, list[int]] = {}
    for result in results:
        if result["reception"] != "recu":
            continue
        truth = truth_by_file[result["fichier"]]
        correct = sum(
            same_value(name, result["champs"].get(name), truth["champs"].get(name))
            for name in FIELD_NAMES
        )
        entry = groups.setdefault(truth.get(key) or "aucune", [0, 0])
        entry[0] += correct
        entry[1] += len(FIELD_NAMES)
    return [
        {
            "critère": key,
            "groupe": group,
            "champs_corrects": ok,
            "champs_total": total,
            "exactitude": ok / total,
        }
        for group, (ok, total) in sorted(groups.items())
    ]


def duplicate_metrics(results: list[dict], truth_by_file: dict) -> dict:
    exact_expected = exact_found = metier_expected = metier_found = 0
    false_positives = flagged = 0
    for result in results:
        truth = truth_by_file[result["fichier"]]
        kind = truth["type_doublon"]
        is_flagged = result["statut"] in ("doublon_exact", "doublon_suspect")
        flagged += is_flagged
        if kind == "exact":
            exact_expected += 1
            exact_found += (
                result["reception"] == "doublon_exact"
                and result["doublon_de"] == truth["doublon_de"]
            )
        elif kind == "metier":
            metier_expected += 1
            metier_found += (
                result["statut"] == "doublon_suspect"
                and result["doublon_de"] == truth["doublon_de"]
            )
        elif is_flagged:
            false_positives += 1
    expected = exact_expected + metier_expected
    found = exact_found + metier_found
    return {
        "exacts_attendus": exact_expected,
        "exacts_detectes": exact_found,
        "taux_exact": _ratio(exact_found, exact_expected),
        "metier_attendus": metier_expected,
        "metier_detectes": metier_found,
        "taux_metier": _ratio(metier_found, metier_expected),
        "faux_positifs": false_positives,
        "précision": _ratio(found, flagged),
        "rappel": _ratio(found, expected),
    }


def expected_status(truth: dict) -> str:
    if truth["type_doublon"] == "exact":
        return "doublon_exact"
    if truth["type_doublon"] == "metier":
        return "doublon_suspect"
    if truth["anomalie_attendue"]:
        return "a_verifier"
    return "validee_auto"


def is_fully_correct(result: dict, truth: dict) -> bool:
    return all(
        same_value(name, result["champs"].get(name), truth["champs"].get(name))
        for name in FIELD_NAMES
    )


def status_summary(results: list[dict], truth_by_file: dict) -> dict:
    distribution = Counter(result["statut"] for result in results)
    confusion: Counter = Counter()
    auto_total = auto_errors = useless = useless_clean = 0
    expected_anomalies = detected = 0
    for result in results:
        truth = truth_by_file[result["fichier"]]
        expected = expected_status(truth)
        confusion[(expected, result["statut"])] += 1
        if result["statut"] == "validee_auto":
            auto_total += 1
            if expected != "validee_auto" or not is_fully_correct(result, truth):
                auto_errors += 1
        if expected == "validee_auto" and result["statut"] != "validee_auto":
            useless += 1
            if is_fully_correct(result, truth):
                useless_clean += 1
        if expected != "validee_auto":
            expected_anomalies += 1
            if result["statut"] != "validee_auto":
                detected += 1
    total = len(results)
    return {
        "total": total,
        "distribution": dict(distribution),
        "confusion": [
            {"attendu": expected, "obtenu": obtained, "n": count}
            for (expected, obtained), count in sorted(confusion.items())
        ],
        "auto_validees": auto_total,
        "faux_auto": auto_errors,
        "taux_automatisation": _ratio(auto_total, total),
        "taux_faux_auto": _ratio(auto_errors, auto_total),
        "revues_inutiles": useless,
        "revues_sans_erreur": useless_clean,
        "revues_avec_erreur": useless - useless_clean,
        "anomalies_attendues": expected_anomalies,
        "anomalies_detectees": detected,
        "taux_detection_anomalies": _ratio(detected, expected_anomalies),
    }


def time_metrics(results: list[dict]) -> dict | None:
    processed = [result for result in results if result["reception"] == "recu"]
    totals = [result["duree_ms"]["total"] for result in processed]
    if not totals:
        return None
    return {
        "n": len(totals),
        "moyenne_ms": statistics.mean(totals),
        "mediane_ms": statistics.median(totals),
        "p90_ms": percentile(totals, 0.9),
        "etapes_moyennes_ms": {
            step: statistics.mean(result["duree_ms"].get(step, 0) for result in processed)
            for step in STEPS
        },
    }


def value_in_text(field: str, expected: str | None, text: str) -> bool:
    if expected is None:
        return False
    if field in ("fournisseur", "numero_facture"):
        return is_text_grounded(expected, text)
    if field == "date_facture":
        return date.fromisoformat(expected) in date_candidates(text)
    return Decimal(expected) in amount_candidates(text)


def _cause(expected: str | None, obtained: str | None, in_text: bool | None) -> str:
    if expected is None:
        return "valeur_non_attendue"
    if obtained is not None:
        return "valeur_incorrecte"
    return "present_non_extrait" if in_text else "absent_du_texte"


def extraction_errors(
    results: list[dict], truth_by_file: dict, ocr_texts: dict | None = None
) -> list[dict]:
    rows = []
    for result in results:
        if result["reception"] != "recu":
            continue
        truth = truth_by_file[result["fichier"]]
        text = (ocr_texts or {}).get(result["fichier"])
        for name in FIELD_NAMES:
            expected, obtained = truth["champs"].get(name), result["champs"].get(name)
            if same_value(name, obtained, expected):
                continue
            row = {
                "fichier": result["fichier"],
                "modele": truth["modele"],
                "type": truth["type"],
                "degradation": truth["degradation"] or "aucune",
                "champ": name,
                "attendu": expected,
                "obtenu": obtained,
                "confiance": result["confiances"].get(name),
                "methode": result["methodes"].get(name),
            }
            if text is not None:
                in_text = value_in_text(name, expected, text) if expected is not None else None
                row["attendu_dans_texte"] = in_text
                row["cause"] = _cause(expected, obtained, in_text)
            rows.append(row)
    return rows


def _rebuild(result: dict) -> tuple[Facture, list[ChampExtrait]]:
    champs = result["champs"]

    def amount(name: str) -> Decimal | None:
        return Decimal(champs[name]) if champs.get(name) else None

    facture = Facture(
        id=1,
        document_id=1,
        fournisseur_id=1 if champs.get("fournisseur") else None,
        numero_facture=champs.get("numero_facture"),
        date_facture=date.fromisoformat(champs["date_facture"]) if champs.get("date_facture") else None,
        montant_ht=amount("montant_ht"),
        tva=amount("tva"),
        montant_ttc=amount("montant_ttc"),
        devise="MGA",
        statut="en_attente",
        score_confiance=None,
        duree_traitement_ms=None,
        created_at=datetime(2026, 1, 1),
        validated_at=None,
    )
    rows = [
        ChampExtrait(
            id=index,
            facture_id=1,
            nom_champ=name,
            valeur_extraite=champs.get(name),
            valeur_corrigee=None,
            confiance=result["confiances"].get(name, 0.0),
            methode=result["methodes"].get(name, "regex"),
        )
        for index, name in enumerate(FIELD_NAMES, start=1)
    ]
    return facture, rows


def threshold_sweep(
    results: list[dict],
    truth_by_file: dict,
    thresholds: list[float],
    tolerance: Decimal = Decimal("1.00"),
) -> list[dict]:
    rows = []
    for threshold in thresholds:
        checker = InvoiceChecker(threshold, tolerance)
        auto = errors = 0
        for result in results:
            truth = truth_by_file[result["fichier"]]
            if result["reception"] != "recu" or result["statut"] in ("doublon_suspect", "erreur_ocr"):
                status = result["statut"]
            else:
                facture, champ_rows = _rebuild(result)
                status = checker.check(facture, champ_rows, None).statut
            if status == "validee_auto":
                auto += 1
                if expected_status(truth) != "validee_auto" or not is_fully_correct(result, truth):
                    errors += 1
        rows.append(
            {
                "seuil": threshold,
                "auto_validees": auto,
                "faux_auto": errors,
                "taux_automatisation": _ratio(auto, len(results)),
                "taux_faux_auto": _ratio(errors, auto),
            }
        )
    return rows


def manual_time_stats(entries: list[dict]) -> dict | None:
    times = [entry["duree_secondes"] for entry in entries]
    if not times:
        return None
    return {
        "n": len(times),
        "moyenne_s": statistics.mean(times),
        "mediane_s": statistics.median(times),
        "p90_s": percentile(times, 0.9),
    }


def manual_accuracy(entries: list[dict], truth_by_file: dict) -> list[dict]:
    counts = {name: [0, 0] for name in FIELD_NAMES}
    for entry in entries:
        if "saisie" not in entry:
            continue
        parsed, _ = parse_form(FormValues(**entry["saisie"]))
        values = canonical_values(parsed)
        truth = truth_by_file[entry["fichier"]]["champs"]
        for name in FIELD_NAMES:
            counts[name][1] += 1
            counts[name][0] += same_value(name, values[name], truth.get(name))
    rows = [
        {"champ": name, "corrects": ok, "total": total, "exactitude": _ratio(ok, total)}
        for name, (ok, total) in counts.items()
    ]
    ok_all = sum(ok for ok, _ in counts.values())
    total_all = sum(total for _, total in counts.values())
    rows.append(
        {"champ": "Global", "corrects": ok_all, "total": total_all, "exactitude": _ratio(ok_all, total_all)}
    )
    return rows


def time_comparison(manual: dict | None, times: dict, summaries: dict) -> list[dict]:
    if not manual:
        return []
    rows = []
    for mode, stats in times.items():
        if not stats:
            continue
        auto_seconds = stats["moyenne_ms"] / 1000
        rows.append(
            {
                "mode": mode,
                "saisie_manuelle_moyenne_s": round(manual["moyenne_s"], 1),
                "traitement_automatise_moyen_s": round(auto_seconds, 1),
                "facteur_gain": round(manual["moyenne_s"] / auto_seconds, 1) if auto_seconds else None,
                "factures_auto_validees": summaries[mode]["auto_validees"],
                "temps_humain_evite_s": round(
                    summaries[mode]["auto_validees"] * manual["moyenne_s"], 1
                ),
            }
        )
    return rows

def wilson_interval(
    successes: int, total: int, z: float = 1.96
) -> tuple[float | None, float | None]:
    if total == 0:
        return None, None
    proportion = successes / total
    denominator = 1 + z * z / total
    centre = (proportion + z * z / (2 * total)) / denominator
    margin = (
        z
        * math.sqrt(proportion * (1 - proportion) / total + z * z / (4 * total * total))
        / denominator
    )
    return max(0.0, centre - margin), min(1.0, centre + margin)