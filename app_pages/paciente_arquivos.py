# app_pages/paciente_arquivos.py — Meus Arquivos Médicos (Paciente, somente leitura)
import streamlit as st

from database import (
    arquivo_esta_vencido,
    formatar_data_br,
    formatar_tamanho,
    listar_arquivos,
    obter_caminho_arquivo,
    obter_paciente,
)
from ui import page_header, render_empty_state, render_file_row_html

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
    "Meus arquivos médicos",
    "Visualize e baixe receitas, laudos e exames anexados pelos seus médicos.",
    icon=":material/folder_shared:",
)

st.info(
    "Política **DOCTOR_ONLY**: apenas médicos e administradores podem anexar novos documentos ao prontuário.",
    icon=":material/verified_user:",
)

arqs = listar_arquivos(paciente_id=pac["id"])
if not arqs:
    render_empty_state(
        "Nenhum arquivo disponível ainda",
        "Quando seu médico enviar receitas, laudos ou exames, eles aparecerão aqui para download.",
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
                    meta=(
                        f"Enviado por {a['enviado_por']} · {formatar_data_br(a['criado_em'], True)} · "
                        f"{formatar_tamanho(a.get('tamanho_bytes'))} · disponível até {formatar_data_br(a['expira_em'])}"
                    ),
                    descricao=a.get("descricao") or "",
                    vencido=vencido,
                )
            if caminho and caminho.exists():
                c2.download_button(
                    "Baixar",
                    data=caminho.read_bytes(),
                    file_name=nome_exib,
                    icon=":material/download:",
                    key=f"pac_dl_{a['id']}",
                    width="stretch",
                )
            else:
                c2.caption("Indisponível")
