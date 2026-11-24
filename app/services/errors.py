class ReceptionError(Exception):
    pass


class UnsupportedFileTypeError(ReceptionError):
    pass


class FileTooLargeError(ReceptionError):
    pass

class DocumentNotFoundError(Exception):
    pass

class OcrError(Exception):
    pass

class OcrRequiredError(Exception):
    pass

class ExtractionRequiredError(Exception):
    pass


class FactureLockedError(Exception):
    pass

class ValidationIncompleteError(Exception):
    pass


class DuplicateValidatedError(Exception):
    pass


class CorrectionError(Exception):
    def __init__(self, errors: dict[str, str]):
        super().__init__("; ".join(f"{name} : {message}" for name, message in errors.items()))
        self.errors = errors

class ArchiveError(Exception):
    pass


class ArchiveFileNotFoundError(ArchiveError):
    pass