import random
from dataclasses import dataclass, replace
from datetime import date, timedelta

SEED = 2026
TVA_RATE = 20

SUPPLIERS = [
    "Tech Solutions SARL",
    "Librairie Universitaire",
    "Mada Bureautique SARL",
    "Ravinala Distribution SA",
    "Tana Informatique SARL",
    "Océan Indien Services SARL",
    "Baobab Fournitures",
    "Zafy Logistique SA",
    "Antsirabe Papeterie SARL",
    "Vanille Import Export",
    "Fanilo Energie SA",
    "Soa Mobilier SARL",
]
CLIENTS = [
    "Groupe Hasina SARL",
    "Cabinet Rado SA",
    "Ecole Fitia SARL",
    "Clinique Mahefa SARL",
]
CATALOG = [
    ("Ordinateur portable", 2_500_000),
    ("Imprimante laser", 850_000),
    ("Ramette papier A4", 18_000),
    ("Clavier sans fil", 65_000),
    ("Écran 24 pouces", 720_000),
    ("Routeur Wi-Fi", 180_000),
    ("Disque dur externe 1 To", 240_000),
    ("Cartouche d'encre", 95_000),
    ("Chaise de bureau", 320_000),
    ("Classeur archives", 12_000),
    ("Souris optique", 25_000),
    ("Onduleur 650 VA", 410_000),
    ("Câble réseau 20 m", 30_000),
    ("Vidéoprojecteur", 1_650_000),
]
STYLES = {
    "T1": ("brut", "points"),
    "T2": ("espaces",),
    "T3": ("virgule",),
    "T4": ("anglais",),
    "T5": ("espaces", "points"),
}
BASE_ASSIGNMENTS = [
    ("F01", "T1", "pdf", None, None),
    ("F02", "T2", "pdf", None, None),
    ("F03", "T3", "pdf", None, None),
    ("F04", "T1", "jpg", "legere", None),
    ("F05", "T2", "pdf", None, None),
    ("F06", "T4", "pdf", None, None),
    ("F07", "T5", "pdf", None, None),
    ("F08", "T3", "png", "moyenne", None),
    ("F09", "T1", "pdf", None, "incoherence"),
    ("F10", "T2", "pdf", None, None),
    ("F11", "T5", "pdf", None, None),
    ("F12", "T1", "pdf", None, None),
    ("F13", "T4", "jpg", "moyenne", None),
    ("F14", "T3", "pdf", None, "sans_tva"),
    ("F15", "T5", "pdf", None, None),
    ("F16", "T2", "pdf", None, None),
    ("F17", "T4", "pdf", None, None),
    ("F18", "T2", "jpg", "forte", None),
    ("F19", "T1", "pdf", None, None),
    ("F20", "T3", "pdf", None, None),
    ("F21", "T5", "pdf", None, "incoherence"),
    ("F22", "T1", "png", "legere", None),
    ("F23", "T4", "pdf", None, None),
    ("F24", "T3", "pdf", None, None),
]
EXACT_DUPLICATES = [("F25", "F03"), ("F26", "F11"), ("F27", "F17")]
BUSINESS_DUPLICATES = [
    ("F28", "F05", "T1", "jpg", "legere"),
    ("F29", "F12", "T2", "pdf", None),
    ("F30", "F20", "T5", "png", "moyenne"),
]
EXPECTED_ANOMALY = {"incoherence": "incoherence_montant", "sans_tva": "champ_manquant"}


@dataclass(frozen=True)
class Item:
    designation: str
    quantite: int
    prix_unitaire: int


@dataclass(frozen=True)
class InvoiceSpec:
    code: str
    modele: str
    format_fichier: str
    degradation: str | None
    fournisseur: str
    client: str
    numero_facture: str
    date: date
    items: tuple[Item, ...]
    ht: int
    tva: int | None
    ttc: int
    style: str
    anomalie: str | None
    doublon_de: str | None
    type_doublon: str | None

    @property
    def fichier(self) -> str:
        return f"{self.code}.{self.format_fichier}"


def _style_for(modele: str, index: int) -> str:
    options = STYLES[modele]
    return options[index % len(options)]


def _number_for(modele: str, index: int) -> str:
    return {
        "T1": f"FAC-2026-{100 + index:03d}",
        "T2": f"2026/{index * 7 + 20:04d}",
        "T3": f"FA-26-{index * 3 + 40:04d}",
        "T4": f"INV-2026-{index * 5 + 60:04d}",
        "T5": f"FA-2026-{index * 11 + 100:04d}",
    }[modele]


def _base_spec(code, modele, fmt, degradation, anomalie) -> InvoiceSpec:
    index = int(code[1:])
    rng = random.Random(f"{SEED}-{code}")
    picks = rng.sample(CATALOG, rng.randint(1, 4))
    items = tuple(
        Item(name, rng.randint(1, 10) if price <= 100_000 else rng.randint(1, 4), price)
        for name, price in picks
    )
    ht = sum(item.quantite * item.prix_unitaire for item in items)
    tva: int | None = ht * TVA_RATE // 100
    ttc = ht + tva
    if anomalie == "sans_tva":
        tva, ttc = None, ht
    elif anomalie == "incoherence":
        ttc += rng.choice([5_000, 10_000, 25_000, 50_000])
    return InvoiceSpec(
        code=code,
        modele=modele,
        format_fichier=fmt,
        degradation=degradation,
        fournisseur=SUPPLIERS[(index * 5) % len(SUPPLIERS)],
        client=CLIENTS[index % len(CLIENTS)],
        numero_facture=_number_for(modele, index),
        date=date(2026, 10, 1) + timedelta(days=rng.randint(0, 80)),
        items=items,
        ht=ht,
        tva=tva,
        ttc=ttc,
        style=_style_for(modele, index),
        anomalie=anomalie,
        doublon_de=None,
        type_doublon=None,
    )


def build_specs() -> list[InvoiceSpec]:
    bases = {
        code: _base_spec(code, modele, fmt, degradation, anomalie)
        for code, modele, fmt, degradation, anomalie in BASE_ASSIGNMENTS
    }
    specs = list(bases.values())
    for code, source_code in EXACT_DUPLICATES:
        source = bases[source_code]
        specs.append(
            replace(source, code=code, doublon_de=source.fichier, type_doublon="exact")
        )
    for code, source_code, modele, fmt, degradation in BUSINESS_DUPLICATES:
        source = bases[source_code]
        specs.append(
            replace(
                source,
                code=code,
                modele=modele,
                format_fichier=fmt,
                degradation=degradation,
                style=_style_for(modele, int(code[1:])),
                doublon_de=source.fichier,
                type_doublon="metier",
            )
        )
    return specs


def truth_entry(spec: InvoiceSpec) -> dict:
    def money(value: int | None) -> str | None:
        return None if value is None else f"{value}.00"

    return {
        "fichier": spec.fichier,
        "code": spec.code,
        "modele": spec.modele,
        "format": spec.format_fichier,
        "type": "natif" if spec.format_fichier == "pdf" else "scan",
        "degradation": spec.degradation,
        "champs": {
            "fournisseur": spec.fournisseur,
            "numero_facture": spec.numero_facture,
            "date_facture": spec.date.isoformat(),
            "montant_ht": money(spec.ht),
            "tva": money(spec.tva),
            "montant_ttc": money(spec.ttc),
        },
        "anomalie_attendue": EXPECTED_ANOMALY.get(spec.anomalie),
        "doublon_de": spec.doublon_de,
        "type_doublon": spec.type_doublon,
    }