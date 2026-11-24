import shutil
import time
from datetime import datetime
from pathlib import Path, PureWindowsPath

from app.services.errors import ArchiveError, ArchiveFileNotFoundError

MOVE_ATTEMPTS = 3


class ArchiveService:
    def __init__(self, inbox: Path, folders: dict[str, Path]):
        self._inbox = inbox
        self._folders = folders

    def archive(self, filename: str, destination: str) -> Path:
        if destination not in self._folders:
            raise ArchiveError(f"Destination inconnue : {destination}")
        name = PureWindowsPath(filename).name
        if name in ("", ".", ".."):
            raise ArchiveError("Nom de fichier invalide")
        source = self._inbox / name
        if not source.is_file():
            raise ArchiveFileNotFoundError(f"Fichier introuvable dans inbox : {name}")

        target_dir = self._folders[destination]
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / name
        if target.exists():
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            target = target_dir / f"{target.stem}_{stamp}{target.suffix}"

        for attempt in range(MOVE_ATTEMPTS):
            try:
                shutil.move(str(source), str(target))
                return target
            except PermissionError:
                if attempt == MOVE_ATTEMPTS - 1:
                    raise
                time.sleep(0.5)
        return target