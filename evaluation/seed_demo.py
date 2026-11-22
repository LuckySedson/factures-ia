import sys
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"


def process(client: httpx.Client, path: Path) -> None:
    with path.open("rb") as handle:
        response = client.post(
            f"{BASE}/documents", files={"file": (path.name, handle)}, timeout=60
        )
    response.raise_for_status()
    reception = response.json()
    print(f"{path.name}: {reception['statut']} (document {reception['document_id']})")
    if reception["statut"] != "recu":
        return
    document_id = reception["document_id"]
    result = None
    for step in ("ocr", "extract", "controls"):
        result = client.post(f"{BASE}/documents/{document_id}/{step}", timeout=600)
        result.raise_for_status()
    print("  statut :", result.json()["statut"])


if __name__ == "__main__":
    targets = [Path(arg) for arg in sys.argv[1:]]
    with httpx.Client() as http:
        for target in targets:
            process(http, target)