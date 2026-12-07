from datetime import datetime, timedelta

import altair as alt
import pandas as pd

from app.services.formatting import to_local

STATUS_COLORS = {
    "en_attente": "#94A3B8",
    "a_verifier": "#F59E0B",
    "doublon_suspect": "#EF4444",
    "validee_auto": "#10B981",
    "validee_manuelle": "#3B82F6",
    "rejetee": "#64748B",
}
STEP_LABELS = {
    "RECEPTION": "Réception",
    "OCR": "OCR",
    "EXTRACTION_REGEX": "Extraction",
    "EXTRACTION_LLM": "Extraction",
    "VERIFICATION_METIER": "Contrôles",
}
STEP_ORDER = ["Réception", "OCR", "Extraction", "Contrôles"]
STEP_COLORS = {
    "Réception": "#6366F1",
    "OCR": "#06B6D4",
    "Extraction": "#8B5CF6",
    "Contrôles": "#F59E0B",
}
CONFIDENCE_SCALE = alt.Scale(
    domain=[50, 80, 100], range=["#EF4444", "#F59E0B", "#10B981"], clamp=True
)
TEXT_COLOR = "#0F172A"


def status_frame(counts: dict[str, int], labels: dict[str, str]) -> pd.DataFrame:
    rows = [
        {"Statut": labels[key], "Factures": counts[key], "Couleur": STATUS_COLORS[key]}
        for key in labels
        if counts.get(key, 0) > 0
    ]
    return pd.DataFrame(rows, columns=["Statut", "Factures", "Couleur"])


def day_labels(days: int, tz_name: str, now: datetime) -> list[str]:
    today = to_local(now, tz_name).date()
    return [(today - timedelta(days=offset)).strftime("%d/%m") for offset in range(days - 1, -1, -1)]


def activity_frame(
    stamps: list[tuple[datetime, str]],
    labels: dict[str, str],
    days: int,
    tz_name: str,
    now: datetime,
) -> pd.DataFrame:
    window = day_labels(days, tz_name, now)
    counts: dict[tuple[str, str], int] = {}
    for created, statut in stamps:
        day = to_local(created, tz_name).strftime("%d/%m")
        if day in window and statut in labels:
            counts[(day, statut)] = counts.get((day, statut), 0) + 1
    rows = [
        {"Jour": day, "Statut": labels[statut], "Factures": n, "Couleur": STATUS_COLORS[statut]}
        for (day, statut), n in counts.items()
    ]
    return pd.DataFrame(rows, columns=["Jour", "Statut", "Factures", "Couleur"])


def confidence_frame(confidence: dict[str, float], labels: dict[str, str]) -> pd.DataFrame:
    rows = [
        {"Champ": label, "Confiance": round(confidence[key] * 100)}
        for key, label in labels.items()
        if key in confidence
    ]
    return pd.DataFrame(rows, columns=["Champ", "Confiance"])


def step_frame(rows: list[dict]) -> pd.DataFrame:
    totals: dict[str, list[float]] = {}
    for row in rows:
        label = STEP_LABELS.get(row["etape"])
        if label is None:
            continue
        count = int(row["n"])
        entry = totals.setdefault(label, [0.0, 0])
        entry[0] += float(row["moyenne"]) * count
        entry[1] += count
    data = [
        {"Etape": label, "Duree": round(totals[label][0] / totals[label][1])}
        for label in STEP_ORDER
        if label in totals and totals[label][1]
    ]
    return pd.DataFrame(data, columns=["Etape", "Duree"])


def _style(chart: alt.Chart) -> alt.Chart:
    return chart.configure_view(strokeWidth=0).configure_axis(
        domain=False, ticks=False, gridColor="#E2E8F0", labelColor="#475569"
    )


def status_donut(frame: pd.DataFrame) -> alt.Chart:
    total = int(frame["Factures"].sum())
    arcs = (
        alt.Chart(frame)
        .mark_arc(innerRadius=62, outerRadius=105, cornerRadius=5, padAngle=0.02)
        .encode(
            theta=alt.Theta("Factures:Q"),
            color=alt.Color(
                "Statut:N",
                scale=alt.Scale(domain=frame["Statut"].tolist(), range=frame["Couleur"].tolist()),
                legend=alt.Legend(orient="bottom", title=None, columns=3),
            ),
            tooltip=["Statut:N", "Factures:Q"],
        )
    )
    center = (
        alt.Chart(pd.DataFrame({"total": [str(total)]}))
        .mark_text(size=32, fontWeight="bold", color=TEXT_COLOR)
        .encode(text="total:N")
    )
    return _style((arcs + center).properties(width="container", height=290))


def activity_bars(frame: pd.DataFrame, order: list[str]) -> alt.Chart:
    pairs = frame[["Statut", "Couleur"]].drop_duplicates()
    chart = (
        alt.Chart(frame)
        .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5, size=28)
        .encode(
            x=alt.X("Jour:N", sort=order, title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("Factures:Q", title=None, axis=alt.Axis(tickMinStep=1)),
            color=alt.Color(
                "Statut:N",
                scale=alt.Scale(domain=pairs["Statut"].tolist(), range=pairs["Couleur"].tolist()),
                legend=alt.Legend(orient="bottom", title=None, columns=3),
            ),
            tooltip=["Jour:N", "Statut:N", "Factures:Q"],
        )
    )
    return _style(chart.properties(width="container", height=290))


def confidence_bars(frame: pd.DataFrame) -> alt.Chart:
    base = alt.Chart(frame).encode(y=alt.Y("Champ:N", sort=None, title=None))
    bars = base.mark_bar(cornerRadiusEnd=6, size=24).encode(
        x=alt.X(
            "Confiance:Q",
            scale=alt.Scale(domain=[0, 100]),
            title=None,
            axis=alt.Axis(labelExpr="datum.value + ' %'"),
        ),
        color=alt.Color("Confiance:Q", scale=CONFIDENCE_SCALE, legend=None),
        tooltip=["Champ:N", alt.Tooltip("Confiance:Q", title="Confiance (%)", format=".0f")],
    )
    labels = base.mark_text(align="left", dx=6, fontWeight="bold", color=TEXT_COLOR).encode(
        x="Confiance:Q", text=alt.Text("Confiance:Q", format=".0f")
    )
    return _style((bars + labels).properties(width="container", height=290))


def step_bars(frame: pd.DataFrame) -> alt.Chart:
    base = alt.Chart(frame).encode(y=alt.Y("Etape:N", sort=STEP_ORDER, title=None))
    bars = base.mark_bar(cornerRadiusEnd=6, size=26).encode(
        x=alt.X("Duree:Q", title="Durée moyenne (ms)"),
        color=alt.Color(
            "Etape:N",
            scale=alt.Scale(domain=list(STEP_COLORS), range=list(STEP_COLORS.values())),
            legend=None,
        ),
        tooltip=[
            alt.Tooltip("Etape:N", title="Étape"),
            alt.Tooltip("Duree:Q", title="Durée (ms)", format=",.0f"),
        ],
    )
    labels = base.mark_text(align="left", dx=6, fontWeight="bold", color=TEXT_COLOR).encode(
        x="Duree:Q", text=alt.Text("Duree:Q", format=",.0f")
    )
    return _style((bars + labels).properties(width="container", height=290))