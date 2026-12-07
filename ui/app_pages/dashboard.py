from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from ui.shared import (
    FIELD_LABELS,
    INVOICE_COLUMNS,
    STATUS_META,
    fetch_overview,
    invoices_dataframe,
    local_time,
    show_flash,
)


@st.fragment(run_every="5s")
def render_dashboard() -> None:
    counts, kpis, confidence, recent = fetch_overview()

    if kpis.total == 0:
        st.info(
            "Aucune facture pour l'instant. Déposez un fichier dans la page « Déposer » "
            "ou directement dans le dossier inbox/.",
            icon=":material/inbox:",
        )
        return

    pending = counts.get("a_verifier", 0) + counts.get("doublon_suspect", 0)
    processed = kpis.total - counts.get("en_attente", 0)
    rate = counts.get("validee_auto", 0) / processed if processed else 0.0
    duration = kpis.avg_duration_ms
    if duration is None:
        duration_text = "—"
    elif duration < 1000:
        duration_text = f"{duration:.0f} ms"
    else:
        duration_text = f"{duration / 1000:.1f} s"

    columns = st.columns(4)
    columns[0].metric("Factures reçues", kpis.total)
    columns[1].metric("À traiter", pending)
    columns[2].metric("Taux d'automatisation", f"{rate:.0%}")
    columns[3].metric("Temps moyen automatisé", duration_text)

    if pending:
        st.page_link(
            "app_pages/queue.py",
            label=f"Traiter les {pending} facture(s) en attente de vérification",
            icon=":material/arrow_forward:",
        )

    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            st.subheader("Répartition par statut")
            order = list(STATUS_META)
            chart = pd.DataFrame(
                {"Factures": [counts.get(key, 0) for key in order]},
                index=[STATUS_META[key][0] for key in order],
            )
            st.bar_chart(chart)
    with right:
        with st.container(border=True):
            st.subheader("Confiance moyenne par champ")
            if confidence:
                chart = pd.DataFrame(
                    {"Confiance (%)": [round(confidence.get(key, 0.0) * 100) for key in FIELD_LABELS]},
                    index=list(FIELD_LABELS.values()),
                )
                st.bar_chart(chart)
            else:
                st.caption("Pas encore de données d'extraction.")

    st.subheader("Dernières factures")
    st.dataframe(invoices_dataframe(recent), hide_index=True, column_config=INVOICE_COLUMNS)
    updated = local_time(datetime.now(timezone.utc), "%H:%M:%S")
    st.caption(f"Actualisation automatique toutes les 5 s · mis à jour à {updated}")


show_flash()
st.title("Tableau de bord")
st.caption("Vue d'ensemble du traitement des factures")
render_dashboard()