from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from app.db.repositories.overview import BatchRow

STAGES = ("Réception", "OCR", "Extraction", "Contrôles")
PERCENT = {"attente": 0, "recue": 25, "ocr": 50, "extraite": 75}
TERMINAL = {"controlee", "doublon_exact", "erreur", "introuvable"}
RANK = {
    "attente": 0,
    "recue": 1,
    "ocr": 2,
    "extraite": 3,
    "controlee": 4,
    "erreur": 4,
    "introuvable": 4,
    "doublon_exact": 1,
}


@dataclass(frozen=True)
class FileProgress:
    fichier: str
    etape: str
    statut: str | None
    pourcentage: int


@dataclass(frozen=True)
class BatchSummary:
    total: int
    termines: int
    pourcentage: int
    etapes: list[tuple[str, int, int]]
    resultats: dict[str, int]


def classify_file(
    name: str,
    row: BatchRow | None,
    in_inbox: bool,
    in_duplicates: bool,
    in_errors: bool,
) -> FileProgress:
    if row is not None:
        if row.en_erreur:
            return FileProgress(name, "erreur", row.statut, 100)
        if row.statut != "en_attente":
            return FileProgress(name, "controlee", row.statut, 100)
        if row.extraite:
            return FileProgress(name, "extraite", None, PERCENT["extraite"])
        if row.ocr_fait:
            return FileProgress(name, "ocr", None, PERCENT["ocr"])
        return FileProgress(name, "recue", None, PERCENT["recue"])
    if in_inbox:
        return FileProgress(name, "attente", None, 0)
    if in_duplicates:
        return FileProgress(name, "doublon_exact", None, 100)
    if in_errors:
        return FileProgress(name, "erreur", None, 100)
    return FileProgress(name, "introuvable", None, 100)


def file_in_folder(folder: Path, name: str, since: float) -> bool:
    if not folder.is_dir():
        return False
    stem, suffix = Path(name).stem, Path(name).suffix
    for candidate in folder.iterdir():
        renamed = candidate.suffix == suffix and candidate.stem.startswith(f"{stem}_")
        if (candidate.name == name or renamed) and candidate.stat().st_mtime >= since - 5:
            return True
    return False


def stage_marks(item: FileProgress) -> list[str]:
    if item.etape in ("erreur", "introuvable"):
        return ["—"] * len(STAGES)
    marks = []
    for index in range(1, len(STAGES) + 1):
        if index > 1 and item.etape == "doublon_exact":
            marks.append("—")
        elif RANK[item.etape] >= index:
            marks.append("✔")
        else:
            marks.append("…")
    return marks


def summarize(items: Sequence[FileProgress]) -> BatchSummary:
    total = len(items)
    if total == 0:
        return BatchSummary(0, 0, 0, [], {})
    stages = []
    for index, label in enumerate(STAGES, start=1):
        eligible = [item for item in items if index == 1 or item.etape != "doublon_exact"]
        done = sum(1 for item in eligible if RANK[item.etape] >= index)
        stages.append((label, done, len(eligible)))
    results = Counter(
        item.statut if item.etape == "controlee" else item.etape
        for item in items
        if item.etape in TERMINAL
    )
    return BatchSummary(
        total=total,
        termines=sum(1 for item in items if item.etape in TERMINAL),
        pourcentage=round(sum(item.pourcentage for item in items) / total),
        etapes=stages,
        resultats=dict(results),
    )


def queue_progress(pending: int, peak: int) -> tuple[int, float | None]:
    if pending <= 0:
        return 0, None
    new_peak = max(peak, pending)
    return new_peak, (new_peak - pending) / new_peak