# app_pages/admin_pacientes.py — Telas 3 e 4: Gerenciar Pacientes e Detalhes
from datetime import date
import pandas as pd
import streamlit as st

from database import (
    PARENTESCOS,
    STATUSS_ASSINATURA,
    TIPOS_ARQUIVO,
    TIPOS_SANGUINEOS,
    arquivo_esta_vencido,
    atualizar_paciente,
    criar_paciente,
    excluir_arquivo,
    excluir_paciente,
    formatar_cpf,
    formatar_data_br,
    formatar_tamanho,
    listar_arquivos,
    listar_consultas,
    listar_dependentes,
    listar_pacientes,
    listar_titulares,
    obter_caminho_arquivo,
    obter_paciente,
    parse_iso,
    renovar_token_acesso,
    toggle_status_assinatura,
    token_esta_valido,
    upload_arquivo,
)
from jaas import is_jaas_sala, link_entrada_consulta
from ui import (
    LABEL_TIPO_ARQUIVO,
    badge_assinatura,
    badge_consulta,
    page_header,
    render_avatar_header,
    render_carteirinha_card,
    render_empty_state,
    render_file_row_html,
    render_info_grid,
    render_token_card,
)

usuario = st.session_state["usuario"]


@st.dialog("Cadastrar novo paciente", width="medium")
def dialog_novo_paciente() -> None:
    titulares = listar_titulares()
    opcoes_titular: list[int | None] = [None] + [t["id"] for t in titulares]
    titular_labels = {t["id"]: f"{t['nome']} ({t['carteirinha_codigo']})" for t in titulares}

    with st.form("form_dialog_novo_paciente"):
        c1, c2 = st.columns(2)
        nome = c1.text_input("Nome completo *")
        cpf = c2.text_input("CPF (obrigatório para titular)", placeholder="000.000.000-00")

        c3, c4 = st.columns(2)
        titular_id = c3.selectbox(
            "Vincular a titular (opcional)",
            options=opcoes_titular,
            format_func=lambda tid: "Titular (não é dependente)" if tid is None else titular_labels[tid],
        )
        parentesco = c4.selectbox("Parentesco (se dependente)", PARENTESCOS)

        c5, c6 = st.columns(2)
        doc_ref = c5.text_input("Documento adicional (RG / CNH)", placeholder="Ex.: RG 12.345.678-9")
        status = c6.selectbox("Status da assinatura", STATUSS_ASSINATURA)

        c7, c8, c9 = st.columns(3)
        data_nasc = c7.date_input("Data de nascimento", value=None, min_value=date(1900, 1, 1), max_value=date.today())
        altura = c8.number_input("Altura (cm)", min_value=0, max_value=250, value=0, step=1)
        peso = c9.number_input("Peso (kg)", min_value=0.0, max_value=350.0, value=0.0, step=0.5)

        c10, c11 = st.columns(2)
        tipo_sang = c10.selectbox("Tipo sanguíneo", TIPOS_SANGUINEOS, format_func=lambda v: v or "Não informado")
        dieta = c11.text_input("Dieta / observação alimentar", placeholder="Ex.: Equilibrada")

        c12, c13 = st.columns(2)
        telefone = c12.text_input("Telefone", placeholder="(11) 99999-9999")
        email = c13.text_input("E-mail", placeholder="paciente@email.com")

        c14, c15 = st.columns(2)
        nome_mae = c14.text_input("Nome completo da mãe")
        endereco = c15.text_input("Endereço")

        st.markdown("**Plano de saúde**")
        c16, c17 = st.columns(2)
        plano_operadora = c16.text_input("Operadora")
        plano_nome = c17.text_input("Nome do plano")
        c18, c19 = st.columns(2)
        plano_matricula = c18.text_input("Matrícula do beneficiário")
        plano_registro_ans = c19.text_input("Registro do plano na ANS")

        st.markdown("**Informações clínicas para demonstração**")
        c20, c21 = st.columns(2)
        alergias = c20.text_area("Alergias conhecidas")
        condicoes_cronicas = c21.text_area("Condições crônicas / antecedentes")
        medicamentos_uso = st.text_area("Medicamentos em uso (informativo)")
        c22, c23 = st.columns(2)
        contato_emergencia = c22.text_input("Contato de emergência")
        telefone_emergencia = c23.text_input("Telefone de emergência")

        gerar_tok = st.checkbox("Gerar token de acesso automático (24h)", value=True)
        enviar = st.form_submit_button("Cadastrar paciente", type="primary", width="stretch")

    if enviar:
        try:
            pid = criar_paciente(
                nome=nome,
                cpf=cpf,
                titular_id=titular_id,
                status_assinatura=status,
                gerar_token_acesso=gerar_tok,
                documento_ref=doc_ref,
                parentesco=parentesco if titular_id else None,
                data_nascimento=data_nasc.isoformat() if data_nasc else None,
                altura_cm=int(altura) if altura > 0 else None,
                peso_kg=float(peso) if peso > 0 else None,
                tipo_sanguineo=tipo_sang,
                dieta=dieta,
                telefone=telefone,
                email=email,
                nome_mae=nome_mae,
                endereco=endereco,
                plano_operadora=plano_operadora,
                plano_nome=plano_nome,
                plano_matricula=plano_matricula,
                plano_registro_ans=plano_registro_ans,
                alergias=alergias,
                condicoes_cronicas=condicoes_cronicas,
                medicamentos_uso=medicamentos_uso,
                contato_emergencia=contato_emergencia,
                telefone_emergencia=telefone_emergencia,
            )
            st.session_state["admin_paciente_detalhe_id"] = pid
            st.toast("Paciente cadastrado com sucesso!", icon=":material/check_circle:")
            st.rerun()
        except Exception as exc:
            st.error(f"Erro ao cadastrar paciente: {exc}", icon=":material/error:")


@st.dialog("Confirmar exclusão de paciente")
def dialog_excluir_paciente(pac: dict) -> None:
    deps = listar_dependentes(pac["id"])
    st.warning(
        f"Esta ação remove **{pac['nome']}**, seus arquivos médicos físicos, "
        "consultas e alarmes de medicação.",
        icon=":material/warning:",
    )
    incluir_deps = False
    if deps:
        st.error(
            f"Este titular possui **{len(deps)} dependente(s)** vinculado(s).",
            icon=":material/group:",
        )
        incluir_deps = st.checkbox(
            "Excluir também todos os dependentes vinculados e seus arquivos",
            value=False,
            key=f"chk_del_deps_{pac['id']}",
        )
    col_a, col_b = st.columns(2)
    if col_a.button("Cancelar", width="stretch"):
        st.rerun()
    if col_b.button("Excluir definitivamente", type="primary", width="stretch"):
        try:
            res = excluir_paciente(pac["id"], excluir_dependentes=incluir_deps)
            st.session_state["admin_paciente_detalhe_id"] = None
            st.toast(
                f"{res['pacientes_removidos']} paciente(s) e {res['arquivos_removidos']} arquivo(s) removidos.",
                icon=":material/delete:",
            )
            st.rerun()
        except Exception as exc:
            st.error(str(exc), icon=":material/error:")


if st.session_state.pop("admin_abrir_novo_paciente", False):
    dialog_novo_paciente()

detalhe_id = st.session_state.get("admin_paciente_detalhe_id")

# ================= TELA 4: DETALHES DO PACIENTE =================
if detalhe_id is not None:
    pac = obter_paciente(detalhe_id)
    if not pac:
        st.session_state["admin_paciente_detalhe_id"] = None
        st.rerun()

    with st.container(horizontal=True, vertical_alignment="center"):
        if st.button("Voltar para lista", icon=":material/arrow_back:", key="btn_voltar_lista"):
            st.session_state["admin_paciente_detalhe_id"] = None
            st.rerun()
        st.space("stretch")
        outro_status = "BLOQUEADO" if pac["status_assinatura"] == "ATIVO" else "ATIVO"
        lbl_toggle = "Bloquear assinatura" if outro_status == "BLOQUEADO" else "Ativar assinatura"
        if st.button(lbl_toggle, icon=":material/sync_lock:", key=f"toggle_det_{pac['id']}"):
            toggle_status_assinatura(pac["id"], outro_status)
            st.toast(f"Status alterado para {outro_status}. Arquivos preservados.", icon=":material/check:")
            st.rerun()
        if st.button("Excluir", icon=":material/delete:", key=f"del_det_{pac['id']}"):
            dialog_excluir_paciente(pac)

    with st.container(border=True):
        tipo_p = (
            f"Dependente ({pac['parentesco'] or '—'}) de {pac['titular_nome']}"
            if pac["titular_id"]
            else "Beneficiário Titular"
        )
        render_avatar_header(
            nome=pac["nome"],
            subtitulo=f"Carteirinha: {pac['carteirinha_codigo']} · {tipo_p}",
            detalhe=f"Cadastrado em {formatar_data_br(pac['data_cadastro'], True)}",
            status_texto=pac["status_assinatura"],
            status_cor="green" if pac["status_assinatura"] == "ATIVO" else "red",
        )

    tab_perfil, tab_deps, tab_arqs, tab_cons = st.tabs(
        [
            ":material/person: Perfil",
            ":material/group: Dependentes",
            ":material/folder: Arquivos",
            ":material/calendar_month: Consultas",
        ]
    )

    with tab_perfil:
        col_dados, col_tok = st.columns([1.45, 1])
        with col_dados:
            with st.container(border=True):
                st.subheader("Dados pessoais e clínicos", icon=":material/badge:")
                render_info_grid(
                    [
                        ("CPF", formatar_cpf(pac["cpf"])),
                        ("Documento adicional", pac["documento_ref"] or "—"),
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
                        ("Registro ANS do plano", pac.get("plano_registro_ans") or "—"),
                        ("Alergias", pac.get("alergias") or "—"),
                        ("Condições / antecedentes", pac.get("condicoes_cronicas") or "—"),
                        ("Medicamentos em uso", pac.get("medicamentos_uso") or "—"),
                        ("Contato de emergência", pac.get("contato_emergencia") or "—"),
                        ("Telefone de emergência", pac.get("telefone_emergencia") or "—"),
                        ("Próx. vencimento", formatar_data_br(pac["assinatura_vencimento"])),
                    ]
                )

            st.space("xsmall")
            @st.dialog("Editar dados do paciente", width="large")
            def editar_dados_paciente():
                dt_nasc_atual = parse_iso(pac["data_nascimento"])
                dt_venc_atual = parse_iso(pac["assinatura_vencimento"])
                with st.form(f"form_edit_pac_{pac['id']}"):
                    e1, e2 = st.columns(2)
                    enome = e1.text_input("Nome *", value=pac["nome"])
                    ecpf = e2.text_input("CPF", value=formatar_cpf(pac["cpf"]) if pac["cpf"] else "")
                    e3, e4 = st.columns(2)
                    edoc = e3.text_input("Documento adicional", value=pac["documento_ref"] or "")
                    estatus = e4.selectbox(
                        "Status da assinatura",
                        STATUSS_ASSINATURA,
                        index=STATUSS_ASSINATURA.index(pac["status_assinatura"]),
                    )
                    e5, e6, e7 = st.columns(3)
                    enasc = e5.date_input(
                        "Data de nascimento",
                        value=dt_nasc_atual.date() if dt_nasc_atual else None,
                        min_value=date(1900, 1, 1),
                        max_value=date.today(),
                    )
                    ealt = e6.number_input("Altura (cm)", min_value=0, max_value=250, value=int(pac["altura_cm"] or 0))
                    epeso = e7.number_input("Peso (kg)", min_value=0.0, max_value=350.0, value=float(pac["peso_kg"] or 0.0))
                    e8, e9 = st.columns(2)
                    idx_s = TIPOS_SANGUINEOS.index(pac["tipo_sanguineo"]) if pac["tipo_sanguineo"] in TIPOS_SANGUINEOS else 0
                    esang = e8.selectbox("Tipo sanguíneo", TIPOS_SANGUINEOS, index=idx_s, format_func=lambda v: v or "Não informado")
                    edieta = e9.text_input("Dieta", value=pac["dieta"] or "")
                    e10, e11, e12 = st.columns(3)
                    etel = e10.text_input("Telefone", value=pac["telefone"] or "")
                    eemail = e11.text_input("E-mail", value=pac["email"] or "")
                    evenc = e12.date_input("Vencimento assinatura", value=dt_venc_atual.date() if dt_venc_atual else None)
                    e13, e14 = st.columns(2)
                    emae = e13.text_input("Nome completo da mãe", value=pac.get("nome_mae") or "")
                    eend = e14.text_input("Endereço", value=pac.get("endereco") or "")
                    st.markdown("**Plano de saúde**")
                    e15, e16 = st.columns(2)
                    eoperadora = e15.text_input("Operadora", value=pac.get("plano_operadora") or "")
                    eplano = e16.text_input("Nome do plano", value=pac.get("plano_nome") or "")
                    e17, e18 = st.columns(2)
                    ematricula = e17.text_input("Matrícula do beneficiário", value=pac.get("plano_matricula") or "")
                    eans = e18.text_input("Registro do plano na ANS", value=pac.get("plano_registro_ans") or "")
                    st.markdown("**Informações clínicas**")
                    e19, e20 = st.columns(2)
                    ealergias = e19.text_area("Alergias conhecidas", value=pac.get("alergias") or "")
                    econdicoes = e20.text_area("Condições crônicas / antecedentes", value=pac.get("condicoes_cronicas") or "")
                    emedicamentos = st.text_area("Medicamentos em uso", value=pac.get("medicamentos_uso") or "")
                    e21, e22 = st.columns(2)
                    eemergencia = e21.text_input("Contato de emergência", value=pac.get("contato_emergencia") or "")
                    etelemergencia = e22.text_input("Telefone de emergência", value=pac.get("telefone_emergencia") or "")
                    salvar = st.form_submit_button("Salvar alterações", type="primary", width="stretch")

                if salvar:
                    try:
                        atualizar_paciente(
                            pid=pac["id"],
                            nome=enome,
                            cpf=ecpf,
                            status_assinatura=estatus,
                            documento_ref=edoc,
                            data_nascimento=enasc.isoformat() if enasc else None,
                            altura_cm=int(ealt) if ealt > 0 else None,
                            peso_kg=float(epeso) if epeso > 0 else None,
                            tipo_sanguineo=esang,
                            dieta=edieta,
                            telefone=etel,
                            email=eemail,
                            assinatura_vencimento=evenc.isoformat() if evenc else None,
                            nome_mae=emae,
                            endereco=eend,
                            plano_operadora=eoperadora,
                            plano_nome=eplano,
                            plano_matricula=ematricula,
                            plano_registro_ans=eans,
                            alergias=ealergias,
                            condicoes_cronicas=econdicoes,
                            medicamentos_uso=emedicamentos,
                            contato_emergencia=eemergencia,
                            telefone_emergencia=telemergencia,
                        )
                        st.toast("Dados atualizados com sucesso!", icon=":material/check_circle:")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc), icon=":material/error:")

            if st.button("Editar dados do paciente", icon=":material/edit:", width="stretch", key=f"editar_paciente_{pac['id']}"):
                editar_dados_paciente()

        with col_tok:
            valido, _ = token_esta_valido(pac)
            render_token_card(
                pac["token_acesso"],
                formatar_data_br(pac["token_expira_em"], True) if pac["token_expira_em"] else None,
                valido,
            )
            st.space("xsmall")
            if st.button("Gerar / renovar token (24h)", type="primary", icon=":material/refresh:", width="stretch", key=f"ren_tok_{pac['id']}"):
                novo_tok, _ = renovar_token_acesso(pac["id"], forcar=True)
                st.toast(f"Novo token gerado: {novo_tok}", icon=":material/key:")
                st.rerun()
            st.space("small")
            render_carteirinha_card(pac)

    with tab_deps:
        if pac["titular_id"]:
            st.info(
                f"Este paciente é dependente de **{pac['titular_nome']}**.",
                icon=":material/info:",
            )
        else:
            deps = listar_dependentes(pac["id"])
            if not deps:
                render_empty_state(
                    "Nenhum dependente vinculado",
                    "Aprove solicitações de dependentes para adicioná-los a este titular.",
                    icon_name="family",
                )
            else:
                for d in deps:
                    with st.container(border=True):
                        dc1, dc2, dc3 = st.columns([3, 1, 1], vertical_alignment="center")
                        dc1.markdown(
                            f"**{d['nome']}** ({d['parentesco'] or 'Dependente'})  \n"
                            f":gray[Carteirinha: {d['carteirinha_codigo']} · Doc: {d['documento_ref'] or formatar_cpf(d['cpf'])}]"
                        )
                        with dc2:
                            badge_assinatura(d["status_assinatura"])
                        if dc3.button("Abrir perfil", key=f"open_dep_{d['id']}", width="stretch"):
                            st.session_state["admin_paciente_detalhe_id"] = d["id"]
                            st.rerun()

    with tab_arqs:
        with st.expander("Enviar novo arquivo para este paciente", icon=":material/upload_file:"):
            with st.form(f"form_up_det_{pac['id']}", clear_on_submit=True):
                tipo_a = st.selectbox("Tipo do arquivo", TIPOS_ARQUIVO, format_func=lambda t: LABEL_TIPO_ARQUIVO[t])
                desc_a = st.text_input("Descrição (opcional)")
                arq_a = st.file_uploader("Arquivo (PDF, JPG, PNG, DOC, DOCX — máx. 10 MB)", type=["pdf", "jpg", "jpeg", "png", "doc", "docx"])
                ok_up = st.form_submit_button("Enviar arquivo", type="primary")
            if ok_up:
                if not arq_a:
                    st.error("Selecione um arquivo.")
                else:
                    try:
                        upload_arquivo(pac["id"], tipo_a, arq_a.getvalue(), arq_a.name, usuario["id"], desc_a)
                        st.toast("Arquivo enviado com validade de 54 meses!", icon=":material/check_circle:")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc), icon=":material/error:")

        arqs = listar_arquivos(paciente_id=pac["id"])
        if not arqs:
            render_empty_state(
                "Sem arquivos médicos",
                "Use o botão acima para anexar receitas, laudos ou exames.",
                icon_name="file",
            )
        else:
            for a in arqs:
                venc = arquivo_esta_vencido(a["expira_em"])
                caminho = obter_caminho_arquivo(a["url_arquivo"])
                nome_exib = a.get("nome_original") or a["url_arquivo"]
                with st.container(border=True):
                    ac1, ac2, ac3 = st.columns([3.5, 1, 1], vertical_alignment="center")
                    with ac1:
                        render_file_row_html(
                            tipo=a["tipo"],
                            nome_arquivo=nome_exib,
                            meta=f"Por {a['enviado_por']} · {formatar_data_br(a['criado_em'], True)} · {formatar_tamanho(a.get('tamanho_bytes'))} · expira em {formatar_data_br(a['expira_em'])}",
                            descricao=a.get("descricao") or "",
                            vencido=venc,
                        )
                    if caminho and caminho.exists():
                        ac2.download_button(
                            "Baixar",
                            data=caminho.read_bytes(),
                            file_name=nome_exib,
                            icon=":material/download:",
                            key=f"dl_det_{a['id']}",
                            width="stretch",
                        )
                    if ac3.button("Excluir", icon=":material/delete:", key=f"del_arq_det_{a['id']}", width="stretch"):
                        excluir_arquivo(a["id"])
                        st.toast("Arquivo excluído.", icon=":material/delete:")
                        st.rerun()

    with tab_cons:
        cons = listar_consultas(paciente_id=pac["id"])
        if not cons:
            render_empty_state(
                "Nenhuma consulta online",
                "As consultas solicitadas ou confirmadas para este paciente aparecerão aqui.",
                icon_name="video",
            )
        else:
            for c in cons:
                with st.container(border=True):
                    cc1, cc2 = st.columns([3, 1], vertical_alignment="center")
                    cc1.markdown(
                        f"**{formatar_data_br(c['horario_proposto'], True)}** — {c['medico_nome']}  \n"
                        f":gray[{c['motivo'] or 'Sem motivo informado'}]"
                    )
                    with cc2:
                        badge_consulta(c["status"])
                    if is_jaas_sala(c.get("link_meet")) and c["status"] in ("CONFIRMADA", "RECONFIRMADA"):
                        try:
                            admin = st.session_state["usuario"]
                            video_url = link_entrada_consulta(
                                c["link_meet"], usuario_id=admin["id"], nome=admin["nome"],
                                email=admin.get("email"), moderador=True,
                            )
                            st.link_button("Abrir videochamada", video_url, icon=":material/videocam:")
                        except Exception as exc:
                            st.error(str(exc), icon=":material/error:")

# ================= TELA 3: LISTA DE PACIENTES =================
else:
    page_header(
        "Lista de pacientes",
        "Busque, filtre e gerencie titulares, dependentes, carteirinhas e tokens de acesso.",
        icon=":material/group:",
    )

    with st.container(border=True):
        with st.container(horizontal=True, vertical_alignment="bottom"):
            busca = st.text_input(
                "Buscar paciente",
                label_visibility="collapsed",
                placeholder="Buscar por nome, CPF, documento ou carteirinha...",
                icon=":material/search:",
                key="pac_busca",
            )
            if st.button("Novo paciente", type="primary", icon=":material/person_add:", key="btn_novo_pac"):
                dialog_novo_paciente()

        filtro_tipo = st.pills(
            "Filtrar pacientes",
            options=["Todos", "Ativos", "Bloqueados", "Titulares", "Dependentes"],
            default="Todos",
            label_visibility="collapsed",
            key="pac_pills_filtro",
        )

    pacientes = listar_pacientes(busca)
    if filtro_tipo == "Ativos":
        pacientes = [p for p in pacientes if p["status_assinatura"] == "ATIVO"]
    elif filtro_tipo == "Bloqueados":
        pacientes = [p for p in pacientes if p["status_assinatura"] == "BLOQUEADO"]
    elif filtro_tipo == "Titulares":
        pacientes = [p for p in pacientes if not p["titular_id"]]
    elif filtro_tipo == "Dependentes":
        pacientes = [p for p in pacientes if p["titular_id"]]

    st.caption(f"Mostrando **{len(pacientes)}** registro(s).")

    if not pacientes:
        render_empty_state(
            "Nenhum paciente encontrado",
            "Ajuste o termo de busca ou cadastre um novo paciente.",
            icon_name="users",
        )
    else:
        rows = []
        for p in pacientes:
            valido, _ = token_esta_valido(p)
            rows.append(
                {
                    "ID": p["id"],
                    "Nome": p["nome"],
                    "Tipo": "Dependente" if p["titular_id"] else "Titular",
                    "CPF / Doc": formatar_cpf(p["cpf"]) if p["cpf"] else (p["documento_ref"] or "—"),
                    "Carteirinha": p["carteirinha_codigo"],
                    "Status": [p["status_assinatura"]],
                    "Token 24h": "Válido" if valido else "Expirado / Não gerado",
                    "Ação": ":material/visibility: Ver detalhes",
                }
            )
        df = pd.DataFrame(rows)

        def _abrir_detalhe() -> None:
            clique = st.session_state.get("tbl_pacientes_acao")
            if clique is not None:
                row_idx = clique["row"] if isinstance(clique, dict) else clique.row
                st.session_state["admin_paciente_detalhe_id"] = int(df.iloc[row_idx]["ID"])

        st.dataframe(
            df,
            hide_index=True,
            alt="Lista de pacientes cadastrados com carteirinha, status da assinatura e validade do token",
            column_config={
                "ID": None,
                "Status": st.column_config.MultiselectColumn(
                    "Status",
                    options=["ATIVO", "BLOQUEADO"],
                    color=["#DCFCE7", "#FEE2E2"],
                ),
                "Ação": st.column_config.ButtonColumn(
                    "Detalhes",
                    on_click=_abrir_detalhe,
                    key="tbl_pacientes_acao",
                    type="tertiary",
                ),
            },
        )
