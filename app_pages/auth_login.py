# app_pages/auth_login.py — Telas 1 e 6: Login Moderno (Admin / Médico / Paciente)
import streamlit as st

from database import autenticar_usuario
from ui import LOGO_PATH


@st.dialog("Recuperação de acesso")
def dialog_esqueci_senha() -> None:
    st.markdown(
        "Para redefinir sua senha no MVP, procure o **Administrador do Sistema** "
        "no menu **Usuários e config.**."
    )
    st.caption("Em produção, este fluxo enviará um link seguro de redefinição por e-mail.")
    if st.button("Entendi", type="primary", width="stretch"):
        st.rerun()


st.space("small")

col_brand, col_form = st.columns([1.15, 1.0], gap="large", vertical_alignment="center")

with col_brand:
    st.html(
        """
        <div style="padding:20px 12px 20px 8px;">
            <span style="
                display:inline-flex;align-items:center;gap:6px;
                background:#DBEAFE;color:#1E40AF;
                font-size:12px;font-weight:700;padding:5px 13px;
                border-radius:999px;margin-bottom:18px;letter-spacing:0.3px;
            ">
                <span style="width:7px;height:7px;border-radius:50%;background:#16A34A;display:inline-block;"></span>
                Plataforma Integrada de Saúde
            </span>
            <h1 style="font-size:40px;font-weight:800;color:#0B2545;line-height:1.12;margin:0 0 14px 0;letter-spacing:-0.03em;">
                Gestão clínica moderna, <span style="color:#0B63CE;">segura e humana.</span>
            </h1>
            <p style="font-size:15.5px;color:#475569;line-height:1.6;max-width:480px;margin:0 0 26px 0;">
                Centralize pacientes, dependentes, prontuários digitais com token de 24 horas,
                teleconsultas e alarmes de medicação em um único ambiente.
            </p>
            <div style="display:grid;grid-template-columns:repeat(3, minmax(0, 1fr));gap:12px;max-width:490px;">
                <div style="background:#FFFFFF;border:1px solid #DCE7F3;border-radius:14px;padding:14px;">
                    <div style="font-size:13px;font-weight:800;color:#0B63CE;margin-bottom:3px;">Token 24h</div>
                    <div style="font-size:12px;color:#64748B;">Acesso médico temporário e seguro</div>
                </div>
                <div style="background:#FFFFFF;border:1px solid #DCE7F3;border-radius:14px;padding:14px;">
                    <div style="font-size:13px;font-weight:800;color:#15803D;margin-bottom:3px;">54 meses</div>
                    <div style="font-size:12px;color:#64748B;">Retenção controlada de laudos e receitas</div>
                </div>
                <div style="background:#FFFFFF;border:1px solid #DCE7F3;border-radius:14px;padding:14px;">
                    <div style="font-size:13px;font-weight:800;color:#6D28D9;margin-bottom:3px;">Teleconsulta</div>
                    <div style="font-size:12px;color:#64748B;">Videochamadas integradas às consultas</div>
                </div>
            </div>
        </div>
        """
    )

with col_form:
    with st.container(border=True, key="login_card"):
        l1, l2, l3 = st.columns([0.35, 2.3, 0.35])
        with l2:
            st.image(LOGO_PATH, width="stretch", alt="Logo Saúde + Você")

        st.space("xsmall")
        papel_escolhido = st.segmented_control(
            "Perfil de acesso",
            options=["Administrador", "Médico", "Paciente"],
            default="Administrador",
            label_visibility="collapsed",
            width="stretch",
            key="login_papel_ctrl",
        )
        papel = papel_escolhido or "Administrador"

        subtitulos = {
            "Administrador": ("Acesso administrativo", "Gerencie pacientes, dependentes, arquivos e consultas."),
            "Médico": ("Acesso médico", "Valide o token de 24h para atender e anexar documentos."),
            "Paciente": ("Área do paciente", "Carteirinha digital, token, consultas e medicações."),
        }
        titulo_acesso, desc_acesso = subtitulos[papel]
        st.html(
            f"""
            <div style="text-align:center;margin:8px 0 6px 0;">
                <div style="font-size:19px;font-weight:800;color:#0B2545;">{titulo_acesso}</div>
                <div style="font-size:12.5px;color:#64748B;margin-top:2px;">{desc_acesso}</div>
            </div>
            """
        )

        with st.form("form_login", border=False):
            email = st.text_input(
                "E-mail",
                placeholder="seuemail@saudemaisvoce.com",
                icon=":material/mail:",
                key="login_email",
            )
            senha = st.text_input(
                "Senha",
                type="password",
                placeholder="Digite sua senha",
                icon=":material/lock:",
                key="login_senha",
            )
            entrar = st.form_submit_button(
                "Entrar",
                type="primary",
                width="stretch",
                icon=":material/login:",
            )

        if entrar:
            usuario = autenticar_usuario(email, senha)
            if not usuario:
                st.error("E-mail ou senha inválidos, ou usuário inativo.", icon=":material/error:")
            else:
                st.session_state["usuario"] = usuario
                st.session_state["medico_paciente_id"] = None
                st.session_state["medico_sessao_usuario_id"] = None
                st.session_state["admin_paciente_detalhe_id"] = None
                st.rerun()

        if st.button("Esqueceu sua senha?", type="tertiary", width="stretch", key="btn_esqueci_senha"):
            dialog_esqueci_senha()

        st.html(
            """
            <div style="
                display:flex;align-items:center;gap:10px;
                margin:6px 0 10px 0;color:#64748B;font-size:11.5px;font-weight:600;
                text-transform:uppercase;letter-spacing:0.6px;
            ">
                <span style="flex:1;height:1px;background:#DCE7F3;"></span>
                <span>Acesso rápido (teste MVP)</span>
                <span style="flex:1;height:1px;background:#DCE7F3;"></span>
            </div>
            """
        )

        def _login_demo(demo_email: str, demo_senha: str) -> None:
            usuario_demo = autenticar_usuario(demo_email, demo_senha)
            if usuario_demo:
                st.session_state["usuario"] = usuario_demo
                st.session_state["medico_paciente_id"] = None
                st.session_state["medico_sessao_usuario_id"] = None
                st.session_state["admin_paciente_detalhe_id"] = None
                st.rerun()
            else:
                st.error(
                    f"Conta de demonstração indisponível ({demo_email}). "
                    "Verifique se o usuário está ativo.",
                    icon=":material/error:",
                )

        q1, q2, q3 = st.columns(3)
        if q1.button(
            "Admin",
            icon=":material/admin_panel_settings:",
            width="stretch",
            key="btn_demo_admin",
            help="Entrar direto como Administrador",
        ):
            _login_demo("admin@saudemaisvoce.com", "admin123")
        if q2.button(
            "Médico",
            icon=":material/stethoscope:",
            width="stretch",
            key="btn_demo_medico",
            help="Entrar direto como médico de demonstração (perfil fictício)",
        ):
            _login_demo("medico@saudemaisvoce.com", "medico123")
        if q3.button(
            "Paciente",
            icon=":material/person:",
            width="stretch",
            key="btn_demo_paciente",
            help="Entrar direto como paciente de demonstração (perfil fictício)",
        ):
            _login_demo("paciente@saudemaisvoce.com", "paciente123")

        st.space("xsmall")
        with st.expander("Credenciais de demonstração (MVP)", icon=":material/key:"):
            st.table(
                {
                    "Perfil": ["Administrador", "Médico", "Paciente"],
                    "E-mail": [
                        "admin@saudemaisvoce.com",
                        "medico@saudemaisvoce.com",
                        "paciente@saudemaisvoce.com",
                    ],
                    "Senha": ["admin123", "medico123", "paciente123"],
                },
                border="horizontal",
                hide_index=True,
                alt="Credenciais de demonstração por perfil de acesso",
            )

st.html(
    """
    <div style="
        margin-top:26px;
        text-align:center;
        color:#64748B;
        font-size:12px;
        font-weight:500;
    ">
        Saúde + Você · Sistema Médico Integrado · Cuidando de você sempre
    </div>
    """
)
