from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_archive_service
from app.api.schemas import ArchiveRequest, ArchiveResponse
from app.services.archive_service import ArchiveService
from app.services.errors import ArchiveError, ArchiveFileNotFoundError

router = APIRouter(tags=["archive"])


@router.post("/archive", response_model=ArchiveResponse)
def archive_file(
    request: ArchiveRequest,
    service: ArchiveService = Depends(get_archive_service),
) -> ArchiveResponse:
    try:
        target = service.archive(request.filename, request.destination)
    except ArchiveFileNotFoundError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc)) from exc
    except ArchiveError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, "Fichier verrouillé, réessayez") from exc
    return ArchiveResponse(fichier=target.name, destination=request.destination)