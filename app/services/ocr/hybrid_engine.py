from pathlib import Path

from app.services.errors import OcrError
from app.services.ocr.base import OcrEngine, OcrResult


class HybridEngine(OcrEngine):
    name = "hybride"

    def __init__(self, native: OcrEngine, fallback: OcrEngine):
        self._native = native
        self._fallback = fallback

    def warm_up(self) -> None:
        warm = getattr(self._fallback, "warm_up", None)
        if warm:
            warm()

    def extract(self, path: Path) -> OcrResult:
        if path.suffix.lower() == ".pdf":
            try:
                return self._native.extract(path)
            except OcrError:
                pass
        return self._fallback.extract(path)