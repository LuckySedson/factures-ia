import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from ui.shared import inject_css, render_topbar, sidebar_summary  # noqa: E402

st.set_page_config(
    page_title="Factures IA · Studio",
    page_icon=":material/receipt_long:",
    layout="wide",
)
inject_css()

navigation = st.navigation(
    [
        st.Page(
            "app_pages/dashboard.py",
            title="Tableau de bord",
            icon=":material/dashboard:",
            default=True,
        ),
        st.Page("app_pages/queue.py", title="À traiter", icon=":material/rule:"),
        st.Page("app_pages/history.py", title="Historique", icon=":material/history:"),
        st.Page("app_pages/upload.py", title="Déposer", icon=":material/upload_file:"),
    ]
)
sidebar_summary()
render_topbar(navigation.title or "Factures IA")
navigation.run()