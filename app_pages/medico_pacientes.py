import streamlit as st

from database import formatar_data_br, listar_acompanhamentos, listar_tokens_compartilhados_medico, listar_sessoes_consulta
from ui import page_header, render_empty_state

usuario = st.session_state["usuario"]
page_header("Pacientes", "Veja os pacientes atendidos, situação dos casos e retornos registrados.", icon=":material/groups:")
registros = listar_acompanhamentos(medico_id=usuario["id"])
tokens_casos = [t for t in listar_tokens_compartilhados_medico(usuario["id"]) if t.get("origem") == "CASO"]
if not registros and not tokens_casos:
    render_empty_state("Nenhum paciente acompanhado", "Pacientes com consultas atribuídas aparecerão aqui.", icon_name="group")
else:
    busca = st.text_input("Buscar paciente", placeholder="Nome ou número da carteirinha", icon=":material/search:")
    status_filtro = st.selectbox("Situação do caso", ["Todos", "EM_ABERTO", "EM_ACOMPANHAMENTO", "AGUARDANDO_EXAMES", "ENCAMINHADO", "RETORNO_AGENDADO", "ENCERRADO"], format_func=lambda x: x.replace("_", " ").title())
    filtrados = [r for r in registros if (not busca or busca.lower() in r["paciente_nome"].lower() or busca.lower() in (r.get("carteirinha_codigo") or "").lower()) and (status_filtro == "Todos" or (r.get("status_acompanhamento") or "EM_ABERTO") == status_filtro)]
    unicos = {}
    for r in filtrados:
        unicos.setdefault(r["paciente_id"], r)
    st.caption(f"{len(unicos)} paciente(s) · {len(filtrados)} consulta(s)/registro(s)")
    for r in filtrados:
        with st.container(border=True):
            st.subheader(r["paciente_nome"])
            st.caption(f"Carteirinha: {r.get('carteirinha_codigo') or '—'} · Consulta {formatar_data_br(r['horario_proposto'], True)}")
            st.write(f"**Caso:** {(r.get('status_acompanhamento') or 'EM_ABERTO').replace('_', ' ').title()}")
            st.write(f"**Consulta:** {r['status'].replace('_', ' ').title()}")
            st.write(f"**Prescrição:** {'Enviada' if r.get('prescricao_enviada') else 'Pendente/não informada'}")
            if r.get("retorno_em"):
                st.write(f"**Retorno:** {formatar_data_br(r['retorno_em'], True)}")
            if r.get("encaminhamento"):
                st.write(f"**Encaminhamento:** {r['encaminhamento']}")
            sessoes = [s for s in listar_sessoes_consulta(r["id"]) if s["medico_id"] == usuario["id"]]
            if sessoes:
                ultima = sessoes[-1]
                segundos = int(ultima.get("duracao_segundos") or 0)
                st.caption(f"Sua última sessão: {ultima['status'].replace('_', ' ').title()} · {segundos // 3600:02d}:{(segundos % 3600) // 60:02d}:{segundos % 60:02d}")
    if tokens_casos:
        st.subheader("Casos compartilhados comigo", icon=":material/share:")
        busca_casos = st.text_input("Buscar caso compartilhado", placeholder="Nome ou carteirinha", key="med_busca_casos_compartilhados")
        for caso in tokens_casos:
            if busca_casos and busca_casos.lower() not in caso["paciente_nome"].lower() and busca_casos.lower() not in (caso.get("carteirinha_codigo") or "").lower():
                continue
            with st.container(border=True):
                st.subheader(caso["paciente_nome"])
                st.caption(f"Carteirinha: {caso['carteirinha_codigo']} · Consulta {formatar_data_br(caso.get('horario_proposto'), True)}")
                st.write(f"**Situação:** {caso['status'].replace('_', ' ').title()}")
                for sessao in listar_sessoes_consulta(caso["consulta_id"]):
                    if sessao["medico_id"] == usuario["id"]:
                        segundos = int(sessao.get("duracao_segundos") or 0)
                        st.caption(f"Início: {formatar_data_br(sessao.get('iniciada_em'), True)} · Fim: {formatar_data_br(sessao.get('encerrada_em'), True) if sessao.get('encerrada_em') else 'Em andamento'} · Duração: {segundos // 3600:02d}:{(segundos % 3600) // 60:02d}:{segundos % 60:02d}")
                        for rotulo, campo in (("Queixa", "queixa_principal"), ("História", "historia_clinica"), ("Avaliação", "avaliacao"), ("Tratamento", "plano_tratamento"), ("Prescrição", "prescricao_orientacoes"), ("Observações", "observacoes")):
                            if sessao.get(campo):
                                st.markdown(f"**{rotulo}:** {sessao[campo]}")
                        st.caption(f"Sua sessão: {sessao['status'].replace('_', ' ').title()} · {segundos // 3600:02d}:{(segundos % 3600) // 60:02d}:{segundos % 60:02d}")
            st.caption("Para registrar ou finalizar o atendimento, abra Consultas online e valide o token de uso único do paciente.")
