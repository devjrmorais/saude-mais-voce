# styles.py — Design system CSS moderno (HealthTech SaaS) para o Saúde + Você
import streamlit as st

_GLOBAL_CSS = """
<style>
/* Design tokens: uma paleta e uma escala compartilhadas entre os perfis. */
:root {
    --smv-navy: #0B2545;
    --smv-blue: #0B63CE;
    --smv-blue-deep: #1D4ED8;
    --smv-cyan: #0EA5E9;
    --smv-bg: #F2F6FB;
    --smv-surface: #FFFFFF;
    --smv-surface-muted: #F7FAFE;
    --smv-text: #0F2942;
    --smv-text-muted: #64748B;
    --smv-border: #DCE7F3;
    --smv-success: #15803D;
    --smv-radius-sm: 10px;
    --smv-radius-md: 14px;
    --smv-radius-lg: 18px;
    --smv-shadow-card: 0 2px 10px rgba(15, 41, 66, 0.04), 0 1px 2px rgba(15, 41, 66, 0.03);
}

html, body, [class*="stApp"] {
    font-family: Inter, "Segoe UI", system-ui, sans-serif !important;
}

[data-testid="stMainBlockContainer"] {
    width: 100%;
    max-width: 1480px;
    padding: 1.5rem clamp(1rem, 3.2vw, 3rem) 3.5rem !important;
}

/* ---------- Base e fundo suave com profundidade ---------- */
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 92% 4%, rgba(56, 189, 248, 0.10) 0%, rgba(242, 246, 251, 0) 38%),
        radial-gradient(circle at 4% 96%, rgba(11, 99, 206, 0.07) 0%, rgba(242, 246, 251, 0) 34%),
        #F2F6FB;
}

[data-testid="stHeader"] {
    background: rgba(242, 246, 251, 0.85);
    backdrop-filter: blur(8px);
}

/* ---------- Sidebar azul-marinho elegante ---------- */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #081C36 0%, #0B2545 55%, #0F3460 100%) !important;
    box-shadow: 4px 0 24px rgba(8, 28, 54, 0.12);
}

[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] {
    border-radius: 10px !important;
    margin: 2px 10px !important;
    padding: 8px 12px !important;
    transition: all 0.18s ease !important;
    color: #CBD5E1 !important;
}

[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover {
    background: rgba(255, 255, 255, 0.09) !important;
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {
    background: linear-gradient(90deg, #0B63CE 0%, #2563EB 100%) !important;
    color: #FFFFFF !important;
    font-weight: 600 !important;
    box-shadow: 0 4px 14px rgba(11, 99, 206, 0.42);
}

[data-testid="stSidebar"] [data-testid="stSidebarNavSeparator"] {
    font-size: 11px !important;
    text-transform: uppercase !important;
    letter-spacing: 0.9px !important;
    color: #7FA3C9 !important;
    padding-left: 16px !important;
    margin-top: 10px !important;
}

[data-testid="stSidebar"] .stButton button {
    border-radius: 10px !important;
    background: rgba(255, 255, 255, 0.08) !important;
    border: 1px solid rgba(255, 255, 255, 0.18) !important;
    color: #F1F5F9 !important;
    transition: all 0.18s ease !important;
}

[data-testid="stSidebar"] .stButton button:hover {
    background: rgba(239, 68, 68, 0.22) !important;
    border-color: rgba(248, 113, 113, 0.55) !important;
    color: #FFFFFF !important;
}

/* ---------- Cards (st.container border=True) ---------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--smv-surface);
    border: 1px solid var(--smv-border) !important;
    border-radius: var(--smv-radius-lg) !important;
    box-shadow: var(--smv-shadow-card);
    transition: box-shadow 0.2s ease, border-color 0.2s ease;
}

[data-testid="stVerticalBlockBorderWrapper"]:hover {
    box-shadow: 0 6px 20px rgba(11, 99, 206, 0.07), 0 2px 6px rgba(15, 41, 66, 0.04);
    border-color: #C2D6EE !important;
}

/* ---------- Tipografia ---------- */
h1 {
    color: #0B2545 !important;
    letter-spacing: -0.025em !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #0F2942 !important;
    letter-spacing: -0.015em !important;
}

[data-testid="stTitle"] h1 {
    margin-bottom: 0.2rem !important;
    line-height: 1.15 !important;
}

[data-testid="stCaptionContainer"] {
    color: var(--smv-text-muted) !important;
}

/* ---------- Botões refinados ---------- */
.stButton button,
.stDownloadButton button,
.stLinkButton a,
.stFormSubmitButton button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    transition: transform 0.14s ease, box-shadow 0.18s ease, background-color 0.18s ease !important;
}

.stButton button[kind="primary"],
.stFormSubmitButton button[kind="primary"],
.stLinkButton a[kind="primary"] {
    background: linear-gradient(135deg, #0B63CE 0%, #1D4ED8 100%) !important;
    border: none !important;
    color: #FFFFFF !important;
    box-shadow: 0 4px 12px rgba(11, 99, 206, 0.28) !important;
}

.stButton button[kind="primary"]:hover,
.stFormSubmitButton button[kind="primary"]:hover,
.stLinkButton a[kind="primary"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(11, 99, 206, 0.36) !important;
}

.stButton button[kind="secondary"],
.stDownloadButton button[kind="secondary"],
.stLinkButton a[kind="secondary"] {
    background: #FFFFFF !important;
    border: 1px solid #CFDDEF !important;
    color: #0F2942 !important;
}

.stButton button[kind="secondary"]:hover,
.stDownloadButton button[kind="secondary"]:hover,
.stLinkButton a[kind="secondary"]:hover {
    border-color: #0B63CE !important;
    background: #F0F6FF !important;
    color: #0B63CE !important;
    transform: translateY(-1px);
}

/* ---------- Inputs com foco suave ---------- */
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stDateInput"] input,
[data-testid="stTimeInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] [data-baseweb="select"] > div {
    border-radius: 10px !important;
    background: #F8FBFF !important;
}

[data-testid="stTextInput"] input:focus,
[data-testid="stNumberInput"] input:focus {
    background: #FFFFFF !important;
    box-shadow: 0 0 0 3px rgba(11, 99, 206, 0.14) !important;
}

[data-testid="stTextArea"] textarea {
    min-height: 96px;
    line-height: 1.5;
}

[data-testid="stWidgetLabel"] p {
    color: #334155 !important;
    font-weight: 600 !important;
}

[data-testid="stForm"] {
    border: 1px solid var(--smv-border) !important;
    border-radius: var(--smv-radius-md) !important;
    background: var(--smv-surface) !important;
    padding: 1rem 1.1rem !important;
}

[data-testid="stAlert"] {
    border-radius: var(--smv-radius-md) !important;
}

:focus-visible {
    outline: 3px solid rgba(14, 165, 233, 0.72) !important;
    outline-offset: 2px !important;
}

/* ---------- File uploader dropzone destacada ---------- */
[data-testid="stFileUploaderDropzone"] {
    background: linear-gradient(180deg, #F4F9FF 0%, #EDF4FC 100%) !important;
    border: 2px dashed #7BB0EB !important;
    border-radius: 14px !important;
    padding: 20px !important;
    transition: border-color 0.2s ease, background 0.2s ease !important;
}

[data-testid="stFileUploaderDropzone"]:hover {
    border-color: #0B63CE !important;
    background: #E8F2FF !important;
}

/* ---------- Tabs elegantes ---------- */
[data-baseweb="tab-list"] {
    gap: 6px !important;
    border-bottom: 1px solid #DCE7F3 !important;
    padding-bottom: 4px !important;
}

[data-baseweb="tab"] {
    border-radius: 10px !important;
    padding: 8px 16px !important;
    font-weight: 600 !important;
    color: #475569 !important;
    transition: all 0.15s ease !important;
}

[data-baseweb="tab"][aria-selected="true"] {
    background: #E8F2FF !important;
    color: #0B63CE !important;
}

/* ---------- Expanders limpos ---------- */
[data-testid="stExpander"] {
    border: 1px solid #DCE7F3 !important;
    border-radius: 14px !important;
    background: #FFFFFF !important;
    overflow: hidden;
}

[data-testid="stExpander"] summary {
    font-weight: 600 !important;
    color: #0F2942 !important;
}

/* ---------- Dataframes ---------- */
[data-testid="stDataFrame"] {
    border-radius: 14px !important;
    overflow: hidden;
    border: 1px solid #DCE7F3 !important;
    box-shadow: 0 2px 8px rgba(15, 41, 66, 0.03);
}

/* ---------- Segmented control ---------- */
[data-testid="stSegmentedControl"] button {
    border-radius: 8px !important;
    font-weight: 600 !important;
}

/* ---------- Scoped: Card de login elevado ---------- */
.st-key-login_card {
    background: #FFFFFF !important;
    border: 1px solid #DCE7F3 !important;
    border-radius: 22px !important;
    padding: 28px 30px 22px 30px !important;
    box-shadow: 0 18px 45px rgba(11, 37, 69, 0.10), 0 4px 12px rgba(11, 99, 206, 0.06) !important;
}

/* ---------- Scoped: Aprovar verde ---------- */
[class*="st-key-aprov_group_"] button[kind="primary"] {
    background: linear-gradient(135deg, #16A34A 0%, #15803D 100%) !important;
    box-shadow: 0 4px 12px rgba(22, 163, 74, 0.28) !important;
}

.smv-card-hover {
    transition: transform 0.18s ease, box-shadow 0.2s ease;
}

.smv-card-hover:hover {
    transform: translateY(-2px);
    box-shadow: 0 10px 24px rgba(11, 37, 69, 0.09);
}

@media (max-width: 760px) {
    [data-testid="stMainBlockContainer"] {
        padding: 1rem 0.85rem 2rem !important;
    }

    h1, [data-testid="stTitle"] h1 {
        font-size: 1.75rem !important;
    }

    h2, h3 {
        line-height: 1.25 !important;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 13px !important;
    }

    .smv-welcome-banner {
        padding: 20px 18px !important;
        border-radius: 16px !important;
    }

    [data-testid="stForm"] {
        padding: 0.8rem !important;
    }

    .stButton button, .stDownloadButton button, .stLinkButton a,
    .stFormSubmitButton button {
        min-height: 42px;
    }
}

@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
        scroll-behavior: auto !important;
        transition-duration: 0.01ms !important;
        animation-duration: 0.01ms !important;
        animation-iteration-count: 1 !important;
    }
}

/* ---------- Ocultar botão deploy / marca d'água desnecessária ---------- */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
[data-testid="stAppDeployButton"] { display: none; }
</style>
"""

_LOGIN_BG_CSS = """
<style>
[data-testid="stAppViewContainer"] {
    background:
        radial-gradient(circle at 15% 15%, rgba(56, 189, 248, 0.20) 0%, rgba(242, 246, 251, 0) 42%),
        radial-gradient(circle at 85% 20%, rgba(22, 163, 74, 0.12) 0%, rgba(242, 246, 251, 0) 36%),
        linear-gradient(180deg, #EAF3FD 0%, #F4F8FD 60%, #E1EEFC 100%) !important;
}
[data-testid="stHeader"] {
    background: transparent !important;
}
</style>
"""


def apply_global_styles(login_mode: bool = False) -> None:
    """Injeta estilos globais modernos em todo o app."""
    st.html(_GLOBAL_CSS)
    if login_mode:
        st.html(_LOGIN_BG_CSS)
