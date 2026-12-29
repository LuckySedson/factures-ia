from datetime import datetime, timezone

import streamlit as st

from app.config import get_settings
from ui import charts
from ui.shared import (
    ACTIVITY_DAYS,
    FIELD_LABELS,
    INVOICE_COLUMNS,
    STATUS_META,
    fetch_overview,
    invoices_dataframe,
    local_time,
    render_page_header,
    show_flash,
)

STATUS_LABELS = {key: meta[0] for key, meta in STATUS_META.items()}


@st.fragment(run_every="5s")
def render_dashboard() -> None:
    counts, kpis, confidence, recent, stamps, steps = fetch_overview()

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

    now = datetime.now(timezone.utc)
    tz = get_settings().timezone

    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            st.markdown("#### Répartition par statut")
            frame = charts.status_frame(counts, STATUS_LABELS)
            if frame.empty:
                st.caption("Aucune donnée.")
            else:
                st.altair_chart(charts.status_donut(frame))
    with right:
        with st.container(border=True):
            st.markdown(f"#### Activité des {ACTIVITY_DAYS} derniers jours")
            activity = charts.activity_frame(stamps, STATUS_LABELS, ACTIVITY_DAYS, tz, now)
            if activity.empty:
                st.caption("Aucune facture reçue sur la période.")
            else:
                order = charts.day_labels(ACTIVITY_DAYS, tz, now)
                st.altair_chart(charts.activity_bars(activity, order))

    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            st.markdown("#### Confiance moyenne par champ")
            frame = charts.confidence_frame(confidence, FIELD_LABELS)
            if frame.empty:
                st.caption("Pas encore de données d'extraction.")
            else:
                st.altair_chart(charts.confidence_bars(frame))
    with right:
        with st.container(border=True):
            st.markdown("#### Temps moyen par étape")
            frame = charts.step_frame(steps)
            if frame.empty:
                st.caption("Pas encore de mesures de durée.")
            else:
                st.altair_chart(charts.step_bars(frame))

    with st.container(border=True):
        st.markdown("#### Dernières factures")
        st.dataframe(
            invoices_dataframe(recent),
            hide_index=True,
            column_config=INVOICE_COLUMNS,
            width="stretch",
        )
    updated = local_time(now, "%H:%M:%S")
    st.caption(f"Actualisation automatique toutes les 5 s · mis à jour à {updated}")


show_flash()
render_page_header(
    "Tableau de bord",
    "Vue d'ensemble du traitement des factures",
    "Les doublons exacts (hash SHA-256) sont archivés dans <code>doublons/</code> ; "
    "les alertes de revue concernent les anomalies métier ou doublons suspects.",
)
render_dashboard()