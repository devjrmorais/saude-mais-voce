# app_pages/paciente_inicio.py — Tela 10: Painel do Paciente Moderno
import streamlit as st

from database import (
    formatar_data_br,
    listar_alarmes_medicacao,
    listar_consultas,
    listar_tokens_consulta_paciente,
    obter_paciente,
)
from jaas import is_jaas_sala, link_entrada_consulta
from ui import (
    badge_consulta,
    render_alarme_html,
    render_avatar_header,
    render_empty_state,
    render_kpi_card,
    render_welcome_banner,
)

usuario = st.session_state["usuario"]
paciente_id = usuario.get("paciente_id")
if not paciente_id:
    st.error(
        "Sua conta de paciente ainda não está vinculada a um cadastro. "
        "Solicite ao administrador para vinculá-la.",
        icon=":material/error:",
    )
    st.stop()

pac = obter_paciente(paciente_id)
if not pac:
    st.error("Cadastro de paciente não encontrado.", icon=":material/error:")
    st.stop()

consultas = [c for c in listar_consultas(paciente_id=pac["id"]) if c["status"] != "CANCELADA"]
tokens_consulta = listar_tokens_consulta_paciente(pac["id"])
tokens_abertos = [t for t in tokens_consulta if t["status"] != "ENCERRADO"]
alarmes = listar_alarmes_medicacao(pac["id"], apenas_ativos=True)

render_welcome_banner(
    nome=pac["nome"],
    subtitulo="Aqui você encontra sua carteirinha, token de acesso, consultas online e alarmes de medicação.",
    perfil_tag=f"Carteirinha {pac['carteirinha_codigo']} · {pac['status_assinatura']}",
)

if pac["status_assinatura"] == "BLOQUEADO":
    st.error(
        "Sua assinatura está **bloqueada**. Entre em contato com a administração para regularização.",
        icon=":material/block:",
    )

# 3 Cards pastel modernos (Tela 10)
c1, c2, c3 = st.columns(3)
with c1:
    render_kpi_card(
        "Minha carteirinha",
        pac["carteirinha_codigo"],
        f"Assinatura: {pac['status_assinatura']}",
        cor="blue",
        icon_name="card",
    )
    if st.button("Ver carteirinha", icon=":material/badge:", width="stretch", key="go_cart"):
        st.switch_page("app_pages/paciente_perfil.py")
with c2:
    render_kpi_card(
        "Atendimentos compartilhados",
        len(tokens_abertos),
        f"{len(tokens_consulta)} token(s) por consulta",
        cor="green" if tokens_abertos else "orange",
        icon_name="key",
    )
    if st.button("Gerenciar tokens", icon=":material/key:", width="stretch", key="go_tok"):
        st.switch_page("app_pages/paciente_consultas.py")
with c3:
    render_kpi_card(
        "Consultas online",
        len(consultas),
        "Agendadas / confirmadas",
        cor="violet",
        icon_name="video",
    )
    if st.button("Ver consultas", icon=":material/video_call:", width="stretch", key="go_con"):
        st.switch_page("app_pages/paciente_consultas.py")

st.space("small")

col_alm, col_con = st.columns([1.25, 1])

with col_alm:
    with st.container(border=True, height="stretch"):
        h1, h2 = st.columns([3, 1.1], vertical_alignment="center")
        h1.subheader("Próximos alarmes de medicação", icon=":material/alarm:")
        if h2.button("Ver todos", type="tertiary", width="stretch", key="go_meds"):
            st.switch_page("app_pages/paciente_medicamentos.py")

        if not alarmes:
            render_empty_state(
                "Nenhum alarme ativo",
                "Cadastre seus medicamentos para acompanhar os horários diários.",
                icon_name="pill",
            )
        else:
            for al in alarmes[:4]:
                with st.container(border=True):
                    render_alarme_html(
                        remedio=al["remedio"],
                        dosagem=al.get("dosagem"),
                        horarios=al["horarios"],
                        obs=al.get("observacoes"),
                        ativo=True,
                    )

with col_con:
    with st.container(border=True, height="stretch"):
        st.subheader("Sua próxima consulta", icon=":material/calendar_month:")
        if not consultas:
            render_empty_state(
                "Nenhuma consulta agendada",
                "Solicite uma teleconsulta quando precisar falar com um médico.",
                icon_name="video",
            )
        else:
            prox = consultas[0]
            render_avatar_header(
                nome=prox["medico_nome"],
                subtitulo=prox.get("medico_especialidade") or "Clínica Geral",
                detalhe=formatar_data_br(prox["horario_proposto"], True),
            )
            st.space("xsmall")
            badge_consulta(prox["status"])
            if prox.get("motivo"):
                st.caption(f"Motivo: {prox['motivo']}")
            if is_jaas_sala(prox.get("link_meet")) and prox["status"] in ("CONFIRMADA", "RECONFIRMADA"):
                st.space("xsmall")
                try:
                    video_url = link_entrada_consulta(
                        prox["link_meet"], usuario_id=usuario["id"], nome=usuario["nome"],
                        email=usuario.get("email"), moderador=False,
                    )
                    st.link_button("Entrar na videochamada", video_url, icon=":material/videocam:", type="primary", width="stretch")
                    st.caption("Se aparecer a tela de espera, mantenha-a aberta até o médico entrar na sala.")
                except Exception as exc:
                    st.error(str(exc), icon=":material/error:")
            elif prox["status"] in ("SOLICITADA", "CONFIRMADA", "RECONFIRMADA"):
                st.caption("A videochamada ficará disponível quando o médico confirmar e criar a sala.")
