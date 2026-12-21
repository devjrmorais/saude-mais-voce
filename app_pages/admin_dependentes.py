# app_pages/admin_dependentes.py — Tela 5: Solicitações de Dependentes
import streamlit as st

from database import (
    PARENTESCOS,
    criar_solicitacao_dependente,
    decidir_solicitacao_dependente,
    formatar_data_br,
    listar_solicitacoes_dependente,
    listar_titulares,
)
from ui import (
    badge_solicitacao,
    page_header,
    render_avatar_header,
    render_empty_state,
    render_kpi_card,
)

usuario = st.session_state["usuario"]

page_header(
    "Solicitações de dependentes",
    "Aprove ou recuse pedidos de inclusão de novos dependentes enviados pelos titulares.",
    icon=":material/how_to_reg:",
)

todas = listar_solicitacoes_dependente()
n_pend = sum(1 for s in todas if s["status"] == "PENDENTE")
n_apr = sum(1 for s in todas if s["status"] == "APROVADO")
n_rec = sum(1 for s in todas if s["status"] == "RECUSADO")

m1, m2, m3 = st.columns(3)
with m1:
    render_kpi_card("Pendentes", n_pend, "Aguardando decisão", cor="orange", icon_name="clock")
with m2:
    render_kpi_card("Aprovadas", n_apr, "Dependentes cadastrados", cor="green", icon_name="check_circle")
with m3:
    render_kpi_card("Recusadas", n_rec, "Não aprovadas", cor="red", icon_name="ban")

st.space("small")

with st.container(horizontal=True, vertical_alignment="center"):
    filtro = st.segmented_control(
        "Filtrar solicitações",
        options=["Todas", "PENDENTE", "APROVADO", "RECUSADO"],
        default="Todas",
        label_visibility="collapsed",
        format_func=lambda s: {"Todas": "Todas", "PENDENTE": "Pendentes", "APROVADO": "Aprovadas", "RECUSADO": "Recusadas"}[s],
        key="filtro_sol_dep",
    )
status_filtro = None if (filtro is None or filtro == "Todas") else filtro

with st.expander("Registrar nova solicitação manualmente", icon=":material/add_circle:"):
    titulares = listar_titulares()
    if not titulares:
        st.warning(
            "Cadastre pelo menos um paciente **titular** antes de abrir solicitações de dependente.",
            icon=":material/warning:",
        )
    else:
        titular_ids = [t["id"] for t in titulares]
        titular_labels = {t["id"]: f"{t['nome']} ({t['carteirinha_codigo']})" for t in titulares}
        with st.form("form_nova_sol_admin", clear_on_submit=True):
            c1, c2 = st.columns(2)
            titular_id = c1.selectbox(
                "Titular responsável *",
                options=titular_ids,
                format_func=lambda tid: titular_labels[tid],
            )
            parentesco = c2.selectbox("Parentesco", PARENTESCOS)
            c3, c4, c5 = st.columns(3)
            nome_dep = c3.text_input("Nome do dependente *")
            doc_ref = c4.text_input("Documento (RG / CNH / Certidão) *")
            cpf_dep = c5.text_input("CPF do dependente (opcional)", placeholder="000.000.000-00")
            obs = st.text_input("Observação (opcional)")
            enviar = st.form_submit_button("Enviar solicitação", type="primary")
        if enviar:
            try:
                criar_solicitacao_dependente(
                    titular_id=titular_id,
                    nome_dependente=nome_dep,
                    documento_ref=doc_ref,
                    parentesco=parentesco,
                    cpf_dependente=cpf_dep,
                    observacao=obs,
                )
                st.toast("Solicitação criada com status PENDENTE!", icon=":material/check_circle:")
                st.rerun()
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")

st.space("small")

solicitacoes = [s for s in todas if (status_filtro is None or s["status"] == status_filtro)]
if not solicitacoes:
    render_empty_state(
        "Nenhuma solicitação encontrada",
        "Não há pedidos de dependente para o filtro selecionado.",
        icon_name="family",
    )
else:
    for s in solicitacoes:
        cor_status = {"PENDENTE": "orange", "APROVADO": "green", "RECUSADO": "red"}[s["status"]]
        with st.container(border=True):
            c_left, c_right = st.columns([3.2, 1.4], vertical_alignment="center")
            with c_left:
                render_avatar_header(
                    nome=s["nome_dependente"],
                    subtitulo=f"{s.get('parentesco') or 'Dependente'} · Titular: {s['titular_nome']} ({s['titular_carteirinha']})",
                    detalhe=f"Documento: {s['documento_ref']} · Enviado em {formatar_data_br(s['criado_em'], True)}",
                    status_texto="",
                    status_cor=cor_status,
                )
                if s.get("observacao"):
                    st.caption(f"Observação: {s['observacao']}")
            with c_right:
                badge_solicitacao(s["status"])
                if s["status"] == "PENDENTE":
                    st.space("xsmall")
                    b1, b2 = st.columns(2)
                    with b1:
                        with st.container(key=f"aprov_group_{s['id']}"):
                            if st.button("Aprovar", type="primary", icon=":material/check:", key=f"aprov_{s['id']}", width="stretch"):
                                try:
                                    decidir_solicitacao_dependente(s["id"], "APROVADO", usuario["id"])
                                    st.toast(f"{s['nome_dependente']} aprovado(a)!", icon=":material/check_circle:")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(str(exc), icon=":material/error:")
                    if b2.button("Recusar", icon=":material/close:", key=f"recus_{s['id']}", width="stretch"):
                        try:
                            decidir_solicitacao_dependente(s["id"], "RECUSADO", usuario["id"])
                            st.toast(f"Solicitação de {s['nome_dependente']} recusada.", icon=":material/cancel:")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc), icon=":material/error:")
                elif s.get("decidido_em"):
                    st.caption(f"Decidido em {formatar_data_br(s['decidido_em'], True)}")
