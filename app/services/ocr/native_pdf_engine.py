import time
from pathlib import Path

from pypdf import PdfReader

from app.services.errors import OcrError
from app.services.ocr.base import OcrEngine, OcrResult

MIN_CHARS = 20
MIN_READABLE_RATIO = 0.6
PUNCTUATION = ".,:;/-%()'°&#@"


class NativePdfEngine(OcrEngine):
    name = "pypdf"

    def extract(self, path: Path) -> OcrResult:
        started = time.perf_counter()
        try:
            reader = PdfReader(str(path))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception as exc:
            raise OcrError(f"Couche texte illisible : {exc}") from exc
        if not self.is_usable(text):
            raise OcrError("Pas de couche texte exploitable")
        elapsed = int((time.perf_counter() - started) * 1000)
        return OcrResult(text=text, engine=self.name, duration_ms=elapsed)

    @staticmethod
    def is_usable(text: str) -> bool:
        stripped = text.strip()
        if len(stripped) < MIN_CHARS:
            return False
        readable = sum(
            1 for char in stripped if char.isalnum() or char.isspace() or char in PUNCTUATION
        )
        return readable / len(stripped) >= MIN_READABLE_RATIO