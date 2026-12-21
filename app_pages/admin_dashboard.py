# app_pages/admin_dashboard.py — Tela 2: Painel Administrativo Moderno
import pandas as pd
import streamlit as st

from database import (
    arquivo_esta_vencido,
    formatar_data_br,
    listar_arquivos,
    listar_consultas,
    obter_metricas_admin,
)
from ui import (
    badge_consulta,
    render_empty_state,
    render_file_row_html,
    render_kpi_card,
    render_welcome_banner,
)

usuario = st.session_state["usuario"]
metricas = obter_metricas_admin()

render_welcome_banner(
    nome=usuario["nome"].split()[0],
    subtitulo="Acompanhe indicadores em tempo real de pacientes, dependentes, solicitações e consultas online.",
    perfil_tag="Painel Administrativo · Sistema operacional",
)

# 4 KPI Cards com ícones SVG e tipografia tabular
with st.container(border=True):
    st.subheader("Administrar perfil", icon=":material/manage_accounts:")
    st.caption("Selecione o tipo de cadastro que deseja localizar, editar ou gerenciar.")
    perfil_col, acao_col = st.columns([3, 1], vertical_alignment="bottom")
    alvo = perfil_col.selectbox(
        "Perfil para administrar",
        ["PACIENTE", "MEDICO"],
        format_func=lambda x: "Paciente" if x == "PACIENTE" else "Médico",
        key="admin_perfil_alvo",
    )
    if acao_col.button("Abrir perfil", type="primary", icon=":material/arrow_forward:", width="stretch"):
        if alvo == "PACIENTE":
            st.switch_page("app_pages/admin_pacientes.py")
        else:
            st.session_state["admin_filtro_usuarios"] = "MEDICO"
            st.switch_page("app_pages/admin_usuarios.py")

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card(
        "Pacientes ativos",
        metricas["pacientes_ativos"],
        f"{metricas['bloqueados']} assinatura(s) bloqueada(s)",
        cor="blue",
        icon_name="users",
    )
with k2:
    render_kpi_card(
        "Dependentes",
        metricas["dependentes"],
        f"{metricas['total_pacientes']} cadastros totais",
        cor="green",
        icon_name="family",
    )
with k3:
    render_kpi_card(
        "Solicitações pendentes",
        metricas["solicitacoes_pendentes"],
        "Aguardando revisão do admin",
        cor="orange",
        icon_name="clock",
    )
with k4:
    render_kpi_card(
        "Consultas online",
        metricas["consultas_ativas"],
        f"{metricas['arquivos_total']} arquivo(s) no prontuário",
        cor="violet",
        icon_name="video",
    )

st.space("small")

# Ações rápidas
with st.container(border=True):
    st.subheader("Ações rápidas", icon=":material/bolt:")
    a1, a2, a3, a4 = st.columns(4)
    with a1:
        if st.button("Novo paciente", icon=":material/person_add:", width="stretch", type="primary"):
            st.session_state["admin_abrir_novo_paciente"] = True
            st.switch_page("app_pages/admin_pacientes.py")
    with a2:
        if st.button("Aprovar dependentes", icon=":material/how_to_reg:", width="stretch"):
            st.switch_page("app_pages/admin_dependentes.py")
    with a3:
        if st.button("Consultas online", icon=":material/video_call:", width="stretch"):
            st.switch_page("app_pages/admin_consultas.py")
    with a4:
        if st.button("Arquivos médicos", icon=":material/folder_shared:", width="stretch"):
            st.switch_page("app_pages/admin_arquivos.py")

st.space("small")

# Bento grid de análise: gráfico de barras + status das assinaturas (donut)
col_g1, col_g2 = st.columns([1.45, 1])

with col_g1:
    with st.container(border=True, height="stretch"):
        st.subheader("Panorama operacional", icon=":material/bar_chart:")
        df_resumo = pd.DataFrame(
            {
                "Categoria": [
                    "Titulares ativos",
                    "Dependentes",
                    "Solicitações pendentes",
                    "Consultas online",
                    "Bloqueados",
                ],
                "Quantidade": [
                    metricas["pacientes_ativos"],
                    metricas["dependentes"],
                    metricas["solicitacoes_pendentes"],
                    metricas["consultas_ativas"],
                    metricas["bloqueados"],
                ],
            }
        )
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": 10, "right": 24, "top": 14, "bottom": 10, "containLabel": True},
                "xAxis": {
                    "type": "value",
                    "minInterval": 1,
                    "splitLine": {"lineStyle": {"type": "dashed", "color": "#E2ECF7"}},
                },
                "yAxis": {
                    "type": "category",
                    "inverse": True,
                    "axisLine": {"show": False},
                    "axisTick": {"show": False},
                },
                "dataset": {"source": df_resumo},
                "series": [
                    {
                        "type": "bar",
                        "encode": {"x": "Quantidade", "y": "Categoria"},
                        "barWidth": "56%",
                        "label": {"show": True, "position": "right", "fontWeight": 700, "color": "#0B2545"},
                        "itemStyle": {
                            "borderRadius": [0, 8, 8, 0],
                            "color": "#0B63CE",
                        },
                    }
                ],
            },
            height=250,
            alt="Panorama operacional comparando titulares ativos, dependentes, solicitações pendentes, consultas online e bloqueados",
        )

with col_g2:
    with st.container(border=True, height="stretch"):
        st.subheader("Saúde das assinaturas", icon=":material/pie_chart:")
        ativos_total = max(0, metricas["total_pacientes"] - metricas["bloqueados"])
        st.echarts_chart(
            {
                "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
                "legend": {"bottom": 0, "icon": "circle"},
                "series": [
                    {
                        "type": "pie",
                        "radius": ["52%", "76%"],
                        "center": ["50%", "44%"],
                        "avoidLabelOverlap": False,
                        "itemStyle": {"borderRadius": 6, "borderColor": "#FFFFFF", "borderWidth": 2},
                        "label": {"show": False},
                        "data": [
                            {"value": ativos_total, "name": "Ativas", "itemStyle": {"color": "#16A34A"}},
                            {"value": metricas["bloqueados"], "name": "Bloqueadas", "itemStyle": {"color": "#EF4444"}},
                        ],
                    }
                ],
            },
            height=250,
            alt="Proporção de assinaturas ativas versus bloqueadas",
        )

st.space("small")

# Linha inferior: arquivos recentes + próximas consultas
col_a, col_c = st.columns([1.2, 1])

with col_a:
    with st.container(border=True, height="stretch"):
        st.subheader("Arquivos médicos recentes", icon=":material/description:")
        arquivos = listar_arquivos()
        if not arquivos:
            render_empty_state(
                "Nenhum arquivo enviado ainda",
                "Envie receitas, laudos ou exames na tela de Arquivos médicos.",
                icon_name="file",
            )
        else:
            for a in arquivos[:5]:
                render_file_row_html(
                    tipo=a["tipo"],
                    nome_arquivo=a.get("nome_original") or a["url_arquivo"],
                    meta=f"{a['paciente_nome']} · por {a['enviado_por']} · {formatar_data_br(a['criado_em'], True)}",
                    vencido=arquivo_esta_vencido(a["expira_em"]),
                )
                st.space("xsmall")

with col_c:
    with st.container(border=True, height="stretch"):
        st.subheader("Próximas consultas", icon=":material/calendar_month:")
        consultas = [c for c in listar_consultas() if c["status"] != "CANCELADA"]
        if not consultas:
            render_empty_state(
                "Agenda livre",
                "Nenhuma consulta online agendada no momento.",
                icon_name="video",
            )
        else:
            for c in consultas[:4]:
                with st.container(border=True):
                    r1, r2 = st.columns([2.6, 1.1], vertical_alignment="center")
                    r1.markdown(
                        f"**{c['paciente_nome']}**  \n"
                        f":gray[{c['medico_nome']} · {formatar_data_br(c['horario_proposto'], True)}]"
                    )
                    with r2:
                        badge_consulta(c["status"])
