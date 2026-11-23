import pytest

from app.services.extraction.base import FIELD_NAMES
from evaluation import metrics as m
from evaluation import compare

CHAMPS = {
    "fournisseur": "Tech Solutions SARL",
    "numero_facture": "FAC-001",
    "date_facture": "2026-11-15",
    "montant_ht": "1000.00",
    "tva": "200.00",
    "montant_ttc": "1200.00",
}


def truth_entry(fichier="F01.pdf", **overrides):
    entry = {
        "fichier": fichier,
        "code": fichier[:3],
        "modele": "T1",
        "format": "pdf",
        "type": "natif",
        "degradation": None,
        "champs": dict(CHAMPS),
        "anomalie_attendue": None,
        "doublon_de": None,
        "type_doublon": None,
    }
    entry.update(overrides)
    return entry


def result(fichier="F01.pdf", **overrides):
    entry = {
        "fichier": fichier,
        "reception": "recu",
        "statut": "validee_auto",
        "champs": dict(CHAMPS),
        "confiances": {name: 0.9 for name in FIELD_NAMES},
        "methodes": {name: "regex" for name in FIELD_NAMES},
        "anomalies": [],
        "doublon_de": None,
        "duree_ms": {"reception": 10, "ocr": 5000, "extraction": 20, "controles": 5, "total": 5035},
    }
    entry.update(overrides)
    return entry


def by_file(*entries):
    return {entry["fichier"]: entry for entry in entries}


def test_same_value_normalization():
    assert m.same_value("fournisseur", "TECH solutions sarl", "Tech Solutions SARL")
    assert m.same_value("montant_ttc", "1000", "1000.00")
    assert m.same_value("numero_facture", "fac-001", "FAC-001")
    assert m.same_value("tva", None, None)
    assert not m.same_value("tva", None, "200.00")
    assert not m.same_value("date_facture", "2026-11-16", "2026-11-15")


def test_field_counts_and_metrics():
    truth = by_file(
        truth_entry("F01.pdf"),
        truth_entry("F02.pdf"),
        truth_entry("F03.pdf"),
        truth_entry("F04.pdf", champs={**CHAMPS, "tva": None}),
    )
    results = [
        result("F01.pdf"),
        result("F02.pdf", champs={**CHAMPS, "montant_ttc": "1300.00"}),
        result("F03.pdf", champs={**CHAMPS, "tva": None}),
        result("F04.pdf", champs={**CHAMPS, "tva": "50.00"}),
    ]
    counts = m.field_counts(results, truth)
    assert counts["montant_ttc"] == {"TP": 3, "FP": 1, "FN": 1, "TN": 0, "N": 4}
    assert counts["tva"] == {"TP": 2, "FP": 1, "FN": 1, "TN": 0, "N": 4}

    rows = {row["champ"]: row for row in m.field_metrics(counts)}
    assert rows["montant_ttc"]["précision"] == pytest.approx(0.75)
    assert rows["montant_ttc"]["rappel"] == pytest.approx(0.75)
    assert rows["tva"]["précision"] == pytest.approx(2 / 3)
    assert rows["Global"]["N"] == 24


def test_exact_duplicates_are_excluded_from_field_counts():
    truth = by_file(
        truth_entry("F01.pdf"),
        truth_entry("F02.pdf", type_doublon="exact", doublon_de="F01.pdf"),
    )
    results = [
        result("F01.pdf"),
        result(
            "F02.pdf",
            reception="doublon_exact",
            statut="doublon_exact",
            champs={name: None for name in FIELD_NAMES},
            doublon_de="F01.pdf",
        ),
    ]
    assert m.field_counts(results, truth)["montant_ttc"]["N"] == 1


def test_duplicate_metrics():
    truth = by_file(
        truth_entry("F01.pdf"),
        truth_entry("F02.pdf", type_doublon="exact", doublon_de="F01.pdf"),
        truth_entry("F03.pdf", type_doublon="metier", doublon_de="F01.pdf"),
        truth_entry("F04.pdf"),
    )
    results = [
        result("F01.pdf"),
        result("F02.pdf", reception="doublon_exact", statut="doublon_exact", doublon_de="F01.pdf"),
        result("F03.pdf", statut="doublon_suspect", doublon_de="F01.pdf"),
        result("F04.pdf", statut="doublon_suspect", doublon_de="F01.pdf"),
    ]
    stats = m.duplicate_metrics(results, truth)
    assert (stats["exacts_attendus"], stats["exacts_detectes"]) == (1, 1)
    assert (stats["metier_attendus"], stats["metier_detectes"]) == (1, 1)
    assert stats["faux_positifs"] == 1
    assert stats["précision"] == pytest.approx(2 / 3)
    assert stats["rappel"] == pytest.approx(1.0)


def test_status_summary():
    truth = by_file(
        truth_entry("F01.pdf"),
        truth_entry("F02.pdf"),
        truth_entry("F03.pdf", anomalie_attendue="incoherence_montant"),
        truth_entry("F04.pdf"),
    )
    results = [
        result("F01.pdf"),
        result("F02.pdf", champs={**CHAMPS, "montant_ttc": "999.00"}),
        result("F03.pdf"),
        result("F04.pdf", statut="a_verifier"),
    ]
    summary = m.status_summary(results, truth)
    assert summary["distribution"] == {"validee_auto": 3, "a_verifier": 1}
    assert summary["auto_validees"] == 3
    assert summary["faux_auto"] == 2
    assert summary["revues_inutiles"] == 1
    assert summary["anomalies_attendues"] == 1
    assert summary["anomalies_detectees"] == 0
    assert summary["taux_automatisation"] == pytest.approx(0.75)
    assert summary["revues_sans_erreur"] == 1
    assert summary["revues_avec_erreur"] == 0


def test_time_metrics_and_percentile():
    results = [
        result(
            f"F0{index}.pdf",
            duree_ms={"reception": 1, "ocr": 2, "extraction": 3, "controles": 4, "total": total},
        )
        for index, total in enumerate([10, 20, 30, 40, 50], start=1)
    ]
    stats = m.time_metrics(results)
    assert stats["moyenne_ms"] == 30
    assert stats["mediane_ms"] == 30
    assert stats["p90_ms"] == pytest.approx(46)
    assert stats["etapes_moyennes_ms"]["ocr"] == 2
    assert m.percentile([], 0.9) is None


def test_threshold_sweep():
    truth = by_file(truth_entry("F01.pdf"))
    results = [
        result(
            "F01.pdf",
            confiances={name: 0.75 for name in FIELD_NAMES},
            methodes={name: "llm" for name in FIELD_NAMES},
        )
    ]
    rows = {row["seuil"]: row for row in m.threshold_sweep(results, truth, [0.7, 0.8])}
    assert rows[0.7]["auto_validees"] == 1
    assert rows[0.7]["faux_auto"] == 0
    assert rows[0.8]["auto_validees"] == 0


def test_manual_stats_and_accuracy():
    truth = by_file(truth_entry("F01.pdf"))
    good = {
        "fournisseur": "Tech Solutions SARL",
        "numero_facture": "FAC-001",
        "date_facture": "15/11/2026",
        "montant_ht": "1 000",
        "tva": "200",
        "montant_ttc": "1 200",
    }
    entries = [
        {"operateur": "A", "fichier": "F01.pdf", "duree_secondes": 100, "saisie": good},
        {"operateur": "B", "fichier": "F01.pdf", "duree_secondes": 200, "saisie": {**good, "montant_ttc": "1 300"}},
    ]
    stats = m.manual_time_stats(entries)
    assert stats["moyenne_s"] == 150
    assert stats["mediane_s"] == 150
    rows = {row["champ"]: row for row in m.manual_accuracy(entries, truth)}
    assert rows["montant_ttc"]["exactitude"] == pytest.approx(0.5)
    assert rows["fournisseur"]["exactitude"] == pytest.approx(1.0)


def test_error_causes_separate_missing_text_from_missed_extraction():
    truth = by_file(truth_entry("F01.pdf"))
    results = [
        result(
            "F01.pdf",
            champs={
                **CHAMPS,
                "numero_facture": None,
                "montant_ttc": None,
                "fournisseur": "Autre SARL",
            },
        )
    ]
    text = "Total 1 200 Ar Tech Solutions SARL"
    rows = m.extraction_errors(results, truth, {"F01.pdf": text})
    causes = {row["champ"]: row["cause"] for row in rows}
    assert causes == {
        "numero_facture": "absent_du_texte",
        "montant_ttc": "present_non_extrait",
        "fournisseur": "valeur_incorrecte",
    }


def test_wilson_interval():
    low, high = m.wilson_interval(0, 16)
    assert low == 0.0
    assert high == pytest.approx(0.1936, abs=1e-3)
    low, high = m.wilson_interval(8, 10)
    assert low == pytest.approx(0.490, abs=1e-3)
    assert high == pytest.approx(0.943, abs=1e-3)
    assert m.wilson_interval(0, 0) == (None, None)


def test_summarize_returns_key_figures():
    truth = by_file(truth_entry("F01.pdf"), truth_entry("F02.pdf"))
    results = [
        result("F01.pdf"),
        result("F02.pdf", champs={**CHAMPS, "montant_ttc": "999.00"}),
    ]
    row = compare.summarize(results, truth)
    assert row["exactitude_globale"] == pytest.approx(11 / 12)
    assert row["auto_validees"] == 2
    assert row["faux_auto"] == 1
    assert row["IC95_bas"] < row["exactitude_globale"] < row["IC95_haut"]