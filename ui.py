# ui.py — Componentes visuais modernos e reutilizáveis (Saúde + Você)
from __future__ import annotations

import html
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
LOGO_PATH = str(ASSETS_DIR / "logo.svg")
LOGO_SIDEBAR_PATH = str(ASSETS_DIR / "logo_sidebar.svg")
ICON_PATH = str(ASSETS_DIR / "icon.svg")

LABEL_TIPO_ARQUIVO = {
    "RECEITA": "Receita médica",
    "LAUDO": "Laudo",
    "RAIOX": "Raio-X / Imagem",
    "ATESTADO": "Atestado médico",
    "DECLARACAO": "Declaração médica",
    "DADO_RELEVANTE": "Dado relevante",
}

TIPO_ARQUIVO_STYLE = {
    "RECEITA": ("#E7F1FF", "#0B63CE", "receipt"),
    "LAUDO": ("#E6F9EE", "#15803D", "file"),
    "RAIOX": ("#EFEAFE", "#6D28D9", "scan"),
    "ATESTADO": ("#E6F9EE", "#15803D", "file"),
    "DECLARACAO": ("#FFF2E2", "#C2410C", "file"),
    "DADO_RELEVANTE": ("#FFF2E2", "#C2410C", "clipboard"),
}

COLOR_CONSULTA = {
    "SOLICITADA": ("orange", ":material/schedule:"),
    "CONFIRMADA": ("green", ":material/check_circle:"),
    "RECONFIRMADA": ("blue", ":material/verified:"),
    "CANCELADA": ("red", ":material/cancel:"),
}

_SVG_ICONS = {
    "users": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    "family": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><circle cx="19" cy="11" r="2.5"/></svg>',
    "clock": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
    "video": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="23 7 16 12 23 17 23 7"/><rect x="1" y="5" width="15" height="14" rx="2" ry="2"/></svg>',
    "card": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="5" width="20" height="14" rx="2"/><line x1="2" y1="10" x2="22" y2="10"/></svg>',
    "key": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="15.5" r="5.5"/><path d="m21 2-9.6 9.6"/><path d="m15.5 7.5 3 3L22 7l-3-3"/></svg>',
    "check": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><polyline points="9 12 11 14 15 10"/></svg>',
    "file": '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>',
    "receipt": '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1z"/><path d="M14 8H8"/><path d="M16 12H8"/><path d="M13 16H8"/></svg>',
    "scan": '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><circle cx="12" cy="12" r="3"/></svg>',
    "clipboard": '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/></svg>',
    "pill": '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="m10.5 20.5 10-10a4.95 4.95 0 1 0-7-7l-10 10a4.95 4.95 0 1 0 7 7Z"/><path d="m8.5 8.5 7 7"/></svg>',
    "ban": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>',
    "check_circle": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
}

_MESES_PT = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]
_DIAS_PT = [
    "Segunda-feira", "Terça-feira", "Quarta-feira",
    "Quinta-feira", "Sexta-feira", "Sábado", "Domingo",
]


def data_hoje_pt() -> str:
    now = datetime.now()
    return f"{_DIAS_PT[now.weekday()]}, {now.day} de {_MESES_PT[now.month - 1]} de {now.year}"


def iniciais(nome: str) -> str:
    partes = [p for p in (nome or "").strip().split() if p]
    if not partes:
        return "?"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[-1][0]).upper()


def cor_avatar(nome: str) -> tuple[str, str]:
    paletas = [
        ("#DBEAFE", "#1E40AF"),
        ("#DCFCE7", "#166534"),
        ("#EDE9FE", "#5B21B6"),
        ("#FFEDD5", "#9A3412"),
        ("#CFFAFE", "#155E75"),
        ("#FCE7F3", "#9D174D"),
    ]
    idx = sum(ord(c) for c in (nome or "A")) % len(paletas)
    return paletas[idx]


def render_avatar_header(
    nome: str,
    subtitulo: str,
    detalhe: str = "",
    status_texto: str = "",
    status_cor: str = "green",
) -> None:
    """Cabeçalho moderno com avatar de iniciais, título e pílula de status."""
    bg, fg = cor_avatar(nome)
    status_pal = {
        "green": ("#DCFCE7", "#166534", "● "),
        "red": ("#FEE2E2", "#991B1B", "● "),
        "orange": ("#FFEDD5", "#9A3412", "● "),
        "blue": ("#DBEAFE", "#1E40AF", "● "),
    }
    sb, sf, dot = status_pal.get(status_cor, status_pal["green"])
    status_html = (
        f'<span style="display:inline-flex;align-items:center;gap:4px;'
        f'background:{sb};color:{sf};font-size:12px;font-weight:700;'
        f'padding:5px 12px;border-radius:999px;white-space:nowrap;">'
        f'{dot}{html.escape(status_texto)}</span>'
        if status_texto
        else ""
    )
    detalhe_html = (
        f'<div style="font-size:12px;color:#64748B;margin-top:2px;">{html.escape(detalhe)}</div>'
        if detalhe
        else ""
    )
    st.html(
        f"""
        <div style="display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;">
            <div style="display:flex;align-items:center;gap:16px;">
                <div style="
                    width:58px;height:58px;border-radius:16px;
                    background:{bg};color:{fg};
                    display:flex;align-items:center;justify-content:center;
                    font-size:20px;font-weight:800;letter-spacing:-0.5px;
                    flex-shrink:0;border:2px solid #FFFFFF;
                    box-shadow:0 4px 12px rgba(15,41,66,0.08);
                ">{html.escape(iniciais(nome))}</div>
                <div>
                    <div style="font-size:22px;font-weight:800;color:#0B2545;line-height:1.15;">
                        {html.escape(nome)}
                    </div>
                    <div style="font-size:13px;color:#475569;margin-top:3px;font-weight:500;">
                        {html.escape(subtitulo)}
                    </div>
                    {detalhe_html}
                </div>
            </div>
            <div>{status_html}</div>
        </div>
        """
    )


def render_kpi_card(
    titulo: str,
    valor: int | str,
    subtitulo: str,
    cor: str = "blue",
    icon_name: str = "users",
    key: str = "kpi",
) -> None:
    """Card KPI moderno com ícone SVG circular, tipografia tabular e degradê sutil."""
    paletas = {
        "blue": ("linear-gradient(145deg, #FFFFFF 0%, #EEF5FF 100%)", "#CFE2FF", "#0B63CE", "#DBEAFE"),
        "green": ("linear-gradient(145deg, #FFFFFF 0%, #ECFDF3 100%)", "#BBF7D0", "#15803D", "#DCFCE7"),
        "orange": ("linear-gradient(145deg, #FFFFFF 0%, #FFF7ED 100%)", "#FED7AA", "#C2410C", "#FFEDD5"),
        "violet": ("linear-gradient(145deg, #FFFFFF 0%, #F5F2FF 100%)", "#DDD6FE", "#6D28D9", "#EDE9FE"),
        "red": ("linear-gradient(145deg, #FFFFFF 0%, #FEF2F2 100%)", "#FECACA", "#B91C1C", "#FEE2E2"),
    }
    bg, border, accent, icon_bg = paletas.get(cor, paletas["blue"])
    svg = _SVG_ICONS.get(icon_name, _SVG_ICONS["users"])
    valor_str = str(valor)
    font_size = "32px" if len(valor_str) <= 6 else "22px"

    st.html(
        f"""
        <div class="smv-card-hover" style="
            background:{bg};
            border:1px solid {border};
            border-radius:16px;
            padding:18px 20px;
            box-shadow:0 3px 12px rgba(15, 41, 66, 0.04);
            margin-bottom:8px;
        ">
            <div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;">
                <span style="font-size:13px;font-weight:600;color:#334155;">
                    {html.escape(str(titulo))}
                </span>
                <span style="
                    width:40px;height:40px;border-radius:12px;
                    background:{icon_bg};color:{accent};
                    display:inline-flex;align-items:center;justify-content:center;
                ">{svg}</span>
            </div>
            <div style="
                font-size:{font_size};
                font-weight:800;
                color:#0B2545;
                line-height:1.1;
                font-variant-numeric:tabular-nums;
                letter-spacing:-0.02em;
                margin-bottom:6px;
            ">{html.escape(valor_str)}</div>
            <div style="font-size:12px;color:{accent};font-weight:600;">
                {html.escape(str(subtitulo))}
            </div>
        </div>
        """
    )


def render_welcome_banner(
    nome: str,
    subtitulo: str,
    perfil_tag: str = "",
    mostrar_data: bool = True,
) -> None:
    """Hero banner com degradê azul-saúde e linha de pulso cardíaco SVG."""
    tag_html = ""
    if perfil_tag:
        tag_html = (
            f'<span style="display:inline-flex;align-items:center;gap:6px;'
            f'background:rgba(255,255,255,0.16);border:1px solid rgba(255,255,255,0.28);'
            f'color:#FFFFFF;font-size:11.5px;font-weight:600;padding:4px 12px;'
            f'border-radius:999px;margin-bottom:10px;letter-spacing:0.2px;">'
            f'<span style="width:7px;height:7px;border-radius:50%;background:#4ADE80;display:inline-block;"></span>'
            f'{html.escape(perfil_tag)}</span>'
        )
    data_html = (
        f'<div style="font-size:12px;color:#BAE6FD;font-weight:500;margin-top:8px;">'
        f'{html.escape(data_hoje_pt())}</div>'
        if mostrar_data
        else ""
    )

    st.html(
        f"""
        <div class="smv-welcome-banner" style="
            position:relative;
            overflow:hidden;
            background:linear-gradient(118deg, #081E3B 0%, #0B4DA2 52%, #0EA5E9 100%);
            border-radius:20px;
            padding:26px 30px;
            color:#FFFFFF;
            margin-bottom:18px;
            box-shadow:0 12px 30px rgba(11, 37, 69, 0.16);
        ">
            <svg viewBox="0 0 600 120" preserveAspectRatio="none"
                 style="position:absolute;right:0;bottom:0;height:100%;width:56%;opacity:0.16;pointer-events:none;">
                <path d="M0,78 L180,78 L205,40 L232,102 L262,22 L288,88 L312,68 L345,78 L600,78"
                      fill="none" stroke="#4ADE80" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>
                <circle cx="520" cy="24" r="68" fill="none" stroke="#FFFFFF" stroke-width="1.5"/>
                <circle cx="565" cy="95" r="42" fill="none" stroke="#38BDF8" stroke-width="1.5"/>
            </svg>
            <div style="position:relative;z-index:1;">
                {tag_html}
                <div style="font-size:27px;font-weight:800;line-height:1.18;letter-spacing:-0.02em;margin-bottom:6px;">
                    Olá, {html.escape(nome)}!
                </div>
                <div style="font-size:14.5px;color:#E0F2FE;max-width:640px;line-height:1.45;">
                    {html.escape(subtitulo)}
                </div>
                {data_html}
            </div>
        </div>
        """
    )


def render_info_grid(itens: list[tuple[str, str]]) -> None:
    """Grade moderna de atributos clínicos/cadastrais em mini-cards limpos."""
    cards_html = []
    for label, valor in itens:
        cards_html.append(
            f"""
            <div style="
                background:#F7FAFE;
                border:1px solid #E2ECF7;
                border-radius:12px;
                padding:11px 14px;
            ">
                <div style="font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:0.5px;color:#64748B;margin-bottom:4px;">
                    {html.escape(label)}
                </div>
                <div style="font-size:14px;font-weight:700;color:#0F2942;word-break:break-word;">
                    {html.escape(valor or '—')}
                </div>
            </div>
            """
        )
    st.html(
        f"""
        <div style="
            display:grid;
            grid-template-columns:repeat(auto-fill, minmax(175px, 1fr));
            gap:10px;
            margin-top:8px;
        ">{''.join(cards_html)}</div>
        """
    )


def render_token_card(token: str | None, expira_em: str | None, valido: bool) -> None:
    """Cartão premium de Token de Acesso 24h (Telas 4 e 10)."""
    token_txt = token or "Não gerado"
    if token and valido:
        status_bg, status_fg, status_label = "#DCFCE7", "#166534", "● Válido por 24h"
        ring_color = "#86EFAC"
    elif token and not valido:
        status_bg, status_fg, status_label = "#FEE2E2", "#991B1B", "● Expirado"
        ring_color = "#FCA5A5"
    else:
        status_bg, status_fg, status_label = "#F1F5F9", "#475569", "Sem token ativo"
        ring_color = "#CBD5E1"

    exp_html = (
        f'<div style="font-size:12px;color:#475569;margin-top:10px;">Expira em: <strong>{html.escape(expira_em)}</strong></div>'
        if expira_em
        else ""
    )


    st.html(
        f"""
        <div style="
            background:linear-gradient(155deg, #FFFFFF 0%, #EDF5FF 100%);
            border:1.5px solid #B7D5F8;
            border-radius:18px;
            padding:22px 20px;
            text-align:center;
            box-shadow:0 6px 20px rgba(11, 99, 206, 0.08);
        ">
            <div style="
                width:48px;height:48px;border-radius:14px;
                background:#DBEAFE;color:#0B63CE;
                display:inline-flex;align-items:center;justify-content:center;
                margin-bottom:10px;
            ">{_SVG_ICONS['key']}</div>
            <div style="font-size:13px;font-weight:700;color:#1E3A8A;margin-bottom:12px;text-transform:uppercase;letter-spacing:0.6px;">
                Token de acesso temporário
            </div>
            <div style="
                font-family:'JetBrains Mono', monospace;
                font-size:28px;
                font-weight:700;
                letter-spacing:3.5px;
                color:#0B2545;
                background:#FFFFFF;
                border:1.5px dashed {ring_color};
                border-radius:12px;
                padding:12px 18px;
                display:inline-block;
                margin-bottom:12px;
                box-shadow:inset 0 2px 6px rgba(15, 41, 66, 0.04);
            ">{html.escape(token_txt)}</div><br/>
            <span style="
                display:inline-block;
                background:{status_bg};
                color:{status_fg};
                font-size:12px;
                font-weight:700;
                padding:4px 12px;
                border-radius:999px;
            ">{status_label}</span>
            {exp_html}
        </div>
        """
    )


def render_copy_token_button(token: str, key: str = "copiar_token") -> None:
    """Botao com copia explicita do token para a area de transferencia do navegador."""
    token_js = json.dumps(token)
    button_id = json.dumps(key)
    components.html(
        f"""<button id={button_id} type="button" style="width:100%;padding:9px 12px;border:1px solid #B7D5F8;border-radius:10px;background:#fff;color:#0B4DA2;font-weight:650;cursor:pointer;font:inherit;">
        Copiar token
        </button><script>
        const btn = document.getElementById({button_id});
        const value = {token_js};
        btn.addEventListener('click', async () => {{
          try {{
            await navigator.clipboard.writeText(value);
          }} catch (e) {{
            const field = document.createElement('textarea');
            field.value = value; document.body.appendChild(field); field.select();
            document.execCommand('copy'); field.remove();
          }}
          btn.textContent = 'Token copiado';
        }});
        </script>""",
        height=44,
        scrolling=False,
    )


def render_cronometro_atendimento(iniciado_em: str) -> None:
    inicio_js = json.dumps(iniciado_em.replace(" ", "T"))
    components.html(
        f"""<div id="cronometro" role="timer" aria-live="off" style="font-size:24px;font-weight:750;color:#0B4DA2;text-align:center;padding:8px;font-variant-numeric:tabular-nums"></div>
        <script>
        const target = document.getElementById('cronometro');
        const started = new Date({inicio_js}).getTime();
        function tick() {{
          let seconds = Math.max(0, Math.floor((Date.now() - started) / 1000));
          const h = String(Math.floor(seconds / 3600)).padStart(2, '0');
          const m = String(Math.floor((seconds % 3600) / 60)).padStart(2, '0');
          const s = String(seconds % 60).padStart(2, '0');
          target.textContent = h + ':' + m + ':' + s;
        }}
        tick(); setInterval(tick, 1000);
        </script>""",
        height=56,
        scrolling=False,
    )


def render_carteirinha_card(paciente: dict[str, Any]) -> None:
    """Carteirinha digital premium Saúde + Você com brilho e padrão sutil."""
    status = paciente.get("status_assinatura", "ATIVO")
    badge_bg = "#22C55E" if status == "ATIVO" else "#EF4444"
    nome = paciente.get("nome", "Paciente")
    codigo = paciente.get("carteirinha_codigo") or "SMV-000000"
    tipo = "Dependente" if paciente.get("titular_id") else "Titular"
    sangue = paciente.get("tipo_sanguineo") or "—"
    venc = paciente.get("assinatura_vencimento") or "—"

    st.html(
        f"""
        <div class="smv-card-hover" style="
            position:relative;
            overflow:hidden;
            background:linear-gradient(132deg, #071A33 0%, #0B4DA2 58%, #0284C7 100%);
            border-radius:20px;
            padding:24px 26px;
            color:#FFFFFF;
            box-shadow:0 14px 32px rgba(11, 37, 69, 0.22);
        ">
            <svg viewBox="0 0 320 180" style="position:absolute;right:-30px;top:-20px;width:210px;opacity:0.12;pointer-events:none;">
                <circle cx="190" cy="80" r="90" fill="none" stroke="#FFFFFF" stroke-width="1.5"/>
                <circle cx="190" cy="80" r="58" fill="none" stroke="#4ADE80" stroke-width="1.5"/>
                <path d="M20,120 L110,120 L125,95 L142,140 L160,72 L176,126 L192,110 L215,120 L310,120"
                      fill="none" stroke="#FFFFFF" stroke-width="2.5" stroke-linecap="round"/>
            </svg>
            <div style="position:relative;z-index:1;">
                <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;">
                    <div style="font-size:18px;font-weight:800;letter-spacing:-0.01em;">
                        Saúde <span style="color:#4ADE80;">+</span> Você
                    </div>
                    <span style="background:{badge_bg};color:#FFFFFF;font-size:11px;font-weight:700;padding:4px 11px;border-radius:999px;letter-spacing:0.4px;">
                        {html.escape(status)}
                    </span>
                </div>
                <div style="font-size:10.5px;text-transform:uppercase;letter-spacing:1.2px;color:#BAE6FD;margin-bottom:4px;font-weight:600;">
                    Beneficiário · {html.escape(tipo)}
                </div>
                <div style="font-size:21px;font-weight:800;margin-bottom:20px;letter-spacing:-0.01em;">
                    {html.escape(nome)}
                </div>
                <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:14px;border-top:1px solid rgba(255,255,255,0.16);padding-top:14px;">
                    <div>
                        <div style="font-size:10px;text-transform:uppercase;letter-spacing:0.8px;color:#BAE6FD;">Carteirinha</div>
                        <div style="font-family:'JetBrains Mono',monospace;font-size:14px;font-weight:700;margin-top:2px;">{html.escape(codigo)}</div>
                    </div>
                    <div>
                        <div style="font-size:10px;text-transform:uppercase;letter-spacing:0.8px;color:#BAE6FD;">Sangue</div>
                        <div style="font-size:14px;font-weight:700;margin-top:2px;">{html.escape(sangue)}</div>
                    </div>
                    <div>
                        <div style="font-size:10px;text-transform:uppercase;letter-spacing:0.8px;color:#BAE6FD;">Próx. vencimento</div>
                        <div style="font-size:14px;font-weight:700;margin-top:2px;">{html.escape(venc)}</div>
                    </div>
                </div>
            </div>
        </div>
        """
    )


def render_file_row_html(
    tipo: str,
    nome_arquivo: str,
    meta: str,
    descricao: str = "",
    vencido: bool = False,
) -> None:
    bg, fg, icon_key = TIPO_ARQUIVO_STYLE.get(tipo, ("#EFF6FF", "#0B63CE", "file"))
    lbl = LABEL_TIPO_ARQUIVO.get(tipo, tipo)
    venc_html = (
        '<span style="background:#FEE2E2;color:#991B1B;font-size:11px;font-weight:700;'
        'padding:2px 8px;border-radius:999px;margin-left:8px;">Vencido</span>'
        if vencido
        else ""
    )
    desc_html = (
        f'<div style="font-size:12px;color:#475569;margin-top:3px;">{html.escape(descricao)}</div>'
        if descricao
        else ""
    )
    st.html(
        f"""
        <div style="display:flex;align-items:center;gap:14px;">
            <div style="
                width:44px;height:44px;border-radius:12px;
                background:{bg};color:{fg};
                display:flex;align-items:center;justify-content:center;
                flex-shrink:0;
            ">{_SVG_ICONS[icon_key]}</div>
            <div style="min-width:0;">
                <div style="font-size:14px;font-weight:700;color:#0F2942;word-break:break-word;">
                    {html.escape(lbl)} <span style="font-weight:500;color:#64748B;">· {html.escape(nome_arquivo)}</span>
                    {venc_html}
                </div>
                <div style="font-size:12px;color:#64748B;margin-top:2px;">{html.escape(meta)}</div>
                {desc_html}
            </div>
        </div>
        """
    )


def render_alarme_html(remedio: str, dosagem: str | None, horarios: str, obs: str | None, ativo: bool) -> None:
    bg = "#E7F1FF" if ativo else "#F1F5F9"
    fg = "#0B63CE" if ativo else "#64748B"
    # Quebra horários por · , ; /
    partes = [p.strip() for p in horarios.replace(",", "·").replace(";", "·").replace("/", "·").split("·") if p.strip()]
    chips = "".join(
        f'<span style="display:inline-block;background:{"#DBEAFE" if ativo else "#E2E8F0"};'
        f'color:{"#1E40AF" if ativo else "#475569"};font-family:JetBrains Mono,monospace;'
        f'font-size:11.5px;font-weight:600;padding:3px 9px;border-radius:999px;margin-right:6px;margin-top:4px;">'
        f'{html.escape(p)}</span>'
        for p in partes
    )
    dos_txt = f" · {dosagem}" if dosagem else ""
    obs_html = (
        f'<div style="font-size:12px;color:#64748B;margin-top:4px;">{html.escape(obs)}</div>'
        if obs
        else ""
    )
    st.html(
        f"""
        <div style="display:flex;align-items:center;gap:14px;">
            <div style="
                width:44px;height:44px;border-radius:12px;
                background:{bg};color:{fg};
                display:flex;align-items:center;justify-content:center;
                flex-shrink:0;
            ">{_SVG_ICONS['pill']}</div>
            <div>
                <div style="font-size:15px;font-weight:700;color:#0F2942;">
                    {html.escape(remedio)}<span style="font-weight:600;color:#0B63CE;">{html.escape(dos_txt)}</span>
                </div>
                <div>{chips}</div>
                {obs_html}
            </div>
        </div>
        """
    )


def render_sidebar_user(nome: str, email: str, perfil: str) -> None:
    bg, fg = cor_avatar(nome)
    st.html(
        f"""
        <div style="
            background:rgba(255,255,255,0.07);
            border:1px solid rgba(255,255,255,0.12);
            border-radius:14px;
            padding:12px 13px;
            display:flex;
            align-items:center;
            gap:10px;
            margin-bottom:10px;
        ">
            <div style="
                width:38px;height:38px;border-radius:11px;
                background:{bg};color:{fg};
                display:flex;align-items:center;justify-content:center;
                font-weight:800;font-size:14px;flex-shrink:0;
            ">{html.escape(iniciais(nome))}</div>
            <div style="min-width:0;overflow:hidden;">
                <div style="font-size:13px;font-weight:700;color:#FFFFFF;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                    {html.escape(nome)}
                </div>
                <div style="font-size:11px;color:#93C5FD;font-weight:600;letter-spacing:0.3px;">
                    {html.escape(perfil)}
                </div>
                <div style="font-size:10.5px;color:#CBD5E1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">
                    {html.escape(email)}
                </div>
            </div>
        </div>
        """
    )


def render_empty_state(titulo: str, subtitulo: str, icon_name: str = "file") -> None:
    svg = _SVG_ICONS.get(icon_name, _SVG_ICONS["file"])
    st.html(
        f"""
        <div style="
            background:#F8FBFF;
            border:1.5px dashed #CBDDF2;
            border-radius:16px;
            padding:32px 20px;
            text-align:center;
            margin:6px 0;
        ">
            <div style="
                width:48px;height:48px;border-radius:14px;
                background:#E7F1FF;color:#0B63CE;
                display:inline-flex;align-items:center;justify-content:center;
                margin-bottom:10px;
            ">{svg}</div>
            <div style="font-size:15px;font-weight:700;color:#0F2942;margin-bottom:4px;">
                {html.escape(titulo)}
            </div>
            <div style="font-size:13px;color:#64748B;">
                {html.escape(subtitulo)}
            </div>
        </div>
        """
    )


def badge_assinatura(status: str) -> None:
    if status == "ATIVO":
        st.badge("Ativo", icon=":material/check_circle:", color="green")
    else:
        st.badge("Bloqueado", icon=":material/block:", color="red")


def badge_solicitacao(status: str) -> None:
    if status == "PENDENTE":
        st.badge("Pendente", icon=":material/schedule:", color="orange")
    elif status == "APROVADO":
        st.badge("Aprovado", icon=":material/check_circle:", color="green")
    else:
        st.badge("Recusado", icon=":material/cancel:", color="red")


def badge_consulta(status: str) -> None:
    cor, icone = COLOR_CONSULTA.get(status, ("gray", ":material/help:"))
    st.badge(status.capitalize(), icon=icone, color=cor)


def page_header(titulo: str, subtitulo: str = "", icon: str | None = None) -> None:
    st.title(titulo, icon=icon)
    if subtitulo:
        st.caption(subtitulo)
