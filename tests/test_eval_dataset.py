import json
from collections import Counter
from datetime import date

import pytest
from PIL import Image

from evaluation.dataset import build_specs
from evaluation.generate_dataset import generate
from evaluation.render import render_file


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    out = tmp_path_factory.mktemp("dataset")
    return out, generate(out)


def test_specs_are_consistent():
    specs = build_specs()
    assert len(specs) == 30
    assert len({spec.code for spec in specs}) == 30
    bases = [spec for spec in specs if spec.type_doublon is None]
    assert Counter(spec.modele for spec in bases) == {"T1": 6, "T2": 5, "T3": 5, "T4": 4, "T5": 4}
    assert sum(1 for spec in specs if spec.format_fichier != "pdf") == 7
    assert Counter(spec.type_doublon for spec in specs if spec.type_doublon) == {"exact": 3, "metier": 3}

    order = {spec.fichier: index for index, spec in enumerate(specs)}
    for spec in specs:
        if spec.doublon_de:
            assert order[spec.doublon_de] < order[spec.fichier]
    assert len({(spec.fournisseur, spec.numero_facture) for spec in bases}) == 24
    assert len({(spec.fournisseur, spec.ttc, spec.date) for spec in bases}) == 24

    for spec in bases:
        if spec.anomalie == "incoherence":
            assert spec.ttc != spec.ht + spec.tva
        elif spec.anomalie == "sans_tva":
            assert spec.tva is None and spec.ttc == spec.ht
        else:
            assert spec.ttc == spec.ht + spec.tva


def test_generated_files_and_truth(dataset):
    out, truth = dataset
    assert len(truth) == 30
    stored = json.loads((out / "verite_terrain.json").read_text(encoding="utf-8"))
    assert len(stored["factures"]) == 30

    by_file = {entry["fichier"]: entry for entry in truth}
    for entry in truth:
        path = out / entry["fichier"]
        assert path.exists()
        if entry["format"] == "pdf":
            assert path.read_bytes().startswith(b"%PDF-")
        else:
            with Image.open(path) as image:
                assert image.width > 500
        if entry["type_doublon"] == "exact":
            assert path.read_bytes() == (out / entry["doublon_de"]).read_bytes()
        if entry["type_doublon"] == "metier":
            assert path.read_bytes() != (out / entry["doublon_de"]).read_bytes()
            assert entry["champs"] == by_file[entry["doublon_de"]]["champs"]


def test_truth_values_are_canonical(dataset):
    _, truth = dataset
    for entry in truth:
        champs = entry["champs"]
        assert date.fromisoformat(champs["date_facture"])
        assert champs["montant_ht"].endswith(".00")
        assert champs["montant_ttc"].endswith(".00")
        assert champs["tva"] is None or champs["tva"].endswith(".00")


def test_pdf_generation_is_deterministic():
    spec = build_specs()[0]
    assert render_file(spec) == render_file(spec)