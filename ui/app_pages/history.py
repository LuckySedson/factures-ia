from datetime import datetime, timezone

import streamlit as st

from ui.shared import (
    INVOICE_COLUMNS,
    fetch_invoices,
    invoices_dataframe,
    live_search,
    local_time,
    open_review,
    render_page_header,
    show_flash,
)

FILTERS = {
    "Toutes": None,
    "Validées": ["validee_auto", "validee_manuelle"],
    "À traiter": ["a_verifier", "doublon_suspect"],
    "Rejetées": ["rejetee"],
}


@st.fragment(run_every="10s")
def render_history() -> None:
    with st.container(border=True):
        top = st.columns([3, 4])
        choice = top[0].segmented_control(
            "Statut",
            list(FILTERS),
            default="Toutes",
            label_visibility="collapsed",
            key="history_filter",
        )
        with top[1]:
            search = live_search(
                "Recherche", "Fournisseur, numéro ou nom de fichier", "history_search"
            )

        rows = fetch_invoices(FILTERS.get(choice or "Toutes"), search or None, False, 500)
        if not rows:
            st.info("Aucune facture ne correspond.", icon=":material/search_off:")
            return

        table = invoices_dataframe(rows)
        event = st.dataframe(
            table,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            column_config=INVOICE_COLUMNS,
            key="history_table",
            width="stretch",
        )

        actions = st.columns([2, 2, 6])
        selected = event.selection.rows
        if actions[0].button(
            "Ouvrir", icon=":material/open_in_new:", type="primary", disabled=not selected
        ):
            open_review(rows[selected[0]].facture_id)
            st.session_state["goto_queue"] = True
            st.rerun()
        actions[1].download_button(
            "Exporter CSV",
            table.to_csv(index=False).encode("utf-8-sig"),
            "factures.csv",
            "text/csv",
            icon=":material/download:",
        )
        updated = local_time(datetime.now(timezone.utc), "%H:%M:%S")
        actions[2].caption(f"{len(rows)} facture(s) · mis à jour à {updated}")


show_flash()
if st.session_state.pop("goto_queue", False):
    st.switch_page("app_pages/queue.py")
render_page_header(
    "Historique",
    "Toutes les factures enregistrées en base, avec leur statut et export CSV.",
)
render_history()