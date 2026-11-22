from datetime import datetime
from pathlib import Path

import streamlit as st

from app.config import get_settings
from ui.shared import show_flash

show_flash()
st.title("Déposer des factures")
st.caption(
    "Les fichiers sont déposés dans le dossier surveillé par n8n et traités "
    "automatiquement (OCR, extraction, contrôles)."
)

key = st.session_state.get("upload_key", 0)
files = st.file_uploader(
    "Glissez vos factures ici (PDF, PNG ou JPEG)",
    type=["pdf", "png", "jpg", "jpeg"],
    accept_multiple_files=True,
    key=f"uploader_{key}",
)

if files and st.button("Envoyer au traitement", type="primary", icon=":material/send:"):
    inbox = get_settings().inbox_path
    inbox.mkdir(parents=True, exist_ok=True)
    for uploaded in files:
        name = Path(uploaded.name).name
        target = inbox / name
        if target.exists():
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            target = inbox / f"{target.stem}_{stamp}{target.suffix}"
        target.write_bytes(uploaded.getbuffer())
    st.session_state["flash"] = (
        f"{len(files)} fichier(s) envoyé(s) au traitement",
        ":material/send:",
    )
    st.session_state["upload_key"] = key + 1
    st.rerun()