from app.db.repositories.overview import BatchRow
from app.services import progress as p


def row(**overrides):
    values = {
        "nom_fichier": "F01.pdf",
        "ocr_fait": False,
        "extraite": False,
        "statut": "en_attente",
        "en_erreur": False,
    }
    values.update(overrides)
    return BatchRow(**values)


def test_file_stage_follows_the_pipeline():
    cases = [
        ({}, "recue", 25),
        ({"ocr_fait": True}, "ocr", 50),
        ({"ocr_fait": True, "extraite": True}, "extraite", 75),
        ({"ocr_fait": True, "extraite": True, "statut": "a_verifier"}, "controlee", 100),
        ({"en_erreur": True}, "erreur", 100),
    ]
    for overrides, stage, percent in cases:
        result = p.classify_file("F01.pdf", row(**overrides), False, False, False)
        assert (result.etape, result.pourcentage) == (stage, percent)


def test_files_without_database_trace_use_the_folders():
    assert p.classify_file("F.pdf", None, True, False, False).etape == "attente"
    assert p.classify_file("F.pdf", None, False, True, False).etape == "doublon_exact"
    assert p.classify_file("F.pdf", None, False, False, True).etape == "erreur"
    assert p.classify_file("F.pdf", None, False, False, False).etape == "introuvable"


def test_file_in_folder_matches_renamed_copies(tmp_path):
    (tmp_path / "F01_20261124-101500-000001.pdf").write_bytes(b"x")
    assert p.file_in_folder(tmp_path, "F01.pdf", 0)
    assert not p.file_in_folder(tmp_path, "F02.pdf", 0)


def test_summary_counts_stages_and_results():
    items = [
        p.FileProgress("a.pdf", "controlee", "validee_auto", 100),
        p.FileProgress("b.pdf", "extraite", None, 75),
        p.FileProgress("c.pdf", "doublon_exact", None, 100),
        p.FileProgress("d.pdf", "recue", None, 25),
    ]
    summary = p.summarize(items)
    assert (summary.total, summary.termines, summary.pourcentage) == (4, 2, 75)
    assert summary.etapes == [
        ("Réception", 4, 4),
        ("OCR", 2, 3),
        ("Extraction", 2, 3),
        ("Contrôles", 1, 3),
    ]
    assert summary.resultats == {"validee_auto": 1, "doublon_exact": 1}


def test_stage_marks():
    assert p.stage_marks(p.FileProgress("a", "ocr", None, 50)) == ["✔", "✔", "…", "…"]
    assert p.stage_marks(p.FileProgress("a", "doublon_exact", None, 100)) == ["✔", "—", "—", "—"]
    assert p.stage_marks(p.FileProgress("a", "erreur", None, 100)) == ["—", "—", "—", "—"]


def test_queue_progress_tracks_the_peak():
    assert p.queue_progress(0, 5) == (0, None)
    assert p.queue_progress(5, 0) == (5, 0.0)
    assert p.queue_progress(3, 5) == (5, 0.4)
    assert p.queue_progress(8, 5) == (8, 0.0)