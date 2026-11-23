import pytest
from PIL import Image
from reportlab.pdfgen import canvas

from app.services.errors import OcrError
from app.services.ocr.base import OcrEngine, OcrResult
from app.services.ocr.hybrid_engine import HybridEngine
from app.services.ocr.native_pdf_engine import NativePdfEngine


class FakeFallback(OcrEngine):
    name = "fake"

    def __init__(self):
        self.calls = 0

    def extract(self, path):
        self.calls += 1
        return OcrResult(text="texte du moteur de repli", engine=self.name, duration_ms=5)


@pytest.fixture
def text_pdf(tmp_path):
    path = tmp_path / "texte.pdf"
    pdf = canvas.Canvas(str(path))
    pdf.drawString(72, 720, "FACTURE N° FAC-2026-777 Fournisseur: Test SARL")
    pdf.save()
    return path


@pytest.fixture
def image_only_pdf(tmp_path):
    path = tmp_path / "scan.pdf"
    Image.new("RGB", (200, 200), "white").save(path, "PDF")
    return path


def test_native_engine_reads_the_text_layer(text_pdf):
    result = NativePdfEngine().extract(text_pdf)
    assert "FAC-2026-777" in result.text
    assert result.engine == "pypdf"


def test_native_engine_refuses_pdf_without_text_layer(image_only_pdf):
    with pytest.raises(OcrError):
        NativePdfEngine().extract(image_only_pdf)


def test_is_usable_rejects_unreadable_text():
    assert not NativePdfEngine.is_usable("x")
    assert not NativePdfEngine.is_usable("\x01\x02\x03\x04" * 20)
    assert NativePdfEngine.is_usable("FACTURE N° FAC-2026-777 Fournisseur: Test SARL")


def test_hybrid_uses_the_text_layer_for_native_pdf(text_pdf):
    fallback = FakeFallback()
    result = HybridEngine(NativePdfEngine(), fallback).extract(text_pdf)
    assert result.engine == "pypdf"
    assert fallback.calls == 0


def test_hybrid_falls_back_for_scans_and_images(image_only_pdf, tmp_path):
    fallback = FakeFallback()
    engine = HybridEngine(NativePdfEngine(), fallback)
    assert engine.extract(image_only_pdf).engine == "fake"
    assert engine.extract(tmp_path / "photo.jpg").engine == "fake"
    assert fallback.calls == 2