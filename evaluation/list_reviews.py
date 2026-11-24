import json
import sys
from pathlib import Path

from evaluation import metrics as m


def main() -> None:
    folder = Path(sys.argv[1] if len(sys.argv) > 1 else "evaluation/results_v6")
    mode = sys.argv[2] if len(sys.argv) > 2 else "regles_llm"
    payload = json.loads(Path("data/factures_fictives/verite_terrain.json").read_text(encoding="utf-8"))
    truth = {entry["fichier"]: entry for entry in payload["factures"]}
    results = json.loads((folder / f"resultats_{mode}.json").read_text(encoding="utf-8"))

    for result in results:
        entry = truth[result["fichier"]]
        expected = m.expected_status(entry)
        if result["statut"] != expected:
            weak = {k: round(v, 2) for k, v in result["confiances"].items() if v < 0.8}
            print(
                f"{result['fichier']:8} attendu={expected:16} obtenu={result['statut']:16} "
                f"champs_justes={m.is_fully_correct(result, entry)} "
                f"anomalies={result['anomalies']} confiances<0.8={weak}"
            )


if __name__ == "__main__":
    main()