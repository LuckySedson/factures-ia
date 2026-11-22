import io
import zlib
from datetime import timedelta

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageEnhance, ImageFilter
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from evaluation.dataset import InvoiceSpec

MONTHS_FR = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]
DEGRADATION = {
    "legere": {"angle": 0.4, "noise": 4, "blur": 0.0, "contrast": 1.0, "quality": 85, "scale": 1.0},
    "moyenne": {"angle": 1.2, "noise": 10, "blur": 0.6, "contrast": 0.9, "quality": 70, "scale": 0.85},
    "forte": {"angle": 2.0, "noise": 18, "blur": 1.0, "contrast": 0.8, "quality": 50, "scale": 0.7},
}


def money(value: int, style: str) -> str:
    if style == "brut":
        text = str(value)
    elif style == "espaces":
        text = f"{value:,}".replace(",", " ")
    elif style == "points":
        text = f"{value:,}".replace(",", ".")
    elif style == "virgule":
        text = f"{value:,}".replace(",", " ") + ",00"
    else:
        text = f"{value:,}.00"
    return f"{text} Ar"


def fmt_date(spec: InvoiceSpec) -> str:
    day = spec.date
    if spec.modele == "T3":
        return f"{day.day} {MONTHS_FR[day.month - 1]} {day.year}"
    if spec.modele == "T5":
        return day.strftime("%d-%m-%Y")
    return day.strftime("%d/%m/%Y")


def template_t1(pdf, s: InvoiceSpec) -> None:
    def m(v):
        return money(v, s.style)

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(60, 790, f"FACTURE N° {s.numero_facture}")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(60, 765, f"Fournisseur: {s.fournisseur}")
    pdf.drawString(60, 748, f"Date: {fmt_date(s)}")
    for x, label in ((60, "Description"), (300, "Quantité"), (380, "Prix unitaire"), (480, "Total")):
        pdf.drawString(x, 710, label)
    y = 690
    for item in s.items:
        pdf.drawString(60, y, item.designation)
        pdf.drawString(300, y, str(item.quantite))
        pdf.drawString(380, y, m(item.prix_unitaire))
        pdf.drawString(480, y, m(item.quantite * item.prix_unitaire))
        y -= 18
    y -= 20
    pdf.drawString(60, y, f"TOTAL HT: {m(s.ht)}")
    y -= 18
    if s.tva is not None:
        pdf.drawString(60, y, f"TVA (20%): {m(s.tva)}")
        y -= 18
    pdf.drawString(60, y, f"TOTAL TTC: {m(s.ttc)}")


def template_t2(pdf, s: InvoiceSpec) -> None:
    def m(v):
        return money(v, s.style)

    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, 790, s.fournisseur)
    pdf.setFont("Helvetica", 9)
    pdf.drawString(50, 775, "Lot II A 45 Antananarivo 101, Madagascar")
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawRightString(545, 790, f"Facture N° {s.numero_facture}")
    pdf.setFont("Helvetica", 10)
    pdf.drawRightString(545, 772, f"Date : {fmt_date(s)}")
    pdf.drawString(50, 720, "Désignation")
    pdf.drawRightString(330, 720, "Qté")
    pdf.drawRightString(440, 720, "P.U.")
    pdf.drawRightString(545, 720, "Montant")
    pdf.line(50, 714, 545, 714)
    y = 698
    for item in s.items:
        pdf.drawString(50, y, item.designation)
        pdf.drawRightString(330, y, str(item.quantite))
        pdf.drawRightString(440, y, m(item.prix_unitaire))
        pdf.drawRightString(545, y, m(item.quantite * item.prix_unitaire))
        y -= 18
    y -= 24
    rows = [("Montant HT", s.ht)]
    if s.tva is not None:
        rows.append(("TVA 20 %", s.tva))
    rows.append(("Net à payer", s.ttc))
    for label, value in rows:
        pdf.drawString(360, y, label)
        pdf.drawRightString(545, y, m(value))
        y -= 18


def template_t3(pdf, s: InvoiceSpec) -> None:
    def m(v):
        return money(v, s.style)

    due = (s.date + timedelta(days=30)).strftime("%d/%m/%Y")
    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(60, 790, "FACTURE")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(60, 760, f"Facture n° {s.numero_facture}")
    pdf.drawString(60, 744, f"Date de facture : {fmt_date(s)}")
    pdf.drawString(60, 728, f"Date d'échéance : {due}")
    pdf.drawString(60, 706, f"Émetteur : {s.fournisseur}")
    for x, label in ((60, "Article"), (320, "Qté"), (370, "Prix unitaire"), (470, "Montant")):
        pdf.drawString(x, 670, label)
    y = 650
    for item in s.items:
        pdf.drawString(60, y, item.designation)
        pdf.drawString(320, y, str(item.quantite))
        pdf.drawString(370, y, m(item.prix_unitaire))
        pdf.drawString(470, y, m(item.quantite * item.prix_unitaire))
        y -= 18
    y -= 20
    pdf.drawString(60, y, f"Total HT : {m(s.ht)}")
    y -= 18
    if s.tva is not None:
        pdf.drawString(60, y, f"TVA 20 % : {m(s.tva)}")
        y -= 18
    pdf.drawString(60, y, f"Total TTC : {m(s.ttc)}")


def template_t4(pdf, s: InvoiceSpec) -> None:
    def m(v):
        return money(v, s.style)

    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(60, 790, "INVOICE")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(60, 765, f"Invoice No: {s.numero_facture}")
    pdf.drawString(60, 749, f"Issued: {fmt_date(s)}")
    pdf.drawString(60, 733, f"From: {s.fournisseur}")
    for x, label in ((60, "Item"), (320, "Qty"), (370, "Unit price"), (470, "Amount")):
        pdf.drawString(x, 700, label)
    y = 680
    for item in s.items:
        pdf.drawString(60, y, item.designation)
        pdf.drawString(320, y, str(item.quantite))
        pdf.drawString(370, y, m(item.prix_unitaire))
        pdf.drawString(470, y, m(item.quantite * item.prix_unitaire))
        y -= 18
    y -= 20
    pdf.drawString(60, y, f"Net amount: {m(s.ht)}")
    y -= 18
    if s.tva is not None:
        pdf.drawString(60, y, f"VAT 20%: {m(s.tva)}")
        y -= 18
    pdf.drawString(60, y, f"Amount due: {m(s.ttc)}")


def template_t5(pdf, s: InvoiceSpec) -> None:
    def m(v):
        return money(v, s.style)

    index = int(s.code[1:])
    nif = f"30{index:02d}{index * 977 % 100000:05d}"
    stat = f"6201{index:02d}201800{index * 31 % 1000:03d}"
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawString(40, 800, s.fournisseur)
    pdf.setFont("Helvetica", 8)
    pdf.drawString(40, 788, "Immeuble Fitaratra, Ankorondrano, Antananarivo")
    pdf.drawString(40, 778, f"NIF : {nif}   STAT : {stat}")
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawRightString(555, 800, f"N° {s.numero_facture}")
    pdf.setFont("Helvetica", 10)
    pdf.drawRightString(555, 784, f"Date: {fmt_date(s)}")
    pdf.drawString(40, 740, f"Client : {s.client}")
    pdf.drawString(40, 710, "Désignation")
    pdf.drawRightString(330, 710, "Qté")
    pdf.drawRightString(440, 710, "Prix")
    pdf.drawRightString(555, 710, "Total")
    y = 692
    for item in s.items:
        pdf.drawString(40, y, item.designation)
        pdf.drawRightString(330, y, str(item.quantite))
        pdf.drawRightString(440, y, m(item.prix_unitaire))
        pdf.drawRightString(555, y, m(item.quantite * item.prix_unitaire))
        y -= 18
    y -= 24
    rows = [("TOTAL HT", s.ht)]
    if s.tva is not None:
        rows.append(("TVA 20%", s.tva))
    rows.append(("TOTAL TTC", s.ttc))
    for label, value in rows:
        pdf.drawString(380, y, label)
        pdf.drawRightString(555, y, m(value))
        y -= 18


TEMPLATES = {
    "T1": template_t1,
    "T2": template_t2,
    "T3": template_t3,
    "T4": template_t4,
    "T5": template_t5,
}


def render_pdf(spec: InvoiceSpec) -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4, invariant=1)
    TEMPLATES[spec.modele](pdf, spec)
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def degrade(image: Image.Image, level: str, seed_key: str) -> Image.Image:
    params = DEGRADATION[level]
    seed = zlib.crc32(seed_key.encode())
    rng = np.random.default_rng(seed)
    angle = params["angle"] * (1 if seed % 2 == 0 else -1)
    image = image.rotate(angle, resample=Image.BICUBIC, expand=True, fillcolor=(255, 255, 255))
    if params["scale"] != 1.0:
        size = (int(image.width * params["scale"]), int(image.height * params["scale"]))
        image = image.resize(size, Image.LANCZOS)
    if params["blur"]:
        image = image.filter(ImageFilter.GaussianBlur(params["blur"]))
    image = ImageEnhance.Contrast(image).enhance(params["contrast"])
    array = np.asarray(image).astype(np.int16)
    array = np.clip(array + rng.normal(0, params["noise"], array.shape), 0, 255)
    return Image.fromarray(array.astype(np.uint8))


def render_scan(spec: InvoiceSpec) -> bytes:
    document = pdfium.PdfDocument(render_pdf(spec))
    try:
        image = document[0].render(scale=2).to_pil().convert("RGB")
    finally:
        document.close()
    image = degrade(image, spec.degradation or "legere", spec.code)
    buffer = io.BytesIO()
    if spec.format_fichier == "png":
        image.save(buffer, format="PNG")
    else:
        image.save(buffer, format="JPEG", quality=DEGRADATION[spec.degradation or "legere"]["quality"])
    return buffer.getvalue()


def render_file(spec: InvoiceSpec) -> bytes:
    return render_pdf(spec) if spec.format_fichier == "pdf" else render_scan(spec)