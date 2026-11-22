import io
from pathlib import Path

import httpx
import pandas as pd
import streamlit as st

from app.config import get_settings
from app.db.connection import Database
from app.db.models import Document
from app.db.repositories.overview import InvoiceRow, OverviewRepository
from app.services.corrections import CorrectionService, FormValues, ParsedForm
from app.services.errors import (
    DocumentNotFoundError,
    DuplicateValidatedError,
    FactureLockedError,
    ValidationIncompleteError,
)
from app.services.formatting import format_amount, format_date
from app.services.review_service import ReviewData, ReviewService
from app.services.validation_service import ValidationService

FIELD_LABELS = {
    "fournisseur": "Fournisseur",
    "numero_facture": "N° facture",
    "date_facture": "Date",
    "montant_ht": "Montant HT",
    "tva": "TVA",
    "montant_ttc": "Montant TTC",
}

STATUS_META = {
    "en_attente": ("En attente", "gray", ":material/hourglass_empty:", "⚪"),
    "a_verifier": ("À vérifier", "orange", ":material/rule:", "🟠"),
    "doublon_suspect": ("Doublon suspect", "red", ":material/content_copy:", "🔴"),
    "validee_auto": ("Validée (auto)", "green", ":material/auto_awesome:", "🟢"),
    "validee_manuelle": ("Validée", "green", ":material/check_circle:", "🟢"),
    "rejetee": ("Rejetée", "gray", ":material/cancel:", "⚫"),
}

INVOICE_COLUMNS = {
    "Confiance": st.column_config.ProgressColumn(
        "Confiance", min_value=0, max_value=100, format="%d%%"
    ),
    "Alertes": st.column_config.NumberColumn("Alertes", format="%d"),
}

CSS = """
<style>
.block-container {padding-top: 2rem; max-width: 1400px;}
h1, h2, h3 {letter-spacing: -0.02em; font-weight: 700;}
div[data-testid="stMetric"] {
    background: #FFFFFF; border: 1px solid #E2E8F0; border-radius: 14px;
    padding: 14px 18px; box-shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
}
[data-testid="stSidebar"] {border-right: 1px solid #E2E8F0;}
.stButton > button {border-radius: 10px; font-weight: 600;}
footer {visibility: hidden;}
</style>
"""


class DecisionError(Exception):
    pass


@st.cache_resource
def get_database() -> Database:
    database = Database(get_settings())
    database.open()
    return database


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def show_flash() -> None:
    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash[0], icon=flash[1])


def status_badge(statut: str) -> str:
    label, color, icon, _ = STATUS_META.get(statut, (statut, "gray", "", ""))
    return f":{color}-badge[{icon} {label}]"


def sidebar_summary() -> None:
    try:
        counts = fetch_status_counts()
    except Exception:
        st.sidebar.error("Base de données injoignable.")
        st.stop()
    pending = counts.get("a_verifier", 0) + counts.get("doublon_suspect", 0)
    with st.sidebar:
        st.markdown("#### Factures IA")
        st.caption("Traitement automatisé des factures fournisseurs")
        st.metric("À traiter", pending)


def fetch_status_counts() -> dict[str, int]:
    with get_database().connection() as conn:
        return OverviewRepository(conn).status_counts()


def fetch_overview():
    with get_database().connection() as conn:
        overview = OverviewRepository(conn)
        return (
            overview.status_counts(),
            overview.kpis(),
            overview.avg_confidence_by_field(),
            overview.list_invoices(None, None, False, 8),
        )


def fetch_invoices(statuts, search, oldest_first=False, limit=200) -> list[InvoiceRow]:
    with get_database().connection() as conn:
        return OverviewRepository(conn).list_invoices(statuts, search, oldest_first, limit)


def invoices_dataframe(rows: list[InvoiceRow]) -> pd.DataFrame:
    def label(statut: str) -> str:
        meta = STATUS_META.get(statut, (statut, "", "", "⚪"))
        return f"{meta[3]} {meta[0]}"

    return pd.DataFrame(
        {
            "Statut": [label(r.statut) for r in rows],
            "Fichier": [r.nom_fichier for r in rows],
            "Fournisseur": [r.fournisseur or "—" for r in rows],
            "N° facture": [r.numero_facture or "—" for r in rows],
            "Date": [format_date(r.date_facture) or "—" for r in rows],
            "Montant TTC": [format_amount(r.montant_ttc, r.devise) for r in rows],
            "Confiance": [round((r.score_confiance or 0.0) * 100) for r in rows],
            "Alertes": [r.nb_anomalies for r in rows],
            "Reçue le": [r.created_at.strftime("%d/%m %H:%M") for r in rows],
        }
    )


def load_review(facture_id: int) -> ReviewData:
    return ReviewService(get_database()).load(facture_id)


def live_check(facture_id: int, parsed: ParsedForm):
    return ReviewService(get_database()).live_check(facture_id, parsed)


def save_corrections(facture_id: int, values: FormValues) -> ParsedForm:
    return CorrectionService(get_database()).save(facture_id, values)


def document_path(document: Document) -> Path:
    return get_settings().storage_path / document.chemin_stockage


def _error_detail(response: httpx.Response) -> str:
    try:
        body = response.json()
    except ValueError:
        return f"Erreur {response.status_code}"
    detail = body.get("detail") or body.get("message") or body
    if response.status_code == 404 and "webhook" in str(detail).lower():
        return (
            "Le webhook n8n n'est pas enregistré : activez le workflow "
            "« Validation manuelle » dans n8n."
        )
    return str(detail)


def submit_decision(document_id: int, decision: str, comment: str | None = None) -> dict:
    settings = get_settings()
    if not settings.validation_via_n8n:
        try:
            outcome = ValidationService(get_database()).decide(document_id, decision, comment)
        except (
            DocumentNotFoundError,
            DuplicateValidatedError,
            FactureLockedError,
            ValidationIncompleteError,
        ) as exc:
            raise DecisionError(str(exc)) from exc
        return {"statut": outcome.statut}

    payload = {"document_id": document_id, "decision": decision, "commentaire": comment or None}
    try:
        response = httpx.post(settings.n8n_webhook_url, json=payload, timeout=30)
    except httpx.HTTPError as exc:
        raise DecisionError(
            "n8n est injoignable. Vérifiez qu'il tourne et que le workflow "
            "« Validation manuelle » est activé."
        ) from exc
    if response.status_code >= 400:
        raise DecisionError(_error_detail(response))
    return response.json()


@st.cache_data(show_spinner=False)
def pdf_page_png(path: str, page_index: int) -> tuple[bytes, int]:
    import pypdfium2 as pdfium

    pdf = pdfium.PdfDocument(path)
    try:
        total = len(pdf)
        image = pdf[page_index].render(scale=1.6).to_pil()
    finally:
        pdf.close()
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue(), total


def render_preview(path: Path, type_document: str, key: str) -> None:
    if not path.exists():
        st.warning("Fichier introuvable dans le stockage.")
        return
    if type_document == "image":
        st.image(str(path), width="stretch")
        return
    _, total = pdf_page_png(str(path), 0)
    page_index = 0
    if total > 1:
        page_number = st.number_input("Page", 1, total, 1, key=f"page_{key}")
        page_index = int(page_number) - 1
    png, _ = pdf_page_png(str(path), page_index)
    st.image(png, width="stretch")


def neighbor_id(current_id: int) -> int | None:
    ids = st.session_state.get("queue_ids", [])
    done = st.session_state.get("done_ids", set())
    if current_id not in ids:
        return None
    position = ids.index(current_id)
    candidates = [i for i in ids[position + 1 :] + ids[:position] if i not in done]
    return candidates[0] if candidates else None


def open_review(facture_id: int) -> None:
    st.session_state["review_id"] = facture_id


def close_review() -> None:
    st.session_state["review_id"] = None
    st.session_state["table_version"] = st.session_state.get("table_version", 0) + 1


def skip_review(current_id: int) -> None:
    following = neighbor_id(current_id)
    if following is not None:
        st.session_state["review_id"] = following


def advance(current_id: int) -> None:
    st.session_state.setdefault("done_ids", set()).add(current_id)
    st.session_state["review_id"] = neighbor_id(current_id)
    st.session_state["table_version"] = st.session_state.get("table_version", 0) + 1
    st.rerun()