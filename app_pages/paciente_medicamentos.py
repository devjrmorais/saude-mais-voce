# app_pages/paciente_medicamentos.py — Alarmes de Medicação (Paciente)
import streamlit as st

from database import (
    criar_alarme_medicacao,
    excluir_alarme_medicacao,
    listar_alarmes_medicacao,
    toggle_alarme_medicacao,
)
from ui import page_header, render_alarme_html, render_empty_state

usuario = st.session_state["usuario"]
paciente_id = usuario.get("paciente_id")
if not paciente_id:
    st.error("Sua conta não está vinculada a um paciente.", icon=":material/error:")
    st.stop()

page_header(
    "Alarmes de medicação",
    "Cadastre seus medicamentos e horários para acompanhar sua rotina diária.",
    icon=":material/medication:",
)

with st.container(border=True):
    st.subheader("Novo alarme de medicação", icon=":material/alarm_add:")
    with st.form("form_novo_alarme", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        remedio = c1.text_input("Medicamento *", placeholder="Ex.: Losartana")
        dosagem = c2.text_input("Dosagem", placeholder="Ex.: 50 mg")
        horarios = c3.text_input("Horários *", placeholder="Ex.: 08:00 · 16:00 · 00:00")
        obs = st.text_input("Observações", placeholder="Ex.: Tomar após as refeições")
        salvar = st.form_submit_button("Adicionar alarme", type="primary", icon=":material/add:")

    if salvar:
        try:
            criar_alarme_medicacao(paciente_id, remedio, horarios, dosagem, obs)
            st.toast("Alarme adicionado!", icon=":material/alarm_on:")
            st.rerun()
        except Exception as exc:
            st.error(str(exc), icon=":material/error:")

st.space("small")
alarmes = listar_alarmes_medicacao(paciente_id)
if not alarmes:
    render_empty_state(
        "Nenhum alarme cadastrado",
        "Adicione seu primeiro medicamento acima para acompanhar os horários.",
        icon_name="pill",
    )
else:
    for al in alarmes:
        ativo = bool(al["ativo"])
        with st.container(border=True):
            a1, a2, a3 = st.columns([3.5, 0.9, 1.2], vertical_alignment="center")
            with a1:
                render_alarme_html(
                    remedio=al["remedio"],
                    dosagem=al.get("dosagem"),
                    horarios=al["horarios"],
                    obs=al.get("observacoes"),
                    ativo=ativo,
                )
            with a2:
                if ativo:
                    st.badge("Ativo", icon=":material/notifications_active:", color="green")
                else:
                    st.badge("Pausado", icon=":material/notifications_off:", color="gray")
            with a3:
                b1, b2 = st.columns(2)
                if b1.button("Pausar" if ativo else "Ativar", key=f"tog_al_{al['id']}", width="stretch"):
                    toggle_alarme_medicacao(al["id"], not ativo)
                    st.rerun()
                if b2.button("", icon=":material/delete:", key=f"del_al_{al['id']}", width="stretch"):
                    excluir_alarme_medicacao(al["id"])
                    st.toast("Alarme excluído.", icon=":material/delete:")
                    st.rerun()
