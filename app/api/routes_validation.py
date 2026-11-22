from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_validation_service
from app.api.schemas import ValidationRequest, ValidationResponse
from app.services.errors import (
    DocumentNotFoundError,
    DuplicateValidatedError,
    FactureLockedError,
    ValidationIncompleteError,
)
from app.services.validation_service import ValidationService

router = APIRouter(prefix="/documents", tags=["validation"])


@router.post("/{document_id}/validation", response_model=ValidationResponse)
def decide(
    document_id: int,
    request: ValidationRequest,
    service: ValidationService = Depends(get_validation_service),
) -> ValidationResponse:
    try:
        outcome = service.decide(document_id, request.decision, request.commentaire)
    except DocumentNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except (FactureLockedError, DuplicateValidatedError) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc)) from exc
    except ValidationIncompleteError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    return ValidationResponse(
        document_id=outcome.document_id,
        facture_id=outcome.facture_id,
        statut=outcome.statut,
    )