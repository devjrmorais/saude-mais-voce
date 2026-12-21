# app_pages/medico_arquivos.py — Tela 8: Upload de Arquivos Médicos (Médico)
import streamlit as st

from database import (
    TIPOS_ARQUIVO,
    arquivo_esta_vencido,
    formatar_data_br,
    formatar_tamanho,
    listar_arquivos,
    obter_sessao_consulta,
    obter_caminho_arquivo,
    obter_paciente,
    upload_arquivo,
)
from ui import (
    LABEL_TIPO_ARQUIVO,
    page_header,
    render_avatar_header,
    render_empty_state,
    render_file_row_html,
)

usuario = st.session_state["usuario"]

page_header(
    "Upload de arquivos médicos",
    "Política DOCTOR_ONLY: anexe receitas, laudos, exames ou documentos relevantes ao prontuário.",
    icon=":material/upload_file:",
)

paciente_id = st.session_state.get("medico_paciente_id")
if not paciente_id or st.session_state.get("medico_sessao_usuario_id") != usuario["id"]:
    st.session_state["medico_paciente_id"] = None
    st.session_state["medico_sessao_usuario_id"] = None
    render_empty_state(
        "Token do paciente necessário",
        "Valide o token de 24 horas do paciente para liberar o envio e consulta de arquivos médicos.",
        icon_name="key",
    )
    st.space("xsmall")
    if st.button("Ir para validação de token", type="primary", icon=":material/verified_user:"):
        st.switch_page("app_pages/medico_token.py")
    st.stop()

pac = obter_paciente(paciente_id)
if not pac:
    st.session_state["medico_paciente_id"] = None
    st.rerun()

sessao_id = st.session_state.get("medico_sessao_atendimento_id")
sessao = obter_sessao_consulta(sessao_id, usuario["id"]) if sessao_id else None
consulta_id = sessao["consulta_id"] if sessao else None
if sessao:
    st.info("Este token autoriza arquivos deste atendimento compartilhado.", icon=":material/shield:")

with st.container(border=True):
    render_avatar_header(
        nome=pac["nome"],
        subtitulo=f"Carteirinha: {pac['carteirinha_codigo']} · Paciente validado por token",
        status_texto=pac["status_assinatura"],
        status_cor="green" if pac["status_assinatura"] == "ATIVO" else "red",
    )

with st.container(border=True):
    st.subheader("Novo documento médico", icon=":material/cloud_upload:")
    with st.form("form_upload_medico", clear_on_submit=True):
        c1, c2 = st.columns([1, 1.6])
        tipo = c1.selectbox(
            "Tipo de documento *",
            options=TIPOS_ARQUIVO,
            format_func=lambda t: LABEL_TIPO_ARQUIVO[t],
        )
        descricao = c2.text_input("Observação clínica (opcional)", placeholder="Ex.: Receita pós-consulta")
        arquivo = st.file_uploader(
            "Arraste um arquivo aqui ou clique para selecionar (PDF, JPG, PNG, DOC, DOCX — Máx.: 10 MB)",
            type=["pdf", "jpg", "jpeg", "png", "doc", "docx"],
        )
        enviar = st.form_submit_button("Enviar arquivo", type="primary", width="stretch", icon=":material/upload:")

    if enviar:
        if not arquivo:
            st.error("Selecione um arquivo antes de enviar.", icon=":material/error:")
        else:
            try:
                upload_arquivo(
                    paciente_id=pac["id"],
                    tipo=tipo,
                    conteudo_bytes=arquivo.getvalue(),
                    nome_arquivo=arquivo.name,
                    usuario_id=usuario["id"],
                    descricao=descricao,
                    consulta_id=consulta_id,
                )
                st.success("Arquivo enviado com sucesso! Retenção legal: 54 meses.", icon=":material/check_circle:")
                st.rerun()
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")

st.space("small")
st.subheader(f"Histórico de arquivos — {pac['nome']}", icon=":material/folder_shared:")
arqs = listar_arquivos(paciente_id=pac["id"], consulta_id=consulta_id)
if not arqs:
    render_empty_state(
        "Nenhum arquivo registrado",
        "Os documentos enviados para este paciente ficarão disponíveis aqui.",
        icon_name="file",
    )
else:
    for a in arqs:
        caminho = obter_caminho_arquivo(a["url_arquivo"])
        nome_exib = a.get("nome_original") or a["url_arquivo"]
        vencido = arquivo_esta_vencido(a["expira_em"])
        with st.container(border=True):
            c1, c2 = st.columns([4, 1], vertical_alignment="center")
            with c1:
                render_file_row_html(
                    tipo=a["tipo"],
                    nome_arquivo=nome_exib,
                    meta=f"Enviado por {a['enviado_por']} · {formatar_data_br(a['criado_em'], True)} · {formatar_tamanho(a.get('tamanho_bytes'))}",
                    descricao=a.get("descricao") or "",
                    vencido=vencido,
                )
            if caminho and caminho.exists():
                c2.download_button(
                    "Baixar",
                    data=caminho.read_bytes(),
                    file_name=nome_exib,
                    icon=":material/download:",
                    key=f"med_dl_{a['id']}",
                    width="stretch",
                )
