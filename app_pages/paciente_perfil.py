# app_pages/paciente_perfil.py — Meu Perfil, Carteirinha e Token 24h (Paciente)
import streamlit as st

from database import (
    formatar_cpf,
    formatar_data_br,
    obter_paciente,
)
from ui import (
    page_header,
    render_carteirinha_card,
    render_info_grid,
)

usuario = st.session_state["usuario"]
paciente_id = usuario.get("paciente_id")
if not paciente_id:
    st.error("Sua conta não está vinculada a um paciente.", icon=":material/error:")
    st.stop()

pac = obter_paciente(paciente_id)
if not pac:
    st.error("Cadastro de paciente não encontrado.", icon=":material/error:")
    st.stop()

page_header(
    "Meu perfil e carteirinha",
    "Consulte seus dados cadastrais e sua carteirinha digital. Gere tokens específicos em cada consulta.",
    icon=":material/badge:",
)

col_esq, col_dir = st.columns([1.3, 1])

with col_esq:
    render_carteirinha_card(pac)
    st.space("small")
    with st.container(border=True):
        st.subheader("Dados pessoais e clínicos", icon=":material/person:")
        st.info("Perfil fictício para demonstração; os dados não representam uma pessoa real.", icon=":material/info:")
        render_info_grid(
            [
                ("Nome", pac["nome"]),
                ("CPF", formatar_cpf(pac["cpf"])),
                ("Data de nascimento", formatar_data_br(pac["data_nascimento"])),
                ("Altura", f"{pac['altura_cm'] / 100:.2f} m" if pac["altura_cm"] else "—"),
                ("Peso", f"{pac['peso_kg']:.1f} kg" if pac["peso_kg"] else "—"),
                ("Tipo sanguíneo", pac["tipo_sanguineo"] or "—"),
                ("Dieta", pac["dieta"] or "—"),
                ("Telefone", pac["telefone"] or "—"),
                ("E-mail", pac["email"] or "—"),
                ("Nome da mãe", pac.get("nome_mae") or "—"),
                ("Endereço", pac.get("endereco") or "—"),
                ("Operadora", pac.get("plano_operadora") or "—"),
                ("Plano", pac.get("plano_nome") or "—"),
                ("Matrícula do plano", pac.get("plano_matricula") or "—"),
                ("Registro ANS", pac.get("plano_registro_ans") or "—"),
                ("Alergias", pac.get("alergias") or "Não informado"),
                ("Condições / antecedentes", pac.get("condicoes_cronicas") or "Não informado"),
                ("Medicamentos em uso", pac.get("medicamentos_uso") or "Não informado"),
                ("Contato de emergência", pac.get("contato_emergencia") or "—"),
                ("Telefone de emergência", pac.get("telefone_emergencia") or "—"),
                ("Próx. vencimento", formatar_data_br(pac["assinatura_vencimento"])),
            ]
        )

with col_dir:
    with st.container(border=True):
        st.subheader("Tokens de atendimento", icon=":material/key:")
        if pac["status_assinatura"] != "ATIVO":
            st.warning("Assinatura bloqueada. Não é possível gerar tokens de atendimento.", icon=":material/lock:")
        else:
            st.info(
                "Cada consulta tem seu próprio token. Você pode gerar vários tokens para atendimentos diferentes; o mesmo token acompanha o caso entre especialistas até o encerramento.",
                icon=":material/shield:",
            )
            if st.button("Ver consultas e gerar tokens", type="primary", icon=":material/video_call:", width="stretch"):
                st.switch_page("app_pages/paciente_consultas.py")
