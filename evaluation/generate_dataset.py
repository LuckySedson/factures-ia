import argparse
import json
import shutil
from collections import Counter
from pathlib import Path

from evaluation.dataset import SEED, build_specs, truth_entry
from evaluation.render import render_file


def generate(out_dir: Path) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    specs = build_specs()
    for spec in specs:
        target = out_dir / spec.fichier
        if spec.type_doublon == "exact":
            shutil.copyfile(out_dir / spec.doublon_de, target)
        else:
            target.write_bytes(render_file(spec))
    truth = [truth_entry(spec) for spec in specs]
    payload = {"version": 1, "seed": SEED, "factures": truth}
    (out_dir / "verite_terrain.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return truth


def main() -> None:
    parser = argparse.ArgumentParser(description="Génère le jeu de 30 factures fictives")
    parser.add_argument("--out", default="data/factures_fictives")
    args = parser.parse_args()
    truth = generate(Path(args.out))
    print(f"{len(truth)} factures générées dans {args.out}")
    print("Modèles    :", dict(sorted(Counter(t["modele"] for t in truth).items())))
    print("Types      :", dict(Counter(t["type"] for t in truth)))
    print("Doublons   :", dict(Counter(t["type_doublon"] for t in truth if t["type_doublon"])))
    print("Anomalies  :", dict(Counter(t["anomalie_attendue"] for t in truth if t["anomalie_attendue"])))


if __name__ == "__main__":
    main()