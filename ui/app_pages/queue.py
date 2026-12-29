from datetime import datetime, timezone

import streamlit as st

from app.services.control_service import LOCKED_STATUSES
from app.services.corrections import FormValues, canonical_values, parse_form
from app.services.errors import (
    CorrectionError,
    DocumentNotFoundError,
    FactureLockedError,
)
from app.services.formatting import format_amount, format_date, format_number
from ui.shared import (
    INVOICE_COLUMNS,
    STATUS_META,
    DecisionError,
    advance,
    close_review,
    document_path,
    fetch_invoices,
    invoices_dataframe,
    live_check,
    live_search,
    load_review,
    local_time,
    open_review,
    render_page_header,
    render_preview,
    save_corrections,
    show_flash,
    skip_review,
    status_badge,
    submit_decision,
)

PENDING = ["a_verifier", "doublon_suspect"]
FILTERS = {
    "Toutes": PENDING,
    "À vérifier": ["a_verifier"],
    "Doublons suspects": ["doublon_suspect"],
}
ANOMALY_LABELS = {
    "champ_manquant": "Champs manquants",
    "incoherence_montant": "Montants incohérents",
    "faible_confiance": "Lecture peu fiable",
    "doublon_metier": "Doublon probable",
}
ESSENTIAL = {
    "fournisseur": "le fournisseur",
    "numero_facture": "le numéro de facture",
    "date_facture": "la date",
    "montant_ttc": "le montant TTC",
}


@st.dialog("Rejeter cette facture ?")
def reject_dialog(facture_id: int, document_id: int) -> None:
    st.write(
        "La facture sera marquée comme rejetée en base (le fichier reste archivé dans son dossier "
        "d'origine) et ne pourra plus être modifiée."
    )
    reason = st.text_area("Motif (facultatif)", placeholder="Ex. document illisible, écart TTC…")
    cancel, confirm = st.columns(2)
    if cancel.button("Annuler", width="stretch"):
        st.rerun()
    if confirm.button("Confirmer le rejet", type="primary", width="stretch"):
        try:
            submit_decision(document_id, "rejeter", reason)
        except DecisionError as exc:
            st.error(str(exc))
            return
        st.session_state["flash"] = ("Facture rejetée", ":material/cancel:")
        advance(facture_id)


def confidence_caption(champ) -> str:
    if champ.valeur_corrigee is not None:
        return ":blue[Corrigé manuellement]"
    if champ.valeur_extraite is None:
        return ":red[Non trouvé]"
    confidence = champ.confiance or 0.0
    color = "green" if confidence >= 0.8 else "orange" if confidence >= 0.5 else "red"
    return f":{color}[Confiance {confidence:.0%} · {champ.methode}]"


@st.fragment(run_every="5s")
def render_queue() -> None:
    with st.container(border=True):
        top = st.columns([3, 4])
        choice = top[0].segmented_control(
            "Filtre",
            list(FILTERS),
            default="Toutes",
            label_visibility="collapsed",
            key="queue_filter",
        )
        with top[1]:
            search = live_search(
                "Recherche",
                "Rechercher par fournisseur, numéro ou nom de fichier",
                "queue_search",
            )

        rows = fetch_invoices(FILTERS.get(choice or "Toutes", PENDING), search or None, True)
        st.session_state["queue_ids"] = [row.facture_id for row in rows]
        st.session_state["done_ids"] = set()

        if not rows:
            if search:
                st.info("Aucune facture ne correspond à la recherche.", icon=":material/search_off:")
            else:
                st.success("Rien à traiter pour le moment.", icon=":material/task_alt:")
            return

        version = st.session_state.get("table_version", 0)
        event = st.dataframe(
            invoices_dataframe(rows),
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            column_config=INVOICE_COLUMNS,
            key=f"queue_table_{version}",
            width="stretch",
        )
        updated = local_time(datetime.now(timezone.utc), "%H:%M:%S")
        st.caption(
            f"{len(rows)} facture(s) · sélectionnez une ligne pour l'ouvrir · "
            f"actualisation automatique, mis à jour à {updated}"
        )
        selected = event.selection.rows
        if selected:
            open_review(rows[selected[0]].facture_id)
            st.rerun()


def render_anomaly(anomaly, data) -> None:
    label = ANOMALY_LABELS.get(anomaly.type_anomalie, anomaly.type_anomalie)
    if anomaly.type_anomalie == "doublon_metier":
        message = data.duplicate_messages.get(
            anomaly.id, "Cette facture ressemble à une facture déjà enregistrée."
        )
        st.error(f"**{label}.** {message}", icon=":material/content_copy:")
        linked = data.linked.get(anomaly.facture_liee_id)
        if linked:
            meta = STATUS_META.get(linked.statut, (linked.statut,))
            st.caption(
                f"Facture existante (ID #{anomaly.facture_liee_id}) : "
                f"{format_amount(linked.montant_ttc, linked.devise)} · "
                f"{format_date(linked.date_facture) or '—'} · statut : {meta[0]}"
            )
    else:
        st.warning(f"**{label}.** {anomaly.details}", icon=":material/warning:")


def render_review(facture_id: int) -> None:
    try:
        data = load_review(facture_id)
    except DocumentNotFoundError:
        st.warning("Cette facture n'existe plus.")
        st.button("Retour à la file", on_click=close_review)
        return

    facture, document = data.facture, data.document
    locked = facture.statut in LOCKED_STATUSES
    score = min(max(facture.score_confiance or 0.0, 0.0), 1.0)
    unit = "Ar" if facture.devise == "MGA" else facture.devise

    with st.container(border=True):
        top = st.columns([2, 6, 3], vertical_alignment="center")
        top[0].button("Retour", icon=":material/arrow_back:", on_click=close_review)
        top[1].markdown(f"### {facture.numero_facture or 'Facture sans numéro'}")
        top[2].progress(score, text=f"Confiance globale {score:.0%}")
        st.markdown(
            f"{status_badge(facture.statut)} &nbsp; `{document.nom_fichier_original}` · "
            f"reçue le {local_time(document.created_at, '%d/%m/%Y à %H:%M')}"
        )

    left, right = st.columns([5, 6], gap="large")

    with left:
        with st.container(border=True):
            preview_tab, text_tab = st.tabs(["Aperçu du document", "Texte OCR"])
            with preview_tab:
                render_preview(document_path(document), document.type_document, str(facture_id))
            with text_tab:
                st.code(document.texte_ocr or "Aucun texte OCR disponible.", language=None)

    validate = draft = reject = False
    with right:
        with st.container(border=True):
            for anomaly in [a for a in data.anomalies if not a.resolue]:
                render_anomaly(anomaly, data)
            if locked:
                st.info("Cette facture est déjà traitée : lecture seule.", icon=":material/lock:")

            initial = {
                "fournisseur": data.fournisseur or "",
                "numero_facture": facture.numero_facture or "",
                "date_facture": format_date(facture.date_facture),
                "montant_ht": format_number(facture.montant_ht),
                "tva": format_number(facture.tva),
                "montant_ttc": format_number(facture.montant_ttc),
            }

            def field(container, label: str, name: str) -> str:
                value = container.text_input(
                    label,
                    value=initial[name],
                    key=f"rv{facture_id}_{name}",
                    disabled=locked,
                )
                champ = data.champs.get(name)
                if champ is not None:
                    container.caption(confidence_caption(champ))
                return value

            supplier = field(st, "Fournisseur", "fournisseur")
            row = st.columns(2)
            number = field(row[0], "N° de facture", "numero_facture")
            date_text = field(row[1], "Date (JJ/MM/AAAA)", "date_facture")
            row = st.columns(3)
            ht = field(row[0], f"Montant HT ({unit})", "montant_ht")
            tva = field(row[1], f"TVA ({unit})", "tva")
            ttc = field(row[2], f"Montant TTC ({unit})", "montant_ttc")

            values = FormValues(supplier, number, date_text, ht, tva, ttc)
            parsed, errors = parse_form(values)
            missing: list[str] = []
            acknowledged = True

            if errors:
                for _, message in errors.items():
                    st.error(f"{message.capitalize()}.", icon=":material/error:")
            else:
                decision = live_check(facture_id, parsed)
                kinds = {item.type_anomalie for item in decision.anomalies}
                canonical = canonical_values(parsed)
                missing = [text for name, text in ESSENTIAL.items() if canonical[name] is None]
                with st.container(border=True):
                    st.markdown("**Contrôles en direct**")
                    for label, ok in (
                        ("Champs complets", "champ_manquant" not in kinds),
                        ("Montants cohérents (HT + TVA = TTC)", "incoherence_montant" not in kinds),
                        ("Aucun doublon détecté", "doublon_metier" not in kinds),
                    ):
                        st.markdown(f"{'✅' if ok else '⚠️'} {label}")
                    if "faible_confiance" in kinds:
                        st.caption(
                            "ℹ️ Certains champs ont une lecture peu fiable : vérifiez-les visuellement."
                        )
                blocking = [a for a in decision.anomalies if a.type_anomalie != "faible_confiance"]
                if blocking and not locked:
                    acknowledged = st.checkbox(
                        "J'ai vérifié les alertes et je confirme la validation",
                        key=f"ack{facture_id}",
                    )

            can_validate = not locked and not errors and not missing and acknowledged
            buttons = st.columns(4)
            validate = buttons[0].button(
                "Valider",
                type="primary",
                icon=":material/check:",
                disabled=not can_validate,
                width="stretch",
                key=f"validate{facture_id}",
            )
            draft = buttons[1].button(
                "Enregistrer",
                icon=":material/save:",
                disabled=locked or bool(errors),
                width="stretch",
                key=f"draft{facture_id}",
            )
            reject = buttons[2].button(
                "Rejeter",
                icon=":material/close:",
                disabled=locked,
                width="stretch",
                key=f"reject{facture_id}",
            )
            buttons[3].button(
                "Passer",
                icon=":material/skip_next:",
                width="stretch",
                on_click=skip_review,
                args=(facture_id,),
                key=f"skip{facture_id}",
            )
            if missing and not locked and not errors:
                st.caption("Pour valider, renseignez " + ", ".join(missing) + ".")

    if validate:
        with st.spinner("Validation en cours…"):
            try:
                save_corrections(facture_id, values)
                submit_decision(document.id, "valider")
            except (CorrectionError, FactureLockedError, DocumentNotFoundError, DecisionError) as exc:
                st.error(str(exc), icon=":material/error:")
                return
        st.session_state["flash"] = ("Facture validée", ":material/check_circle:")
        advance(facture_id)
    elif draft:
        try:
            save_corrections(facture_id, values)
        except (CorrectionError, FactureLockedError, DocumentNotFoundError) as exc:
            st.error(str(exc), icon=":material/error:")
            return
        st.session_state["flash"] = ("Corrections enregistrées", ":material/save:")
        st.rerun()
    elif reject:
        reject_dialog(facture_id, document.id)


show_flash()
review_id = st.session_state.get("review_id")
if review_id is not None:
    render_review(review_id)
else:
    render_page_header(
        "Factures à traiter",
        "Vérifiez, corrigez puis validez ou rejetez chaque facture.",
    )
    render_queue()