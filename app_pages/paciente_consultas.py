# app_pages/paciente_consultas.py — Minhas Consultas Online (Paciente)
from datetime import date, datetime, time
import streamlit as st

from database import (
    cancelar_consulta,
    criar_consulta,
    formatar_data_br,
    gerar_token_consulta,
    obter_atendimento,
    listar_consultas,
    listar_medicos,
    listar_sessoes_consulta,
    obter_paciente,
    obter_token_consulta,
    compartilhar_token_consulta,
    reconfirmar_consulta,
    obter_avaliacao_atendimento,
    salvar_avaliacao_atendimento,
)
from jaas import is_jaas_sala, link_entrada_consulta
from ui import badge_consulta, page_header, render_avatar_header, render_empty_state
from ui import render_copy_token_button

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
    "Consultas online",
    "Solicite teleconsultas, acompanhe o status e entre na videochamada quando confirmada.",
    icon=":material/video_call:",
)

medicos = listar_medicos()
with st.container(border=True):
    st.subheader("Solicitar consulta online", icon=":material/add_circle:")
    st.caption("Localize um médico pelo nome, código do sistema ou especialidade.")
    if pac["status_assinatura"] != "ATIVO":
        st.warning("Sua assinatura está bloqueada. Não é possível solicitar novas consultas.", icon=":material/lock:")
    else:
        busca_medico = st.text_input(
            "Buscar médico",
            placeholder="Nome, código SMV-MED-... ou especialidade",
            icon=":material/search:",
            key="pac_busca_medico",
        )
        especialidades = sorted({m["especialidade"] for m in medicos if m.get("especialidade")})
        opcoes_especialidade = ["Todas", *especialidades]
        especialidade = st.selectbox("Especialidade", opcoes_especialidade, key="pac_filtro_especialidade")
        medicos_encontrados = listar_medicos(
            busca=busca_medico,
            especialidade=None if especialidade == "Todas" else especialidade,
        )
        if not medicos_encontrados:
            st.warning("Nenhum médico encontrado com esses filtros.", icon=":material/person_search:")
        else:
            med_ids = [m["id"] for m in medicos_encontrados]
            med_labels = {
                m["id"]: f"{m['nome']} — {m.get('especialidade') or 'Especialidade não informada'} · {m.get('codigo_medico') or 'Código pendente'}"
                for m in medicos_encontrados
            }
            st.caption(f"{len(medicos_encontrados)} médico(s) encontrado(s). Os perfis marcados DEMO são fictícios.")
            for medico in medicos_encontrados:
                with st.container(border=True):
                    st.markdown(f"**{medico['nome']}** · `{medico.get('codigo_medico') or 'Código pendente'}`")
                    detalhes_medico = [medico.get("especialidade") or "Especialidade não informada"]
                    if medico.get("crm"):
                        detalhes_medico.append(f"CRM-{medico.get('crm_uf') or 'UF'} {medico['crm']}")
                    if medico.get("rqe"):
                        detalhes_medico.append(f"RQE: {medico['rqe']}")
                    st.caption(" · ".join(detalhes_medico))
            with st.form("form_pac_consulta", clear_on_submit=True):
                mid = st.selectbox("Médico *", options=med_ids, format_func=lambda x: med_labels[x])
                c1, c2 = st.columns(2)
                data_c = c1.date_input("Data preferida *", value=date.today(), min_value=date.today())
                hora_c = c2.time_input("Horário preferido *", value=time(15, 0))
                motivo = st.text_input("Motivo da consulta *", placeholder="Ex.: Retorno de exames / dor de cabeça")
                enviar = st.form_submit_button("Solicitar consulta", type="primary", icon=":material/send:")

            if enviar:
                if not motivo.strip():
                    st.error("Descreva o motivo da consulta.", icon=":material/error:")
                else:
                    try:
                        horario = datetime.combine(data_c, hora_c).isoformat(sep=" ", timespec="seconds")
                        criar_consulta(
                            paciente_id=pac["id"],
                            medico_id=mid,
                            horario_proposto=horario,
                            motivo=motivo,
                            status="SOLICITADA",
                        )
                        st.success("Consulta solicitada! Após a confirmação, a sala de videochamada será criada automaticamente.", icon=":material/check_circle:")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc), icon=":material/error:")

st.space("small")
st.subheader("Histórico de consultas", icon=":material/event_note:")
consultas = listar_consultas(paciente_id=pac["id"])
if not consultas:
    render_empty_state(
        "Sem consultas registradas",
        "Solicite sua primeira teleconsulta no formulário acima.",
        icon_name="video",
    )
else:
    for c in consultas:
        with st.container(border=True):
            cl, cr = st.columns([3.3, 1.2], vertical_alignment="center")
            with cl:
                render_avatar_header(
                    nome=c["medico_nome"],
                    subtitulo=f"{c.get('medico_especialidade') or 'Clínica Geral'} · {formatar_data_br(c['horario_proposto'], True)}",
                    detalhe=f"Motivo: {c['motivo']}" if c.get("motivo") else "",
                )
                if c.get("observacoes"):
                    st.info(f"Orientações médicas: {c['observacoes']}", icon=":material/medical_information:")
                if is_jaas_sala(c.get("link_meet")) and c["status"] in ("CONFIRMADA", "RECONFIRMADA"):
                    st.space("xsmall")
                    try:
                        video_url = link_entrada_consulta(
                            c["link_meet"], usuario_id=usuario["id"], nome=usuario["nome"],
                            email=usuario.get("email"), moderador=False,
                        )
                        st.link_button(
                            "Entrar na videochamada",
                            video_url, icon=":material/videocam:", type="primary",
                        )
                        st.info(
                            "Se aparecer a tela de espera, mantenha-a aberta: o médico precisa entrar primeiro como moderador.",
                            icon=":material/hourglass_top:",
                        )
                    except Exception as exc:
                        st.error(str(exc), icon=":material/error:")
                elif c["status"] in ("SOLICITADA", "CONFIRMADA", "RECONFIRMADA"):
                    st.info("A sala aparecerá aqui depois que o médico confirmar a consulta e criá-la.", icon=":material/video_call:")
                caso = obter_token_consulta(c["id"], pac["id"])
                sessoes_caso = listar_sessoes_consulta(c["id"])
                if sessoes_caso:
                    st.markdown("**Sessões dos médicos neste atendimento**")
                    for sessao_caso in sessoes_caso:
                        segundos = int(sessao_caso.get("duracao_segundos") or 0)
                        if sessao_caso["status"] == "ATIVA":
                            st.warning(f"{sessao_caso['medico_nome']} está atendendo agora · início {formatar_data_br(sessao_caso.get('iniciada_em'), True)}.", icon=":material/timer:")
                        else:
                            st.caption(f"{sessao_caso['medico_nome']} · {sessao_caso['status'].replace('_', ' ').title()} · {formatar_data_br(sessao_caso.get('iniciada_em'), True)} a {formatar_data_br(sessao_caso.get('encerrada_em'), True)} · duração {segundos // 3600:02d}:{(segundos % 3600) // 60:02d}:{segundos % 60:02d}")
                        if sessao_caso.get("encaminhado_medico_nome"):
                            st.write(f"**Encaminhado para:** {sessao_caso['encaminhado_medico_nome']} · {sessao_caso.get('encaminhado_especialidade') or 'Especialidade não informada'}")
                        if sessao_caso.get("resumo"):
                            st.write(sessao_caso["resumo"])
                        for rotulo, campo in (("Queixa", "queixa_principal"), ("História", "historia_clinica"), ("Avaliação", "avaliacao"), ("Tratamento", "plano_tratamento"), ("Prescrição e orientações", "prescricao_orientacoes"), ("Observações", "observacoes")):
                            if sessao_caso.get(campo):
                                st.markdown(f"**{rotulo}:** {sessao_caso[campo]}")
                if caso and caso["status"] != "ENCERRADO":
                    st.markdown("**Token deste atendimento compartilhado**")
                    st.code(caso["token"], language=None)
                    render_copy_token_button(caso["token"], key=f"copiar_token_consulta_{c['id']}")
                    if caso["status"] == "AGUARDANDO_EXAMES":
                        st.info("Atendimento pausado enquanto o médico aguarda seus exames.", icon=":material/pause_circle:")
                    elif caso["status"] == "ENCAMINHADO":
                        st.info("Atendimento encaminhado. O token pode ser compartilhado com o especialista indicado.", icon=":material/forward:")
                    medicos_token = listar_medicos()
                    if medicos_token:
                        medicos_ids = [m["id"] for m in medicos_token]
                        medicos_por_id = {m["id"]: m for m in medicos_token}
                        destino = st.selectbox(
                            "Compartilhar este atendimento com médico",
                            medicos_ids,
                            index=medicos_ids.index(c["medico_id"]) if c["medico_id"] in medicos_ids else 0,
                            format_func=lambda mid: f"{medicos_por_id[mid]['nome']} · {medicos_por_id[mid].get('especialidade') or 'Especialidade não informada'}",
                            key=f"destino_token_consulta_{c['id']}",
                        )
                        if st.button("Enviar token ao médico", key=f"enviar_token_consulta_{c['id']}", icon=":material/send:"):
                            try:
                                compartilhar_token_consulta(pac["id"], c["id"], destino)
                                st.success(f"Token enviado para {medicos_por_id[destino]['nome']}.", icon=":material/check_circle:")
                                st.rerun()
                            except Exception as exc:
                                st.error(str(exc), icon=":material/error:")
                elif not caso and c["status"] in ("CONFIRMADA", "RECONFIRMADA"):
                    if st.button("Gerar token para este atendimento", key=f"gerar_token_consulta_{c['id']}", icon=":material/key:", type="primary"):
                        try:
                            gerar_token_consulta(pac["id"], c["id"])
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc), icon=":material/error:")
                elif caso and caso["status"] == "ENCERRADO":
                    st.success("Atendimento finalizado. Para uma nova consulta, gere um novo atendimento e token.", icon=":material/check_circle:")
                    avaliacao_existente = obter_avaliacao_atendimento(c["id"], pac["id"])
                    with st.expander("Avalie seu atendimento", expanded=avaliacao_existente is None, icon=":material/rate_review:"):
                        if avaliacao_existente:
                            st.success("Obrigado! Sua avaliação foi registrada.", icon=":material/check_circle:")
                        with st.form(f"avaliacao_token_caso_{c['id']}"):
                            nota = st.select_slider("Como foi o atendimento?", options=[1, 2, 3, 4, 5], value=(avaliacao_existente or {}).get("nota", 5), format_func=lambda x: {1: "1 · Muito ruim", 2: "2 · Ruim", 3: "3 · Regular", 4: "4 · Bom", 5: "5 · Muito bom"}[x])
                            comunicacao = st.select_slider("As orientações ficaram claras?", options=[1, 2, 3, 4, 5], value=(avaliacao_existente or {}).get("comunicacao", 5), format_func=lambda x: {1: "1 · Nada claras", 2: "2 · Pouco claras", 3: "3 · Mais ou menos", 4: "4 · Claras", 5: "5 · Muito claras"}[x])
                            recomendaria = st.radio("Você recomendaria este atendimento?", ["Sim", "Não"], index=0 if (avaliacao_existente or {}).get("recomendaria", 1) else 1, horizontal=True)
                            comentario = st.text_area("Comentário (opcional)", value=(avaliacao_existente or {}).get("comentario") or "")
                            enviar_avaliacao = st.form_submit_button("Enviar avaliação", type="primary", icon=":material/send:")
                        if enviar_avaliacao:
                            try:
                                salvar_avaliacao_atendimento(c["id"], pac["id"], nota, comunicacao, recomendaria == "Sim", comentario)
                                st.success("Obrigado pela sua avaliação.", icon=":material/check_circle:")
                                st.rerun()
                            except Exception as exc:
                                st.error(str(exc), icon=":material/error:")
                if c["status"] == "CONFIRMADA":
                    if st.button("Reconfirmar consulta", key=f"pac_reconfirmar_{c['id']}", icon=":material/check:"):
                        try:
                            reconfirmar_consulta(c["id"], pac["id"])
                            st.success("Consulta reconfirmada.", icon=":material/check_circle:")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc), icon=":material/error:")
                atendimento = obter_atendimento(c["id"], paciente_id=pac["id"])
                if atendimento:
                    st.info(
                        f"Acompanhamento: {(atendimento.get('status_acompanhamento') or 'EM_ABERTO').replace('_', ' ').title()}",
                        icon=":material/monitoring:",
                    )
                    if atendimento.get("retorno_em"):
                        st.write(f"**Próximo retorno:** {formatar_data_br(atendimento['retorno_em'], True)}")
                    if atendimento.get("retorno_orientacao"):
                        st.write(f"**Orientação para retorno:** {atendimento['retorno_orientacao']}")
                    if atendimento.get("prescricao_enviada"):
                        st.success("O médico sinalizou que a prescrição foi enviada.", icon=":material/medication:")
                    if atendimento.get("encaminhamento"):
                        st.write(f"**Encaminhamento:** {atendimento['encaminhamento']}")
                    with st.expander("Registro do atendimento", icon=":material/clinical_notes:"):
                        for rotulo, campo in (
                            ("Queixa principal", "queixa_principal"),
                            ("História clínica", "historia_clinica"),
                            ("Avaliação", "avaliacao"),
                            ("Plano / conduta", "plano_conduta"),
                            ("Prescrição / orientações", "prescricao_orientacoes"),
                            ("Observações", "observacoes"),
                        ):
                            if atendimento.get(campo):
                                st.markdown(f"**{rotulo}**")
                                st.write(atendimento[campo])
            with cr:
                badge_consulta(c["status"])
                if c["status"] == "SOLICITADA":
                    st.space("xsmall")
                    if st.button("Cancelar", key=f"pac_canc_{c['id']}", width="stretch"):
                        cancelar_consulta(c["id"])
                        st.toast("Consulta cancelada.", icon=":material/cancel:")
                        st.rerun()
