import time

import pandas as pd
import streamlit as st

from detector import compute_risk_score, fetch_account_snapshot
from pacifica_client import get_public_key, load_keypair


SEVERITY_THEME = {
    "low": {
        "label": "Stable",
        "accent": "#2ef2a3",
        "soft": "rgba(46, 242, 163, 0.14)",
        "glow": "rgba(46, 242, 163, 0.32)",
    },
    "medium": {
        "label": "Warning",
        "accent": "#ffb84d",
        "soft": "rgba(255, 184, 77, 0.16)",
        "glow": "rgba(255, 184, 77, 0.30)",
    },
    "high": {
        "label": "Critical",
        "accent": "#ff5f86",
        "soft": "rgba(255, 95, 134, 0.18)",
        "glow": "rgba(255, 95, 134, 0.34)",
    },
}


def format_number(value, decimals=2):
    try:
        return f"{float(value):,.{decimals}f}"
    except (TypeError, ValueError):
        return "0.00"


def format_percent(value, decimals=2):
    try:
        return f"{float(value) * 100:.{decimals}f}%"
    except (TypeError, ValueError):
        return "0.00%"


def resolve_default_account():
    try:
        return get_public_key(load_keypair())
    except Exception:
        return ""


def safe_frame(rows, columns=None):
    if not rows:
        return pd.DataFrame()

    frame = pd.DataFrame(rows)
    if columns:
        ordered = [column for column in columns if column in frame.columns]
        ordered += [column for column in frame.columns if column not in ordered]
        frame = frame[ordered]
    return frame


def has_meaningful_activity(account_data, positions, trades, funding):
    if positions or trades or funding:
        return True

    counters = [
        account_data.get("positions_count"),
        account_data.get("orders_count"),
        account_data.get("stop_orders_count"),
    ]
    return any(str(value) not in {"", "0", "0.0", "None"} for value in counters if value is not None)


def sanitize_account_input(value):
    if value is None:
        return ""
    return "".join(str(value).split())


def collect_snapshot_errors(snapshot):
    issues = []
    for key in ["account", "positions", "trades", "funding"]:
        payload = snapshot.get(key) or {}
        if payload.get("success") is False and payload.get("error"):
            issues.append(f"{key}: {payload.get('error')}")
    return issues


def inject_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap');
        :root {
            --bg-main: #07111f;
            --bg-panel: rgba(10, 20, 36, 0.78);
            --bg-panel-2: rgba(7, 16, 30, 0.92);
            --line: rgba(93, 128, 173, 0.24);
            --text-main: #e8f2ff;
            --text-muted: #8ea7c7;
            --cyan: #4bd7ff;
            --cyan-soft: rgba(75, 215, 255, 0.12);
            --green: #2ef2a3;
            --pink: #ff5f86;
            --yellow: #ffb84d;
        }
        .stApp {
            background:
                radial-gradient(circle at 15% 15%, rgba(75, 215, 255, 0.18), transparent 20%),
                radial-gradient(circle at 85% 12%, rgba(255, 95, 134, 0.16), transparent 22%),
                radial-gradient(circle at 60% 82%, rgba(46, 242, 163, 0.12), transparent 24%),
                linear-gradient(180deg, #08101d 0%, #050b14 100%);
            color: var(--text-main);
            font-family: 'IBM Plex Sans', 'Segoe UI', sans-serif;
        }
        .stMarkdown, .stCaption, .stTextInput label, .stSlider label, .stCheckbox label,
        .stSelectSlider label, .stAlert, .stCode, .stDataFrame, .stJson, .stTabs,
        div[data-testid="stMetric"] {
            font-family: 'IBM Plex Sans', 'Segoe UI', sans-serif !important;
        }
        [data-testid="stHeader"] {
            background: linear-gradient(180deg, rgba(5, 11, 20, 0.92), rgba(5, 11, 20, 0.58));
            backdrop-filter: blur(10px);
        }
        .block-container {
            width: min(1240px, 100%);
            max-width: 1240px;
            padding-top: 4.35rem;
            padding-left: clamp(1rem, 2vw, 1.4rem);
            padding-right: clamp(1rem, 2vw, 1.4rem);
            padding-bottom: 1.5rem;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, rgba(8, 17, 31, 0.98), rgba(4, 10, 18, 0.98));
            border-right: 1px solid rgba(93, 128, 173, 0.14);
            min-width: min(20rem, 82vw);
        }
        [data-testid="stSidebar"] [data-testid="stSidebarContent"] {
            padding-top: 0.7rem;
            padding-left: 0.8rem;
            padding-right: 0.8rem;
            padding-bottom: 1rem;
        }
        [data-testid="stSidebar"] * {
            color: #dcecff;
        }
        [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
            color: #8ea7c7;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-size: 0.72rem;
            font-weight: 700;
        }
        [data-testid="stSidebar"] .stTextInput,
        [data-testid="stSidebar"] .stSlider,
        [data-testid="stSidebar"] .stSelectSlider,
        [data-testid="stSidebar"] .stCheckbox,
        [data-testid="stSidebar"] .stButton {
            margin-bottom: 0.35rem;
        }
        [data-testid="stSidebar"] .stTextInput input {
            min-height: 2.9rem;
            border-radius: 14px;
            font-family: 'IBM Plex Mono', 'Consolas', monospace !important;
            font-size: 0.9rem !important;
        }
        [data-testid="stSidebar"] .stCheckbox {
            padding-top: 0.15rem;
        }
        [data-testid="stSidebar"] .stButton > button {
            min-height: 2.8rem;
            font-weight: 800;
            letter-spacing: 0.02em;
        }
        .sidebar-hero {
            border-radius: 20px;
            border: 1px solid rgba(93, 128, 173, 0.16);
            background: linear-gradient(180deg, rgba(12, 24, 42, 0.92), rgba(7, 15, 28, 0.98));
            padding: 1rem 1rem 0.95rem;
            margin-bottom: 1rem;
            box-shadow: 0 18px 36px rgba(0, 0, 0, 0.24);
        }
        .sidebar-kicker {
            color: #4bd7ff;
            text-transform: uppercase;
            letter-spacing: 0.14em;
            font-size: 0.68rem;
            font-weight: 800;
            margin-bottom: 0.35rem;
        }
        .sidebar-title {
            color: #eff7ff;
            font-size: 1.25rem;
            font-weight: 800;
            line-height: 1.1;
            margin-bottom: 0.45rem;
        }
        .sidebar-copy {
            color: #93a8c4;
            font-size: 0.88rem;
            line-height: 1.55;
        }
        .sidebar-section-label {
            color: #eff7ff;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            font-size: 0.72rem;
            font-weight: 800;
            margin-top: 0.1rem;
            margin-bottom: 0.25rem;
        }
        .sidebar-helper {
            color: #7f9bbd;
            font-size: 0.83rem;
            line-height: 1.5;
            margin-bottom: 0.6rem;
        }
        .sidebar-divider {
            height: 1px;
            background: linear-gradient(90deg, transparent, rgba(75, 215, 255, 0.3), transparent);
            margin: 0.65rem 0 0.85rem;
        }
        .sidebar-footnote {
            color: #7f9bbd;
            font-size: 0.82rem;
            line-height: 1.45;
            margin-top: 0.35rem;
        }
        section.main [data-testid="stHorizontalBlock"] {
            align-items: stretch;
        }
        section.main [data-testid="column"] {
            min-width: 0;
        }
        .stTextInput input, .stNumberInput input, .stSelectbox div[data-baseweb="select"] > div,
        .stSlider, .stMultiSelect div[data-baseweb="select"] > div {
            background: rgba(14, 28, 48, 0.72) !important;
            border: 1px solid rgba(82, 125, 182, 0.22) !important;
            color: #e8f2ff !important;
        }
        .stButton > button {
            background: linear-gradient(135deg, rgba(75, 215, 255, 0.2), rgba(64, 98, 255, 0.22));
            color: #eff7ff;
            border: 1px solid rgba(75, 215, 255, 0.38);
            border-radius: 12px;
            box-shadow: 0 0 0 1px rgba(75, 215, 255, 0.08) inset, 0 0 22px rgba(75, 215, 255, 0.16);
        }
        .stButton > button:hover {
            border-color: rgba(75, 215, 255, 0.65);
            box-shadow: 0 0 0 1px rgba(75, 215, 255, 0.12) inset, 0 0 28px rgba(75, 215, 255, 0.24);
        }
        .stTabs [data-baseweb="tab-list"] {
            gap: 0.55rem;
            background: transparent;
        }
        .stTabs [data-baseweb="tab"] {
            background: rgba(12, 24, 42, 0.75);
            border: 1px solid rgba(93, 128, 173, 0.14);
            border-radius: 999px;
            color: #9eb4d0;
            padding: 0.55rem 1rem;
        }
        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, rgba(75, 215, 255, 0.20), rgba(64, 98, 255, 0.20));
            color: #eff8ff;
            border-color: rgba(75, 215, 255, 0.42);
            box-shadow: 0 0 26px rgba(75, 215, 255, 0.14);
        }
        .stDataFrame, .stJson {
            border-radius: 18px;
            overflow: hidden;
            border: 1px solid rgba(93, 128, 173, 0.14);
        }
        div[data-testid="stMetric"] {
            background: linear-gradient(180deg, rgba(11, 21, 38, 0.90), rgba(7, 15, 28, 0.95));
            border: 1px solid rgba(93, 128, 173, 0.14);
            border-radius: 18px;
            padding: 0.95rem 1rem;
            box-shadow: 0 18px 36px rgba(0, 0, 0, 0.22);
        }
        div[data-testid="stMetricLabel"] p {
            color: #8ea7c7;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-size: 0.76rem;
            font-weight: 700;
        }
        div[data-testid="stMetricValue"] {
            color: #eff7ff;
            font-weight: 800;
            font-size: clamp(1.5rem, 2.6vw, 2.35rem);
            line-height: 1.05;
        }
        .panel, .hero, .strip, .callout {
            border-radius: 22px;
            border: 1px solid rgba(93, 128, 173, 0.14);
            background: linear-gradient(180deg, rgba(10, 19, 34, 0.88), rgba(6, 13, 24, 0.96));
            box-shadow: 0 16px 40px rgba(0, 0, 0, 0.28), inset 0 1px 0 rgba(255, 255, 255, 0.02);
        }
        .hero {
            padding: 1.35rem 1.45rem;
            margin-bottom: 0.85rem;
            position: relative;
            overflow: visible;
            min-height: 205px;
            display: flex;
            flex-direction: column;
            justify-content: center;
        }
        .hero::after {
            content: "";
            position: absolute;
            inset: auto -80px -80px auto;
            width: 240px;
            height: 240px;
            background: radial-gradient(circle, rgba(75, 215, 255, 0.22), transparent 62%);
            pointer-events: none;
        }
        .kicker {
            color: #4bd7ff;
            font-family: 'Space Grotesk', 'IBM Plex Sans', sans-serif;
            text-transform: uppercase;
            letter-spacing: 0.14em;
            font-size: 0.72rem;
            font-weight: 800;
            margin-bottom: 0.55rem;
        }
        .hero-title {
            color: #eff7ff;
            font-family: 'Space Grotesk', 'IBM Plex Sans', sans-serif;
            font-size: 2.35rem;
            line-height: 1.02;
            font-weight: 900;
            margin-bottom: 0.45rem;
            max-width: 44rem;
            display: block;
        }
        .hero-copy {
            color: #93a8c4;
            font-size: 0.98rem;
            max-width: 56rem;
            line-height: 1.58;
            display: block;
        }
        .hero-pills {
            display: flex;
            gap: 0.55rem;
            flex-wrap: wrap;
            margin-top: 0.8rem;
            position: relative;
            z-index: 2;
        }
        .pill {
            border-radius: 999px;
            background: rgba(75, 215, 255, 0.08);
            border: 1px solid rgba(75, 215, 255, 0.18);
            color: #cdeaff;
            padding: 0.42rem 0.74rem;
            font-size: 0.8rem;
            font-weight: 600;
        }
        .risk-panel {
            padding: 1.1rem;
            min-height: 305px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
        }
        .risk-label {
            color: #8ea7c7;
            font-family: 'Space Grotesk', 'IBM Plex Sans', sans-serif;
            text-transform: uppercase;
            letter-spacing: 0.12em;
            font-size: 0.74rem;
            font-weight: 700;
            margin-bottom: 0.7rem;
        }
        .risk-core {
            display: flex;
            gap: 1rem;
            align-items: center;
            margin-bottom: 0.8rem;
        }
        .risk-ring {
            width: 170px;
            height: 170px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            position: relative;
            background: radial-gradient(circle at 50% 50%, rgba(11, 21, 38, 0.95), rgba(5, 12, 22, 0.98));
            border: 1px solid rgba(93, 128, 173, 0.24);
        }
        .risk-ring::before {
            content: "";
            position: absolute;
            inset: 14px;
            border-radius: 50%;
            border: 1px solid rgba(255, 255, 255, 0.05);
        }
        .risk-ring::after {
            content: "";
            position: absolute;
            inset: -1px;
            border-radius: 50%;
        }
        .risk-score {
            font-family: 'Space Grotesk', 'IBM Plex Sans', sans-serif;
            font-size: 3rem;
            font-weight: 900;
            line-height: 1;
        }
        .risk-side {
            flex: 1;
        }
        .status-chip {
            display: inline-block;
            border-radius: 999px;
            padding: 0.45rem 0.8rem;
            font-size: 0.82rem;
            font-weight: 800;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-bottom: 0.85rem;
        }
        .risk-copy {
            color: #93a8c4;
            line-height: 1.55;
            font-size: 0.95rem;
        }
        .quad-grid {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 0.75rem;
            margin-top: 1rem;
        }
        .signal-box {
            background: rgba(75, 215, 255, 0.05);
            border: 1px solid rgba(75, 215, 255, 0.12);
            border-radius: 16px;
            padding: 0.8rem 0.9rem;
        }
        .signal-label {
            color: #7f9bbd;
            font-family: 'Space Grotesk', 'IBM Plex Sans', sans-serif;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-size: 0.72rem;
            font-weight: 700;
            margin-bottom: 0.35rem;
        }
        .signal-value {
            color: #eff7ff;
            font-size: 1.12rem;
            font-weight: 800;
        }
        .callout {
            padding: 1rem;
            min-height: 305px;
        }
        .callout-title {
            color: #eff7ff;
            font-size: 1rem;
            font-weight: 800;
            margin-bottom: 0.7rem;
        }
        .callout-copy {
            color: #93a8c4;
            line-height: 1.58;
            font-size: 0.94rem;
        }
        .strip {
            padding: 0.9rem 0.95rem;
            margin-bottom: 0.75rem;
        }
        .strip-title {
            color: #7f9bbd;
            font-family: 'Space Grotesk', 'IBM Plex Sans', sans-serif;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            font-size: 0.72rem;
            font-weight: 700;
            margin-bottom: 0.55rem;
        }
        .strip-value {
            color: #eff7ff;
            font-size: 1.6rem;
            font-weight: 800;
            line-height: 1.1;
            margin-bottom: 0.25rem;
        }
        .strip-note {
            color: #8ea7c7;
            font-size: 0.88rem;
        }
        .block {
            padding: 0.95rem 1rem;
            margin-top: 0.45rem;
            margin-bottom: 0.8rem;
        }
        .block-title {
            color: #eff7ff;
            font-family: 'Space Grotesk', 'IBM Plex Sans', sans-serif;
            font-weight: 800;
            font-size: 1rem;
            margin-bottom: 0.55rem;
        }
        .block-copy {
            color: #93a8c4;
            line-height: 1.58;
            font-size: 0.94rem;
        }
        .glow-line {
            height: 1px;
            background: linear-gradient(90deg, transparent, rgba(75, 215, 255, 0.45), transparent);
            margin: 0.8rem 0 1rem 0;
        }
        .hero-inner {
            position: relative;
            z-index: 2;
            width: 100%;
            display: block;
        }
        .section-gap-tight {
            height: 0.95rem;
        }
        @media (max-width: 1200px) {
            .block-container {
                padding-top: 4rem;
            }
            .risk-core {
                flex-direction: column;
                align-items: flex-start;
            }
            .risk-panel, .callout {
                min-height: auto;
            }
            .risk-ring {
                width: 150px;
                height: 150px;
            }
        }
        @media (max-width: 980px) {
            .block-container {
                padding-top: 3.7rem;
                padding-left: 0.9rem;
                padding-right: 0.9rem;
            }
            section.main [data-testid="stHorizontalBlock"] {
                flex-wrap: wrap;
                gap: 0.9rem;
            }
            section.main [data-testid="column"] {
                flex: 1 1 100% !important;
                width: 100% !important;
            }
            .hero-title {
                font-size: 1.95rem;
            }
            .quad-grid {
                grid-template-columns: 1fr;
            }
            .section-gap-tight {
                height: 0.75rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_top_banner(account):
    short_account = account if not account else f"{account[:8]}...{account[-8:]}"
    left, right = st.columns([0.76, 0.24], gap="large")

    with left:
        st.markdown("### Pacifica - RiskSentinel")
        st.markdown("## Real-time behavioral risk intelligence for Pacifica")
        st.caption(
            "RiskSentinel analyzes Pacifica trading activity in real time, combining behavioral signals "
            "and anomaly detection to surface suspicious account patterns early."
        )

    with right:
        st.metric("Tracked Wallet", short_account)
        st.caption("Behavioral Risk Engine")

    st.markdown("---")


def render_stat_strip(title, value, note):
    st.markdown(
        f"""
        <div class="strip">
            <div class="strip-title">{title}</div>
            <div class="strip-value">{value}</div>
            <div class="strip-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_risk_summary(result):
    theme = SEVERITY_THEME[result["severity"]]
    features = result["features"]
    ring_style = f"box-shadow: 0 0 0 1px {theme['glow']} inset, 0 0 34px {theme['glow']};"
    score_style = f"color: {theme['accent']}; text-shadow: 0 0 18px {theme['glow']};"
    chip_style = f"background: {theme['soft']}; color: {theme['accent']}; border: 1px solid {theme['glow']};"

    left, right = st.columns([1.22, 0.78], gap="large")
    with left:
        st.markdown(
            f"""
            <div class="panel risk-panel">
                <div>
                    <div class="risk-label">Live risk engine</div>
                    <div class="risk-core">
                        <div class="risk-ring" style="{ring_style}">
                            <div class="risk-score" style="{score_style}">{result['risk_score']:.1f}</div>
                        </div>
                        <div class="risk-side">
                            <div class="status-chip" style="{chip_style}">{theme['label']}</div>
                            <div class="risk-copy">
                                Blends heuristic signals with an ML anomaly score.
                                More switching, larger notional, or higher margin pressure push risk higher.
                            </div>
                        </div>
                    </div>
                </div>
                <div class="quad-grid">
                    <div class="signal-box">
                        <div class="signal-label">Heuristic</div>
                        <div class="signal-value">{result['heuristic_score']}</div>
                    </div>
                    <div class="signal-box">
                        <div class="signal-label">ML Signal</div>
                        <div class="signal-value">{result['ml_score'] if result['ml_score'] is not None else 'Warm-up'}</div>
                    </div>
                    <div class="signal-box">
                        <div class="signal-label">Side Switches</div>
                        <div class="signal-value">{features['side_switches']}</div>
                    </div>
                    <div class="signal-box">
                        <div class="signal-label">Margin Ratio</div>
                        <div class="signal-value">{format_percent(features['margin_ratio'])}</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right:
        st.markdown(
            """
            <div class="callout">
                <div class="callout-title">Quick read</div>
                <div class="callout-copy">
                    The left panel shows the account's current risk state.
                    More activity and larger exposure push the score up.
                </div>
                <div class="glow-line"></div>
                <div class="callout-title">Demo trigger</div>
                <div class="callout-copy">
                    Use an active account or run a small burst.
                    The fastest changes usually appear in trade count, side flips, and severity.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.code(
            "python attacker.py --execute --bursts 2 --amount 0.001 --symbol BTC",
            language="bash",
        )


def render_metrics(result):
    account = result["account"]
    features = result["features"]

    row1 = st.columns(4, gap="medium")
    items1 = [
        ("Account Equity", f"${format_number(account.get('account_equity'))}", "available capital on testnet"),
        ("Available Spend", f"${format_number(account.get('available_to_spend'))}", "free margin"),
        ("Open Positions", str(features["position_count"]), "current exposure"),
        ("Trade Count", str(features["trade_count"]), "events analyzed"),
    ]
    for column, item in zip(row1, items1):
        with column:
            render_stat_strip(*item)

    row2 = st.columns(4, gap="medium")
    items2 = [
        ("Total Notional", f"${format_number(features['total_notional'])}", "sampled size"),
        ("Abs PnL", f"${format_number(features['absolute_pnl'])}", "sampled PnL magnitude"),
        ("Funding Events", str(features["funding_events"]), "records captured"),
        ("Liquidation Flags", str(features["liquidation_count"]), "non-normal trade causes"),
    ]
    for column, item in zip(row2, items2):
        with column:
            render_stat_strip(*item)


def render_context_panels():
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(
            """
            <div class="block panel">
                <div class="block-title">What this monitor does</div>
                <div class="block-copy">
                    Reads account, position, trade, and funding data,
                    then converts them into one simple risk signal.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.markdown(
            """
            <div class="block panel">
                <div class="block-title">What matters in demo</div>
                <div class="block-copy">
                    Watch trade count, direction flips, total notional,
                    exposure, and severity.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(
            """
            <div class="block panel">
                <div class="block-title">Project thesis</div>
                <div class="block-copy">
                    <strong>RiskSentinel</strong> turns raw Pacifica trading activity into clear,
                    real-time behavioral risk signals before suspicious patterns escalate.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_table(title, rows, columns, empty_message):
    st.markdown(f"### {title}")
    frame = safe_frame(rows, columns)
    if frame.empty:
        st.info(empty_message)
        return
    st.dataframe(frame, use_container_width=True, hide_index=True)


def render_sidebar_intro():
    st.markdown(
        """
        <div class="sidebar-hero">
            <div class="sidebar-kicker">RiskSentinel Console</div>
            <div class="sidebar-title">Terminal Controls</div>
            <div class="sidebar-copy">
                Point the dashboard at a Pacifica account, tune the analysis window,
                and refresh the detector on demand.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_section(title, helper):
    st.markdown(f'<div class="sidebar-section-label">{title}</div>', unsafe_allow_html=True)
    st.markdown(f'<div class="sidebar-helper">{helper}</div>', unsafe_allow_html=True)


def main():
    st.set_page_config(
        page_title="Pacifica RiskSentinel",
        page_icon="P",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_styles()

    with st.sidebar:
        render_sidebar_intro()
        default_account = resolve_default_account()
        render_sidebar_section(
            "Account target",
            "Load the default wallet from your local keypair or paste another Pacifica account.",
        )
        raw_account = st.text_input("Account", value=default_account, placeholder="Enter Pacifica account")

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)
        render_sidebar_section(
            "Sampling window",
            "Control how much trade and funding history is pulled into the risk score.",
        )
        trade_limit = st.slider("Trade window", min_value=10, max_value=200, value=50, step=10)
        funding_limit = st.slider("Funding window", min_value=5, max_value=100, value=20, step=5)

        st.markdown('<div class="sidebar-divider"></div>', unsafe_allow_html=True)
        render_sidebar_section(
            "Refresh behavior",
            "Keep updates manual or let the dashboard poll every few seconds.",
        )
        auto_refresh = st.select_slider("Auto refresh", options=[0, 5, 10, 15, 30], value=0)
        show_technical = st.checkbox("Show technical data", value=False)
        refresh_now = st.button("Refresh now", use_container_width=True)
        st.markdown(
            '<div class="sidebar-footnote">Set auto refresh to 0 if you want manual refresh only.</div>',
            unsafe_allow_html=True,
        )

    if refresh_now:
        st.rerun()

    account = sanitize_account_input(raw_account)

    if raw_account and account != raw_account:
        st.caption("Whitespace was removed from the pasted account address.")

    if not account:
        st.error("Account address is empty. Enter one from the sidebar or make sure `.env` is valid.")
        return

    try:
        with st.spinner("Syncing Pacifica data stream..."):
            snapshot = fetch_account_snapshot(account, trade_limit=trade_limit, funding_limit=funding_limit)
    except Exception as exc:
        st.error(f"Failed to fetch Pacifica data: {exc}")
        return

    snapshot_errors = collect_snapshot_errors(snapshot)
    if snapshot_errors and not any((snapshot.get(name) or {}).get("success") for name in ["account", "positions", "trades", "funding"]):
        st.error(
            "This address could not be loaded from Pacifica. Check that it is a valid Pacifica/Solana account address and try again."
        )
        st.caption(" | ".join(snapshot_errors))
        return

    result = compute_risk_score(snapshot)

    trades = snapshot["trades"].get("data") or []
    positions = snapshot["positions"].get("data") or []
    funding = snapshot["funding"].get("data") or []
    account_data = snapshot["account"].get("data") or {}
    has_activity = has_meaningful_activity(account_data, positions, trades, funding)

    render_top_banner(account)
    render_risk_summary(result)
    st.markdown('<div class="section-gap-tight"></div>', unsafe_allow_html=True)
    render_metrics(result)
    render_context_panels()

    if not has_activity:
        st.info(
            "This address is valid, but no Pacifica trading activity was found yet. "
            "Try an account that has deposits, positions, trades, or funding history."
        )

    tab_names = ["Overview", "Trades", "Positions", "Funding"]
    if show_technical:
        tab_names.append("Raw JSON")
    tabs = st.tabs(tab_names)
    overview_tab, trades_tab, positions_tab, funding_tab = tabs[:4]
    raw_tab = tabs[4] if show_technical else None

    with overview_tab:
        metrics = st.columns(4, gap="medium")
        metrics[0].metric("Severity", SEVERITY_THEME[result["severity"]]["label"])
        metrics[1].metric("Heuristic", result["heuristic_score"])
        metrics[2].metric("ML Signal", result["ml_score"] if result["ml_score"] is not None else "Warm-up")
        metrics[3].metric("Margin Ratio", format_percent(result["features"]["margin_ratio"]))
        left, right = st.columns([1.1, 0.9], gap="large")
        with left:
            st.markdown("### Detector summary")
            st.write(
                "The risk score combines heuristics with an ML anomaly signal."
                " It reacts to activity volume, side switching, notional, funding, liquidation flags, and margin ratio."
            )
            st.write(
                "The sidebar address field can inspect other Pacifica accounts if they have activity."
            )
        with right:
            st.markdown("### Current snapshot")
            st.json(
                {
                    "risk_score": result["risk_score"],
                    "severity": result["severity"],
                    "trade_count": result["features"]["trade_count"],
                    "position_count": result["features"]["position_count"],
                    "funding_events": result["features"]["funding_events"],
                }
            )

    with trades_tab:
        render_table(
            "Recent trades",
            trades,
            ["created_at", "symbol", "side", "event_type", "cause", "amount", "price", "pnl", "fee"],
            "No trade history yet. If beta trading access is enabled, run a small attacker burst to generate activity.",
        )

    with positions_tab:
        render_table(
            "Open positions",
            positions,
            ["updated_at", "symbol", "side", "amount", "entry_price", "funding", "isolated"],
            "No open positions yet. That is normal if this account has not executed trades recently.",
        )

    with funding_tab:
        render_table(
            "Funding history",
            funding,
            ["created_at", "symbol", "side", "amount", "rate", "payout"],
            "Funding history is still empty. This data becomes useful once there are relevant positions or trades.",
        )

    if raw_tab is not None:
        with raw_tab:
            st.markdown("### Raw snapshot")
            st.json(snapshot)

    if auto_refresh > 0:
        st.caption(f"Auto refresh is active. The dashboard will reload again in {auto_refresh} seconds.")
        time.sleep(auto_refresh)
        st.rerun()


if __name__ == "__main__":
    main()
