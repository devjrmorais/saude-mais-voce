import streamlit as st

from database import (
    formatar_cpf,
    formatar_data_br,
    iniciar_sessao_consulta,
    listar_sessoes_consulta,
    listar_medicos,
    listar_pacientes,
    listar_tokens_compartilhados_medico,
    obter_sessao_consulta,
    obter_paciente,
    salvar_detalhes_sessao,
    encerrar_sessao_consulta,
    validar_token_consulta,
)
from ui import (page_header, render_avatar_header, render_empty_state,
                render_info_grid, render_cronometro_atendimento)

usuario = st.session_state["usuario"]
page_header(
    "Localizar paciente e abrir atendimento",
    "Pesquise o paciente e valide o token vinculado ao atendimento compartilhado.",
    icon=":material/verified_user:",
)

paciente_ativo_id = st.session_state.get("medico_paciente_id")
sessao_medico_id = st.session_state.get("medico_sessao_usuario_id")
if paciente_ativo_id and sessao_medico_id != usuario["id"]:
    st.session_state["medico_paciente_id"] = None
    st.session_state["medico_sessao_usuario_id"] = None
    st.session_state["medico_sessao_atendimento_id"] = None
    paciente_ativo_id = None

if paciente_ativo_id:
    pac = obter_paciente(paciente_ativo_id)
    if not pac or pac["status_assinatura"] != "ATIVO":
        st.session_state["medico_paciente_id"] = None
        st.session_state["medico_sessao_usuario_id"] = None
        st.session_state["medico_sessao_atendimento_id"] = None
        st.rerun()

    sessao_id = st.session_state.get("medico_sessao_atendimento_id")
    sessao = obter_sessao_consulta(sessao_id, usuario["id"]) if sessao_id else None
    with st.container(border=True):
        render_avatar_header(
            nome=pac["nome"],
            subtitulo=f"Carteirinha: {pac['carteirinha_codigo']} | Acesso autorizado nesta sessao",
            detalhe=f"Medico: {usuario['nome']} | Codigo: {usuario.get('codigo_medico') or 'Nao informado'}",
            status_texto="Sessao ativa",
            status_cor="green",
        )
        if sessao:
            render_info_grid(
                [
                    ("Consulta autorizada", formatar_data_br(sessao.get("horario_proposto"), True)),
                    ("Motivo deste atendimento", sessao.get("motivo") or "Não informado"),
                    ("Acesso", "Restrito a este atendimento compartilhado"),
                ]
            )
        else:
            render_info_grid(
                [
                    ("CPF", formatar_cpf(pac["cpf"])),
                    ("Nascimento", formatar_data_br(pac["data_nascimento"])),
                    ("Tipo sanguineo", pac["tipo_sanguineo"] or "?"),
                    ("Dieta", pac["dieta"] or "?"),
                    ("Plano", pac.get("plano_nome") or "?"),
                    ("Operadora", pac.get("plano_operadora") or "?"),
                    ("Matricula do plano", pac.get("plano_matricula") or "?"),
                    ("Alergias", pac.get("alergias") or "Nao informado"),
                    ("Condicoes / antecedentes", pac.get("condicoes_cronicas") or "Nao informado"),
                    ("Medicamentos em uso", pac.get("medicamentos_uso") or "Nao informado"),
                    ("Contato de emergencia", pac.get("contato_emergencia") or "?"),
                    ("Telefone de emergencia", pac.get("telefone_emergencia") or "?"),
                ]
            )
        if sessao and sessao["status"] == "ATIVA":
            st.markdown("#### Cronômetro desta sessão")
            render_cronometro_atendimento(sessao["iniciada_em"])
            historico = listar_sessoes_consulta(sessao["consulta_id"])
            total = sum(int(item.get("duracao_segundos") or 0) for item in historico)
            st.caption(f"Tempo registrado em sessões anteriores deste atendimento: {total // 3600:02d}:{(total % 3600) // 60:02d}:{total % 60:02d}")
            with st.expander("Registro clínico detalhado desta sessão", icon=":material/clinical_notes:"):
                with st.form(f"detalhes_sessao_{sessao_id}"):
                    queixa = st.text_area("Problema de saúde / queixa", value=sessao.get("queixa_principal") or "")
                    historia = st.text_area("História e informações consultadas", value=sessao.get("historia_clinica") or "")
                    avaliacao = st.text_area("Avaliação clínica", value=sessao.get("avaliacao") or "")
                    plano = st.text_area("Tratamento / plano", value=sessao.get("plano_tratamento") or "")
                    prescricao = st.text_area("Prescrição e orientações", value=sessao.get("prescricao_orientacoes") or "")
                    salvar_registro = st.form_submit_button("Salvar registro clínico", type="primary", icon=":material/save:")
                if salvar_registro:
                    try:
                        salvar_detalhes_sessao(sessao_id, usuario["id"], queixa, historia, avaliacao, plano, prescricao, "")
                        st.success("Registro clínico salvo nesta sessão.", icon=":material/check_circle:")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc), icon=":material/error:")
            medicos_destino = [m for m in listar_medicos() if m["id"] != usuario["id"]]
            acao_sessao = st.selectbox(
                "Próxima situação do atendimento",
                ["AGUARDANDO_EXAMES", "ENCAMINHADO", "ENCERRADA"],
                format_func=lambda x: {
                    "AGUARDANDO_EXAMES": "Aguardando exames (pausar cronômetro)",
                    "ENCAMINHADO": "Encaminhar para outro especialista (pausar cronômetro)",
                    "ENCERRADA": "Finalizar atendimento",
                }[x],
                key=f"acao_sessao_caso_{sessao_id}",
            )
            destino_id = None
            if medicos_destino:
                destino_ids = [m["id"] for m in medicos_destino]
                destino_map = {m["id"]: m for m in medicos_destino}
                destino_id = st.selectbox(
                    "Especialista de destino",
                    [None] + destino_ids,
                    format_func=lambda mid: "Selecione um médico" if mid is None else f"{destino_map[mid]['nome']} · {destino_map[mid].get('especialidade') or 'Especialidade não informada'}",
                    disabled=acao_sessao != "ENCAMINHADO",
                    key=f"destino_sessao_caso_{sessao_id}",
                )
            resumo_sessao = st.text_area(
                "Resumo e orientações para continuidade",
                placeholder="Ex.: exames solicitados, conduta e informações para o próximo especialista.",
                key=f"resumo_sessao_caso_{sessao_id}",
            )
            concluir_sessao = st.button("Salvar situação", type="primary", icon=":material/pause_circle:", key=f"salvar_situacao_caso_{sessao_id}")
            if concluir_sessao:
                try:
                    encerrar_sessao_consulta(sessao_id, usuario["id"], acao_sessao, destino_id, resumo_sessao)
                    st.session_state["medico_sessao_atendimento_id"] = None
                    st.session_state["medico_paciente_id"] = None
                    st.session_state["medico_sessao_usuario_id"] = None
                    st.success("Cronômetro pausado e situação registrada.", icon=":material/check_circle:")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc), icon=":material/error:")
        elif sessao:
            st.info("Esta sessão já foi pausada ou encerrada.", icon=":material/pause_circle:")
        st.caption("O acesso fica restrito a este atendimento compartilhado. O mesmo token pode continuar com outros especialistas até o caso ser encerrado.")
        b1, b2, b3 = st.columns(3)
        if b1.button("Enviar arquivo medico", type="primary", icon=":material/upload_file:", width="stretch"):
            st.switch_page("app_pages/medico_arquivos.py")
        if b2.button("Histórico do caso" if sessao else "Registrar atendimento", icon=":material/clinical_notes:", width="stretch"):
            st.switch_page("app_pages/medico_pacientes.py" if sessao else "app_pages/medico_consultas.py")
        if b3.button("Encerrar sessao", icon=":material/logout:", width="stretch"):
            if sessao and sessao["status"] == "ATIVA":
                encerrar_sessao_consulta(sessao["id"], usuario["id"], "AGUARDANDO_EXAMES")
            st.session_state["medico_sessao_atendimento_id"] = None
            st.session_state["medico_paciente_id"] = None
            st.session_state["medico_sessao_usuario_id"] = None
            st.rerun()
    st.stop()

st.info(
    f"Medico: {usuario['nome']} | Codigo do sistema: {usuario.get('codigo_medico') or 'Nao informado'} | "
    f"{usuario.get('especialidade') or 'Especialidade nao informada'}",
    icon=":material/stethoscope:",
)

tokens_recebidos = listar_tokens_compartilhados_medico(usuario["id"])
if tokens_recebidos:
    st.subheader("Tokens de atendimento compartilhados", icon=":material/forward_to_inbox:")
    for recebido in tokens_recebidos:
        with st.container(border=True):
            st.markdown(f"**{recebido['paciente_nome']}** · carteirinha `{recebido['carteirinha_codigo']}`")
            st.caption(f"Consulta {formatar_data_br(recebido.get('horario_proposto'), True)} · {recebido.get('motivo') or 'Motivo não informado'}")
            st.code(recebido["token"], language=None)
            if st.button("Validar token e iniciar cronômetro", key=f"validar_token_recebido_{recebido['id']}", type="primary", icon=":material/verified_user:"):
                try:
                    sessao = iniciar_sessao_consulta(recebido["id"], usuario["id"])
                    st.session_state["medico_paciente_id"] = recebido["paciente_id"]
                    st.session_state["medico_sessao_usuario_id"] = usuario["id"]
                    st.session_state["medico_sessao_atendimento_id"] = sessao["id"]
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc), icon=":material/error:")
busca = st.text_input(
    "Nome, CPF ou numero da carteirinha do paciente",
    placeholder="Digite nome, CPF ou codigo SMV-...",
    icon=":material/search:",
    key="med_busca_paciente",
)
if not busca.strip():
    render_empty_state(
        "Pesquise um paciente",
        "Digite nome, CPF ou carteirinha para localizar o cadastro.",
        icon_name="search",
    )
    st.stop()

resultados = listar_pacientes(busca)
if not resultados:
    st.warning("Nenhum paciente localizado com esses dados.", icon=":material/person_search:")
    st.stop()

paciente_labels = {
    p["id"]: f"{p['nome']} | {p['carteirinha_codigo']} | CPF {formatar_cpf(p['cpf'])}"
    for p in resultados
}
paciente_selecionado_id = st.selectbox(
    "Paciente localizado",
    options=[p["id"] for p in resultados],
    format_func=lambda pid: paciente_labels[pid],
    key="med_paciente_selecionado",
)
paciente_selecionado = next(p for p in resultados if p["id"] == paciente_selecionado_id)

if paciente_selecionado["status_assinatura"] != "ATIVO":
    st.warning("A assinatura deste paciente esta bloqueada; o prontuario nao pode ser aberto.", icon=":material/lock:")
else:
    st.caption("A busca identifica o cadastro. Para abrir dados, o paciente deve gerar e compartilhar o token de uma consulta específica.")

    with st.form("form_validar_token"):
        token_input = st.text_input("Token de acesso compartilhado pelo paciente", placeholder="Ex.: 7F3A-9B2C", icon=":material/key:")
        validar = st.form_submit_button("Validar e abrir prontuario", type="primary", width="stretch", icon=":material/verified:")
    if validar:
        try:
            caso_validado = validar_token_consulta(token_input, usuario["id"], paciente_selecionado_id)
            if caso_validado:
                st.session_state["medico_paciente_id"] = caso_validado["paciente_id"]
                st.session_state["medico_sessao_usuario_id"] = usuario["id"]
                st.session_state["medico_sessao_atendimento_id"] = caso_validado["sessao_id"]
                st.success("Token do atendimento validado. O cronômetro desta sessão foi iniciado.", icon=":material/check_circle:")
                st.rerun()
            st.error("Token inválido, encerrado ou não compartilhado com este médico.", icon=":material/error:")
        except Exception as exc:
            st.error(str(exc), icon=":material/error:")
