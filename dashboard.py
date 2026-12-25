import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st

st.set_page_config(
    page_title="Beijing Air Quality Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

data_file = "main_data.csv"
THRESHOLD_GB3095 = 75.0
NUMERIC_COLS = ["PM2.5", "PM10", "SO2", "NO2", "CO", "O3", "TEMP", "PRES", "DEWP", "RAIN", "WSPM"]
USE_COLS = ["station", "season", *NUMERIC_COLS]
BINS = [0, 35, 75, 150, float("inf")]
CAT_LABELS = ["Sangat Baik", "Sedang", "Tidak Sehat", "Berbahaya"]


@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    # Baca kolom terpakai saja dengan dtype ringan agar cold start dan RAM lebih hemat.
    dtypes = {col: "float32" for col in NUMERIC_COLS}
    dtypes["station"] = "category"
    dtypes["season"] = "category"
    return pd.read_csv(path, usecols=USE_COLS, dtype=dtypes)


@st.cache_data
def compute_aggregates(_df: pd.DataFrame, stations_key: tuple, seasons_key: tuple):
    filtered = _df[_df["station"].isin(stations_key) & _df["season"].isin(seasons_key)]
    if filtered.empty:
        return None

    season_order = [s for s in ["Winter", "Spring", "Summer", "Autumn"] if s in seasons_key]
    pm25_season = filtered.groupby("season", observed=True)["PM2.5"].mean().reindex(season_order).dropna()
    pm25_station = filtered.groupby("station", observed=True)["PM2.5"].mean().sort_values(ascending=True).dropna()

    corr_cols = [c for c in NUMERIC_COLS if c in filtered.columns]
    corr_matrix = filtered[corr_cols].corr()

    wspm_pm25 = None
    if "WSPM" in filtered.columns:
        wspm_bin = pd.cut(filtered["WSPM"], bins=[0, 1, 2, 4, 6, 15], labels=["0-1", "1-2", "2-4", "4-6", ">6"])
        wspm_pm25 = filtered.groupby(wspm_bin, observed=True)["PM2.5"].mean().dropna()

    station_avg = pm25_station.reset_index()
    station_avg.columns = ["Stasiun", "Rata-rata PM2.5 (µg/m³)"]
    station_avg["Rata-rata PM2.5 (µg/m³)"] = station_avg["Rata-rata PM2.5 (µg/m³)"].round(2)
    station_avg["Kategori"] = pd.cut(station_avg["Rata-rata PM2.5 (µg/m³)"], bins=BINS, labels=CAT_LABELS)
    station_avg = station_avg.sort_values("Rata-rata PM2.5 (µg/m³)", ascending=False)

    return {
        "row_count": len(filtered),
        "avg_pm25": float(filtered["PM2.5"].mean()),
        "avg_pm10": float(filtered["PM10"].mean()),
        "avg_co": float(filtered["CO"].mean()),
        "n_stations": int(filtered["station"].nunique()),
        "exceed_pct": float((filtered["PM2.5"] > THRESHOLD_GB3095).mean() * 100),
        "pm25_season": pm25_season,
        "pm25_station": pm25_station,
        "corr_matrix": corr_matrix,
        "wspm_pm25": wspm_pm25,
        "station_avg": station_avg,
    }


with st.sidebar:
    theme_mode = st.radio(
        "Tema tampilan",
        ["Gelap", "Terang"],
        horizontal=True,
        help="Sesuaikan warna antarmuka, tabel, dan grafik.",
    )

is_dark = theme_mode == "Gelap"

if is_dark:
    tokens = {
        "bg": "#0F172A",
        "surface": "#1E293B",
        "surface_subtle": "#172033",
        "text": "#F1F5F9",
        "text_muted": "#CBD5E1",
        "border": "#334155",
        "accent": "#60A5FA",
        "accent_text": "#0F172A",
        "grid": "#334155",
        "info_bg": "#14243A",
        "info_text": "#BFDBFE",
        "info_border": "#1D4ED8",
        "warning_bg": "#2A2418",
        "warning_text": "#FDE68A",
        "warning_border": "#854D0E",
        "error_bg": "#2D1618",
        "error_text": "#FECACA",
        "error_border": "#B91C1C",
        "cat_good": "#34D399",
        "cat_moderate": "#FBBF24",
        "cat_unhealthy": "#F87171",
        "cat_hazardous": "#FDA4AF",
        "limit_line": "#F87171",
    }
else:
    tokens = {
        "bg": "#F8FAFC",
        "surface": "#FFFFFF",
        "surface_subtle": "#F1F5F9",
        "text": "#0F172A",
        "text_muted": "#475569",
        "border": "#CBD5E1",
        "accent": "#1D4ED8",
        "accent_text": "#FFFFFF",
        "grid": "#CBD5E1",
        "info_bg": "#EFF6FF",
        "info_text": "#1E40AF",
        "info_border": "#3B82F6",
        "warning_bg": "#FEF9C3",
        "warning_text": "#713F12",
        "warning_border": "#CA8A04",
        "error_bg": "#FEF2F2",
        "error_text": "#991B1B",
        "error_border": "#DC2626",
        "cat_good": "#047857",
        "cat_moderate": "#B45309",
        "cat_unhealthy": "#B91C1C",
        "cat_hazardous": "#881337",
        "limit_line": "#DC2626",
    }

SEASON_COLORS = {
    "Winter": "#3B82F6",
    "Spring": "#10B981",
    "Summer": "#D97706",
    "Autumn": "#EA580C",
}

STATION_COLORS = {
    "Tidak Sehat": tokens["cat_unhealthy"],
    "Sedang": tokens["cat_moderate"],
    "Sangat Baik": tokens["cat_good"],
    "Berbahaya": tokens["cat_hazardous"],
}

st.markdown(
    f"""
<style>
    :root {{
        --aw-bg: {tokens["bg"]};
        --aw-surface: {tokens["surface"]};
        --aw-surface-subtle: {tokens["surface_subtle"]};
        --aw-text: {tokens["text"]};
        --aw-muted: {tokens["text_muted"]};
        --aw-border: {tokens["border"]};
        --aw-accent: {tokens["accent"]};
        --aw-accent-text: {tokens["accent_text"]};
        --aw-info-bg: {tokens["info_bg"]};
        --aw-info-text: {tokens["info_text"]};
        --aw-info-border: {tokens["info_border"]};
        --aw-warning-bg: {tokens["warning_bg"]};
        --aw-warning-text: {tokens["warning_text"]};
        --aw-warning-border: {tokens["warning_border"]};
        --aw-error-bg: {tokens["error_bg"]};
        --aw-error-text: {tokens["error_text"]};
        --aw-error-border: {tokens["error_border"]};
        --aw-radius: 8px;
        --aw-radius-sm: 6px;
        --aw-font: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    }}

    .stApp {{
        background-color: var(--aw-bg);
        color: var(--aw-text);
        font-family: var(--aw-font);
    }}

    header[data-testid="stHeader"] {{
        background-color: var(--aw-bg);
        border-bottom: 1px solid var(--aw-border);
    }}

    header[data-testid="stHeader"] button,
    header[data-testid="stHeader"] a,
    header[data-testid="stHeader"] svg {{
        color: var(--aw-text);
        fill: currentColor;
    }}

    [data-testid="stSidebar"] {{
        background-color: var(--aw-surface-subtle);
        border-right: 1px solid var(--aw-border);
    }}

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] [data-testid="stWidgetLabel"] * {{
        color: var(--aw-text);
    }}

    [data-testid="stTooltipHoverTarget"] svg,
    [data-testid="stTooltipIcon"] svg,
    [data-testid="stSidebarCollapseButton"] svg {{
        color: var(--aw-muted) !important;
        stroke: currentColor !important;
    }}

    [data-testid="stSidebar"] [data-baseweb="select"],
    [data-testid="stSidebar"] [data-baseweb="select"] div,
    [data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-baseweb="select"] > div {{
        background-color: var(--aw-surface) !important;
        border-color: var(--aw-border) !important;
        color: var(--aw-text) !important;
    }}

    [data-testid="stSidebar"] [data-baseweb="select"] > div {{
        border: 1px solid var(--aw-border) !important;
        border-radius: var(--aw-radius-sm) !important;
    }}

    [data-testid="stSidebar"] [data-baseweb="select"] input {{
        color: var(--aw-text) !important;
        -webkit-text-fill-color: var(--aw-text) !important;
    }}

    [data-testid="stSidebar"] [data-baseweb="select"] svg {{
        color: var(--aw-muted) !important;
        fill: var(--aw-muted) !important;
    }}

    [data-testid="stSidebar"] [data-baseweb="tag"] {{
        background-color: var(--aw-surface-subtle) !important;
        border: 1px solid var(--aw-border) !important;
        border-radius: var(--aw-radius-sm) !important;
    }}

    [data-testid="stSidebar"] [data-baseweb="tag"] span,
    [data-testid="stSidebar"] [data-baseweb="tag"] svg {{
        color: var(--aw-text) !important;
        fill: var(--aw-text) !important;
    }}

    [data-baseweb="popover"] [role="listbox"],
    [data-baseweb="popover"] ul {{
        background-color: var(--aw-surface) !important;
        border: 1px solid var(--aw-border) !important;
    }}

    [data-baseweb="popover"] [role="option"] {{
        background-color: var(--aw-surface) !important;
        color: var(--aw-text) !important;
    }}

    [data-baseweb="popover"] [role="option"]:hover,
    [data-baseweb="popover"] [aria-selected="true"] {{
        background-color: var(--aw-surface-subtle) !important;
        color: var(--aw-accent) !important;
    }}

    [data-testid="stAlertContentInfo"],
    div[data-baseweb="notification"]:has([data-testid="stAlertContentInfo"]) {{
        background-color: var(--aw-info-bg) !important;
        border: 1px solid var(--aw-info-border) !important;
        color: var(--aw-info-text) !important;
        border-radius: var(--aw-radius-sm) !important;
    }}

    [data-testid="stAlertContentInfo"] *,
    div[data-baseweb="notification"]:has([data-testid="stAlertContentInfo"]) * {{
        color: var(--aw-info-text) !important;
    }}

    [data-testid="stAlertContentWarning"],
    div[data-baseweb="notification"]:has([data-testid="stAlertContentWarning"]) {{
        background-color: var(--aw-warning-bg) !important;
        border: 1px solid var(--aw-warning-border) !important;
        color: var(--aw-warning-text) !important;
        border-radius: var(--aw-radius-sm) !important;
    }}

    [data-testid="stAlertContentWarning"] *,
    div[data-baseweb="notification"]:has([data-testid="stAlertContentWarning"]) * {{
        color: var(--aw-warning-text) !important;
    }}

    [data-testid="stAlertContentError"],
    div[data-baseweb="notification"]:has([data-testid="stAlertContentError"]) {{
        background-color: var(--aw-error-bg) !important;
        border: 1px solid var(--aw-error-border) !important;
        color: var(--aw-error-text) !important;
        border-radius: var(--aw-radius-sm) !important;
    }}

    [data-testid="stAlertContentError"] *,
    div[data-baseweb="notification"]:has([data-testid="stAlertContentError"]) * {{
        color: var(--aw-error-text) !important;
    }}

    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] button,
    [data-testid="stSidebar"] [role="radiogroup"] label,
    [data-testid="stSidebar"] [data-baseweb="select"] > div {{
        cursor: pointer;
    }}

    button:focus-visible,
    input:focus-visible,
    [tabindex]:focus-visible {{
        outline: 2px solid var(--aw-accent) !important;
        outline-offset: 2px !important;
    }}

    .page-header {{
        padding: 1.5rem 0 1.25rem 0;
        border-bottom: 1px solid var(--aw-border);
        margin-bottom: 1.25rem;
    }}

    .page-title {{
        font-size: 2rem;
        font-weight: 700;
        color: var(--aw-text);
        margin: 0 0 0.25rem 0;
        line-height: 1.2;
    }}

    .page-subtitle {{
        font-size: 0.96rem;
        color: var(--aw-muted);
        margin: 0;
    }}

    .metric-row {{
        display: grid;
        grid-template-columns: 1.2fr 1.2fr 1fr 1fr 0.8fr;
        gap: 1rem;
        padding: 0.75rem 0 1.25rem 0;
        border-bottom: 1px solid var(--aw-border);
        margin-bottom: 1.5rem;
    }}

    .metric-block.primary .metric-value {{
        font-size: 1.65rem;
        font-weight: 700;
        color: var(--aw-text);
    }}

    .metric-block.secondary .metric-value {{
        font-size: 1.2rem;
        font-weight: 600;
        color: var(--aw-text);
    }}

    .metric-label {{
        font-size: 0.8rem;
        color: var(--aw-muted);
        margin-bottom: 0.2rem;
    }}

    .metric-value {{
        font-variant-numeric: tabular-nums;
        line-height: 1.2;
    }}

    .metric-note {{
        font-size: 0.78rem;
        color: var(--aw-muted);
        margin-top: 0.2rem;
    }}

    .section-head {{
        margin: 2rem 0 0.75rem 0;
        padding-bottom: 0.45rem;
        border-bottom: 1px solid var(--aw-border);
    }}

    .section-title {{
        font-size: 1.15rem;
        font-weight: 600;
        color: var(--aw-text);
        margin: 0;
    }}

    .dataset-meta {{
        font-size: 0.82rem;
        color: var(--aw-muted);
        line-height: 1.6;
    }}

    .dataset-meta strong {{
        color: var(--aw-text);
    }}

    .dist-row {{
        margin-bottom: 0.85rem;
    }}

    .dist-head {{
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 0.25rem;
        font-size: 0.86rem;
    }}

    .dist-count {{
        color: var(--aw-muted);
        font-variant-numeric: tabular-nums;
    }}

    .dist-track {{
        background-color: var(--aw-surface-subtle);
        border: 1px solid var(--aw-border);
        border-radius: 4px;
        height: 8px;
        overflow: hidden;
    }}

    .dist-fill {{
        height: 100%;
    }}

    .summary-grid {{
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 1rem;
        margin-bottom: 1rem;
    }}

    .summary-box {{
        background-color: var(--aw-surface-subtle);
        border: 1px solid var(--aw-border);
        border-radius: var(--aw-radius);
        padding: 1rem 1.2rem;
    }}

    .summary-box h3 {{
        font-size: 0.95rem;
        font-weight: 600;
        color: var(--aw-text);
        margin: 0 0 0.4rem 0;
    }}

    .summary-box p {{
        font-size: 0.88rem;
        color: var(--aw-muted);
        line-height: 1.55;
        margin: 0;
    }}

    .rec-list {{
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 1.25rem;
        margin-top: 0.75rem;
    }}

    .rec-item {{
        padding-top: 0.75rem;
        border-top: 1px solid var(--aw-border);
    }}

    .rec-item h4 {{
        font-size: 0.92rem;
        font-weight: 600;
        color: var(--aw-text);
        margin: 0 0 0.3rem 0;
    }}

    .rec-item p {{
        font-size: 0.85rem;
        color: var(--aw-muted);
        line-height: 1.5;
        margin: 0;
    }}

    .site-footer {{
        margin-top: 2.5rem;
        padding: 1.25rem 0 0.75rem 0;
        border-top: 1px solid var(--aw-border);
        color: var(--aw-muted);
        font-size: 0.82rem;
    }}

    @media (max-width: 768px) {{
        .page-title {{
            font-size: 1.5rem;
        }}
        .metric-row {{
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }}
        .summary-grid,
        .rec-list {{
            grid-template-columns: 1fr;
        }}
    }}

    @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
        }}
    }}
</style>
""",
    unsafe_allow_html=True,
)

plt.rcParams.update(
    {
        "figure.facecolor": tokens["bg"],
        "axes.facecolor": tokens["surface"],
        "axes.edgecolor": tokens["grid"],
        "axes.labelcolor": tokens["text_muted"],
        "xtick.color": tokens["text_muted"],
        "ytick.color": tokens["text_muted"],
        "text.color": tokens["text"],
        "grid.color": tokens["grid"],
        "grid.linewidth": 0.6,
        "axes.grid": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.family": "sans-serif",
        "figure.dpi": 100,
    }
)

try:
    with st.spinner("Memuat dataset kualitas udara..."):
        df = load_data(data_file)
except FileNotFoundError:
    st.error(f"File `{data_file}` tidak ditemukan. Pastikan script dijalankan dari root folder proyek.")
    st.stop()
except Exception as exc:
    st.error(f"Gagal membaca `{data_file}`: {exc}")
    st.stop()

if df.empty:
    st.warning("Dataset kosong.")
    st.stop()

with st.sidebar:
    st.subheader("Filter Data")
    stations = sorted(df["station"].unique())
    selected_station = st.multiselect(
        "Stasiun",
        stations,
        default=stations,
        placeholder="Pilih stasiun...",
    )
    selected_season = st.multiselect(
        "Musim",
        ["Winter", "Spring", "Summer", "Autumn"],
        default=["Winter", "Spring", "Summer", "Autumn"],
        placeholder="Pilih musim...",
    )
    st.divider()
    st.markdown(
        """
<div class="dataset-meta">
    <strong>Dataset</strong><br>
    Beijing Multi-Site Air Quality<br>
    12 stasiun pemantauan (2013-2017)<br><br>
    <strong>Variabel Polutan</strong><br>
    PM2.5, PM10, SO2, NO2, CO, O3
</div>
""",
        unsafe_allow_html=True,
    )

st.markdown(
    """
<header class="page-header">
    <h1 class="page-title">Beijing Air Quality Dashboard</h1>
    <p class="page-subtitle">
        Distribusi polutan udara dari 12 stasiun pemantauan di Beijing (Maret 2013 - Februari 2017).
        Ambang batas grafik memakai standar China GB 3095 Grade II 24-jam (75 µg/m³); panduan WHO 2021 24-jam adalah 15 µg/m³.
    </p>
</header>
""",
    unsafe_allow_html=True,
)

agg = compute_aggregates(df, tuple(sorted(selected_station)), tuple(sorted(selected_season)))

if agg is None:
    st.warning("Tidak ada data untuk kombinasi filter saat ini. Pilih minimal satu stasiun dan satu musim di sidebar.")
    st.stop()

avg_pm25 = agg["avg_pm25"]
avg_pm10 = agg["avg_pm10"]
avg_co = agg["avg_co"]
n_stations = agg["n_stations"]
exceed_pct = agg["exceed_pct"]
row_count = agg["row_count"]
delta_limit = avg_pm25 - THRESHOLD_GB3095

st.markdown(
    f"""
<section class="metric-row" aria-label="Ringkasan metrik polutan">
    <div class="metric-block primary">
        <div class="metric-label">Rata-rata PM2.5</div>
        <div class="metric-value">{avg_pm25:.1f} µg/m³</div>
        <div class="metric-note">{delta_limit:+.1f} vs batas 75 µg/m³</div>
    </div>
    <div class="metric-block primary">
        <div class="metric-label">Jam &gt; 75 µg/m³</div>
        <div class="metric-value">{exceed_pct:.1f}%</div>
        <div class="metric-note">dari {row_count:,} baris terpilih</div>
    </div>
    <div class="metric-block secondary">
        <div class="metric-label">Rata-rata PM10</div>
        <div class="metric-value">{avg_pm10:.1f} µg/m³</div>
    </div>
    <div class="metric-block secondary">
        <div class="metric-label">Rata-rata CO</div>
        <div class="metric-value">{avg_co:.0f} µg/m³</div>
    </div>
    <div class="metric-block secondary">
        <div class="metric-label">Stasiun Aktif</div>
        <div class="metric-value">{n_stations}</div>
    </div>
</section>
""",
    unsafe_allow_html=True,
)

st.markdown('<div class="section-head"><h2 class="section-title">Tren PM2.5 Berdasarkan Musim &amp; Stasiun</h2></div>', unsafe_allow_html=True)

col_l, col_r = st.columns(2, gap="large")

pm25_season = agg["pm25_season"]

with col_l:
    fig, ax = plt.subplots(figsize=(6, 3.8))
    fig.patch.set_facecolor(tokens["bg"])
    bars = ax.bar(
        pm25_season.index,
        pm25_season.values,
        color=[SEASON_COLORS[s] for s in pm25_season.index],
        width=0.55,
        zorder=3,
        edgecolor=tokens["bg"],
        linewidth=1,
    )
    ax.axhline(
        THRESHOLD_GB3095,
        color=tokens["limit_line"],
        linestyle="--",
        linewidth=1.2,
        zorder=4,
        label=f"GB 3095 Grade II ({THRESHOLD_GB3095:.0f} µg/m³)",
    )
    for bar, val in zip(bars, pm25_season.values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + 1.2,
            f"{val:.1f}",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="600",
            color=tokens["text"],
        )
    ax.set_title("Rata-rata PM2.5 per Musim", fontsize=11, fontweight="700", color=tokens["text"], pad=10)
    ax.set_ylabel("PM2.5 (µg/m³)", fontsize=9, color=tokens["text_muted"])
    ax.set_ylim(0, max(float(pm25_season.max()), THRESHOLD_GB3095) * 1.18)
    ax.legend(fontsize=8, facecolor=tokens["surface"], edgecolor=tokens["grid"], labelcolor=tokens["text"])
    plt.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

pm25_station = agg["pm25_station"]
categories = pd.cut(pm25_station.values, bins=BINS, labels=CAT_LABELS)
bar_colors = [STATION_COLORS.get(str(c), tokens["text_muted"]) for c in categories]

with col_r:
    fig, ax = plt.subplots(figsize=(6, 3.8))
    fig.patch.set_facecolor(tokens["bg"])
    bars = ax.barh(
        pm25_station.index,
        pm25_station.values,
        color=bar_colors,
        height=0.6,
        edgecolor=tokens["bg"],
        linewidth=0.6,
        zorder=3,
    )
    ax.axvline(THRESHOLD_GB3095, color=tokens["limit_line"], linestyle="--", linewidth=1.2, zorder=4)
    for bar, val in zip(bars, pm25_station.values):
        ax.text(
            val + 0.5,
            bar.get_y() + bar.get_height() / 2,
            f"{val:.1f}",
            va="center",
            fontsize=8.5,
            fontweight="600",
            color=tokens["text"],
        )
    patches = [mpatches.Patch(color=STATION_COLORS[k], label=k) for k in ["Tidak Sehat", "Sedang", "Sangat Baik"]]
    ax.legend(handles=patches, fontsize=7.5, facecolor=tokens["surface"], edgecolor=tokens["grid"], labelcolor=tokens["text"])
    ax.set_title("Rata-rata PM2.5 per Stasiun", fontsize=11, fontweight="700", color=tokens["text"], pad=10)
    ax.set_xlabel("PM2.5 (µg/m³)", fontsize=9, color=tokens["text_muted"])
    ax.set_xlim(0, max(float(pm25_station.max()), THRESHOLD_GB3095) * 1.15)
    plt.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

worst_season_name = str(pm25_season.idxmax())
worst_season_val = float(pm25_season.max())
best_season_name = str(pm25_season.idxmin())
best_season_val = float(pm25_season.min())
worst_station_name = str(pm25_station.idxmax())
worst_station_val = float(pm25_station.max())
best_station_name = str(pm25_station.idxmin())
best_station_val = float(pm25_station.min())

st.info(
    f"Ringkasan filter aktif: rata-rata tertinggi pada musim **{worst_season_name}** ({worst_season_val:.1f} µg/m³) "
    f"dan terendah pada **{best_season_name}** ({best_season_val:.1f} µg/m³). "
    f"Stasiun tertinggi: **{worst_station_name}** ({worst_station_val:.1f} µg/m³); "
    f"terendah: **{best_station_name}** ({best_station_val:.1f} µg/m³)."
)

st.markdown('<div class="section-head"><h2 class="section-title">Faktor Meteorologi &amp; Korelasi PM2.5</h2></div>', unsafe_allow_html=True)

col_a, col_b = st.columns([1.2, 0.8], gap="large")
corr_matrix = agg["corr_matrix"]

with col_a:
    fig, ax = plt.subplots(figsize=(7, 5.0))
    fig.patch.set_facecolor(tokens["bg"])
    mask = np.triu(np.ones_like(corr_matrix, dtype=bool))
    hm = sns.heatmap(
        corr_matrix,
        mask=mask,
        ax=ax,
        annot=True,
        fmt=".2f",
        annot_kws={"size": 8},
        cmap="RdBu_r",
        center=0,
        vmin=-1,
        vmax=1,
        linewidths=0.4,
        linecolor=tokens["bg"],
        cbar_kws={"shrink": 0.8},
    )
    cbar = hm.collections[0].colorbar
    cbar.ax.tick_params(colors=tokens["text_muted"], labelsize=8)
    ax.set_title("Heatmap Korelasi Antar Variabel", fontsize=11, fontweight="700", color=tokens["text"], pad=10)
    ax.tick_params(axis="x", rotation=45, labelsize=8.5, colors=tokens["text_muted"])
    ax.tick_params(axis="y", labelsize=8.5, colors=tokens["text_muted"])
    plt.tight_layout()
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)

wspm_corr = float(corr_matrix.loc["PM2.5", "WSPM"]) if "WSPM" in corr_matrix.columns else float("nan")
co_corr = float(corr_matrix.loc["PM2.5", "CO"]) if "CO" in corr_matrix.columns else float("nan")

with col_b:
    wspm_pm25 = agg["wspm_pm25"]
    if wspm_pm25 is not None and not wspm_pm25.empty:
        fig, ax = plt.subplots(figsize=(5, 5.0))
        fig.patch.set_facecolor(tokens["bg"])
        wspm_colors = ["#dc2626", "#ea580c", "#d97706", "#3b82f6", "#1d4ed8"][: len(wspm_pm25)]
        bars = ax.bar(
            wspm_pm25.index.astype(str),
            wspm_pm25.values,
            color=wspm_colors,
            width=0.6,
            edgecolor=tokens["bg"],
            linewidth=1,
            zorder=3,
        )
        ax.axhline(THRESHOLD_GB3095, color=tokens["limit_line"], linestyle="--", linewidth=1.2, zorder=4, label=f"GB 3095 ({THRESHOLD_GB3095:.0f} µg/m³)")
        for bar, val in zip(bars, wspm_pm25.values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                val + 1,
                f"{val:.1f}",
                ha="center",
                va="bottom",
                fontsize=9,
                fontweight="700",
                color=tokens["text"],
            )
        ax.set_title(f"PM2.5 vs Kecepatan Angin (r = {wspm_corr:.2f})", fontsize=11, fontweight="700", color=tokens["text"], pad=10)
        ax.set_xlabel("Kecepatan Angin WSPM (m/s)", fontsize=9, color=tokens["text_muted"])
        ax.set_ylabel("Rata-rata PM2.5 (µg/m³)", fontsize=9, color=tokens["text_muted"])
        ax.set_ylim(0, max(float(wspm_pm25.max()), THRESHOLD_GB3095) * 1.2)
        ax.legend(fontsize=8, facecolor=tokens["surface"], edgecolor=tokens["grid"], labelcolor=tokens["text"])
        plt.tight_layout()
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

st.info(
    f"Pada data terpilih, korelasi PM2.5 dengan **CO** adalah r = **{co_corr:.2f}** "
    f"dan dengan kecepatan angin (**WSPM**) adalah r = **{wspm_corr:.2f}**."
)

st.markdown('<div class="section-head"><h2 class="section-title">Kategori Kualitas Udara per Stasiun</h2></div>', unsafe_allow_html=True)

station_avg = agg["station_avg"]

col_t, col_s = st.columns([1.4, 0.6], gap="large")

with col_t:
    def style_kategori(val):
        color = STATION_COLORS.get(str(val), tokens["text"])
        return f"color: {color}; font-weight: 600;"

    def style_pm25(val):
        if val > 75:
            color = tokens["cat_unhealthy"]
        elif val > 35:
            color = tokens["cat_moderate"]
        else:
            color = tokens["cat_good"]
        return f"color: {color};"

    styled = (
        station_avg.style.map(style_kategori, subset=["Kategori"])
        .map(style_pm25, subset=["Rata-rata PM2.5 (µg/m³)"])
        .format({"Rata-rata PM2.5 (µg/m³)": "{:.2f}"})
        .set_properties(
            **{
                "background-color": tokens["surface"],
                "color": tokens["text"],
                "border-color": tokens["grid"],
                "font-size": "13px",
            }
        )
        .set_table_styles(
            [
                {
                    "selector": "th",
                    "props": [
                        ("background-color", tokens["surface_subtle"]),
                        ("color", tokens["text_muted"]),
                        ("font-size", "11px"),
                        ("text-transform", "uppercase"),
                        ("border-bottom", f"1px solid {tokens['grid']}"),
                    ],
                }
            ]
        )
    )
    st.dataframe(styled, use_container_width=True, hide_index=True, height=440)

with col_s:
    counts = station_avg["Kategori"].value_counts()
    total = len(station_avg)
    st.markdown("**Distribusi Kategori**")
    for cat in ["Tidak Sehat", "Sedang", "Sangat Baik", "Berbahaya"]:
        n = int(counts.get(cat, 0))
        if n == 0:
            continue
        pct = n / total * 100
        col = STATION_COLORS[cat]
        st.markdown(
            f"""
<div class="dist-row">
    <div class="dist-head">
        <span style="font-weight:600;color:{col};">{cat}</span>
        <span class="dist-count">{n} stasiun</span>
    </div>
    <div class="dist-track">
        <div class="dist-fill" style="background:{col};width:{pct:.0f}%;"></div>
    </div>
</div>
""",
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown(
        f"""
<div class="dataset-meta">
    <strong>Ambang Kategori PM2.5</strong><br>
    Sangat Baik: 0-35 µg/m³<br>
    Sedang: 35-75 µg/m³<br>
    Tidak Sehat: 75-150 µg/m³<br>
    Berbahaya: &gt;150 µg/m³
</div>
""",
        unsafe_allow_html=True,
    )

st.markdown('<div class="section-head"><h2 class="section-title">Kesimpulan &amp; Rekomendasi</h2></div>', unsafe_allow_html=True)

unhealthy_count = int((station_avg["Kategori"] == "Tidak Sehat").sum())
moderate_count = int((station_avg["Kategori"] == "Sedang").sum())

st.markdown(
    f"""
<div class="summary-grid">
    <div class="summary-box">
        <h3>Tren Musiman &amp; Spasial</h3>
        <p>
            Pada filter aktif, musim <strong>{worst_season_name}</strong> mencatat rata-rata tertinggi ({worst_season_val:.1f} µg/m³)
            dan <strong>{best_season_name}</strong> terendah ({best_season_val:.1f} µg/m³).
            Dari {total} stasiun aktif, {unhealthy_count} berada pada kategori Tidak Sehat dan {moderate_count} pada Sedang.
        </p>
    </div>
    <div class="summary-box">
        <h3>Faktor Meteorologi</h3>
        <p>
            Korelasi PM2.5 dengan <strong>CO</strong> tercatat r = {co_corr:.2f}, mengarah pada kontribusi emisi pembakaran.
            Korelasi dengan kecepatan angin (<strong>WSPM</strong>) adalah r = {wspm_corr:.2f}, membantu dispersi polutan saat angin lebih kencang.
        </p>
    </div>
</div>

<div class="rec-list">
    <div class="rec-item">
        <h4>Kebijakan Musiman</h4>
        <p>Prioritaskan pembatasan emisi kendaraan dan industri berat saat musim dingin serta percepat konversi pemanas batubara.</p>
    </div>
    <div class="rec-item">
        <h4>Peringatan Dini</h4>
        <p>Gabungkan prakiraan kecepatan angin ke sistem peringatan kualitas udara saat kondisi angin tenang berlangsung lama.</p>
    </div>
    <div class="rec-item">
        <h4>Prioritas Stasiun</h4>
        <p>Fokuskan intervensi zona rendah emisi dan ruang hijau pada stasiun pusat kota dengan rata-rata PM2.5 tertinggi.</p>
    </div>
</div>

<footer class="site-footer">
    Beijing Air Quality Dashboard · Ariq Marwan Permana (ARQ31) · AIC012B6Y0004
</footer>
""",
    unsafe_allow_html=True,
)
