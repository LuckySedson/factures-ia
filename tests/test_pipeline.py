from app.services.extraction.base import FIELD_NAMES, FieldExtractor, FieldValue
from app.services.extraction.pipeline import ExtractionPipeline


def all_fields(confiance, methode, valeur="x"):
    return {name: FieldValue(valeur, confiance, methode) for name in FIELD_NAMES}


class StubExtractor(FieldExtractor):
    def __init__(self, fields):
        self.fields = fields
        self.calls = 0

    def extract(self, text):
        self.calls += 1
        return dict(self.fields)


def test_fallback_improves_low_confidence_fields():
    primary = all_fields(0.9, "regex")
    primary["tva"] = FieldValue(None, 0.0, "regex")
    fallback = StubExtractor(all_fields(0.7, "llm", valeur="y"))
    result = ExtractionPipeline(StubExtractor(primary), [fallback]).run("texte")
    assert result["tva"].methode == "llm"
    assert result["numero_facture"].methode == "regex"


def test_fallback_not_called_when_primary_is_confident():
    fallback = StubExtractor(all_fields(1.0, "llm"))
    ExtractionPipeline(StubExtractor(all_fields(0.9, "regex")), [fallback]).run("texte")
    assert fallback.calls == 0

VALID = {
    "fournisseur": "Tech Solutions SARL",
    "numero_facture": "FAC-001",
    "date_facture": "2026-11-15",
    "montant_ht": "1000.00",
    "tva": "200.00",
    "montant_ttc": "1200.00",
}


def valid_fields(confiance, methode, **overrides):
    values = {**VALID, **overrides}
    return {name: FieldValue(values[name], confiance, methode) for name in FIELD_NAMES}


def test_agreement_raises_confidence():
    primary = StubExtractor(valid_fields(0.5, "regex"))
    fallback = StubExtractor(valid_fields(0.75, "llm"))
    result = ExtractionPipeline(primary, [fallback]).run("texte")
    assert all(champ.confiance == 0.9 for champ in result.values())
    assert all(champ.methode == "regex" for champ in result.values())


def test_disagreement_keeps_the_best_confidence():
    primary = StubExtractor(valid_fields(0.5, "regex"))
    fallback = StubExtractor(valid_fields(0.75, "llm", numero_facture="FAC-999"))
    result = ExtractionPipeline(primary, [fallback]).run("texte")
    assert result["numero_facture"].valeur == "FAC-999"
    assert result["numero_facture"].methode == "llm"
    assert result["numero_facture"].confiance == 0.75


def test_doubtful_value_is_not_boosted_by_agreement():
    primary = StubExtractor(valid_fields(0.3, "regex"))
    fallback = StubExtractor(valid_fields(0.75, "llm"))
    result = ExtractionPipeline(primary, [fallback]).run("texte")
    assert all(champ.confiance == 0.75 for champ in result.values())