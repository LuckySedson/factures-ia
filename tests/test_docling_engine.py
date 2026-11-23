from types import SimpleNamespace

from app.services.ocr.docling_engine import DoclingEngine


class FakeDocument:
    def __init__(self):
        self.kwargs = None

    def export_to_markdown(self, **kwargs):
        self.kwargs = kwargs
        return "texte"


class FakeConverter:
    def __init__(self, document):
        self.document = document

    def convert(self, path):
        return SimpleNamespace(document=self.document)


def make_engine(include_furniture):
    document = FakeDocument()
    engine = DoclingEngine(include_furniture=include_furniture)
    engine._converter = FakeConverter(document)
    return engine, document


def test_furniture_layer_is_exported_when_requested(tmp_path):
    engine, document = make_engine(True)
    result = engine.extract(tmp_path / "facture.pdf")
    layers = document.kwargs["included_content_layers"]
    assert {layer.name for layer in layers} == {"BODY", "FURNITURE"}
    assert result.text == "texte"


def test_body_only_export_is_the_default_behaviour(tmp_path):
    engine, document = make_engine(False)
    engine.extract(tmp_path / "facture.pdf")
    assert document.kwargs == {}