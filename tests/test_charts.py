from datetime import datetime, timezone

from ui import charts

LABELS = {"a_verifier": "À vérifier", "validee_auto": "Validée (auto)", "rejetee": "Rejetée"}


def test_status_frame_skips_empty_statuses():
    frame = charts.status_frame({"a_verifier": 2, "validee_auto": 0, "rejetee": 1}, LABELS)
    assert frame["Statut"].tolist() == ["À vérifier", "Rejetée"]
    assert frame["Factures"].tolist() == [2, 1]


def test_activity_frame_counts_per_local_day():
    now = datetime(2026, 11, 24, 12, 0, tzinfo=timezone.utc)
    stamps = [
        (datetime(2026, 11, 23, 22, 30, tzinfo=timezone.utc), "a_verifier"),
        (datetime(2026, 11, 24, 8, 0, tzinfo=timezone.utc), "a_verifier"),
        (datetime(2026, 11, 22, 10, 0, tzinfo=timezone.utc), "validee_auto"),
        (datetime(2026, 11, 1, 10, 0, tzinfo=timezone.utc), "validee_auto"),
    ]
    frame = charts.activity_frame(stamps, LABELS, 3, "Indian/Antananarivo", now)
    counts = {(row.Jour, row.Statut): row.Factures for row in frame.itertuples()}
    assert counts == {("24/11", "À vérifier"): 2, ("22/11", "Validée (auto)"): 1}
    assert charts.day_labels(3, "Indian/Antananarivo", now) == ["22/11", "23/11", "24/11"]


def test_step_frame_merges_extraction_steps():
    rows = [
        {"etape": "RECEPTION", "moyenne": 10.0, "n": 2},
        {"etape": "EXTRACTION_REGEX", "moyenne": 100.0, "n": 1},
        {"etape": "EXTRACTION_LLM", "moyenne": 400.0, "n": 3},
        {"etape": "VALIDATION_MANUELLE", "moyenne": 5.0, "n": 1},
    ]
    frame = charts.step_frame(rows)
    assert frame["Etape"].tolist() == ["Réception", "Extraction"]
    assert frame["Duree"].tolist() == [10, 325]


def test_confidence_frame_follows_field_order():
    labels = {"fournisseur": "Fournisseur", "tva": "TVA", "montant_ttc": "Montant TTC"}
    frame = charts.confidence_frame({"tva": 0.5, "fournisseur": 0.9}, labels)
    assert frame["Champ"].tolist() == ["Fournisseur", "TVA"]
    assert frame["Confiance"].tolist() == [90, 50]