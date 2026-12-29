import io
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx
import pandas as pd
import streamlit as st

from app.config import get_settings
from app.db.connection import Database
from app.db.models import Document
from app.db.repositories.overview import InvoiceRow, OverviewRepository
from app.services import progress as pipeline_progress
from app.services.corrections import CorrectionService, FormValues, ParsedForm
from app.services.errors import (
    DocumentNotFoundError,
    DuplicateValidatedError,
    FactureLockedError,
    ValidationIncompleteError,
)
from app.services.formatting import format_amount, format_date, format_datetime
from app.services.review_service import ReviewData, ReviewService
from app.services.validation_service import ValidationService

ACTIVITY_DAYS = 7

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
.stApp {
    background: #F6F7F9;
    color: #0F172A;
}
.block-container {
    padding-top: 1.35rem;
    padding-bottom: 2.5rem;
    max-width: 1420px;
}
h1, h2, h3, h4 {
    letter-spacing: -0.025em;
    font-weight: 700;
    color: #0F172A;
}
[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #DCE3EC;
}
div[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-left: 4px solid #1D4ED8;
    border-radius: 12px;
    padding: 14px 18px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
div[data-testid="stMetricValue"] {
    font-variant-numeric: tabular-nums;
}
.ledger-topbar {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    background: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-radius: 14px;
    padding: 14px 20px;
    margin-bottom: 1.15rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}
.ledger-brand {
    font-size: 0.78rem;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: #64748B;
    font-weight: 700;
}
.ledger-page-title {
    font-size: 1.25rem;
    font-weight: 700;
    color: #0F172A;
    margin-top: 2px;
}
.ledger-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}
.ledger-pill {
    font-size: 0.78rem;
    font-weight: 600;
    color: #1D4ED8;
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    border-radius: 999px;
    padding: 5px 12px;
}
.ledger-pill-muted {
    color: #334155;
    background: #F1F5F9;
    border-color: #CBD5E1;
}
.ledger-side-card {
    background: #F8FAFC;
    border: 1px solid #DCE3EC;
    border-radius: 12px;
    padding: 12px 14px;
    margin: 8px 0 12px 0;
}
.ledger-note {
    background: #FFFFFF;
    border: 1px solid #DCE3EC;
    border-left: 4px solid #0F766E;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 0.88rem;
    color: #334155;
    margin-bottom: 1rem;
}
.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    border: 1px solid #CBD5E1;
}
.stButton > button[kind="primary"] {
    background: #1D4ED8;
    border-color: #1D4ED8;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: #FFFFFF;
    border-radius: 14px;
    border-color: #DCE3EC;
}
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


def render_topbar(page_title: str) -> None:
    settings = get_settings()
    mode = "n8n actif" if settings.validation_via_n8n else "mode local"
    st.markdown(
        f"""
        <div class="ledger-topbar">
            <div>
                <div class="ledger-brand">Factures IA · OCR &amp; Contrôle</div>
                <div class="ledger-page-title">{page_title}</div>
            </div>
            <div class="ledger-pills">
                <span class="ledger-pill">PostgreSQL + Docling</span>
                <span class="ledger-pill ledger-pill-muted">Validation : {mode}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str, note: str | None = None) -> None:
    st.markdown(f"## {title}")
    st.caption(subtitle)
    if note:
        st.markdown(f'<div class="ledger-note">{note}</div>', unsafe_allow_html=True)


def show_flash() -> None:
    flash = st.session_state.pop("flash", None)
    if flash:
        st.toast(flash[0], icon=flash[1])


def status_badge(statut: str) -> str:
    label, color, icon, _ = STATUS_META.get(statut, (statut, "gray", "", ""))
    return f":{color}-badge[{icon} {label}]"


def sidebar_summary() -> None:
    with st.sidebar:
        st.markdown("### Factures IA")
        st.caption("Extraction, contrôle TTC & anti-doublons")
        st.markdown('<div class="ledger-side-card">', unsafe_allow_html=True)
        sidebar_status()
        st.markdown("</div>", unsafe_allow_html=True)
        st.caption("Doublons exacts : archivés dans `doublons/` hors file de revue.")


@st.fragment(run_every="5s")
def sidebar_status() -> None:
    try:
        counts = fetch_status_counts()
        waiting = inbox_count()
    except Exception:
        st.error("Base de données injoignable.")
        return
    pending = counts.get("a_verifier", 0) + counts.get("doublon_suspect", 0)
    st.metric("À traiter", pending)

    peak, fraction = pipeline_progress.queue_progress(
        waiting, st.session_state.get("queue_peak", 0)
    )
    st.session_state["queue_peak"] = peak
    if fraction is not None:
        st.progress(fraction, text=f"Traitement : {peak - waiting}/{peak} fichiers")
        st.caption(f"{waiting} fichier(s) restant(s) dans la file")


def fetch_status_counts() -> dict[str, int]:
    with get_database().connection() as conn:
        return OverviewRepository(conn).status_counts()


def fetch_overview():
    since = datetime.now(timezone.utc) - timedelta(days=ACTIVITY_DAYS + 1)
    with get_database().connection() as conn:
        overview = OverviewRepository(conn)
        return (
            overview.status_counts(),
            overview.kpis(),
            overview.avg_confidence_by_field(),
            overview.list_invoices(None, None, False, 8),
            overview.recent_activity(since),
            overview.step_durations(),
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
            "Reçue le": [local_time(r.created_at, "%d/%m %H:%M") for r in rows],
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


def local_time(value: datetime | None, pattern: str = "%d/%m/%Y %H:%M") -> str:
    return format_datetime(value, get_settings().timezone, pattern)


def live_search(label: str, placeholder: str, key: str) -> str:
    if get_settings().live_search:
        try:
            from st_keyup import st_keyup
        except ImportError:
            st_keyup = None
        if st_keyup is not None:
            try:
                value = st_keyup(
                    label,
                    debounce=250,
                    key=key,
                    placeholder=placeholder,
                    label_visibility="collapsed",
                )
            except TypeError:
                value = st_keyup(label, debounce=250, key=key)
            return value or ""
    return st.text_input(label, placeholder=placeholder, label_visibility="collapsed", key=key)


def inbox_count() -> int:
    inbox = get_settings().inbox_path
    if not inbox.is_dir():
        return 0
    return sum(1 for item in inbox.iterdir() if item.is_file() and item.name != ".gitkeep")


def fetch_batch_progress(names: list[str], started: float) -> list[pipeline_progress.FileProgress]:
    settings = get_settings()
    since = datetime.fromtimestamp(started, tz=timezone.utc) - timedelta(seconds=5)
    with get_database().connection() as conn:
        rows = {
            row.nom_fichier: row
            for row in OverviewRepository(conn).batch_progress(names, since)
        }
    return [
        pipeline_progress.classify_file(
            name,
            rows.get(name),
            (settings.inbox_path / name).exists(),
            pipeline_progress.file_in_folder(settings.duplicates_path, name, started),
            pipeline_progress.file_in_folder(settings.errors_path, name, started),
        )
        for name in names
    ]