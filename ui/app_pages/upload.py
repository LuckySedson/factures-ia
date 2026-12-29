import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from app.config import get_settings
from app.services import progress as pipeline_progress
from ui.shared import fetch_batch_progress, render_page_header, show_flash

STAGE_LABELS = {
    "attente": "⏳ En file d'attente",
    "recue": "📥 Reçue",
    "ocr": "🔎 OCR terminé",
    "extraite": "🧮 Champs extraits",
    "controlee": "✅ Contrôlée",
    "doublon_exact": "♻️ Doublon exact",
    "erreur": "❌ Erreur",
    "introuvable": "❔ Introuvable",
}
RESULT_LABELS = {
    "validee_auto": "Validée (auto)",
    "a_verifier": "À vérifier",
    "doublon_suspect": "Doublon suspect",
}


def render_uploader() -> None:
    with st.container(border=True):
        key = st.session_state.get("upload_key", 0)
        files = st.file_uploader(
            "Glissez vos factures ici (PDF, PNG ou JPEG)",
            type=["pdf", "png", "jpg", "jpeg"],
            accept_multiple_files=True,
            key=f"uploader_{key}",
        )
        if not files or not st.button(
            "Envoyer au traitement", type="primary", icon=":material/send:"
        ):
            return

        inbox = get_settings().inbox_path
        inbox.mkdir(parents=True, exist_ok=True)
        started = time.time()
        names = []
        bar = st.progress(0.0, text="Envoi des fichiers…")
        for position, uploaded in enumerate(files, start=1):
            target = inbox / Path(uploaded.name).name
            if target.exists():
                stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
                target = inbox / f"{target.stem}_{stamp}{target.suffix}"
            target.write_bytes(uploaded.getbuffer())
            names.append(target.name)
            bar.progress(position / len(files), text=f"Envoi : {position}/{len(files)}")

        st.session_state["upload_batch"] = {"names": names, "started": started, "finished": False}
        st.session_state["upload_key"] = key + 1
        st.rerun()


def batch_body(batch: dict) -> None:
    items = fetch_batch_progress(batch["names"], batch["started"])
    summary = pipeline_progress.summarize(items)
    elapsed = batch.get("elapsed") or int(time.time() - batch["started"])

    with st.container(border=True):
        st.progress(
            summary.pourcentage / 100,
            text=(
                f"Avancement global : {summary.termines}/{summary.total} fichiers traités "
                f"({summary.pourcentage} %)"
            ),
        )
        for label, done, eligible in summary.etapes:
            st.progress(done / eligible if eligible else 1.0, text=f"{label} : {done}/{eligible}")

    results = summary.resultats
    columns = st.columns(4)
    columns[0].metric("Validées automatiquement", results.get("validee_auto", 0))
    columns[1].metric("À vérifier", results.get("a_verifier", 0))
    columns[2].metric(
        "Doublons", results.get("doublon_exact", 0) + results.get("doublon_suspect", 0)
    )
    columns[3].metric("Erreurs", results.get("erreur", 0) + results.get("introuvable", 0))

    table = pd.DataFrame(
        {
            "Fichier": [item.fichier for item in items],
            "Étape": [STAGE_LABELS[item.etape] for item in items],
            **{
                label: [pipeline_progress.stage_marks(item)[index] for item in items]
                for index, label in enumerate(pipeline_progress.STAGES)
            },
            "Résultat": [RESULT_LABELS.get(item.statut or "", "") for item in items],
            "Progression": [item.pourcentage for item in items],
        }
    )
    with st.container(border=True):
        st.dataframe(
            table,
            hide_index=True,
            column_config={
                "Progression": st.column_config.ProgressColumn(
                    "Progression", min_value=0, max_value=100, format="%d%%"
                )
            },
            width="stretch",
        )
        st.caption(f"Durée écoulée : {elapsed} s")

    if elapsed > 60 and summary.pourcentage == 0:
        st.warning(
            "Aucun fichier n'a été pris en charge : vérifiez que le workflow n8n est activé "
            "et que l'API tourne.",
            icon=":material/warning:",
        )
    if summary.termines == summary.total and not batch["finished"]:
        batch["finished"] = True
        batch["elapsed"] = elapsed
        st.rerun()


def render_batch(batch: dict) -> None:
    refresh = None if batch["finished"] else "2s"
    st.fragment(batch_body, run_every=refresh)(batch)
    if batch["finished"]:
        st.success("Traitement terminé.", icon=":material/task_alt:")
        st.page_link(
            "app_pages/queue.py",
            label="Voir les factures à traiter",
            icon=":material/arrow_forward:",
        )
    if st.button("Nouvel envoi", icon=":material/add:"):
        st.session_state.pop("upload_batch", None)
        st.rerun()


show_flash()
render_page_header(
    "Déposer des factures",
    "Les fichiers sont déposés dans le dossier surveillé par n8n et traités automatiquement "
    "(OCR, extraction, contrôles). L'avancement s'affiche en direct.",
)

batch = st.session_state.get("upload_batch")
if batch is None:
    render_uploader()
else:
    render_batch(batch)