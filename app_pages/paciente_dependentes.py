# app_pages/paciente_dependentes.py — Meus Dependentes e Solicitações (Paciente)
import streamlit as st

from database import (
    PARENTESCOS,
    criar_solicitacao_dependente,
    formatar_data_br,
    listar_dependentes,
    listar_solicitacoes_dependente,
    obter_paciente,
)
from ui import (
    badge_solicitacao,
    page_header,
    render_avatar_header,
    render_empty_state,
)

usuario = st.session_state["usuario"]
paciente_id = usuario.get("paciente_id")
if not paciente_id:
    st.error("Sua conta não está vinculada a um paciente.", icon=":material/error:")
    st.stop()

pac = obter_paciente(paciente_id)
if not pac:
    st.error("Cadastro não encontrado.", icon=":material/error:")
    st.stop()

page_header(
    "Dependentes",
    "Visualize seus dependentes ativos e solicite a inclusão de novos familiares.",
    icon=":material/family_restroom:",
)

if pac["titular_id"]:
    st.info(
        f"Sua conta está registrada como dependente de **{pac['titular_nome']}**. "
        "Apenas titulares podem solicitar novos dependentes.",
        icon=":material/info:",
    )
    st.stop()

st.subheader("Dependentes ativos", icon=":material/group:")
deps = listar_dependentes(pac["id"])
if not deps:
    render_empty_state(
        "Nenhum dependente ativo ainda",
        "Use o formulário abaixo para solicitar a inclusão de um familiar.",
        icon_name="family",
    )
else:
    for d in deps:
        with st.container(border=True):
            render_avatar_header(
                nome=d["nome"],
                subtitulo=f"{d.get('parentesco') or 'Dependente'} · Carteirinha {d['carteirinha_codigo']}",
                detalhe=f"Documento: {d.get('documento_ref') or '—'}",
                status_texto=d["status_assinatura"],
                status_cor="green" if d["status_assinatura"] == "ATIVO" else "red",
            )

st.space("small")
with st.container(border=True):
    st.subheader("Solicitar novo dependente", icon=":material/person_add:")
    with st.form("form_pac_sol_dep", clear_on_submit=True):
        c1, c2 = st.columns(2)
        nome_dep = c1.text_input("Nome completo do dependente *")
        parentesco = c2.selectbox("Parentesco *", PARENTESCOS)
        c3, c4 = st.columns(2)
        doc_ref = c3.text_input("Documento (RG / CNH / Certidão) *")
        cpf_dep = c4.text_input("CPF (opcional)", placeholder="000.000.000-00")
        obs = st.text_input("Observação (opcional)")
        enviar = st.form_submit_button("Enviar solicitação", type="primary", icon=":material/send:")

    if enviar:
        try:
            criar_solicitacao_dependente(
                titular_id=pac["id"],
                nome_dependente=nome_dep,
                documento_ref=doc_ref,
                parentesco=parentesco,
                cpf_dependente=cpf_dep,
                observacao=obs,
            )
            st.success(
                "Solicitação enviada com sucesso! Aguarde a aprovação do administrador.",
                icon=":material/check_circle:",
            )
            st.rerun()
        except Exception as exc:
            st.error(str(exc), icon=":material/error:")

st.space("small")
st.subheader("Minhas solicitações", icon=":material/history:")
sols = listar_solicitacoes_dependente(titular_id=pac["id"])
if not sols:
    st.caption("Nenhuma solicitação enviada até o momento.")
else:
    for s in sols:
        with st.container(border=True):
            sc1, sc2 = st.columns([3.5, 1], vertical_alignment="center")
            with sc1:
                render_avatar_header(
                    nome=s["nome_dependente"],
                    subtitulo=f"{s.get('parentesco') or '—'} · Documento: {s['documento_ref']}",
                    detalhe=f"Enviado em {formatar_data_br(s['criado_em'], True)}",
                )
            with sc2:
                badge_solicitacao(s["status"])
