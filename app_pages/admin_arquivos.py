# app_pages/admin_arquivos.py — Gestão de Arquivos Médicos (Admin)
import streamlit as st

from database import (
    TIPOS_ARQUIVO,
    arquivo_esta_vencido,
    excluir_arquivo,
    formatar_data_br,
    formatar_tamanho,
    listar_arquivos,
    listar_pacientes,
    obter_caminho_arquivo,
    upload_arquivo,
)
from ui import LABEL_TIPO_ARQUIVO, page_header, render_empty_state, render_file_row_html

usuario = st.session_state["usuario"]

page_header(
    "Arquivos médicos",
    "Envie, baixe e gerencie receitas, laudos, exames e documentos com retenção de 54 meses.",
    icon=":material/folder_shared:",
)

pacientes = listar_pacientes()
with st.container(border=True):
    st.subheader("Novo upload", icon=":material/cloud_upload:")
    if not pacientes:
        st.warning(
            "Cadastre pelo menos um paciente antes de enviar arquivos médicos.",
            icon=":material/warning:",
        )
    else:
        pac_ids = [p["id"] for p in pacientes]
        pac_labels = {p["id"]: f"{p['nome']} ({p['carteirinha_codigo']})" for p in pacientes}
        with st.form("form_upload_admin", clear_on_submit=True):
            c1, c2 = st.columns(2)
            pid = c1.selectbox("Paciente *", options=pac_ids, format_func=lambda x: pac_labels[x])
            tipo = c2.selectbox(
                "Tipo do arquivo *",
                options=TIPOS_ARQUIVO,
                format_func=lambda t: LABEL_TIPO_ARQUIVO[t],
            )
            desc = st.text_input("Descrição / observação (opcional)", placeholder="Ex.: Exame de sangue trimestral")
            arquivo = st.file_uploader(
                "Arraste um arquivo aqui ou clique para selecionar (PDF, JPG, PNG, DOC, DOCX — máx. 10 MB)",
                type=["pdf", "jpg", "jpeg", "png", "doc", "docx"],
            )
            enviar = st.form_submit_button("Enviar arquivo", type="primary", width="stretch", icon=":material/upload:")

        if enviar:
            if not arquivo:
                st.error("Selecione um arquivo para envio.", icon=":material/error:")
            else:
                try:
                    upload_arquivo(
                        paciente_id=pid,
                        tipo=tipo,
                        conteudo_bytes=arquivo.getvalue(),
                        nome_arquivo=arquivo.name,
                        usuario_id=usuario["id"],
                        descricao=desc,
                    )
                    st.success("Arquivo enviado com sucesso! Retenção configurada para 54 meses.", icon=":material/check_circle:")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc), icon=":material/error:")

st.space("small")
h1, h2 = st.columns([2, 1.3], vertical_alignment="center")
h1.subheader("Arquivos armazenados", icon=":material/inventory_2:")
filtro_pac = h2.selectbox(
    "Filtrar por paciente",
    label_visibility="collapsed",
    options=[None] + [p["id"] for p in pacientes],
    format_func=lambda x: "Todos os pacientes" if x is None else next((f"{p['nome']} ({p['carteirinha_codigo']})" for p in pacientes if p["id"] == x), "—"),
    key="filtro_arq_pac",
)

arquivos = listar_arquivos()
if filtro_pac is not None:
    arquivos = [a for a in arquivos if a["paciente_id"] == filtro_pac]

if not arquivos:
    render_empty_state(
        "Nenhum arquivo médico encontrado",
        "Envie receitas, laudos ou exames usando o formulário acima.",
        icon_name="file",
    )
else:
    for a in arquivos:
        vencido = arquivo_esta_vencido(a["expira_em"])
        caminho = obter_caminho_arquivo(a["url_arquivo"])
        nome_exib = a.get("nome_original") or a["url_arquivo"]
        with st.container(border=True):
            col_info, col_dl, col_del = st.columns([3.7, 0.9, 0.9], vertical_alignment="center")
            with col_info:
                render_file_row_html(
                    tipo=a["tipo"],
                    nome_arquivo=nome_exib,
                    meta=(
                        f"Paciente: {a['paciente_nome']} · por {a['enviado_por']} · "
                        f"{formatar_data_br(a['criado_em'], True)} · {formatar_tamanho(a.get('tamanho_bytes'))} · "
                        f"expira em {formatar_data_br(a['expira_em'])}"
                    ),
                    descricao=a.get("descricao") or "",
                    vencido=vencido,
                )
            if caminho and caminho.exists():
                col_dl.download_button(
                    "Baixar",
                    data=caminho.read_bytes(),
                    file_name=nome_exib,
                    icon=":material/download:",
                    key=f"adm_dl_{a['id']}",
                    width="stretch",
                )
            else:
                col_dl.caption("Indisponível")
            if col_del.button("Excluir", icon=":material/delete:", key=f"adm_del_arq_{a['id']}", width="stretch"):
                excluir_arquivo(a["id"])
                st.toast("Arquivo removido do banco e do disco.", icon=":material/delete:")
                st.rerun()
