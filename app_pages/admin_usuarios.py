# app_pages/admin_usuarios.py — Usuários e Configurações (Admin)
import streamlit as st

from database import (
    PERFIS,
    UFS_BRASIL,
    atualizar_usuario_ativo,
    atualizar_perfil_medico,
    criar_usuario,
    excluir_usuario,
    listar_especialidades_medicas,
    listar_pacientes,
    listar_usuarios,
    redefinir_senha_usuario,
)
from ui import page_header, render_avatar_header

usuario_logado = st.session_state["usuario"]

page_header(
    "Usuários e configurações",
    "Gerencie contas de acesso (Admin, Médico e Paciente), status e senhas.",
    icon=":material/manage_accounts:",
)

pacientes = listar_pacientes()
especialidades_medicas = listar_especialidades_medicas()
pac_ids: list[int | None] = [None] + [p["id"] for p in pacientes]
pac_labels = {p["id"]: f"{p['nome']} ({p['carteirinha_codigo']})" for p in pacientes}

with st.expander("Cadastrar novo usuário", icon=":material/person_add:"):
    with st.form("form_novo_usuario", clear_on_submit=True):
        c1, c2 = st.columns(2)
        unome = c1.text_input("Nome completo *")
        uemail = c2.text_input("E-mail *")
        c3, c4, c5 = st.columns(3)
        uperfil = c3.selectbox("Perfil *", PERFIS)
        usenha = c4.text_input("Senha inicial *", type="password", placeholder="Mínimo 6 caracteres")
        uativo = c5.checkbox("Conta ativa", value=True)
        c6, c7 = st.columns(2)
        uesp_opcoes = ["Não informada", *especialidades_medicas]
        uesp_label = c6.selectbox("Especialidade médica (para médicos)", uesp_opcoes)
        uesp = None if uesp_label == "Não informada" else uesp_label
        ucrm_uf = c7.selectbox("UF de inscrição no CRM", UFS_BRASIL, index=UFS_BRASIL.index("SP"))
        c8, c9 = st.columns(2)
        ucrm = c8.text_input("Número do CRM (médico)")
        urqe = c9.text_input("RQE (médico, se aplicável)")
        utel = st.text_input("Telefone profissional (médico)")
        upac_id = st.selectbox(
            "Vincular a paciente (se perfil PACIENTE)",
            options=pac_ids,
            format_func=lambda x: "Sem vínculo" if x is None else pac_labels[x],
        )
        enviar = st.form_submit_button("Cadastrar usuário", type="primary")

    if enviar:
        try:
            criar_usuario(
                nome=unome,
                email=uemail,
                perfil=uperfil,
                ativo=uativo,
                senha=usenha,
                paciente_id=upac_id,
                especialidade=uesp,
                crm=ucrm,
                crm_uf=ucrm_uf,
                rqe=urqe,
                telefone=utel,
            )
            st.toast("Usuário cadastrado com sucesso!", icon=":material/check_circle:")
            st.rerun()
        except Exception as exc:
            st.error(str(exc), icon=":material/error:")

st.space("small")
st.info(
    "Os perfis pré-cadastrados são fictícios para demonstração. CRM, RQE, plano, "
    "contatos e dados clínicos de exemplo não identificam profissionais ou beneficiários reais.",
    icon=":material/info:",
)
perfis_filtro = ["Todos", "PACIENTE", "MEDICO", "ADMIN"]
perfil_inicial = st.session_state.pop("admin_filtro_usuarios", "Todos")
if perfil_inicial not in perfis_filtro:
    perfil_inicial = "Todos"
filtro = st.selectbox(
    "Perfil para administrar",
    perfis_filtro,
    index=perfis_filtro.index(perfil_inicial),
    format_func=lambda x: {"Todos": "Todos os perfis", "PACIENTE": "Pacientes", "MEDICO": "Médicos", "ADMIN": "Administradores"}[x],
    key="admin_usuarios_filtro_perfil",
)
usuarios = [u for u in listar_usuarios() if filtro == "Todos" or u["perfil"] == filtro]
st.caption(f"{len(usuarios)} conta(s) no filtro selecionado.")
for u in usuarios:
    detalhes = [u["email"]]
    if u.get("especialidade"):
        detalhes.append(u["especialidade"])
    if u.get("crm"):
        detalhes.append(f"CRM-{u.get('crm_uf') or 'UF'} {u['crm']}")
    if u.get("codigo_medico"):
        detalhes.append(f"Código: {u['codigo_medico']}")
    if u.get("rqe"):
        detalhes.append(f"RQE: {u['rqe']}")
    if u.get("perfil") == "MEDICO" and u.get("telefone"):
        detalhes.append(u["telefone"])
    if u.get("paciente_nome"):
        detalhes.append(f"Paciente: {u['paciente_nome']}")

    with st.container(border=True):
        c1, c2, c3 = st.columns([3.2, 1.3, 1.6], vertical_alignment="center")
        with c1:
            render_avatar_header(
                nome=u["nome"],
                subtitulo=u["perfil"],
                detalhe=" · ".join(detalhes),
            )
        with c2:
            cor_perfil = {"ADMIN": "blue", "MEDICO": "violet", "PACIENTE": "green"}[u["perfil"]]
            st.badge(u["perfil"], color=cor_perfil)
            st.badge("Ativo" if u["ativo"] else "Inativo", color="green" if u["ativo"] else "gray")
        with c3:
            if u["perfil"] == "MEDICO":
                with st.expander("Editar ficha profissional", icon=":material/stethoscope:"):
                    with st.form(f"form_medico_{u['id']}"):
                        mnome = st.text_input("Nome completo", value=u["nome"])
                        memail = st.text_input("E-mail profissional", value=u["email"])
                        mesp_opcoes = ["Não informada", *especialidades_medicas]
                        mesp_atual = u.get("especialidade") or "Não informada"
                        if mesp_atual not in mesp_opcoes:
                            mesp_opcoes.insert(1, mesp_atual)
                        mesp_label = st.selectbox(
                            "Especialidade médica",
                            mesp_opcoes,
                            index=mesp_opcoes.index(mesp_atual),
                        )
                        mesp = None if mesp_label == "Não informada" else mesp_label
                        mcrm = st.text_input("Número do CRM", value=u.get("crm") or "")
                        crm_uf_atual = u.get("crm_uf") if u.get("crm_uf") in UFS_BRASIL else "SP"
                        mcrm_uf = st.selectbox(
                            "UF de inscrição no CRM",
                            UFS_BRASIL,
                            index=UFS_BRASIL.index(crm_uf_atual),
                        )
                        mrqe = st.text_input("RQE", value=u.get("rqe") or "")
                        mtel = st.text_input("Telefone profissional", value=u.get("telefone") or "")
                        if st.form_submit_button("Salvar ficha profissional", type="primary"):
                            try:
                                atualizar_perfil_medico(
                                    u["id"], mnome, memail, mesp, mcrm, mcrm_uf, mrqe, mtel
                                )
                                st.toast("Ficha profissional atualizada.", icon=":material/check_circle:")
                                st.rerun()
                            except Exception as exc:
                                st.error(str(exc), icon=":material/error:")
            if u["id"] == usuario_logado["id"]:
                st.caption("Conta atual")
            else:
                with st.expander("Gerenciar conta", icon=":material/more_horiz:"):
                    if st.button(
                        "Desativar" if u["ativo"] else "Reativar",
                        key=f"tog_u_{u['id']}",
                        width="stretch",
                    ):
                        atualizar_usuario_ativo(u["id"], not bool(u["ativo"]))
                        st.rerun()
                    with st.form(f"pwd_u_{u['id']}", clear_on_submit=True):
                        nova_s = st.text_input("Nova senha", type="password")
                        if st.form_submit_button("Redefinir senha", width="stretch"):
                            try:
                                redefinir_senha_usuario(u["id"], nova_s)
                                st.toast("Senha atualizada!", icon=":material/lock_reset:")
                                st.rerun()
                            except Exception as exc:
                                st.error(str(exc))
                    if st.button("Excluir", icon=":material/delete:", key=f"del_u_{u['id']}", width="stretch"):
                        try:
                            excluir_usuario(u["id"])
                            st.toast("Usuário excluído.", icon=":material/delete:")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc), icon=":material/error:")
