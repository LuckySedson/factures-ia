import argparse
from pathlib import Path

from pypdf import PdfReader


def main() -> None:
    parser = argparse.ArgumentParser(description="Texte natif du PDF contre éléments retenus par Docling")
    parser.add_argument("fichier")
    parser.add_argument("--dataset", default="data/factures_fictives")
    args = parser.parse_args()
    path = Path(args.dataset) / args.fichier

    if path.suffix.lower() == ".pdf":
        native = "\n".join((page.extract_text() or "") for page in PdfReader(str(path)).pages)
        print("=== Texte natif du PDF (pypdf) ===")
        print(native)

    from docling.document_converter import DocumentConverter
    from docling_core.types.doc.document import ContentLayer

    document = DocumentConverter().convert(path).document
    print("\n=== Éléments reconnus par Docling (couche | étiquette | texte) ===")
    for item, _level in document.iterate_items(included_content_layers=set(ContentLayer)):
        text = getattr(item, "text", None) or "(sans texte)"
        print(f"{item.content_layer.name:10} | {item.label.value:16} | {text[:90]}")


if __name__ == "__main__":
    main()