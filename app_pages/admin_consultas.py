# app_pages/admin_consultas.py — Gestão de Consultas Online (Admin)
from datetime import date, datetime, time
import streamlit as st

from database import (
    STATUSS_CONSULTA,
    cancelar_consulta,
    confirmar_consulta,
    criar_consulta,
    excluir_consulta,
    formatar_data_br,
    formatar_tamanho,
    listar_arquivos,
    listar_consultas,
    listar_medicos,
    listar_pacientes,
    listar_sessoes_consulta,
    obter_avaliacao_atendimento,
    obter_caminho_arquivo,
    obter_token_consulta,
)
from jaas import gerar_link_sala, is_jaas_sala, jaas_configurado, link_entrada_consulta
from ui import badge_consulta, page_header, render_avatar_header, render_empty_state

page_header(
    "Consultas online",
    "Agende e gerencie teleconsultas com salas de vídeo criadas automaticamente.",
    icon=":material/video_call:",
)

pacientes = listar_pacientes()
medicos = listar_medicos()
if not jaas_configurado():
    st.info(
        "A sala JaaS será criada automaticamente após cadastrar as chaves nos Secrets do Streamlit. "
        "Você ainda pode registrar consultas para confirmação posterior.",
        icon=":material/settings:",
    )

with st.expander("Agendar nova consulta online", icon=":material/add_circle:"):
    if not pacientes or not medicos:
        st.warning(
            "É necessário ter ao menos um **paciente** e um **médico** ativo cadastrados.",
            icon=":material/warning:",
        )
    else:
        pac_ids = [p["id"] for p in pacientes]
        pac_labels = {p["id"]: f"{p['nome']} ({p['carteirinha_codigo']})" for p in pacientes}
        med_ids = [m["id"] for m in medicos]
        med_labels = {m["id"]: f"{m['nome']} — {m.get('especialidade') or 'Médico'}" for m in medicos}

        with st.form("form_nova_consulta_admin", clear_on_submit=True):
            c1, c2 = st.columns(2)
            pid = c1.selectbox("Paciente *", options=pac_ids, format_func=lambda x: pac_labels[x])
            mid = c2.selectbox("Médico *", options=med_ids, format_func=lambda x: med_labels[x])
            c3, c4 = st.columns(2)
            data_c = c3.date_input("Data *", value=date.today(), min_value=date.today())
            hora_c = c4.time_input("Horário *", value=time(15, 0))
            motivo = st.text_input("Motivo / observação", placeholder="Ex.: Retorno de exames")
            salvar = st.form_submit_button("Registrar consulta", type="primary")

        if salvar:
            horario_iso = datetime.combine(data_c, hora_c).isoformat(sep=" ", timespec="seconds")
            try:
                criar_consulta(
                    paciente_id=pid,
                    medico_id=mid,
                    horario_proposto=horario_iso,
                    motivo=motivo,
                    status="SOLICITADA",
                )
                st.toast("Consulta registrada. O médico deverá confirmar e criar a sala de vídeo.", icon=":material/check_circle:")
                st.rerun()
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")

filtro = st.segmented_control(
    "Filtrar por status",
    options=["Todas", *STATUSS_CONSULTA],
    default="Todas",
    label_visibility="collapsed",
    format_func=lambda s: s if s == "Todas" else s.capitalize(),
    key="adm_filtro_cons",
)
status_sel = None if (filtro is None or filtro == "Todas") else filtro

st.space("xsmall")
consultas = listar_consultas(status=status_sel)
if not consultas:
    render_empty_state(
        "Nenhuma consulta encontrada",
        "Não há consultas registradas para este filtro.",
        icon_name="video",
    )
else:
    for c in consultas:
        with st.container(border=True):
            c_left, c_right = st.columns([3.1, 1.3], vertical_alignment="center")
            with c_left:
                render_avatar_header(
                    nome=c["paciente_nome"],
                    subtitulo=f"Médico: {c['medico_nome']} · {formatar_data_br(c['horario_proposto'], True)}",
                    detalhe=f"Carteirinha {c['carteirinha_codigo']}" + (f" · {c['motivo']}" if c.get("motivo") else ""),
                )
                if is_jaas_sala(c.get("link_meet")) and c["status"] != "CANCELADA":
                    st.space("xsmall")
                    try:
                        admin = st.session_state["usuario"]
                        video_url = link_entrada_consulta(
                            c["link_meet"], usuario_id=admin["id"], nome=admin["nome"],
                            email=admin.get("email"), moderador=True,
                        )
                        st.link_button("Abrir videochamada", video_url, icon=":material/videocam:", type="primary")
                    except Exception as exc:
                        st.error(str(exc), icon=":material/error:")
            with c_right:
                badge_consulta(c["status"])
                st.space("xsmall")
                with st.expander("Gerenciar", icon=":material/edit:"):
                    if is_jaas_sala(c.get("link_meet")):
                        with st.form(f"adm_conf_cons_{c['id']}"):
                            st.caption("A sala foi criada pelo médico; o administrador pode atualizar o status da consulta.")
                            prox_status = "RECONFIRMADA" if c["status"] == "CONFIRMADA" else "CONFIRMADA"
                            if st.form_submit_button(f"Salvar ({prox_status.capitalize()})", type="primary", width="stretch"):
                                try:
                                    confirmar_consulta(c["id"], c["link_meet"], status=prox_status)
                                    st.toast("Consulta atualizada!", icon=":material/check_circle:")
                                    st.rerun()
                                except Exception as exc:
                                    st.error(str(exc))
                    elif c["status"] != "CANCELADA":
                        st.info("A sala ainda n?o foi criada. O administrador ou o m?dico pode confirm?-la.", icon=":material/video_call:")
                    if not is_jaas_sala(c.get("link_meet")) and c["status"] != "CANCELADA":
                        if st.button(
                            "Confirmar consulta e criar sala",
                            key=f"adm_criar_sala_{c['id']}",
                            type="primary",
                            icon=":material/video_call:",
                            width="stretch",
                        ):
                            try:
                                confirmar_consulta(c["id"], gerar_link_sala(), status="CONFIRMADA")
                                st.toast("Sala criada. Entre na chamada como moderador antes de o paciente acessar.", icon=":material/check_circle:")
                                st.rerun()
                            except Exception as exc:
                                st.error(str(exc), icon=":material/error:")
                    b1, b2 = st.columns(2)
                    if c["status"] != "CANCELADA" and b1.button("Cancelar", key=f"adm_canc_c_{c['id']}", width="stretch"):
                        cancelar_consulta(c["id"])
                        st.rerun()
                    if b2.button("Excluir", key=f"adm_del_c_{c['id']}", width="stretch"):
                        excluir_consulta(c["id"])
                        st.rerun()
            caso = obter_token_consulta(c["id"], c["paciente_id"])
            if caso or listar_sessoes_consulta(c["id"]):
                with st.expander("Acessar atendimento e auditoria", icon=":material/clinical_notes:"):
                    if caso:
                        st.write(f"**Situação do caso:** {caso['status'].replace('_', ' ').title()}")
                        st.caption(f"Token criado em {formatar_data_br(caso['criado_em'], True)} · código oculto nesta visão administrativa")
                    sessoes = listar_sessoes_consulta(c["id"])
                    if sessoes:
                        st.markdown("**Sessões registradas**")
                        for sessao in sessoes:
                            segundos = int(sessao.get("duracao_segundos") or 0)
                            fim = sessao.get("encerrada_em") or "Em andamento"
                            with st.container(border=True):
                                st.markdown(f"**{sessao['medico_nome']}** · {sessao['status'].replace('_', ' ').title()}")
                                st.caption(f"Início: {sessao.get('iniciada_em')} · Fim: {fim} · Duração: {segundos // 3600:02d}:{(segundos % 3600) // 60:02d}:{segundos % 60:02d}")
                                if sessao.get("encaminhado_medico_nome"):
                                    st.write(f"Encaminhado para: {sessao['encaminhado_medico_nome']} · {sessao.get('encaminhado_especialidade') or 'Especialidade não informada'}")
                                for rotulo, campo in (("Queixa", "queixa_principal"), ("História", "historia_clinica"), ("Avaliação", "avaliacao"), ("Tratamento", "plano_tratamento"), ("Prescrição", "prescricao_orientacoes"), ("Observações", "observacoes")):
                                    if sessao.get(campo):
                                        st.markdown(f"**{rotulo}:** {sessao[campo]}")
                    documentos = listar_arquivos(paciente_id=c["paciente_id"], consulta_id=c["id"])
                    if documentos:
                        st.markdown("**Documentos do caso**")
                        for documento in documentos:
                            d1, d2 = st.columns([4, 1], vertical_alignment="center")
                            nome = documento.get("nome_original") or documento["url_arquivo"]
                            d1.caption(f"{documento['tipo']} · {nome} · {formatar_data_br(documento['criado_em'], True)} · {formatar_tamanho(documento.get('tamanho_bytes'))}")
                            caminho = obter_caminho_arquivo(documento["url_arquivo"])
                            if caminho and caminho.exists():
                                d2.download_button("Baixar", data=caminho.read_bytes(), file_name=nome, key=f"adm_dl_caso_{documento['id']}", icon=":material/download:")
                    avaliacao = obter_avaliacao_atendimento(c["id"], c["paciente_id"])
                    if avaliacao:
                        st.markdown("**Avaliação do paciente**")
                        st.write(f"Atendimento: {avaliacao['nota']}/5 · Clareza: {avaliacao['comunicacao']}/5 · Recomendaria: {'Sim' if avaliacao['recomendaria'] else 'Não'}")
                        if avaliacao.get("comentario"):
                            st.caption(avaliacao["comentario"])
