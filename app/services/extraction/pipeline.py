from collections.abc import Sequence

from app.services.extraction.base import FIELD_NAMES, FieldExtractor, FieldValue
from app.services.extraction.normalizers import same_field_value

AGREEMENT_CONFIDENCE = 0.9
AGREEMENT_MINIMUM = 0.5


class ExtractionPipeline:
    def __init__(
        self,
        primary: FieldExtractor,
        fallbacks: Sequence[FieldExtractor] = (),
        threshold: float = 0.8,
    ):
        self._primary = primary
        self._fallbacks = tuple(fallbacks)
        self._threshold = threshold

    def run(self, text: str) -> dict[str, FieldValue]:
        result = dict(self._primary.extract(text))
        for extractor in self._fallbacks:
            if all(result[name].confiance >= self._threshold for name in FIELD_NAMES):
                break
            candidate = extractor.extract(text)
            for name in FIELD_NAMES:
                result[name] = self._merge(name, result[name], candidate[name])
        return result

    @staticmethod
    def _merge(name: str, current: FieldValue, other: FieldValue) -> FieldValue:
        agree = (
            current.valeur is not None
            and other.valeur is not None
            and current.confiance >= AGREEMENT_MINIMUM
            and other.confiance >= AGREEMENT_MINIMUM
            and same_field_value(name, current.valeur, other.valeur)
        )
        if agree:
            confidence = max(current.confiance, other.confiance, AGREEMENT_CONFIDENCE)
            return FieldValue(current.valeur, confidence, current.methode)
        if other.confiance > current.confiance:
            return other
        return current