# app.py — Entrypoint Saúde + Você (MVP Integrado: Admin, Médico e Paciente)
import streamlit as st

from database import encerrar_sessao_consulta, init_db, obter_paciente, obter_sessao_consulta, seed_data
from styles import apply_global_styles
from ui import ICON_PATH, LOGO_SIDEBAR_PATH, render_sidebar_user

st.set_page_config(
    page_title="Saúde + Você",
    page_icon=ICON_PATH,
    layout="wide",
)

init_db()
seed_data()

if "usuario" not in st.session_state:
    st.session_state["usuario"] = None
if "medico_paciente_id" not in st.session_state:
    st.session_state["medico_paciente_id"] = None
if "medico_sessao_usuario_id" not in st.session_state:
    st.session_state["medico_sessao_usuario_id"] = None
if "medico_sessao_atendimento_id" not in st.session_state:
    st.session_state["medico_sessao_atendimento_id"] = None
if "admin_paciente_detalhe_id" not in st.session_state:
    st.session_state["admin_paciente_detalhe_id"] = None

usuario = st.session_state["usuario"]

# ================= NÃO AUTENTICADO → LOGIN =================
if not usuario:
    apply_global_styles(login_mode=True)
    page = st.navigation(
        [
            st.Page(
                "app_pages/auth_login.py",
                title="Entrar — Saúde + Você",
                icon=":material/login:",
                default=True,
                help="Acesso ao sistema Saúde + Você para Administrador, Médico e Paciente.",
            )
        ],
        position="hidden",
    )
    page.run()
    st.stop()

# ================= AUTENTICADO → MENU POR PERFIL (RBAC) =================
apply_global_styles(login_mode=False)
perfil = usuario["perfil"]
if perfil == "MEDICO" and st.session_state.get("medico_paciente_id") and not st.session_state.get("medico_sessao_atendimento_id"):
    st.session_state["medico_paciente_id"] = None
    st.session_state["medico_sessao_usuario_id"] = None
st.logo(LOGO_SIDEBAR_PATH, size="large", icon_image=ICON_PATH)

if perfil == "ADMIN":
    nav_pages = {
        "Principal": [
            st.Page(
                "app_pages/admin_dashboard.py",
                title="Início",
                icon=":material/home:",
                default=True,
                help="Painel administrativo com indicadores, ações rápidas, arquivos recentes e consultas.",
            ),
            st.Page(
                "app_pages/admin_pacientes.py",
                title="Pacientes",
                icon=":material/group:",
                help="Lista, cadastro, edição, carteirinha, token 24h e detalhes completos do paciente.",
            ),
            st.Page(
                "app_pages/admin_dependentes.py",
                title="Solicitações",
                icon=":material/how_to_reg:",
                help="Aprovar ou recusar solicitações de inclusão de dependentes enviadas pelos titulares.",
            ),
            st.Page(
                "app_pages/admin_arquivos.py",
                title="Arquivos médicos",
                icon=":material/folder_shared:",
                help="Envio, download, exclusão e acompanhamento de validade (54 meses) de exames e receitas.",
            ),
            st.Page(
                "app_pages/admin_consultas.py",
                title="Consultas online",
                icon=":material/video_call:",
                help="Agendamento e gestão de teleconsultas com link do Google Meet.",
            ),
            st.Page(
                "app_pages/admin_acompanhamento.py",
                title="Acompanhamento",
                icon=":material/monitoring:",
                help="Veja os vínculos de acompanhamento entre pacientes e médicos.",
            ),
        ],
        "Sistema": [
            st.Page(
                "app_pages/admin_usuarios.py",
                title="Usuários e config.",
                icon=":material/manage_accounts:",
                help="Cadastro de contas, ativação/desativação e redefinição de senhas.",
            ),
        ],
    }
elif perfil == "MEDICO":
    nav_pages = {
        "Área médica": [
            st.Page(
                "app_pages/medico_token.py",
                title="Localizar paciente",
                icon=":material/verified_user:",
                default=True,
                help="Pesquise paciente por nome, CPF ou carteirinha e valide o token para abrir o prontuário.",
            ),
            st.Page(
                "app_pages/medico_arquivos.py",
                title="Upload de arquivos",
                icon=":material/upload_file:",
                help="Envie receitas, laudos e exames para o paciente validado (máx. 10 MB).",
            ),
            st.Page(
                "app_pages/medico_consultas.py",
                title="Consultas online",
                icon=":material/video_call:",
                help="Confirme ou reconfirme teleconsultas informando o link do Google Meet.",
            ),
            st.Page(
                "app_pages/medico_pacientes.py",
                title="Pacientes",
                icon=":material/groups:",
                help="Acompanhe pacientes atendidos, retornos e estado dos casos.",
            ),
        ]
    }
else:  # PACIENTE
    nav_pages = {
        "Minha saúde": [
            st.Page(
                "app_pages/paciente_inicio.py",
                title="Início",
                icon=":material/home:",
                default=True,
                help="Painel inicial com carteirinha, token de acesso (24h), consultas e alarmes.",
            ),
            st.Page(
                "app_pages/paciente_perfil.py",
                title="Perfil e carteirinha",
                icon=":material/badge:",
                help="Visualize seus dados, sua carteirinha digital e gere novo token de acesso.",
            ),
            st.Page(
                "app_pages/paciente_dependentes.py",
                title="Dependentes",
                icon=":material/family_restroom:",
                help="Acompanhe dependentes ativos e envie novas solicitações de inclusão.",
            ),
            st.Page(
                "app_pages/paciente_arquivos.py",
                title="Arquivos médicos",
                icon=":material/folder_shared:",
                help="Baixe receitas, laudos e exames enviados pelo seu médico.",
            ),
            st.Page(
                "app_pages/paciente_consultas.py",
                title="Consultas online",
                icon=":material/video_call:",
                help="Solicite teleconsultas e acesse o link do Google Meet quando confirmado.",
            ),
            st.Page(
                "app_pages/paciente_acompanhamento.py",
                title="Acompanhamento",
                icon=":material/monitoring:",
                help="Acompanhe consultas, médicos responsáveis e próximos retornos da família.",
            ),
            st.Page(
                "app_pages/paciente_medicamentos.py",
                title="Medicamentos",
                icon=":material/medication:",
                help="Gerencie seus alarmes e horários diários de medicação.",
            ),
        ]
    }

page = st.navigation(nav_pages, position="sidebar")

with st.sidebar:
    st.space("stretch")
    render_sidebar_user(usuario["nome"], usuario["email"], perfil)
    if st.button("Sair da conta", icon=":material/logout:", width="stretch", key="btn_sair_global"):
        sessao_atendimento = st.session_state.get("medico_sessao_atendimento_id")
        if sessao_atendimento and perfil == "MEDICO":
            try:
                encerrar_sessao_consulta(sessao_atendimento, usuario["id"], "AGUARDANDO_EXAMES")
            except ValueError:
                pass
        st.session_state["usuario"] = None
        st.session_state["medico_paciente_id"] = None
        st.session_state["medico_sessao_usuario_id"] = None
        st.session_state["medico_sessao_atendimento_id"] = None
        st.session_state["admin_paciente_detalhe_id"] = None
        st.rerun()

if perfil == "MEDICO":
    atendimento_id = st.session_state.get("medico_sessao_atendimento_id")
    atendimento = obter_sessao_consulta(atendimento_id, usuario["id"]) if atendimento_id else None
    if atendimento and atendimento["status"] == "ATIVA":
        paciente_atendimento = obter_paciente(atendimento["paciente_id"])
        with st.container(border=True):
            sinal, voltar = st.columns([4, 1.5], vertical_alignment="center")
            sinal.badge(
                f"EM ATENDIMENTO · {paciente_atendimento['nome'] if paciente_atendimento else 'Paciente'}",
                icon=":material/radio_button_checked:",
                color="green",
            )
            if voltar.button("Voltar ao atendimento", icon=":material/arrow_forward:", type="primary", width="stretch", key="voltar_atendimento_topo"):
                st.switch_page("app_pages/medico_token.py")

page.run()
