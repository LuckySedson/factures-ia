import streamlit as st

from ui.shared import (
    INVOICE_COLUMNS,
    fetch_invoices,
    invoices_dataframe,
    open_review,
    show_flash,
)

FILTERS = {
    "Toutes": None,
    "Validées": ["validee_auto", "validee_manuelle"],
    "À traiter": ["a_verifier", "doublon_suspect"],
    "Rejetées": ["rejetee"],
}

show_flash()
st.title("Historique")
st.caption("Toutes les factures, avec leur statut.")

top = st.columns([3, 4])
choice = top[0].segmented_control(
    "Statut", list(FILTERS), default="Toutes", label_visibility="collapsed"
)
search = top[1].text_input(
    "Recherche",
    placeholder="Fournisseur, numéro ou nom de fichier",
    label_visibility="collapsed",
)

rows = fetch_invoices(FILTERS.get(choice or "Toutes"), search or None, False, 500)
if not rows:
    st.info("Aucune facture ne correspond.", icon=":material/search_off:")
    st.stop()

table = invoices_dataframe(rows)
event = st.dataframe(
    table,
    hide_index=True,
    on_select="rerun",
    selection_mode="single-row",
    column_config=INVOICE_COLUMNS,
    key="history_table",
)

actions = st.columns([2, 2, 6])
selected = event.selection.rows
if actions[0].button(
    "Ouvrir", icon=":material/open_in_new:", type="primary", disabled=not selected
):
    open_review(rows[selected[0]].facture_id)
    st.switch_page("app_pages/queue.py")
actions[1].download_button(
    "Exporter CSV",
    table.to_csv(index=False).encode("utf-8-sig"),
    "factures.csv",
    "text/csv",
    icon=":material/download:",
)