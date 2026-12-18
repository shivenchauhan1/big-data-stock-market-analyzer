from __future__ import annotations

from html import escape
from io import BytesIO
from pathlib import Path
from typing import Iterable, Sequence

import pandas as pd
import plotly.graph_objects as go
import streamlit as st


# -----------------------------------------------------------------------------
# Data contract: this is the unchanged, headerless 15-column output of
# com.stockmarket.indicators.IndicatorReducer.
# -----------------------------------------------------------------------------
COLUMNS = [
    "trade_date", "ticker", "open_price", "high_price", "low_price",
    "close_price", "volume", "sma20", "sma50", "ema12", "ema26",
    "macd", "rsi14", "daily_return", "signal",
]
NUMERIC_COLUMNS = [
    "open_price", "high_price", "low_price", "close_price", "volume",
    "sma20", "sma50", "ema12", "ema26", "macd", "rsi14", "daily_return",
]
INDICATOR_COLUMNS = ["sma20", "sma50", "ema12", "ema26", "macd", "rsi14", "daily_return"]
SIGNALS = ["BULLISH", "BEARISH", "NEUTRAL", "INSUFFICIENT_HISTORY"]

# One palette dictionary per theme is the sole source for CSS variables,
# Plotly templates, semantic signal styling, tables and custom HTML.
THEME_PALETTES = {
    "dark": {
        "background": "#0B1220",
        "surface": "#111A2E",
        "surface_2": "#16213A",
        "border": "#22304D",
        "text": "#E6EBF5",
        "muted": "#8B98B5",
        "accent": "#6C7CFF",
        "accent_soft": "#1C2850",
        "shadow": "0 14px 36px rgba(0, 0, 0, 0.18)",
        "grid": "rgba(139, 152, 181, 0.16)",
        "hover_bg": "#16213A",
        "hover_border": "#344362",
        "chart_aux": "#9BA9C4",
        "chart_aux_2": "#65748F",
        "rsi_overbought": "rgba(244, 63, 94, 0.10)",
        "rsi_oversold": "rgba(34, 197, 94, 0.09)",
        "accent_tint": "rgba(108, 124, 255, 0.14)",
        "transparent": "rgba(0, 0, 0, 0)",
        "signal": {
            "BULLISH": "#22C55E",
            "BEARISH": "#F43F5E",
            "NEUTRAL": "#94A3B8",
            "INSUFFICIENT_HISTORY": "#F59E0B",
        },
        "signal_tint": {
            "BULLISH": "rgba(34, 197, 94, 0.14)",
            "BEARISH": "rgba(244, 63, 94, 0.06)",
            "NEUTRAL": "rgba(148, 163, 184, 0.14)",
            "INSUFFICIENT_HISTORY": "rgba(245, 158, 11, 0.14)",
        },
    },
    "light": {
        "background": "#F5F7FB",
        "surface": "#FFFFFF",
        "surface_2": "#F1F4FA",
        "border": "#E3E8F1",
        "text": "#0F172A",
        "muted": "#5B6B85",
        "accent": "#4F46E5",
        "accent_soft": "#EEF0FF",
        "shadow": "0 12px 32px rgba(15, 23, 42, 0.055)",
        "grid": "rgba(91, 107, 133, 0.16)",
        "hover_bg": "#FFFFFF",
        "hover_border": "#D6DEEA",
        "chart_aux": "#64748B",
        "chart_aux_2": "#9AA7BA",
        "rsi_overbought": "rgba(220, 38, 38, 0.08)",
        "rsi_oversold": "rgba(22, 163, 74, 0.08)",
        "accent_tint": "rgba(79, 70, 229, 0.10)",
        "transparent": "rgba(0, 0, 0, 0)",
        "signal": {
            "BULLISH": "#15803D",
            "BEARISH": "#DC2626",
            "NEUTRAL": "#64748B",
            "INSUFFICIENT_HISTORY": "#B45309",
        },
        "signal_tint": {
            "BULLISH": "rgba(21, 128, 61, 0.06)",
            "BEARISH": "rgba(220, 38, 38, 0.03)",
            "NEUTRAL": "rgba(100, 116, 139, 0.03)",
            "INSUFFICIENT_HISTORY": "rgba(180, 83, 9, 0.06)",
        },
    },
}
DEFAULT_THEME = "dark"
DATA_PATH = Path(__file__).resolve().parent / "data" / "stock_indicators.tsv"
STYLE_PATH = Path(__file__).resolve().parent / "assets" / "style.css"


st.set_page_config(
    page_title="StockScope | Market Intelligence",
    page_icon=None,
    layout="wide",
    initial_sidebar_state="collapsed",
    menu_items={},
)


def load_stylesheet() -> None:
    """Load the one central stylesheet. Theme colors are injected from the palette."""
    try:
        css = STYLE_PATH.read_text(encoding="utf-8")
    except OSError:
        st.error("The dashboard stylesheet is missing. Restore dashboard/assets/style.css.")
        st.stop()
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


load_stylesheet()


def streamlit_theme_type() -> str | None:
    """Read Streamlit's active theme when available (Streamlit >= 1.46)."""
    try:
        theme_type = st.context.theme.type
        if str(theme_type).lower() in {"light", "dark"}:
            return str(theme_type).lower()
    except Exception:
        return None
    return None


def palette_for(theme_name: str) -> dict:
    return THEME_PALETTES[theme_name]


def inject_palette_variables(theme_name: str) -> None:
    """Generate all CSS theme variables from THEME_PALETTES."""
    palette = palette_for(theme_name)
    flattened = {
        key: value for key, value in palette.items()
        if key not in {"signal", "signal_tint"}
    }
    for signal, value in palette["signal"].items():
        flattened[f"signal-{signal.lower().replace('_', '-')}"] = value
    for signal, value in palette["signal_tint"].items():
        flattened[f"signal-{signal.lower().replace('_', '-')}-tint"] = value
    variables = "\n".join(f"  --ss-{key.replace('_', '-')}: {value};" for key, value in flattened.items())
    color_scheme = "dark" if theme_name == "dark" else "light"
    st.markdown(
        f"<style>:root {{\n{variables}\n  color-scheme: {color_scheme};\n}}</style>",
        unsafe_allow_html=True,
    )


def icon_svg(name: str) -> str:
    """Small inline SVG icons. Strokes inherit the current semantic text color."""
    paths = {
        "records": '<rect x="3.5" y="3.5" width="17" height="17" rx="3"/><path d="M7.5 8h9M7.5 12h9M7.5 16h5"/>',
        "tickers": '<circle cx="9" cy="8" r="3.2"/><path d="M3.5 19c.4-3 2.4-4.7 5.5-4.7s5.1 1.7 5.5 4.7M16 5.5a3 3 0 0 1 0 5.8M17 14.5c2 .5 3.2 2 3.5 4.5"/>',
        "up": '<path d="M4 16 10 10l4 4 6-7"/><path d="M14.5 7H20v5.5"/>',
        "down": '<path d="m4 8 6 6 4-4 6 7"/><path d="M14.5 17H20v-5.5"/>',
        "close": '<path d="M4 18V6M4 18h16"/><path d="m7 14 4-4 3 2 5-6"/>',
        "sma": '<path d="M3.5 17.5 8 12l3 2 5-7 4.5 3"/><path d="M3.5 20.5h17"/>',
        "signal": '<path d="M4 17.5 9 12l3.3 3.2L20 7"/><path d="M14.5 7H20v5.5"/>',
        "database": '<ellipse cx="12" cy="5.5" rx="8" ry="3"/><path d="M4 5.5v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6M4 11.5v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
        "search": '<circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4.5 4.5"/>',
        "calendar": '<rect x="3.5" y="5" width="17" height="15.5" rx="2.5"/><path d="M7.5 3v4M16.5 3v4M3.5 9.5h17"/>',
        "spark": '<path d="m12 2.8 1.9 6.3 6.3 1.9-6.3 1.9-1.9 6.3-1.9-6.3-6.3-1.9 6.3-1.9z"/>',
    }
    body = paths.get(name, paths["spark"])
    return (
        '<svg class="ss-icon" viewBox="0 0 24 24" aria-hidden="true" '
        'fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round">'
        f"{body}</svg>"
    )


# -----------------------------------------------------------------------------
# Unchanged TSV loading and parsing contract.
# -----------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_indicator_data(data_bytes: bytes) -> pd.DataFrame:
    """Read the headerless 15-column TSV written by IndicatorReducer."""
    frame = pd.read_csv(
        BytesIO(data_bytes),
        sep="\t",
        header=None,
        names=COLUMNS,
        na_values=["NULL", "", "null", "NaN"],
        keep_default_na=True,
        low_memory=False,
        on_bad_lines="error",
    )
    frame = frame.dropna(how="all")
    frame["trade_date"] = pd.to_datetime(frame["trade_date"], errors="coerce")
    frame["ticker"] = frame["ticker"].astype("string").str.strip().str.upper()
    frame["signal"] = frame["signal"].astype("string").str.strip().str.upper()
    for column in NUMERIC_COLUMNS:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna(subset=["trade_date", "ticker", "close_price"])
    frame = frame[frame["signal"].isin(SIGNALS)].copy()
    frame = frame.sort_values(["ticker", "trade_date"], kind="stable").reset_index(drop=True)
    return frame


@st.cache_data(show_spinner=False)
def latest_rows_per_ticker(frame: pd.DataFrame) -> pd.DataFrame:
    return (
        frame.sort_values(["ticker", "trade_date"], kind="stable")
        .groupby("ticker", sort=False, as_index=False)
        .tail(1)
        .sort_values("ticker")
        .copy()
    )


@st.cache_data(show_spinner=False)
def daily_signal_history(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return daily raw signal counts and seven-trading-session rolling means."""
    trend_source = frame[frame["signal"].isin(["BULLISH", "BEARISH", "NEUTRAL"])]
    trend_daily = trend_source.groupby(["trade_date", "signal"], as_index=False).size()
    if frame.empty:
        empty = pd.DataFrame(columns=["BULLISH", "BEARISH", "NEUTRAL"])
        return empty, empty
    date_index = pd.DatetimeIndex(sorted(frame["trade_date"].dt.normalize().unique()))
    trend_pivot = (
        trend_daily.pivot(index="trade_date", columns="signal", values="size")
        .reindex(date_index)
        .fillna(0)
        .reindex(columns=["BULLISH", "BEARISH", "NEUTRAL"], fill_value=0)
    )
    smoothed = trend_pivot.rolling(window=7, min_periods=1).mean()
    return trend_pivot, smoothed


def fmt_number(value: object, digits: int = 2) -> str:
    if value is None or pd.isna(value):
        return "–"
    return f"{float(value):,.{digits}f}"


def fmt_date(value: object) -> str:
    if value is None or pd.isna(value):
        return "–"
    return pd.Timestamp(value).strftime("%Y-%m-%d")


def signal_css_class(signal: str) -> str:
    return {
        "BULLISH": "bullish",
        "BEARISH": "bearish",
        "NEUTRAL": "neutral",
        "INSUFFICIENT_HISTORY": "insufficient",
    }.get(str(signal), "neutral")


def signal_pill(signal: str, compact: bool = False) -> str:
    label = "INSUFFICIENT HISTORY" if signal == "INSUFFICIENT_HISTORY" else str(signal)
    compact_class = " compact" if compact else ""
    return (
        f'<span class="ss-signal-pill {signal_css_class(str(signal))}{compact_class}">'
        '<span class="ss-signal-dot"></span>'
        f"{escape(label)}</span>"
    )


def section_header(title: str, note: str | None = None, right_html: str = "") -> None:
    note_html = f'<p class="ss-section-note">{escape(note)}</p>' if note else ""
    st.markdown(
        '<div class="ss-section-header">'
        f'<div><h2>{escape(title)}</h2>{note_html}</div>{right_html}'
        '</div>',
        unsafe_allow_html=True,
    )


def card_container(parent, key: str):
    """Return a consistently keyed Streamlit container used as a styled card."""
    return parent.container(key=f"ss-panel-{key}")


def plotly_template(palette: dict) -> go.layout.Template:
    """The shared Plotly theme generated from the same palette as the CSS."""
    return go.layout.Template(
        layout=go.Layout(
            paper_bgcolor=palette["transparent"],
            plot_bgcolor=palette["transparent"],
            font=dict(family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", color=palette["text"], size=11),
            colorway=[palette["accent"], palette["chart_aux"], palette["chart_aux_2"]],
            hoverlabel=dict(
                bgcolor=palette["hover_bg"],
                bordercolor=palette["hover_border"],
                font=dict(color=palette["text"], family="Inter, sans-serif", size=11),
            ),
            xaxis=dict(
                showgrid=False,
                zeroline=False,
                tickfont=dict(color=palette["muted"], size=10),
                title_font=dict(color=palette["muted"], size=11),
                linecolor=palette["border"],
                automargin=True,
            ),
            yaxis=dict(
                showgrid=True,
                gridcolor=palette["grid"],
                zeroline=False,
                tickfont=dict(color=palette["muted"], size=10),
                title_font=dict(color=palette["muted"], size=11),
                linecolor=palette["border"],
                automargin=True,
            ),
        )
    )


def style_plotly(
    figure: go.Figure,
    palette: dict,
    height: int = 350,
    show_legend: bool = True,
    unified_hover: bool = True,
) -> go.Figure:
    """Apply the single shared, theme-aware layout to every Plotly figure."""
    figure.update_layout(
        template=plotly_template(palette),
        height=height,
        margin=dict(l=12, r=16, t=18, b=12),
        paper_bgcolor=palette["transparent"],
        plot_bgcolor=palette["transparent"],
        font=dict(family="Inter, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", color=palette["text"], size=11),
        showlegend=show_legend,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=10, color=palette["muted"]),
            bgcolor=palette["transparent"],
            itemclick="toggle",
            itemdoubleclick="toggleothers",
        ) if show_legend else dict(visible=False),
        hovermode="x unified" if unified_hover else "closest",
        hoverlabel=dict(
            bgcolor=palette["hover_bg"],
            bordercolor=palette["hover_border"],
            font=dict(color=palette["text"], family="Inter, sans-serif", size=11),
        ),
        title=None,
        uirevision="stockscope-theme",
    )
    figure.update_xaxes(
        showgrid=False,
        zeroline=False,
        tickfont=dict(color=palette["muted"], size=10),
        title_font=dict(color=palette["muted"], size=11),
        linecolor=palette["border"],
        automargin=True,
    )
    figure.update_yaxes(
        showgrid=True,
        gridcolor=palette["grid"],
        zeroline=False,
        tickfont=dict(color=palette["muted"], size=10),
        title_font=dict(color=palette["muted"], size=11),
        linecolor=palette["border"],
        automargin=True,
    )
    return figure


def chart_config() -> dict:
    return {"displayModeBar": False, "displaylogo": False, "responsive": True, "scrollZoom": False}


def kpi_card(container, key: str, label: str, value: str, icon: str, help_text: str, spark: Sequence[float] | None = None) -> None:
    with container.container(key=f"ss-kpi-{key}"):
        st.markdown(f'<div class="ss-kpi-icon">{icon_svg(icon)}</div>', unsafe_allow_html=True)
        st.metric(label=label, value=value, help=help_text)
        if spark is not None and len(spark) > 1:
            values = [float(x) for x in spark]
            low, high = min(values), max(values)
            span = high - low or 1.0
            points = []
            for index, val in enumerate(values):
                x = 2 + index * 96 / max(1, len(values) - 1)
                y = 24 - ((val - low) / span) * 19
                points.append(f"{x:.1f},{y:.1f}")
            line = " ".join(points)
            st.markdown(
                f'<div class="ss-sparkline"><svg viewBox="0 0 100 28" preserveAspectRatio="none">'
                f'<polyline points="{line}" fill="none" stroke="var(--ss-accent)" stroke-width="2" '
                'stroke-linecap="round" stroke-linejoin="round"/></svg></div>',
                unsafe_allow_html=True,
            )


def signal_kpi_card(container, key: str, signal: str, help_text: str) -> None:
    with container.container(key=f"ss-kpi-{key}"):
        st.markdown(f'<div class="ss-kpi-icon">{icon_svg("signal")}</div>', unsafe_allow_html=True)
        st.markdown(
            '<div class="ss-kpi-custom-label">Latest signal</div>'
            f'<div class="ss-kpi-signal-value" title="{escape(help_text)}">{signal_pill(signal)}</div>',
            unsafe_allow_html=True,
        )


def table_column_config(columns: Iterable[str]) -> dict:
    labels = {
        "trade_date": "Date", "ticker": "Ticker", "open_price": "Open", "high_price": "High",
        "low_price": "Low", "close_price": "Close", "volume": "Volume", "sma20": "SMA 20",
        "sma50": "SMA 50", "ema12": "EMA 12", "ema26": "EMA 26", "macd": "MACD",
        "rsi14": "RSI 14", "daily_return": "Daily return", "signal": "Signal",
        "missing_values": "Missing values", "indicator": "Indicator",
    }
    config = {}
    for column in columns:
        label = labels.get(column, column.replace("_", " ").title())
        if column in {"trade_date", "ticker", "signal", "daily_return", "indicator"}:
            width = {"trade_date": 112, "ticker": 82, "signal": 172, "daily_return": 124, "indicator": 112}.get(column, "medium")
            config[column] = st.column_config.TextColumn(label, width=width)
        elif column in {"volume", "missing_values"}:
            config[column] = st.column_config.NumberColumn(label, format="localized", width=132 if column == "missing_values" else 112)
        elif column == "missing_pct":
            config[column] = st.column_config.NumberColumn(label, format="%.2f%%", width=112)
        elif column in NUMERIC_COLUMNS:
            config[column] = st.column_config.NumberColumn(label, format="%.2f", width=106)
        else:
            config[column] = st.column_config.TextColumn(label, width="medium")
    return config


def display_table(frame: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    visible = frame.loc[:, list(columns)].copy()
    if "trade_date" in visible.columns:
        visible["trade_date"] = pd.to_datetime(visible["trade_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    if "daily_return" in visible.columns:
        visible["daily_return"] = visible["daily_return"].map(
            lambda value: "–" if pd.isna(value) else f"{float(value):+,.2f}%"
        )
    if "signal" in visible.columns:
        visible["signal"] = visible["signal"].map(
            lambda value: "–" if pd.isna(value) else f"● {str(value).replace('_', ' ')}"
        )
    return visible


def show_table(frame: pd.DataFrame, columns: Iterable[str], palette: dict, height: int = 360) -> None:
    columns = list(columns)
    if frame.empty:
        st.info("No rows are available for this selection.")
        return
    visible = display_table(frame, columns)
    formatters = {}
    for column in columns:
        if column == "volume" or column == "missing_values":
            formatters[column] = lambda value: "–" if pd.isna(value) else f"{float(value):,.0f}"
        elif column == "missing_pct":
            formatters[column] = lambda value: "–" if pd.isna(value) else f"{float(value):.2f}%"
        elif column in NUMERIC_COLUMNS and column != "daily_return":
            # daily_return is already rendered as a signed percentage string by
            # display_table(); formatting it as a float again raises ValueError.
            formatters[column] = lambda value: "–" if pd.isna(value) else f"{float(value):,.2f}"
    styler = visible.style.format(formatters, na_rep="–").set_table_styles(
        [
            {"selector": "th", "props": [
                ("background-color", palette["surface_2"]),
                ("color", palette["muted"]),
                ("font-weight", "700"),
                ("border-bottom", f"1px solid {palette['border']}"),
            ]},
            {"selector": "td", "props": [
                ("background-color", palette["surface"]),
                ("color", palette["text"]),
                ("border-bottom", f"1px solid {palette['border']}"),
            ]},
        ],
        overwrite=False,
    )
    if "signal" in columns:
        def signal_text_style(value: object) -> str:
            text = str(value)
            for signal in SIGNALS:
                if signal.replace("_", " ") in text:
                    return f"color: {palette['signal'][signal]}; font-weight: 700;"
            return f"color: {palette['muted']};"
        styler = styler.map(signal_text_style, subset=["signal"])
    if "daily_return" in columns:
        def return_text_style(value: object) -> str:
            text = str(value)
            if text.startswith("+"):
                return f"color: {palette['signal']['BULLISH']}; font-weight: 700;"
            if text.startswith("-"):
                return f"color: {palette['signal']['BEARISH']}; font-weight: 700;"
            return f"color: {palette['muted']};"
        styler = styler.map(return_text_style, subset=["daily_return"])
    st.dataframe(
        styler,
        column_config=table_column_config(columns),
        use_container_width=True,
        hide_index=True,
        height=height,
        placeholder="–",
    )


def trailing_window(frame: pd.DataFrame, choice: str, field: str = "trade_date") -> pd.DataFrame:
    offsets = {"1M": pd.DateOffset(months=1), "6M": pd.DateOffset(months=6), "1Y": pd.DateOffset(years=1),
               "2Y": pd.DateOffset(years=2), "3Y": pd.DateOffset(years=3)}
    if choice == "All" or frame.empty or choice not in offsets:
        return frame
    latest = pd.Timestamp(frame[field].max())
    cutoff = latest - offsets[choice]
    return frame[frame[field] >= cutoff]


def render_mover_rows(frame: pd.DataFrame, palette: dict) -> None:
    if frame.empty:
        st.markdown('<div class="ss-empty-state">No daily-return observations are available in this date range.</div>', unsafe_allow_html=True)
        return
    parts = ['<div class="ss-mover-list">']
    for _, row in frame.iterrows():
        change = row["daily_return"]
        if pd.isna(change):
            return_text = "–"
            return_class = "flat"
            arrow = ""
        else:
            change = float(change)
            return_text = f"{change:+.2f}%"
            return_class = "positive" if change > 0 else "negative" if change < 0 else "flat"
            arrow = icon_svg("up" if change > 0 else "down") if change != 0 else ""
        ticker = escape(str(row["ticker"]))
        close_value = fmt_number(row["close_price"])
        signal = signal_pill(str(row["signal"]), compact=True)
        parts.append(
            '<div class="ss-mover-row">'
            f'<div class="ss-mover-name"><span class="ss-mover-ticker">{ticker}</span>'
            f'<span class="ss-mover-date">{fmt_date(row["trade_date"])}</span></div>'
            f'<div class="ss-mover-close">{close_value}</div>'
            f'<div class="ss-mover-return {return_class}">{arrow}<span>{return_text}</span></div>'
            f'<div class="ss-mover-signal">{signal}</div>'
            '</div>'
        )
    parts.append("</div>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def insight_card(insights: Sequence[str]) -> None:
    rows = "".join(
        f'<div class="ss-insight-row"><span class="ss-insight-mark">{icon_svg("spark")}</span><p>{escape(line)}</p></div>'
        for line in insights
    )
    st.markdown(f'<div class="ss-insights-card">{rows}</div>', unsafe_allow_html=True)


def render_empty_data_state() -> None:
    st.markdown(
        '<div class="ss-empty-card">'
        f'<div class="ss-empty-icon">{icon_svg("database")}</div>'
        '<h2>Connect your indicator output</h2>'
        '<p>StockScope reads the same 15-column, tab-separated output produced by your Java Indicator MapReduce job.</p>'
        '<div class="ss-empty-path">dashboard/data/stock_indicators.tsv</div>'
        '</div>',
        unsafe_allow_html=True,
    )
    st.code("cd ~/StockMarketAnalyzer\nbash dashboard/export_hdfs.sh\nstreamlit run dashboard/app.py", language="bash")
    st.caption("You can also upload a headerless TSV/TXT file from the Data control above.")


# -----------------------------------------------------------------------------
# Top bar: no sidebar. Data uploader lives in the Data popover.
# -----------------------------------------------------------------------------
if "ss_theme_mode" not in st.session_state:
    detected_theme = streamlit_theme_type() or DEFAULT_THEME
    st.session_state["ss_theme_mode"] = "Light" if detected_theme == "light" else "Dark"

with st.container(key="ss-topbar"):
    brand_col, ticker_col, date_col, theme_col, data_col = st.columns(
        [1.32, 1.25, 2.08, 0.88, 0.58], gap="small", vertical_alignment="center"
    )
    brand_slot = brand_col.empty()
    ticker_slot = ticker_col.empty()
    date_slot = date_col.empty()
    theme_slot = theme_col.empty()
    with data_col:
        with st.popover("Data", help="Upload a compatible MapReduce indicator TSV or view the data source.", use_container_width=True):
            st.markdown('<div class="ss-popover-title">Dataset</div>', unsafe_allow_html=True)
            uploaded = st.file_uploader(
                "Upload indicator output",
                type=["tsv", "txt"],
                key="ss_indicator_upload",
                help="Headerless 15-column TSV/TXT exported from /user/shiven/stock_market/indicators_v2.",
            )
            source_slot = st.empty()
            st.caption(f"Expected local path: {DATA_PATH.as_posix()}")
            st.caption("Historical dataset only · not live market data")

# Load the uploaded file first, otherwise use the unchanged local data path.
data: pd.DataFrame | None = None
data_source_label = ""
load_error: str | None = None
if uploaded is not None:
    try:
        with st.spinner("Validating uploaded indicator output…"):
            data = load_indicator_data(uploaded.getvalue())
        data_source_label = uploaded.name
    except Exception as exc:
        load_error = f"We couldn't read that indicator file. Upload the headerless 15-column TSV/TXT from the Indicator MapReduce output. Details: {exc}"
elif DATA_PATH.exists():
    try:
        with st.spinner("Loading historical MapReduce output…"):
            data = load_indicator_data(DATA_PATH.read_bytes())
        data_source_label = DATA_PATH.as_posix()
    except Exception as exc:
        load_error = f"We couldn't read {DATA_PATH.name}. Re-export the MapReduce output from HDFS or upload a valid TSV. Details: {exc}"

source_slot.caption(f"Current source: {data_source_label or 'No file loaded'}")

# Fill the top-bar placeholders after data has been read, preserving a single row.
with brand_slot:
    st.markdown(
        '<div class="ss-brand-lockup"><div class="ss-brand-mark">'
        '<svg viewBox="0 0 32 32" aria-hidden="true"><path d="M6 22 12 15l4 3 10-11"/><path d="M20 7h6v6"/></svg>'
        '</div><div><div class="ss-brand-title">StockScope</div><div class="ss-brand-caption">MARKET INTELLIGENCE</div></div></div>',
        unsafe_allow_html=True,
    )

with theme_slot:
    theme_choice = st.segmented_control(
        "Theme", ["Dark", "Light"], key="ss_theme_mode", label_visibility="collapsed",
        help="Switch the complete dashboard, Streamlit controls and Plotly charts between themes.",
    )
if theme_choice not in {"Dark", "Light"}:
    theme_choice = "Dark"
active_theme = "dark" if theme_choice == "Dark" else "light"
palette = palette_for(active_theme)
inject_palette_variables(active_theme)

if data is not None and not data.empty:
    min_date = data["trade_date"].min().date()
    max_date = data["trade_date"].max().date()
    all_tickers = sorted(data["ticker"].dropna().unique().tolist())
    if "ss_selected_ticker" in st.session_state and st.session_state["ss_selected_ticker"] not in all_tickers:
        del st.session_state["ss_selected_ticker"]
    if "ss_date_range" in st.session_state:
        old_range = st.session_state["ss_date_range"]
        try:
            old_start, old_end = old_range
            if old_start < min_date or old_start > max_date or old_end < min_date or old_end > max_date:
                del st.session_state["ss_date_range"]
        except Exception:
            del st.session_state["ss_date_range"]
    with ticker_slot:
        selected_ticker = st.selectbox(
            "Find a ticker",
            all_tickers,
            key="ss_selected_ticker",
            label_visibility="collapsed",
            help="Search or select a real ticker from the loaded historical dataset.",
            placeholder="Search ticker…",
        )
    with date_slot:
        date_selection = st.date_input(
            "Trading date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key="ss_date_range",
            format="YYYY-MM-DD",
            label_visibility="collapsed",
            help="Choose the date range used across the dashboard.",
        )
    if isinstance(date_selection, (tuple, list)) and len(date_selection) == 2:
        start_date, end_date = date_selection
    else:
        start_date = end_date = date_selection
else:
    min_date = max_date = None
    all_tickers = []
    with ticker_slot:
        st.text_input("Find a ticker", value="Load data to search tickers", disabled=True, label_visibility="collapsed")
    with date_slot:
        st.text_input("Trading date range", value="Load data to select dates", disabled=True, label_visibility="collapsed")

# The signal pills sit directly beneath the top bar.
if "ss_signal_filter" not in st.session_state:
    st.session_state["ss_signal_filter"] = SIGNALS
st.markdown('<div class="ss-filter-label">SIGNALS</div>', unsafe_allow_html=True)
signal_filter = st.segmented_control(
    "Signal filters",
    SIGNALS,
    key="ss_signal_filter",
    selection_mode="multi",
    label_visibility="collapsed",
    help="Choose which signal groups are shown in the screener and signal summaries.",
)
if signal_filter is None:
    signal_filter = []

# -----------------------------------------------------------------------------
# Data states and page context.
# -----------------------------------------------------------------------------
if load_error:
    st.error(load_error)
    render_empty_data_state()
    st.stop()
if data is None:
    render_empty_data_state()
    st.stop()
if data.empty:
    st.warning("The file was read, but no valid indicator records were found. Check that it contains 15 tab-separated columns and valid ticker/date/close values.")
    st.stop()

start_ts = pd.Timestamp(start_date)
end_ts = pd.Timestamp(end_date) + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
filtered = data[data["trade_date"].between(start_ts, end_ts)].copy()
if filtered.empty:
    st.warning("No observations match the selected date range. Widen the date range in the top bar to continue.")
    st.stop()

latest_by_ticker = latest_rows_per_ticker(filtered)
full_signal_counts = filtered["signal"].value_counts().reindex(SIGNALS, fill_value=0)
latest_signal_counts = latest_by_ticker["signal"].value_counts().reindex(SIGNALS, fill_value=0)
bullish_count = int(latest_signal_counts.get("BULLISH", 0))
bearish_count = int(latest_signal_counts.get("BEARISH", 0))

# Header, source context, and KPIs.
historical_end = fmt_date(max_date)
full_start = fmt_date(data["trade_date"].min())
full_end = fmt_date(data["trade_date"].max())
st.markdown(
    '<div class="ss-page-heading">'
    '<div class="ss-heading-main"><div class="ss-eyebrow">DISTRIBUTED MARKET ANALYTICS</div>'
    '<h1>Market overview</h1>'
    '<p>Historical S&amp;P 500 signals and technical indicators, processed through your Java MapReduce and Hive pipeline.</p>'
    '<div class="ss-tech-pills"><span>Java MapReduce</span><span>Hadoop HDFS</span><span>Apache Hive</span><span>ORC</span></div></div>'
    f'<div class="ss-history-badge"><span class="ss-history-dot"></span>Historical data · ends {historical_end}</div>'
    '</div>',
    unsafe_allow_html=True,
)
st.markdown(
    f'<div class="ss-info-line"><span>Showing <strong>{fmt_date(start_date)}</strong> to <strong>{fmt_date(end_date)}</strong></span>'
    f'<span>{filtered["ticker"].nunique():,} tickers</span><span>{len(filtered):,} observations</span>'
    f'<span class="ss-info-full">Full source range: {full_start} to {full_end}</span></div>',
    unsafe_allow_html=True,
)

signal_daily_for_spark = filtered[filtered["signal"].isin(["BULLISH", "BEARISH"])].groupby(["trade_date", "signal"]).size().unstack(fill_value=0)
bull_spark = signal_daily_for_spark.get("BULLISH", pd.Series(dtype=float)).tail(28).tolist()
bear_spark = signal_daily_for_spark.get("BEARISH", pd.Series(dtype=float)).tail(28).tolist()
kpi_cols = st.columns(4, gap="medium")
kpi_card(kpi_cols[0], "overview-records", "Indicator records", f"{len(filtered):,}", "records", "Ticker-day observations in the selected date range.")
kpi_card(kpi_cols[1], "overview-tickers", "Tickers in range", f"{filtered['ticker'].nunique():,}", "tickers", "Unique stock tickers represented in the selected date range.")
kpi_card(kpi_cols[2], "overview-bullish", "Latest bullish tickers", f"{bullish_count:,}", "up", "Tickers whose latest row in the selected date range is classified as BULLISH.", bull_spark)
kpi_card(kpi_cols[3], "overview-bearish", "Latest bearish tickers", f"{bearish_count:,}", "down", "Tickers whose latest row in the selected date range is classified as BEARISH.", bear_spark)

# The four existing tabs are retained; only their presentation is changed.
overview_tab, explorer_tab, screener_tab, quality_tab = st.tabs(
    ["Overview", "Stock explorer", "Signal screener", "Data quality"]
)

with overview_tab:
    section_header("Signal distribution", "Every ticker-day observation in the selected date range.")
    left, right = st.columns([0.95, 1.35], gap="large")
    with card_container(left, "distribution"):
        total_records = int(full_signal_counts.sum())
        donut_labels = [signal.replace("_", " ") for signal in SIGNALS]
        donut_values = [int(full_signal_counts.get(signal, 0)) for signal in SIGNALS]
        donut_colors = [palette["signal"][signal] for signal in SIGNALS]
        donut = go.Figure(go.Pie(
            labels=donut_labels,
            values=donut_values,
            hole=0.73,
            sort=False,
            direction="clockwise",
            marker=dict(colors=donut_colors, line=dict(color=palette["surface"], width=3)),
            textinfo="none",
            hovertemplate="<b>%{label}</b><br>%{value:,} observations<br>%{percent:.1%}<extra></extra>",
        ))
        donut.add_annotation(
            x=0.5, y=0.51,
            text=f"<b>{total_records:,}</b><br><span style='font-size:11px'>records</span>",
            showarrow=False,
            font=dict(size=20, color=palette["text"], family="Inter, sans-serif"),
        )
        style_plotly(donut, palette, height=280, show_legend=False, unified_hover=False)
        st.plotly_chart(donut, use_container_width=True, config=chart_config())
        legend_html = ['<div class="ss-donut-legend">']
        for signal in SIGNALS:
            count = int(full_signal_counts.get(signal, 0))
            percentage = (count / total_records * 100) if total_records else 0.0
            signal_class = signal_css_class(signal)
            label = "Insufficient history" if signal == "INSUFFICIENT_HISTORY" else signal.title()
            legend_html.append(
                f'<div class="ss-donut-legend-row {signal_class}">'
                f'<span class="ss-legend-dot"></span><span class="ss-legend-name">{label}</span>'
                f'<span class="ss-legend-percent">{percentage:.1f}%</span>'
                f'<span class="ss-legend-count">{count:,}</span></div>'
            )
        legend_html.append("</div>")
        st.markdown("".join(legend_html), unsafe_allow_html=True)

    with card_container(right, "history"):
        history_header, history_control = st.columns([1.45, 1], vertical_alignment="center")
        with history_header:
            st.markdown('<h3 class="ss-card-heading">Market signal history</h3><p class="ss-card-note">Seven-session rolling average of daily ticker counts.</p>', unsafe_allow_html=True)
        with history_control:
            history_window = st.segmented_control(
                "History window", ["1Y", "2Y", "3Y", "All"], default="All",
                key="ss_history_window", label_visibility="collapsed",
                help="Show the most recent one, two or three years, or the full selected date range.",
            ) or "All"
        raw_history, smoothed_history = daily_signal_history(filtered)
        visible_history = trailing_window(smoothed_history.reset_index(names="trade_date"), history_window)
        visible_history = visible_history.set_index("trade_date") if not visible_history.empty else smoothed_history.iloc[0:0]
        history_fig = go.Figure()
        for signal in ["BULLISH", "BEARISH", "NEUTRAL"]:
            if signal not in visible_history.columns:
                continue
            raw_values = raw_history.reindex(visible_history.index)[signal].fillna(0).astype(int).tolist()
            history_fig.add_trace(go.Scatter(
                x=visible_history.index,
                y=visible_history[signal],
                name=signal.title(),
                mode="lines",
                line=dict(color=palette["signal"][signal], width=1.7),
                customdata=raw_values,
                hovertemplate="<b>%{fullData.name}</b><br>%{x|%Y-%m-%d}<br>7-session average: %{y:.1f}<br>Daily count: %{customdata:,}<extra></extra>",
            ))
        history_fig.update_yaxes(title_text="Number of tickers", rangemode="tozero")
        style_plotly(history_fig, palette, height=315, show_legend=True, unified_hover=True)
        if visible_history.empty:
            st.info("No directional signal history is available for this selection.")
        else:
            st.plotly_chart(history_fig, use_container_width=True, config=chart_config())

    bottom_left, bottom_right = st.columns([1, 1.25], gap="large")
    with card_container(bottom_left, "insights"):
        st.markdown('<h3 class="ss-card-heading">Key insights</h3><p class="ss-card-note">Automatically calculated from the selected data range.</p>', unsafe_allow_html=True)
        total = max(1, int(full_signal_counts.sum()))
        bullish_share = int(full_signal_counts.get("BULLISH", 0)) / total * 100
        neutral_share = int(full_signal_counts.get("NEUTRAL", 0)) / total * 100
        bearish_by_date = filtered[filtered["signal"] == "BEARISH"].groupby("trade_date").size()
        if not bearish_by_date.empty:
            peak_date = bearish_by_date.idxmax()
            peak_count = int(bearish_by_date.max())
            peak_text = f"Peak bearish activity was {peak_count:,} tickers on {fmt_date(peak_date)}."
        else:
            peak_text = "No bearish observations occurred in this selected date range."
        insight_card([
            f"BULLISH signals account for {bullish_share:.1f}% of all ticker-day observations.",
            peak_text,
            f"NEUTRAL signals account for {neutral_share:.1f}% of the selected observations.",
        ])
    with card_container(bottom_right, "movers"):
        st.markdown(
            '<h3 class="ss-card-heading">Top movers</h3>'
            '<p class="ss-card-note">Five strongest and five weakest latest daily returns per ticker in this range.</p>',
            unsafe_allow_html=True,
        )
        mover_data = latest_by_ticker.dropna(subset=["daily_return"])
        gainers = mover_data.nlargest(5, "daily_return")
        losers = mover_data.nsmallest(5, "daily_return")
        gain_col, loss_col = st.columns(2, gap="medium")
        with gain_col:
            st.markdown('<div class="ss-mover-group-title"><span class="ss-mover-group-dot positive"></span>Top gainers</div>', unsafe_allow_html=True)
            render_mover_rows(gainers, palette)
        with loss_col:
            st.markdown('<div class="ss-mover-group-title"><span class="ss-mover-group-dot negative"></span>Top losers</div>', unsafe_allow_html=True)
            render_mover_rows(losers, palette)

with explorer_tab:
    stock = filtered[filtered["ticker"] == selected_ticker].sort_values("trade_date").copy()
    section_header(f"{selected_ticker} · Stock explorer", "Historical price, trend and momentum indicators for the selected ticker.")
    if stock.empty:
        st.info("There are no observations for this ticker in the selected date range. Widen the date range or select another ticker from the top bar.")
    else:
        latest = stock.iloc[-1]
        metric_cols = st.columns(4, gap="medium")
        kpi_card(metric_cols[0], "explorer-close", "Latest close", fmt_number(latest["close_price"]), "close", "Most recent closing price in the selected date range.")
        kpi_card(metric_cols[1], "explorer-sma20", "SMA 20", fmt_number(latest["sma20"]), "sma", "Latest 20-observation simple moving average.")
        kpi_card(metric_cols[2], "explorer-sma50", "SMA 50", fmt_number(latest["sma50"]), "sma", "Latest 50-observation simple moving average.")
        signal_kpi_card(metric_cols[3], "explorer-signal", str(latest["signal"]), "Rule-based classification from the latest selected observation.")

        price_heading_col, price_range_col = st.columns([1.7, 1], vertical_alignment="center")
        with price_heading_col:
            st.markdown('<h3 class="ss-card-heading">Closing price and moving averages</h3><p class="ss-card-note">Close is emphasized; SMA 20 and SMA 50 are secondary trend references.</p>', unsafe_allow_html=True)
        with price_range_col:
            price_window = st.segmented_control(
                "Price range", ["1M", "6M", "1Y", "All"], default="All",
                key="ss_price_window", label_visibility="collapsed",
                help="Adjust the displayed history for this ticker without changing the global date filter.",
            ) or "All"
        price_stock = trailing_window(stock, price_window)
        price_fig = go.Figure()
        price_fig.add_trace(go.Scatter(
            x=price_stock["trade_date"], y=price_stock["close_price"], name="Close", mode="lines",
            line=dict(width=2.7, color=palette["accent"]),
            hovertemplate="%{x|%Y-%m-%d}<br><b>Close: %{y:.2f}</b><extra></extra>",
        ))
        price_fig.add_trace(go.Scatter(
            x=price_stock["trade_date"], y=price_stock["sma20"], name="SMA 20", mode="lines",
            line=dict(width=1.55, color=palette["chart_aux"], dash="solid"),
            hovertemplate="%{x|%Y-%m-%d}<br>SMA 20: %{y:.2f}<extra></extra>",
        ))
        price_fig.add_trace(go.Scatter(
            x=price_stock["trade_date"], y=price_stock["sma50"], name="SMA 50", mode="lines",
            line=dict(width=1.45, color=palette["chart_aux_2"], dash="dot"),
            hovertemplate="%{x|%Y-%m-%d}<br>SMA 50: %{y:.2f}<extra></extra>",
        ))
        price_fig.update_yaxes(title_text="Price")
        style_plotly(price_fig, palette, height=390, show_legend=True, unified_hover=True)
        st.plotly_chart(price_fig, use_container_width=True, config=chart_config())

        rsi_col, macd_col = st.columns(2, gap="large")
        with card_container(rsi_col, "rsi"):
            st.markdown('<h3 class="ss-card-heading">Relative Strength Index</h3><p class="ss-card-note">RSI 14 · reference zones at 70 and 30.</p>', unsafe_allow_html=True)
            rsi_fig = go.Figure()
            rsi_fig.add_shape(type="rect", xref="paper", x0=0, x1=1, yref="y", y0=70, y1=100,
                              fillcolor=palette["rsi_overbought"], line=dict(width=0), layer="below")
            rsi_fig.add_shape(type="rect", xref="paper", x0=0, x1=1, yref="y", y0=0, y1=30,
                              fillcolor=palette["rsi_oversold"], line=dict(width=0), layer="below")
            rsi_fig.add_trace(go.Scatter(
                x=stock["trade_date"], y=stock["rsi14"], name="RSI 14", mode="lines",
                line=dict(color=palette["accent"], width=1.9),
                hovertemplate="%{x|%Y-%m-%d}<br>RSI 14: %{y:.2f}<extra></extra>",
            ))
            rsi_fig.add_hline(y=70, line_dash="dash", line_color=palette["signal"]["BEARISH"], line_width=1)
            rsi_fig.add_hline(y=30, line_dash="dash", line_color=palette["signal"]["BULLISH"], line_width=1)
            rsi_fig.add_annotation(xref="paper", x=0.985, y=70, text="70", showarrow=False,
                                   xanchor="right", yanchor="bottom", font=dict(color=palette["signal"]["BEARISH"], size=10))
            rsi_fig.add_annotation(xref="paper", x=0.985, y=30, text="30", showarrow=False,
                                   xanchor="right", yanchor="top", font=dict(color=palette["signal"]["BULLISH"], size=10))
            rsi_fig.update_yaxes(title_text="RSI", range=[0, 100])
            style_plotly(rsi_fig, palette, height=300, show_legend=False, unified_hover=True)
            st.plotly_chart(rsi_fig, use_container_width=True, config=chart_config())
        with card_container(macd_col, "macd"):
            st.markdown('<h3 class="ss-card-heading">MACD</h3><p class="ss-card-note">EMA 12 minus EMA 26 · zero line as the reference.</p>', unsafe_allow_html=True)
            macd_fig = go.Figure()
            macd_fig.add_hline(y=0, line_dash="solid", line_color=palette["muted"], line_width=1)
            macd_fig.add_trace(go.Scatter(
                x=stock["trade_date"], y=stock["macd"], name="MACD", mode="lines",
                line=dict(color=palette["accent"], width=1.9),
                hovertemplate="%{x|%Y-%m-%d}<br>MACD: %{y:.4f}<extra></extra>",
            ))
            macd_fig.update_yaxes(title_text="MACD")
            style_plotly(macd_fig, palette, height=300, show_legend=False, unified_hover=True)
            st.plotly_chart(macd_fig, use_container_width=True, config=chart_config())
        st.caption("MACD is EMA 12 minus EMA 26. This implementation does not calculate a separate MACD signal line or histogram.")

with screener_tab:
    section_header("Signal screener", "One latest observation per ticker within the selected global date range.")
    filter_col, search_col, count_col = st.columns([1, 1.7, 0.8], gap="medium", vertical_alignment="bottom")
    with filter_col:
        signal_choice = st.selectbox("Focus signal", ["ALL"] + SIGNALS, index=0, key="ss_focus_signal",
                                     help="Show all latest signals or focus on one signal category.")
    with search_col:
        screener_search = st.text_input("Find ticker", placeholder="Search a real ticker symbol…", key="ss_screener_search",
                                        help="Search ticker symbols using a full or partial match.")
    screened = latest_by_ticker[latest_by_ticker["signal"].isin(signal_filter)].copy()
    if signal_choice != "ALL":
        screened = screened[screened["signal"] == signal_choice]
    if screener_search.strip():
        screened = screened[screened["ticker"].str.contains(screener_search.strip(), case=False, na=False)]
    with count_col:
        st.markdown(f'<div class="ss-match-chip">{len(screened):,} matching</div>', unsafe_allow_html=True)
    sorted_screen = screened.sort_values("daily_return", ascending=False, na_position="last")
    if sorted_screen.empty:
        st.markdown('<div class="ss-empty-state">No tickers match these filters. Adjust the signal selection or search term.</div>', unsafe_allow_html=True)
    else:
        show_table(sorted_screen, ["ticker", "trade_date", "close_price", "sma20", "sma50", "rsi14", "macd", "daily_return", "signal"], palette, height=520)
    st.download_button(
        "Download CSV",
        data=sorted_screen.to_csv(index=False).encode("utf-8"),
        file_name="stock_signal_screener.csv",
        mime="text/csv",
        type="primary",
        help="Download the rows that match the current signal and ticker filters.",
    )

with quality_tab:
    section_header("Data quality", "Validation summary for the Java MapReduce indicator output loaded into StockScope.")
    q1, q2, q3, q4 = st.columns(4, gap="medium")
    kpi_card(q1, "quality-rows", "Rows loaded", f"{len(data):,}", "records", "Total valid indicator observations loaded from the TSV.")
    kpi_card(q2, "quality-tickers", "Unique tickers", f"{data['ticker'].nunique():,}", "tickers", "Number of distinct ticker symbols in the loaded file.")
    kpi_card(q3, "quality-warmup", "Warm-up rows", f"{int(data['signal'].eq('INSUFFICIENT_HISTORY').sum()):,}", "signal", "Initial records where the required rolling indicators are not yet available.")
    kpi_card(q4, "quality-range", "Rows in range", f"{len(filtered):,}", "calendar", "Rows remaining after applying the global top-bar date range.")

    missing = data[INDICATOR_COLUMNS].isna().sum().rename_axis("indicator").reset_index(name="missing_values")
    missing = missing[missing["missing_values"] > 0].sort_values("missing_values", ascending=False)
    missing_left, missing_right = st.columns([1, 1.35], gap="large")
    with card_container(missing_left, "missing"):
        st.markdown('<h3 class="ss-card-heading">Missing indicator values</h3><p class="ss-card-note">Expected during indicator warm-up; not automatically treated as data errors.</p>', unsafe_allow_html=True)
        if missing.empty:
            st.success("No missing technical-indicator values were found.")
        else:
            missing["missing_pct"] = missing["missing_values"] / max(1, len(data)) * 100
            show_table(missing, ["indicator", "missing_values", "missing_pct"], palette, height=250)
    with card_container(missing_right, "rules"):
        st.markdown('<h3 class="ss-card-heading">Signal classification rules</h3><p class="ss-card-note">The same rule conditions are applied by the Java MapReduce reducer.</p>', unsafe_allow_html=True)
        rules = [
            ("BULLISH", "Close &gt; SMA 20 &gt; SMA 50 and RSI 14 &gt; 50."),
            ("BEARISH", "Close &lt; SMA 20 &lt; SMA 50 and RSI 14 &lt; 50."),
            ("NEUTRAL", "Neither directional condition is satisfied."),
            ("INSUFFICIENT_HISTORY", "Not enough prior observations to calculate the required indicators."),
        ]
        rule_html = ['<div class="ss-rule-grid">']
        for signal, text in rules:
            label = "Insufficient history" if signal == "INSUFFICIENT_HISTORY" else signal.title()
            rule_html.append(
                f'<div class="ss-rule-card">{signal_pill(signal, compact=True)}'
                f'<p>{text}</p></div>'
            )
        rule_html.append('</div>')
        st.markdown("".join(rule_html), unsafe_allow_html=True)

    section_header("Indicator output preview", "First 20 rows from the unchanged 15-column TSV written by IndicatorReducer.")
    show_table(data.head(20), COLUMNS, palette, height=420)

# A compact footer that wraps completely at laptop and narrow widths.
st.markdown(
    '<footer class="ss-footer">'
    '<span>StockScope · INT312 Big Data Stock Market Analyzer</span>'
    f'<span>Historical S&amp;P 500 daily observations · {full_start} to {full_end}</span>'
    '<span>Historical, rule-based academic classifications only · not live market data and not investment advice.</span>'
    '</footer>',
    unsafe_allow_html=True,
)
