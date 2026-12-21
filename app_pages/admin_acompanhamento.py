import streamlit as st

from database import formatar_data_br, listar_acompanhamentos, listar_arquivos, listar_medicos, listar_sessoes_consulta
from ui import page_header, render_empty_state

page_header("Acompanhamento de pacientes", "Visão administrativa dos casos e médicos responsáveis.", icon=":material/monitoring:")
medicos = listar_medicos()
opcoes = [None] + [m["id"] for m in medicos]
selecionado = st.selectbox("Médico", opcoes, format_func=lambda mid: "Todos os médicos" if mid is None else next((m["nome"] for m in medicos if m["id"] == mid), "Médico"))
registros = listar_acompanhamentos(medico_id=selecionado)
busca = st.text_input("Buscar paciente", placeholder="Nome ou carteirinha", icon=":material/search:")
if busca:
    registros = [r for r in registros if busca.lower() in r["paciente_nome"].lower() or busca.lower() in (r.get("carteirinha_codigo") or "").lower()]
if not registros:
    render_empty_state("Nenhum acompanhamento encontrado", "Os vínculos de consultas e atendimentos aparecerão nesta visão.", icon_name="monitoring")
else:
    for r in registros:
        with st.container(border=True):
            st.subheader(r["paciente_nome"])
            st.caption(f"Médico: {r['medico_nome']} · {r.get('medico_especialidade') or 'Especialidade não informada'} · Carteirinha: {r.get('carteirinha_codigo') or '—'}")
            st.write(f"**Consulta:** {formatar_data_br(r['horario_proposto'], True)} · {r['status'].replace('_', ' ').title()}")
            st.write(f"**Caso:** {(r.get('status_acompanhamento') or 'EM_ABERTO').replace('_', ' ').title()} · **Prescrição:** {'Enviada' if r.get('prescricao_enviada') else 'Pendente/não informada'}")
            if r.get("retorno_em"):
                st.write(f"**Retorno:** {formatar_data_br(r['retorno_em'], True)}")
            if r.get("encaminhamento"):
                st.write(f"**Encaminhamento:** {r['encaminhamento']}")
            sessoes = listar_sessoes_consulta(r["id"])
            if sessoes:
                with st.expander("Sessões por médico", icon=":material/timer:"):
                    for sessao in sessoes:
                        segundos = int(sessao.get("duracao_segundos") or 0)
                        fim = sessao.get("encerrada_em") or "Em andamento"
                        st.write(f"**{sessao['medico_nome']}** · {sessao['status'].replace('_', ' ').title()}")
                        st.caption(f"Início: {sessao.get('iniciada_em')} · Fim: {fim} · Duração: {segundos // 3600:02d}:{(segundos % 3600) // 60:02d}:{segundos % 60:02d}")
                        for rotulo, campo in (("Queixa", "queixa_principal"), ("História", "historia_clinica"), ("Avaliação", "avaliacao"), ("Tratamento", "plano_tratamento"), ("Prescrição", "prescricao_orientacoes"), ("Observações", "observacoes")):
                            if sessao.get(campo):
                                st.markdown(f"**{rotulo}:** {sessao[campo]}")
            documentos = listar_arquivos(paciente_id=r["paciente_id"], consulta_id=r["id"])
            if documentos:
                with st.expander("Arquivos deste atendimento", icon=":material/folder_shared:"):
                    for documento in documentos:
                        st.write(f"**{documento['tipo']}** · {documento.get('nome_original') or 'Arquivo'} · {formatar_data_br(documento['criado_em'], True)} · enviado por {documento['enviado_por']}")
                        if sessao.get("resumo"):
                            st.caption(sessao["resumo"])
