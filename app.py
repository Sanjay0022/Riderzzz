"""
RideFlow Analytics — Rideshare Operations Dashboard
A custom-branded Streamlit dashboard for exploring trip, fare, and rider data.
"""

import os

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Resolve data.csv relative to this script's own folder, not the process's
# working directory — this is what prevents "FileNotFoundError: data.csv"
# on Streamlit Cloud when the app is launched from a different cwd.
APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(APP_DIR, "data.csv")

# ──────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ──────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="RideFlow Analytics",
    page_icon="🚕",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────────────────────────────────
# DATA LOADING
# ──────────────────────────────────────────────────────────────────────────
@st.cache_data
def load_data(path: str = DATA_PATH) -> pd.DataFrame:
    if not os.path.exists(path):
        st.error(
            f"Couldn't find `data.csv` at `{path}`. "
            "Make sure data.csv is committed to the same folder as app.py in your repo."
        )
        st.stop()
    df = pd.read_csv(path, parse_dates=["date"])
    df["revenue"] = df["fare"]
    df["week"] = df["date"].dt.to_period("W").apply(lambda p: p.start_time)
    df["dow"] = df["date"].dt.day_name()
    df["payment_method"] = df["payment_method"].replace(
        {"cc": "card", "credit card": "card", "swiftwallet": "wallet"}
    )
    return df


df_raw = load_data()

# ──────────────────────────────────────────────────────────────────────────
# REUSABLE COLOR MAP — auto-generated from the data's product/category column
# ──────────────────────────────────────────────────────────────────────────
PRODUCT_COL = "trip_type"

# A distinctive, non-default palette (no Plotly/Streamlit stock colors)
_PALETTE = [
    "#FF6B6B",  # coral red
    "#4ECDC4",  # teal
    "#FFD166",  # amber
    "#A78BFA",  # violet
    "#5EEAD4",  # aqua
    "#F472B6",  # pink
    "#60A5FA",  # blue
    "#FB923C",  # orange
]


def build_color_map(series: pd.Series, palette: list[str]) -> dict:
    """Assigns a fixed color to every unique value in `series`, cycling
    through `palette` if there are more categories than colors, so the
    dashboard adapts automatically if the dataset changes."""
    uniques = sorted(series.dropna().unique().tolist())
    return {val: palette[i % len(palette)] for i, val in enumerate(uniques)}


color_map = build_color_map(df_raw[PRODUCT_COL], _PALETTE)

# Secondary color maps for other dimensions (reuse same palette logic)
zone_color_map = build_color_map(df_raw["city_zone"], _PALETTE[::-1])
segment_color_map = build_color_map(df_raw["rider_segment"], _PALETTE[2:] + _PALETTE[:2])

ACCENT = "#FF6B6B"
ACCENT2 = "#4ECDC4"

# ──────────────────────────────────────────────────────────────────────────
# THEME TOGGLE (affects chart template + custom CSS accents)
# ──────────────────────────────────────────────────────────────────────────
if "theme_mode" not in st.session_state:
    st.session_state.theme_mode = "Dark"

with st.sidebar:
    st.session_state.theme_mode = st.radio(
        "🎨 Chart theme", ["Dark", "Light"],
        index=0 if st.session_state.theme_mode == "Dark" else 1,
        horizontal=True,
    )

IS_DARK = st.session_state.theme_mode == "Dark"
PLOTLY_TEMPLATE = "plotly_dark" if IS_DARK else "plotly_white"
PAPER_BG = "rgba(0,0,0,0)"
FONT_COLOR = "#E8E9ED" if IS_DARK else "#1A1D27"
CARD_BG = "linear-gradient(135deg, #1A1D27 0%, #23273a 100%)" if IS_DARK else "linear-gradient(135deg, #ffffff 0%, #f2f3f7 100%)"
CARD_BORDER = "#2E3346" if IS_DARK else "#E2E4EC"
CARD_TEXT = "#E8E9ED" if IS_DARK else "#1A1D27"

# ──────────────────────────────────────────────────────────────────────────
# CUSTOM CSS — header, metric cards, tab styling
# ──────────────────────────────────────────────────────────────────────────
st.markdown(
    f"""
    <style>
        .rf-header {{
            display: flex;
            align-items: center;
            gap: 16px;
            padding: 22px 28px;
            border-radius: 16px;
            margin-bottom: 22px;
            background: linear-gradient(120deg, #FF6B6B 0%, #FFD166 45%, #4ECDC4 100%);
            box-shadow: 0 8px 24px rgba(255,107,107,0.25);
        }}
        .rf-logo {{
            font-size: 34px;
            background: rgba(255,255,255,0.22);
            border-radius: 12px;
            padding: 6px 12px;
        }}
        .rf-title {{
            color: #ffffff;
            font-size: 28px;
            font-weight: 800;
            letter-spacing: -0.5px;
            margin: 0;
            text-shadow: 0 2px 6px rgba(0,0,0,0.15);
        }}
        .rf-subtitle {{
            color: rgba(255,255,255,0.92);
            font-size: 14px;
            margin: 0;
            font-weight: 500;
        }}
        div[data-testid="stMetric"] {{
            background: {CARD_BG};
            border: 1px solid {CARD_BORDER};
            padding: 16px 18px 10px 18px;
            border-radius: 14px;
            box-shadow: 0 4px 14px rgba(0,0,0,0.12);
        }}
        div[data-testid="stMetric"] label {{
            color: {CARD_TEXT} !important;
            opacity: 0.75;
            font-weight: 600;
        }}
        div[data-testid="stMetricValue"] {{
            color: {CARD_TEXT} !important;
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 6px;
        }}
        .stTabs [data-baseweb="tab"] {{
            border-radius: 10px 10px 0 0;
            padding: 8px 18px;
            font-weight: 600;
        }}
        .stTabs [aria-selected="true"] {{
            background: linear-gradient(120deg, {ACCENT}, {ACCENT2}) !important;
            color: white !important;
        }}
    </style>
    <div class="rf-header">
        <div class="rf-logo">🚕</div>
        <div>
            <p class="rf-title">RideFlow Analytics</p>
            <p class="rf-subtitle">Q1 2025 Trip Operations &nbsp;•&nbsp; Live dataset: {len(df_raw):,} trips</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ──────────────────────────────────────────────────────────────────────────
# SIDEBAR FILTERS (apply globally → gives charts click-to-filter-like behavior)
# ──────────────────────────────────────────────────────────────────────────
st.sidebar.markdown("### 🔎 Filters")

date_min, date_max = df_raw["date"].min().date(), df_raw["date"].max().date()
date_range = st.sidebar.date_input(
    "Date range", value=(date_min, date_max), min_value=date_min, max_value=date_max
)

zones = st.sidebar.multiselect(
    "City zone", sorted(df_raw["city_zone"].unique()), default=sorted(df_raw["city_zone"].unique())
)
types = st.sidebar.multiselect(
    "Trip type", sorted(df_raw[PRODUCT_COL].unique()), default=sorted(df_raw[PRODUCT_COL].unique())
)
segments = st.sidebar.multiselect(
    "Rider segment", sorted(df_raw["rider_segment"].unique()), default=sorted(df_raw["rider_segment"].unique())
)

if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = date_min, date_max

df = df_raw[
    (df_raw["date"].dt.date >= start_date)
    & (df_raw["date"].dt.date <= end_date)
    & (df_raw["city_zone"].isin(zones))
    & (df_raw[PRODUCT_COL].isin(types))
    & (df_raw["rider_segment"].isin(segments))
].copy()

st.sidebar.markdown(f"**{len(df):,}** trips match your filters")

if df.empty:
    st.warning("No trips match the current filters — adjust them in the sidebar.")
    st.stop()

# Helper: split filtered range in half to compute deltas
mid_point = start_date + (end_date - start_date) / 2
first_half = df[df["date"].dt.date <= mid_point]
second_half = df[df["date"].dt.date > mid_point]


def pct_delta(new: float, old: float) -> str:
    if old == 0:
        return "0%"
    change = (new - old) / old * 100
    return f"{change:+.1f}%"


def style_fig(fig: go.Figure, title: str | None = None) -> go.Figure:
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        paper_bgcolor=PAPER_BG,
        plot_bgcolor=PAPER_BG,
        font=dict(color=FONT_COLOR, family="sans-serif"),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
        margin=dict(t=50, b=10, l=10, r=10),
    )
    if title:
        fig.update_layout(title=dict(text=title, font=dict(size=17)))
    return fig


# ──────────────────────────────────────────────────────────────────────────
# TABS
# ──────────────────────────────────────────────────────────────────────────
tab_overview, tab_trends, tab_compare, tab_raw = st.tabs(
    ["📊 Overview", "📈 Trends", "🆚 Product Comparison", "🗂️ Raw Data"]
)

# ═══════════════════════════════ OVERVIEW ═══════════════════════════════
with tab_overview:
    c1, c2, c3, c4 = st.columns(4)

    total_trips_new = len(second_half) if not second_half.empty else len(df)
    total_trips_old = len(first_half) if not first_half.empty else len(df)
    c1.metric(
        "Total Trips",
        f"{len(df):,}",
        pct_delta(len(second_half), len(first_half)) if not first_half.empty else None,
    )

    c2.metric(
        "Total Revenue",
        f"${df['revenue'].sum():,.0f}",
        pct_delta(second_half["revenue"].sum(), first_half["revenue"].sum()) if not first_half.empty else None,
    )

    c3.metric(
        "Avg Fare",
        f"${df['fare'].mean():,.2f}",
        pct_delta(second_half["fare"].mean() if not second_half.empty else 0,
                   first_half["fare"].mean() if not first_half.empty else 1) if not first_half.empty else None,
    )

    c4.metric(
        "Avg Rating",
        f"{df['rating'].mean():.2f} ★",
        pct_delta(second_half["rating"].mean() if not second_half.empty else 0,
                   first_half["rating"].mean() if not first_half.empty else 1) if not first_half.empty else None,
    )

    st.markdown("###")
    col_left, col_right = st.columns([1.3, 1])

    with col_left:
        breakdown = df.groupby(["city_zone", PRODUCT_COL], as_index=False)["revenue"].sum()
        fig_tree = px.treemap(
            breakdown,
            path=["city_zone", PRODUCT_COL],
            values="revenue",
            color=PRODUCT_COL,
            color_discrete_map=color_map,
            hover_data={"revenue": ":.2f"},
        )
        fig_tree.update_traces(
            hovertemplate="<b>%{label}</b><br>Revenue: $%{value:,.0f}<extra></extra>",
            textfont=dict(size=13),
        )
        st.plotly_chart(style_fig(fig_tree, "Revenue by Zone → Trip Type"), use_container_width=True)

    with col_right:
        share = df.groupby(PRODUCT_COL, as_index=False)["trip_id"].count().rename(columns={"trip_id": "trips"})
        fig_donut = px.pie(
            share, names=PRODUCT_COL, values="trips", hole=0.55,
            color=PRODUCT_COL, color_discrete_map=color_map,
        )
        fig_donut.update_traces(
            hovertemplate="<b>%{label}</b><br>%{value:,} trips (%{percent})<extra></extra>",
            textinfo="percent",
        )
        st.plotly_chart(style_fig(fig_donut, "Share of Trips by Type"), use_container_width=True)

# ═══════════════════════════════ TRENDS ═══════════════════════════════
with tab_trends:
    daily = df.groupby(["date", PRODUCT_COL], as_index=False).agg(
        trips=("trip_id", "count"), revenue=("revenue", "sum")
    )

    metric_choice = st.radio("Metric", ["trips", "revenue"], horizontal=True, key="trend_metric")

    fig_line = px.line(
        daily, x="date", y=metric_choice, color=PRODUCT_COL,
        color_discrete_map=color_map, markers=False,
    )
    fig_line.update_traces(
        hovertemplate="<b>%{fullData.name}</b><br>%{x|%b %d}: %{y:,.0f}<extra></extra>",
        line=dict(width=2.5),
    )
    st.plotly_chart(style_fig(fig_line, f"Daily {metric_choice.title()} by Trip Type"), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        hourly = df.groupby(["hour", PRODUCT_COL], as_index=False)["trip_id"].count().rename(columns={"trip_id": "trips"})
        fig_hour = px.area(
            hourly, x="hour", y="trips", color=PRODUCT_COL,
            color_discrete_map=color_map,
        )
        fig_hour.update_traces(hovertemplate="Hour %{x}:00<br>%{y:,} trips<extra></extra>")
        st.plotly_chart(style_fig(fig_hour, "Trips by Hour of Day"), use_container_width=True)

    with c2:
        dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        dow = df.groupby(["dow", PRODUCT_COL], as_index=False)["trip_id"].count().rename(columns={"trip_id": "trips"})
        fig_dow = px.bar(
            dow, x="dow", y="trips", color=PRODUCT_COL,
            color_discrete_map=color_map, category_orders={"dow": dow_order}, barmode="stack",
        )
        fig_dow.update_traces(hovertemplate="<b>%{fullData.name}</b><br>%{x}: %{y:,} trips<extra></extra>")
        st.plotly_chart(style_fig(fig_dow, "Trips by Day of Week"), use_container_width=True)

# ═══════════════════════════════ PRODUCT COMPARISON ═══════════════════════════════
with tab_compare:
    agg = df.groupby(PRODUCT_COL).agg(
        avg_fare=("fare", "mean"),
        avg_distance=("distance_km", "mean"),
        avg_duration=("duration_min", "mean"),
        avg_rating=("rating", "mean"),
        trips=("trip_id", "count"),
    ).reset_index()

    metric_pick = st.selectbox(
        "Compare by metric",
        ["avg_fare", "avg_distance", "avg_duration", "avg_rating", "trips"],
        format_func=lambda x: x.replace("_", " ").title(),
    )

    fig_bar = px.bar(
        agg.sort_values(metric_pick, ascending=False),
        x=PRODUCT_COL, y=metric_pick, color=PRODUCT_COL,
        color_discrete_map=color_map, text_auto=".2f",
    )
    fig_bar.update_traces(
        hovertemplate="<b>%{x}</b><br>" + metric_pick.replace("_", " ") + ": %{y:.2f}<extra></extra>",
    )
    st.plotly_chart(style_fig(fig_bar, f"{metric_pick.replace('_',' ').title()} by Trip Type"), use_container_width=True)

    c1, c2 = st.columns(2)
    with c1:
        zone_type = df.groupby(["city_zone", PRODUCT_COL], as_index=False)["fare"].mean()
        fig_grouped = px.bar(
            zone_type, x="city_zone", y="fare", color=PRODUCT_COL,
            color_discrete_map=color_map, barmode="group",
        )
        fig_grouped.update_traces(hovertemplate="<b>%{fullData.name}</b><br>%{x}: $%{y:.2f} avg fare<extra></extra>")
        fig_grouped.update_xaxes(tickangle=-30)
        st.plotly_chart(style_fig(fig_grouped, "Avg Fare by Zone & Type"), use_container_width=True)

    with c2:
        sun = df.groupby([PRODUCT_COL, "rider_segment"], as_index=False)["trip_id"].count().rename(columns={"trip_id": "trips"})
        fig_sun = px.sunburst(
            sun, path=[PRODUCT_COL, "rider_segment"], values="trips",
            color=PRODUCT_COL, color_discrete_map=color_map,
        )
        fig_sun.update_traces(hovertemplate="<b>%{label}</b><br>%{value:,} trips<extra></extra>")
        st.plotly_chart(style_fig(fig_sun, "Trip Type → Rider Segment"), use_container_width=True)

# ═══════════════════════════════ RAW DATA ═══════════════════════════════
with tab_raw:
    st.markdown(f"Showing **{len(df):,}** of **{len(df_raw):,}** total trips (filtered)")
    st.dataframe(
        df.drop(columns=["revenue", "week", "dow"]).sort_values("date", ascending=False),
        use_container_width=True,
        height=520,
    )
    st.download_button(
        "⬇️ Download filtered data as CSV",
        data=df.drop(columns=["revenue", "week", "dow"]).to_csv(index=False).encode("utf-8"),
        file_name="rideflow_filtered.csv",
        mime="text/csv",
    )
