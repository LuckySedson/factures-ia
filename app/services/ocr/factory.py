from app.config import Settings
from app.services.ocr.base import OcrEngine
from app.services.ocr.docling_engine import DoclingEngine
from app.services.ocr.hybrid_engine import HybridEngine
from app.services.ocr.native_pdf_engine import NativePdfEngine


def build_ocr_engine(settings: Settings) -> OcrEngine:
    docling = DoclingEngine(include_furniture=settings.ocr_include_furniture)
    if settings.ocr_mode == "hybride":
        return HybridEngine(NativePdfEngine(), docling)
    return docling