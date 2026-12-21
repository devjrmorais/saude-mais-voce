# app_pages/medico_consultas.py — Tela 9: Confirmar Consulta Online (Médico)
import streamlit as st

from database import (
    STATUSS_ACOMPANHAMENTO,
    confirmar_consulta,
    formatar_data_br,
    listar_consultas,
    obter_atendimento,
    salvar_atendimento,
)
from jaas import gerar_link_sala, jaas_configurado, link_entrada_consulta
from ui import badge_consulta, page_header, render_avatar_header, render_empty_state

usuario = st.session_state["usuario"]

page_header(
    "Consultas online",
    "Confirme horários, entre na videochamada e registre o atendimento após autorização do paciente.",
    icon=":material/video_call:",
)

consultas = listar_consultas(medico_id=usuario["id"])
if not jaas_configurado():
    st.warning(
        "A sala automática ainda depende das chaves JaaS nos Secrets do Streamlit. "
        "Consultas com links externos existentes continuam acessíveis.",
        icon=":material/settings:",
    )
st.info(
    f"Perfil profissional: {usuario['nome']} · Código {usuario.get('codigo_medico') or '—'} · "
    f"CRM-{usuario.get('crm_uf') or 'UF'} {usuario.get('crm') or 'não informado'}",
    icon=":material/stethoscope:",
)
if not consultas:
    render_empty_state(
        "Sem consultas atribuídas",
        "Quando pacientes solicitarem teleconsultas com você, elas aparecerão aqui.",
        icon_name="video",
    )
else:
    for c in consultas:
        with st.container(border=True):
            h1, h2 = st.columns([3.5, 1], vertical_alignment="center")
            with h1:
                render_avatar_header(
                    nome=c["paciente_nome"],
                    subtitulo=f"Data/Horário: {formatar_data_br(c['horario_proposto'], True)}",
                    detalhe=f"Carteirinha: {c['carteirinha_codigo']}" + (f" · Motivo: {c['motivo']}" if c.get("motivo") else ""),
                )
            with h2:
                badge_consulta(c["status"])

            if c["status"] == "CANCELADA":
                st.caption("Esta consulta foi cancelada.")
                continue

            if c.get("link_meet"):
                st.space("xsmall")
                try:
                    video_url = link_entrada_consulta(
                        c["link_meet"], usuario_id=usuario["id"], nome=usuario["nome"],
                        email=usuario.get("email"), moderador=True,
                    )
                    is_jaas = "8x8.vc/" in c["link_meet"]
                    st.success(
                        "Sala JaaS pronta para acesso." if is_jaas else "Link da consulta pronto para acesso.",
                        icon=":material/check_circle:",
                    )
                    st.link_button(
                        "Entrar na videochamada" if is_jaas else "Abrir link da consulta",
                        video_url, icon=":material/videocam:", type="primary",
                    )
                except Exception as exc:
                    st.error(str(exc), icon=":material/error:")

            with st.form(f"med_conf_{c['id']}"):
                obs = st.text_input(
                    "Orientações ao paciente (opcional)",
                    value=c.get("observacoes") or "",
                    placeholder="Ex.: Tenha exames anteriores em mãos.",
                )
                prox_status = "RECONFIRMADA" if c["status"] == "CONFIRMADA" else "CONFIRMADA"
                lbl_btn = (
                    "Reconfirmar consulta"
                    if c["status"] == "CONFIRMADA"
                    else "Confirmar consulta"
                )
                submit = st.form_submit_button(lbl_btn, type="primary", icon=":material/check:")

            if submit:
                try:
                    link_sala = c.get("link_meet")
                    if not link_sala or "8x8.vc/" not in link_sala:
                        link_sala = gerar_link_sala()
                    confirmar_consulta(c["id"], link_sala, status=prox_status, observacoes=obs)
                    st.success("Consulta confirmada com sucesso!", icon=":material/check_circle:")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc), icon=":material/error:")

            if c["status"] == "RECONFIRMADA":
                paciente_autorizado = (
                    st.session_state.get("medico_paciente_id") == c["paciente_id"]
                    and st.session_state.get("medico_sessao_usuario_id") == usuario["id"]
                )
                if not paciente_autorizado:
                    st.info("Valide o token de uso único deste paciente antes de abrir o formulário clínico.")
                    if st.button(
                        "Abrir perfil e validar token",
                        key=f"abrir_atend_{c['id']}",
                        icon=":material/verified_user:",
                    ):
                        st.switch_page("app_pages/medico_token.py")
                else:
                    atendimento = obter_atendimento(c["id"], medico_id=usuario["id"])
                    with st.expander("Registrar atendimento clínico", expanded=atendimento is None, icon=":material/clinical_notes:"):
                        st.caption("Registre apenas informações confirmadas durante esta consulta.")
                        with st.form(f"form_atendimento_{c['id']}"):
                            queixa = st.text_area("Queixa principal", value=(atendimento or {}).get("queixa_principal") or c.get("motivo") or "")
                            historia = st.text_area("História clínica / relato", value=(atendimento or {}).get("historia_clinica") or "")
                            avaliacao = st.text_area("Avaliação clínica", value=(atendimento or {}).get("avaliacao") or "")
                            conduta = st.text_area("Plano / conduta", value=(atendimento or {}).get("plano_conduta") or "")
                            prescricao = st.text_area("Prescrição / orientações", value=(atendimento or {}).get("prescricao_orientacoes") or "")
                            notas = st.text_area("Observações", value=(atendimento or {}).get("observacoes") or "")
                            opcoes_status = list(STATUSS_ACOMPANHAMENTO)
                            status_atend = st.selectbox(
                                "Situação do acompanhamento",
                                opcoes_status,
                                index=opcoes_status.index((atendimento or {}).get("status_acompanhamento") or "EM_ACOMPANHAMENTO"),
                                format_func=lambda x: {
                                    "EM_ABERTO": "Em aberto",
                                    "EM_ACOMPANHAMENTO": "Em acompanhamento",
                                    "AGUARDANDO_EXAMES": "Aguardando exames",
                                    "RETORNO_AGENDADO": "Aguardando retorno / retorno agendado",
                                    "ENCERRADO": "Encerrar atendimento",
                                }[x],
                            )
                            retorno = st.text_input("Data/hora do retorno (opcional)", value=(atendimento or {}).get("retorno_em") or "", placeholder="2026-12-30 14:00")
                            retorno_orientacao = st.text_input("Orientação para o retorno", value=(atendimento or {}).get("retorno_orientacao") or "")
                            encaminhamento = st.text_area("Encaminhamento", value=(atendimento or {}).get("encaminhamento") or "")
                            prescricao_enviada = st.checkbox("Prescrição/receita enviada ao paciente", value=bool((atendimento or {}).get("prescricao_enviada")))
                            acao_label = "Finalizar atendimento" if status_atend == "ENCERRADO" else "Salvar acompanhamento"
                            salvar = st.form_submit_button(acao_label, type="primary", icon=":material/check_circle:" if status_atend == "ENCERRADO" else ":material/save:")
                        if salvar:
                            try:
                                salvar_atendimento(
                                    c["id"], usuario["id"], queixa, historia,
                                    avaliacao, conduta, prescricao, notas,
                                    status_acompanhamento=status_atend,
                                    prescricao_enviada=prescricao_enviada,
                                    encaminhamento=encaminhamento,
                                    retorno_em=retorno.strip() or None,
                                    retorno_orientacao=retorno_orientacao,
                                )
                                st.success("Registro do atendimento salvo.", icon=":material/check_circle:")
                                st.rerun()
                            except Exception as exc:
                                st.error(str(exc), icon=":material/error:")
