import httpx

from app.config import Settings, get_settings
from app.diagnostic import check_database, check_folders, check_ollama


def ollama_client(models):
    def handler(request):
        return httpx.Response(200, json={"models": [{"name": name} for name in models]})

    return httpx.Client(transport=httpx.MockTransport(handler))


def test_ollama_check_ok_when_model_is_present():
    settings = Settings(ollama_model="llama3.2:3b", llm_enabled=True)
    assert check_ollama(settings, ollama_client(["llama3.2:3b"])).status == "OK"


def test_ollama_check_warns_when_model_is_missing():
    settings = Settings(ollama_model="llama3.2:3b", llm_enabled=True)
    check = check_ollama(settings, ollama_client(["autre:7b"]))
    assert check.status == "ATTENTION"
    assert "ollama pull" in check.detail


def test_folders_check_creates_missing_directories(tmp_path):
    settings = Settings(
        storage_dir=str(tmp_path / "s"),
        inbox_dir=str(tmp_path / "i"),
        processed_dir=str(tmp_path / "p"),
        duplicates_dir=str(tmp_path / "d"),
        errors_dir=str(tmp_path / "e"),
    )
    assert check_folders(settings).status == "OK"
    assert (tmp_path / "e").is_dir()


def test_database_check_reports_ok():
    assert check_database(get_settings()).status == "OK"