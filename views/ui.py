"""Shared branding, kinetic theme-aware CSS, theme detection, and UI helpers.

- Uses built-in Streamlit APIs + CSS animations + optional HTML5 Canvas/SVG components (views/dynamic.py).
- Adapts cleanly to both [theme.light] and [theme.dark] (no hard-coded white/black UI bg/text).
- Respects prefers-reduced-motion.
- Exam-taking view uses .iti-exam-mode-marker so background orbs pause and entry animations do not replay on clicks.
"""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

APP_NAME = "ITI Examination System"
LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"

_STATUS_STYLES = {
    "Open": ("rgba(46, 160, 95, 0.16)", "#2EA05F"),
    "Submitted": ("rgba(66, 133, 214, 0.16)", "#4285D6"),
    "Upcoming": ("rgba(217, 148, 30, 0.16)", "#C98A1A"),
    "Closed": ("rgba(185, 43, 43, 0.18)", "#C92A2A"),
    "Expired": ("rgba(130, 130, 140, 0.20)", "currentColor"),
    "Missed": ("rgba(185, 43, 43, 0.22)", "#C92A2A"),
    "Pending": ("rgba(130, 130, 140, 0.16)", "currentColor"),
    "Active": ("rgba(46, 160, 95, 0.16)", "#2EA05F"),
    "Inactive": ("rgba(185, 43, 43, 0.16)", "#C92A2A"),
    "Correct": ("rgba(46, 160, 95, 0.16)", "#2EA05F"),
    "Wrong": ("rgba(185, 43, 43, 0.18)", "#C92A2A"),
    "MCQ": ("rgba(158, 27, 27, 0.15)", "#C92A2A"),
    "TF": ("rgba(66, 133, 214, 0.16)", "#4285D6"),
}


def is_dark_mode() -> bool:
    """Return True if Streamlit's active theme is dark (server-side st.context.theme)."""
    try:
        theme = getattr(st.context, "theme", None)
        t_type = getattr(theme, "type", None) or (theme.get("type") if isinstance(theme, dict) else None)
        return str(t_type).lower() == "dark"
    except Exception:
        return False


def inject_css() -> None:
    """Apply kinetic, GPU-accelerated CSS animations and editorial styling."""
    st.markdown(
        """
        <style>
            /* ==================== KEYFRAMES ==================== */
            @keyframes itiSpringIn {
                0% {
                    opacity: 0;
                    transform: translateY(14px) scale(0.985);
                }
                65% {
                    opacity: 1;
                    transform: translateY(-2px) scale(1.003);
                }
                100% {
                    opacity: 1;
                    transform: translateY(0) scale(1);
                }
            }

            @keyframes itiOrbFloatA {
                0%   { transform: translate(-8%, -6%) scale(1); }
                33%  { transform: translate(8%, 4%) scale(1.12); }
                66%  { transform: translate(2%, 12%) scale(0.96); }
                100% { transform: translate(-8%, -6%) scale(1); }
            }

            @keyframes itiOrbFloatB {
                0%   { transform: translate(6%, 8%) scale(1.04); }
                50%  { transform: translate(-10%, -4%) scale(1.14); }
                100% { transform: translate(6%, 8%) scale(1.04); }
            }

            @keyframes itiGridShift {
                0%   { background-position: 0 0; }
                100% { background-position: 44px 44px; }
            }

            @keyframes itiPulseLow {
                0%, 100% {
                    box-shadow: 0 0 0 0 rgba(201, 42, 42, 0.45);
                    border-color: rgba(201, 42, 42, 0.6);
                }
                50% {
                    box-shadow: 0 0 0 8px rgba(201, 42, 42, 0);
                    border-color: rgba(201, 42, 42, 1);
                }
            }

            @keyframes itiLivePulse {
                0%, 100% { transform: scale(1); opacity: 1; }
                50%      { transform: scale(1.75); opacity: 0.2; }
            }

            @keyframes itiProgressShine {
                0%   { background-position: 0 0; }
                100% { background-position: 28px 0; }
            }

            @keyframes itiShimmerText {
                0%   { background-position: 0% 50%; }
                100% { background-position: 200% 50%; }
            }

            @keyframes itiGlowPulse {
                0%, 100% { box-shadow: 0 0 0 0 rgba(185, 43, 43, 0.0), 0 8px 24px rgba(158, 27, 27, 0.08); }
                50%      { box-shadow: 0 0 18px 0 rgba(201, 42, 42, 0.16), 0 12px 30px rgba(158, 27, 27, 0.14); }
            }

            /* ==================== ANIMATED AMBIENT BACKGROUND ==================== */
            .stApp {
                overflow-x: hidden;
            }
            .stApp::before,
            .stApp::after {
                content: "";
                position: fixed;
                inset: 0;
                pointer-events: none;
                z-index: 0;
            }
            .stApp::before {
                background:
                    radial-gradient(ellipse 46% 38% at 14% 16%, rgba(158, 27, 27, 0.14), transparent 72%),
                    radial-gradient(ellipse 40% 34% at 88% 82%, rgba(201, 42, 42, 0.11), transparent 72%);
                animation: itiOrbFloatA 18s ease-in-out infinite;
                filter: blur(28px);
            }
            .stApp::after {
                background-image: radial-gradient(color-mix(in srgb, currentColor 9%, transparent) 1px, transparent 1px);
                background-size: 44px 44px;
                opacity: 0.28;
                animation: itiGridShift 28s linear infinite;
            }
            /* Keep exam-taking mode super calm and focused */
            .stApp:has(.iti-exam-mode-marker)::before,
            .stApp:has(.iti-exam-mode-marker)::after {
                animation: none !important;
                opacity: 0.12;
            }

            /* ==================== LAYOUT ==================== */
            .block-container {
                position: relative;
                z-index: 1;
                padding-top: 1.5rem;
                padding-bottom: 2.75rem;
                max-width: 1220px;
            }

            /* Opt-out scope so exam question clicks never replay entry animations */
            .block-container:has(.iti-exam-mode-marker) div[data-testid="stVerticalBlockBorderWrapper"],
            .block-container:has(.iti-exam-mode-marker) div[data-testid="stMetric"],
            .block-container:has(.iti-exam-mode-marker) .iti-page-header,
            .block-container:has(.iti-exam-mode-marker) .iti-enter {
                animation: none !important;
            }
            .block-container:has(.iti-exam-mode-marker) div[data-testid="stVerticalBlockBorderWrapper"]:hover {
                transform: none;
                box-shadow: none;
            }

            /* ==================== LOGO PLATE ==================== */
            .iti-logo-plate {
                display: inline-flex;
                align-items: center;
                padding: 0.45rem 0.78rem;
                border-radius: 12px;
                background: rgba(247, 245, 245, 0.96);
                border: 1px solid rgba(158, 27, 27, 0.24);
                margin-bottom: 0.75rem;
                box-shadow: 0 4px 14px rgba(0, 0, 0, 0.08);
                transition: transform 0.22s ease, box-shadow 0.22s ease;
            }
            .iti-logo-plate:hover {
                transform: translateY(-2px) scale(1.02);
                box-shadow: 0 8px 20px rgba(158, 27, 27, 0.18);
            }
            .iti-logo-plate img {
                display: block;
                height: 36px;
                width: auto;
            }
            .iti-logo-plate-sm img {
                height: 30px;
            }

            /* ==================== PAGE HEADER (FALLBACK) ==================== */
            .iti-page-header {
                position: relative;
                overflow: hidden;
                padding: 1.35rem 1.5rem 1.25rem 1.5rem;
                border-radius: 14px;
                border: 1px solid color-mix(in srgb, currentColor 13%, transparent);
                background:
                    radial-gradient(ellipse 65% 110% at 6% 10%, rgba(158, 27, 27, 0.16), transparent 62%),
                    radial-gradient(ellipse 50% 90% at 96% 90%, rgba(201, 42, 42, 0.09), transparent 65%);
                margin-bottom: 1.15rem;
                animation: itiSpringIn 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;
            }
            .iti-eyebrow {
                font-size: 0.72rem;
                font-weight: 700;
                letter-spacing: 0.15em;
                text-transform: uppercase;
                background: linear-gradient(90deg, #9E1B1B, #E04848, #9E1B1B);
                background-size: 200% auto;
                -webkit-background-clip: text;
                background-clip: text;
                color: transparent;
                animation: itiShimmerText 5s linear infinite;
                margin-bottom: 0.35rem;
            }
            .iti-page-title {
                font-size: clamp(1.55rem, 2.5vw, 2.2rem);
                font-weight: 800;
                line-height: 1.06;
                letter-spacing: -0.025em;
                text-transform: uppercase;
                margin: 0;
            }
            .iti-page-subtitle {
                font-size: 0.94rem;
                line-height: 1.45;
                opacity: 0.76;
                margin: 0.38rem 0 0 0;
            }

            /* Auth card title */
            .iti-auth-eyebrow {
                font-size: 0.72rem;
                font-weight: 800;
                letter-spacing: 0.15em;
                text-transform: uppercase;
                color: #C92A2A;
                margin-bottom: 0.2rem;
            }
            .iti-auth-heading {
                font-size: 1.55rem;
                font-weight: 800;
                letter-spacing: -0.02em;
                text-transform: uppercase;
                margin: 0 0 0.75rem 0;
            }

            /* ==================== KINETIC CARDS & METRICS ==================== */
            div[data-testid="stVerticalBlockBorderWrapper"] {
                backdrop-filter: blur(6px);
                -webkit-backdrop-filter: blur(6px);
                transition: transform 0.28s cubic-bezier(0.22, 1, 0.36, 1),
                            border-color 0.25s ease,
                            box-shadow 0.28s ease;
                animation: itiSpringIn 0.48s cubic-bezier(0.22, 1, 0.36, 1) both;
            }
            div[data-testid="stVerticalBlockBorderWrapper"]:hover {
                border-color: rgba(201, 42, 42, 0.55);
                box-shadow: 0 14px 34px rgba(158, 27, 27, 0.15);
                transform: translateY(-4px);
            }

            div[data-testid="stMetric"] {
                border: 1px solid color-mix(in srgb, currentColor 13%, transparent);
                border-left: 4px solid #9E1B1B;
                border-radius: 12px;
                padding: 0.85rem 1.05rem;
                background: color-mix(in srgb, currentColor 3%, transparent);
                transition: transform 0.24s cubic-bezier(0.22, 1, 0.36, 1),
                            border-color 0.22s ease,
                            box-shadow 0.24s ease;
                animation: itiSpringIn 0.48s cubic-bezier(0.22, 1, 0.36, 1) both;
            }
            div[data-testid="stMetric"]:hover {
                transform: translateY(-3px);
                border-color: rgba(201, 42, 42, 0.55);
                box-shadow: 0 10px 24px rgba(158, 27, 27, 0.14);
            }

            /* Staggered reveals across columns */
            div[data-testid="stHorizontalBlock"] > div:nth-child(2) div[data-testid="stMetric"],
            div[data-testid="stHorizontalBlock"] > div:nth-child(2) div[data-testid="stVerticalBlockBorderWrapper"] {
                animation-delay: 0.06s;
            }
            div[data-testid="stHorizontalBlock"] > div:nth-child(3) div[data-testid="stMetric"],
            div[data-testid="stHorizontalBlock"] > div:nth-child(3) div[data-testid="stVerticalBlockBorderWrapper"] {
                animation-delay: 0.12s;
            }
            div[data-testid="stHorizontalBlock"] > div:nth-child(4) div[data-testid="stMetric"],
            div[data-testid="stHorizontalBlock"] > div:nth-child(4) div[data-testid="stVerticalBlockBorderWrapper"] {
                animation-delay: 0.18s;
            }

            /* ==================== BUTTONS WITH LIGHT-SWEEP SHINE ==================== */
            button[kind="primary"] {
                position: relative;
                overflow: hidden;
                transition: transform 0.18s cubic-bezier(0.22, 1, 0.36, 1),
                            box-shadow 0.22s ease;
            }
            button[kind="primary"]::after {
                content: "";
                position: absolute;
                top: -20%;
                left: -60%;
                width: 45%;
                height: 140%;
                background: linear-gradient(110deg, transparent, rgba(255, 255, 255, 0.28), transparent);
                transform: skewX(-22deg);
                transition: left 0.55s cubic-bezier(0.22, 1, 0.36, 1);
                pointer-events: none;
            }
            button[kind="primary"]:hover {
                transform: translateY(-2px);
                box-shadow: 0 10px 24px rgba(158, 27, 27, 0.32);
            }
            button[kind="primary"]:hover::after {
                left: 125%;
            }
            button[kind="primary"]:active {
                transform: translateY(0) scale(0.98);
            }

            button[kind="secondary"] {
                transition: transform 0.16s ease, border-color 0.18s ease, box-shadow 0.18s ease;
            }
            button[kind="secondary"]:hover {
                transform: translateY(-1px);
                border-color: rgba(201, 42, 42, 0.5);
                box-shadow: 0 4px 12px rgba(158, 27, 27, 0.10);
            }

            button[data-baseweb="tab"] {
                transition: color 0.18s ease, background-color 0.18s ease, transform 0.18s ease;
                border-radius: 10px 10px 0 0;
            }
            button[data-baseweb="tab"]:hover {
                background: rgba(158, 27, 27, 0.08);
                transform: translateY(-1px);
            }

            /* ==================== ANIMATED PROGRESS BAR ==================== */
            div[data-testid="stProgress"] > div > div > div > div {
                transition: width 0.65s cubic-bezier(0.22, 1, 0.36, 1);
                background-image: linear-gradient(
                    45deg,
                    rgba(255, 255, 255, 0.22) 25%,
                    transparent 25%,
                    transparent 50%,
                    rgba(255, 255, 255, 0.22) 50%,
                    rgba(255, 255, 255, 0.22) 75%,
                    transparent 75%,
                    transparent
                );
                background-size: 28px 28px;
                animation: itiProgressShine 1.1s linear infinite;
            }

            /* ==================== SIDEBAR ==================== */
            .iti-sidebar-brand {
                border-bottom: 2px solid #9E1B1B;
                padding-bottom: 0.55rem;
                margin-bottom: 0.7rem;
            }
            .iti-sidebar-brand h2 {
                color: #C92A2A;
                font-size: 1.08rem;
                font-weight: 800;
                text-transform: uppercase;
                letter-spacing: 0.02em;
                margin: 0;
                line-height: 1.22;
            }
            .iti-sidebar-brand span {
                opacity: 0.68;
                font-size: 0.76rem;
                letter-spacing: 0.04em;
            }
            .iti-user-card {
                padding: 0.68rem 0.85rem;
                border-radius: 12px;
                border: 1px solid color-mix(in srgb, currentColor 13%, transparent);
                background:
                    radial-gradient(circle at 0% 0%, rgba(158, 27, 27, 0.12), transparent 65%),
                    color-mix(in srgb, currentColor 3%, transparent);
                margin-bottom: 0.7rem;
                font-size: 0.84rem;
                line-height: 1.45;
                transition: transform 0.2s ease, border-color 0.2s ease;
            }
            .iti-user-card:hover {
                transform: translateX(3px);
                border-color: rgba(201, 42, 42, 0.45);
            }
            .iti-user-name { font-weight: 800; font-size: 0.92rem; margin-bottom: 0.12rem; }
            .iti-user-meta { opacity: 0.74; font-size: 0.78rem; }

            /* ==================== BADGES WITH PULSING LIVE DOT ==================== */
            .iti-badge {
                display: inline-flex;
                align-items: center;
                gap: 0.38rem;
                padding: 0.22rem 0.7rem;
                border-radius: 999px;
                font-size: 0.72rem;
                font-weight: 800;
                letter-spacing: 0.05em;
                text-transform: uppercase;
            }
            .iti-live-dot {
                position: relative;
                display: inline-block;
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background: #2EA05F;
            }
            .iti-live-dot::after {
                content: "";
                position: absolute;
                inset: 0;
                border-radius: 50%;
                background: #2EA05F;
                animation: itiLivePulse 1.6s ease-out infinite;
            }

            .iti-card-title {
                margin: 0.4rem 0 0.35rem 0;
                font-size: 1.15rem;
                font-weight: 800;
                letter-spacing: -0.015em;
            }
            .iti-meta {
                opacity: 0.78;
                font-size: 0.86rem;
                margin-bottom: 0.2rem;
            }
            .iti-empty {
                text-align: center;
                padding: 2rem 1.25rem;
                border-radius: 14px;
                border: 1px dashed color-mix(in srgb, currentColor 22%, transparent);
                background: color-mix(in srgb, currentColor 2%, transparent);
                margin: 0.6rem 0;
                animation: itiSpringIn 0.4s ease both;
            }
            .iti-empty-title { font-size: 1.04rem; font-weight: 800; margin-bottom: 0.25rem; }
            .iti-empty-desc { font-size: 0.88rem; opacity: 0.74; }

            /* ==================== FLOATING EXAM TIMER POPUP & REVIEW ==================== */
            .block-container:has(.iti-exam-mode-marker) {
                padding-bottom: 6.5rem;
            }
            .iti-timer-popup {
                position: fixed;
                right: 1.5rem;
                bottom: 1.4rem;
                z-index: 999;
                min-width: 215px;
                padding: 0.8rem 1.05rem 0.78rem 1.05rem;
                border-radius: 16px;
                backdrop-filter: blur(14px);
                -webkit-backdrop-filter: blur(14px);
                box-shadow: 0 12px 32px rgba(0, 0, 0, 0.24);
                transition: background-color 0.3s ease, border-color 0.3s ease, color 0.3s ease, transform 0.2s ease;
            }
            .iti-timer-popup:hover {
                transform: translateY(-2px);
            }
            .iti-timer-popup-light {
                background: rgba(255, 255, 255, 0.96);
                color: #1B1B1E;
            }
            .iti-timer-popup-dark {
                background: rgba(25, 25, 32, 0.96);
                color: #F1F0F2;
            }
            .iti-timer-ok {
                border: 1px solid rgba(158, 27, 27, 0.28);
                border-left: 4px solid #9E1B1B;
            }
            .iti-timer-warn {
                border: 1px solid rgba(217, 148, 30, 0.65);
                border-left: 4px solid #C98A1A;
                box-shadow: 0 12px 32px rgba(217, 148, 30, 0.18);
            }
            .iti-timer-low {
                border: 1px solid rgba(201, 42, 42, 0.85);
                border-left: 4px solid #C92A2A;
                animation: itiPulseLow 1.1s ease-in-out infinite;
            }
            .iti-timer-head {
                display: flex;
                align-items: center;
                gap: 0.42rem;
                font-size: 0.66rem;
                font-weight: 800;
                letter-spacing: 0.13em;
                text-transform: uppercase;
                opacity: 0.78;
                margin-bottom: 0.2rem;
            }
            .iti-timer-dot {
                width: 7px;
                height: 7px;
                border-radius: 50%;
                background: #9E1B1B;
                display: inline-block;
            }
            .iti-timer-warn .iti-timer-dot { background: #C98A1A; }
            .iti-timer-low .iti-timer-dot {
                background: #C92A2A;
                animation: itiLivePulse 1s ease-in-out infinite;
            }
            .iti-timer-clock {
                font-size: 1.55rem;
                font-weight: 900;
                letter-spacing: 0.02em;
                font-variant-numeric: tabular-nums;
                line-height: 1.1;
            }
            .iti-timer-warn .iti-timer-clock { color: #C98A1A; }
            .iti-timer-low .iti-timer-clock { color: #C92A2A; }
            .iti-timer-note {
                font-size: 0.74rem;
                opacity: 0.72;
                margin-top: 0.24rem;
                line-height: 1.25;
            }
            @media (max-width: 768px) {
                .iti-timer-popup {
                    left: 0.75rem;
                    right: 0.75rem;
                    bottom: 0.75rem;
                    min-width: 0;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                    gap: 0.75rem;
                    padding: 0.65rem 0.9rem;
                }
                .iti-timer-note { margin-top: 0; text-align: right; }
            }

            .iti-review-choice {
                padding: 0.5rem 0.8rem;
                margin: 0.28rem 0;
                border-radius: 9px;
                border: 1px solid color-mix(in srgb, currentColor 12%, transparent);
                font-size: 0.92rem;
                transition: transform 0.18s ease, background-color 0.2s ease;
            }
            .iti-review-choice:hover { transform: translateX(4px); }
            .iti-review-choice-correct {
                border-color: rgba(46, 160, 95, 0.55);
                background: rgba(46, 160, 95, 0.14);
            }
            .iti-review-choice-wrong {
                border-color: rgba(201, 42, 42, 0.55);
                background: rgba(201, 42, 42, 0.14);
            }

            .iti-score-box {
                text-align: center;
                padding: 1.5rem 1.25rem;
                border-radius: 14px;
                border: 1px solid color-mix(in srgb, currentColor 14%, transparent);
                background:
                    radial-gradient(ellipse 80% 90% at 50% 0%, rgba(158, 27, 27, 0.16), transparent 70%);
                margin-bottom: 1rem;
                animation: itiSpringIn 0.48s cubic-bezier(0.22, 1, 0.36, 1) both;
            }
            .iti-score-big {
                font-size: clamp(2.1rem, 4vw, 2.8rem);
                font-weight: 800;
                color: #C92A2A;
                letter-spacing: -0.02em;
                margin: 0.3rem 0;
            }

            /* ==================== DIALOGS & IFRAMES ==================== */
            div[data-testid="stDialog"] > div {
                animation: itiSpringIn 0.32s cubic-bezier(0.22, 1, 0.36, 1) both;
            }
            iframe[title="streamlit_components_v1.html"] {
                border: none !important;
                background: transparent !important;
            }

            /* ==================== RESPONSIVE ==================== */
            @media (max-width: 768px) {
                .block-container {
                    padding-top: 0.9rem;
                    padding-left: 0.75rem;
                    padding-right: 0.75rem;
                }
                .iti-page-header { padding: 1.05rem 1.1rem; }
            }

            /* ==================== ACCESSIBILITY ==================== */
            @media (prefers-reduced-motion: reduce) {
                *, *::before, *::after {
                    animation-duration: 0.001ms !important;
                    animation-iteration-count: 1 !important;
                    transition-duration: 0.001ms !important;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def has_logo() -> bool:
    """Return True if assets/logo.png exists."""
    return LOGO_PATH.is_file()


def logo_data_uri() -> str | None:
    """Return a base64 data URI for assets/logo.png if present."""
    if not has_logo():
        return None
    encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def logo_html(small: bool = False) -> str:
    """Return HTML for the logo inside a contrast-safe plate, or text fallback."""
    uri = logo_data_uri()
    if not uri:
        return f'<div class="iti-eyebrow">{APP_NAME}</div>'
    extra = " iti-logo-plate-sm" if small else ""
    return (
        f'<div class="iti-logo-plate{extra}">'
        f'<img src="{uri}" alt="{APP_NAME} logo" />'
        f"</div>"
    )


def render_sidebar_brand() -> None:
    """Show assets/logo.png in the sidebar if present, else branded text."""
    st.markdown(
        f'{logo_html(small=True)}'
        f'<div class="iti-sidebar-brand"><h2>{APP_NAME}</h2>'
        f"<span>Online Assessment Portal</span></div>",
        unsafe_allow_html=True,
    )


def render_sidebar_user(user: dict) -> None:
    """Render a compact theme-adaptive signed-in user card in the sidebar."""
    st.markdown(
        f"""
        <div class="iti-user-card">
            <div class="iti-user-name">{user['fname']} {user['lname']}</div>
            <div class="iti-user-meta">{user['role']} · {user['branch_name']}</div>
            <div class="iti-user-meta">{user['track_name']}</div>
            <div class="iti-user-meta">{user['email']}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(eyebrow: str, title: str, subtitle: str = "") -> None:
    """Render a consistent editorial page header across all pages."""
    sub_html = f'<p class="iti-page-subtitle">{subtitle}</p>' if subtitle else ""
    st.markdown(
        f"""
        <div class="iti-page-header">
            <div class="iti-eyebrow">{eyebrow}</div>
            <h1 class="iti-page-title">{title}</h1>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, description: str) -> None:
    """Render a clean, friendly empty state block."""
    st.markdown(
        f"""
        <div class="iti-empty">
            <div class="iti-empty-title">{title}</div>
            <div class="iti-empty-desc">{description}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def status_badge(status: str) -> str:
    """Return HTML span for a theme-adaptive status pill (pulsing live dot for Open)."""
    bg, fg = _STATUS_STYLES.get(status, ("rgba(130, 130, 140, 0.16)", "currentColor"))
    dot = '<span class="iti-live-dot"></span>' if status == "Open" else ""
    return (
        f'<span class="iti-badge" style="color:{fg};background:{bg};">'
        f"{dot}{status}</span>"
    )


def flash_success(message: str) -> None:
    """Persist a success toast across a single st.rerun()."""
    st.session_state["_flash_success"] = message


def flash_error(message: str) -> None:
    """Persist an error toast/notice across a single st.rerun()."""
    st.session_state["_flash_error"] = message


def show_flashes() -> None:
    """Render and clear any queued flash messages via st.toast."""
    ok = st.session_state.pop("_flash_success", None)
    err = st.session_state.pop("_flash_error", None)
    if ok:
        st.toast(ok, icon=":material/check_circle:")
    if err:
        st.toast(err, icon=":material/error:")
        st.error(err)


def filter_rows(rows: list[dict], query: str, fields: list[str]) -> list[dict]:
    """Case-insensitive substring filter across selected dict keys."""
    q = query.strip().lower()
    if not q:
        return rows
    return [
        row for row in rows if any(q in str(row.get(f, "") or "").lower() for f in fields)
    ]
