import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_archive_service
from app.main import app
from app.services.archive_service import ArchiveService
from app.services.errors import ArchiveError, ArchiveFileNotFoundError


@pytest.fixture
def folders(tmp_path):
    inbox = tmp_path / "inbox"
    inbox.mkdir()
    return inbox, {name: tmp_path / name for name in ("processed", "doublons", "errors")}


@pytest.fixture
def service(folders):
    inbox, targets = folders
    return ArchiveService(inbox, targets)


def test_file_is_moved_to_destination(service, folders):
    inbox, targets = folders
    (inbox / "F01.pdf").write_bytes(b"contenu")
    moved = service.archive("F01.pdf", "processed")
    assert moved == targets["processed"] / "F01.pdf"
    assert moved.read_bytes() == b"contenu"
    assert not (inbox / "F01.pdf").exists()


def test_name_collision_keeps_both_files(service, folders):
    inbox, targets = folders
    for content in (b"premier", b"second"):
        (inbox / "F01.pdf").write_bytes(content)
        service.archive("F01.pdf", "doublons")
    assert len(list(targets["doublons"].iterdir())) == 2


def test_directory_components_are_ignored(service, folders, tmp_path):
    inbox, targets = folders
    (inbox / "evil.pdf").write_bytes(b"x")
    moved = service.archive("..\\..\\evil.pdf", "errors")
    assert moved.parent == targets["errors"]
    assert not (tmp_path / "evil.pdf").exists()


def test_unknown_destination_is_refused(service, folders):
    inbox, _ = folders
    (inbox / "F01.pdf").write_bytes(b"x")
    with pytest.raises(ArchiveError):
        service.archive("F01.pdf", "ailleurs")


def test_missing_file_is_reported(service):
    with pytest.raises(ArchiveFileNotFoundError):
        service.archive("absent.pdf", "processed")


@pytest.fixture
def client(service):
    app.dependency_overrides[get_archive_service] = lambda: service
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_archive_route_moves_the_file(client, folders):
    inbox, targets = folders
    (inbox / "F02.pdf").write_bytes(b"x")
    response = client.post("/archive", json={"filename": "F02.pdf", "destination": "processed"})
    assert response.status_code == 200
    assert (targets["processed"] / "F02.pdf").exists()


def test_archive_route_missing_file_returns_404(client):
    response = client.post("/archive", json={"filename": "absent.pdf", "destination": "errors"})
    assert response.status_code == 404