import streamlit as st

from database import (formatar_data_br, listar_acompanhamentos, listar_arquivos,
                      listar_pacientes_familia, listar_notificacoes_paciente,
                      listar_sessoes_consulta,
                      obter_caminho_arquivo, obter_avaliacao_atendimento,
                      salvar_avaliacao_atendimento)
from ui import page_header, render_empty_state

usuario = st.session_state["usuario"]
paciente_id = usuario.get("paciente_id")
page_header("Acompanhamento", "Veja quem acompanha cada caso, consultas, retornos e atualizações da família.", icon=":material/monitoring:")
if not paciente_id:
    st.error("Sua conta não está vinculada a um paciente.")
    st.stop()

familia = listar_pacientes_familia(paciente_id)
ids = [p["id"] for p in familia]
pacientes = {p["id"]: p for p in familia}
registros = listar_acompanhamentos(paciente_ids=ids)
notificacoes = listar_notificacoes_paciente(ids)
if notificacoes:
    st.subheader("Mensagens", icon=":material/notifications:")
    for n in notificacoes:
        with st.container(border=True):
            st.markdown(f"**{n['titulo']} · {n['paciente_nome']}**")
            st.write(n["mensagem"])
            st.caption(f"Médico: {n['medico_nome']} · {formatar_data_br(n['criado_em'], True)}")
if not registros:
    render_empty_state("Ainda sem acompanhamento", "Consultas e registros médicos aparecerão aqui quando forem cadastrados.", icon_name="event_note")
else:
    proximas = [r for r in registros if r["status"] in ("SOLICITADA", "CONFIRMADA", "RECONFIRMADA")]
    atendidos = [r for r in registros if r.get("atendimento_registrado_em")]
    ultimo = atendidos[0] if atendidos else registros[0]
    proximas = sorted(proximas, key=lambda r: r.get("horario_proposto") or "9999")
    m1, m2, m3 = st.columns(3)
    m1.metric("Casos da família", len({r["paciente_id"] for r in registros}))
    m2.metric("Último médico", ultimo["medico_nome"])
    m3.metric("Próxima consulta", formatar_data_br(proximas[0]["horario_proposto"], True) if proximas else "Não agendada")
    escolha = st.selectbox("Pessoa acompanhada", ids, format_func=lambda i: pacientes[i]["nome"], key="acomp_pessoa") if len(ids) > 1 else ids[0]
    for r in [x for x in registros if x["paciente_id"] == escolha]:
        with st.container(border=True):
            st.subheader(f"{r['medico_nome']} · {r.get('medico_especialidade') or 'Especialidade não informada'}")
            st.caption(f"Consulta: {formatar_data_br(r['horario_proposto'], True)} · {r['status'].replace('_', ' ').title()}")
            estado = (r.get("status_acompanhamento") or "EM_ABERTO").replace("_", " ").title()
            st.write(f"**Estado do caso:** {estado}")
            sessoes = listar_sessoes_consulta(r["id"])
            if sessoes:
                st.markdown("**Médicos que atenderam este caso**")
                for sessao in sessoes:
                    segundos = int(sessao.get("duracao_segundos") or 0)
                    st.caption(f"{sessao['medico_nome']} · {sessao['status'].replace('_', ' ').title()} · {segundos // 3600:02d}:{(segundos % 3600) // 60:02d}:{segundos % 60:02d}")
                    if sessao.get("encaminhado_medico_nome"):
                        st.write(f"Encaminhado para {sessao['encaminhado_medico_nome']} · {sessao.get('encaminhado_especialidade') or 'Especialidade não informada'}")
                    if sessao.get("resumo"):
                        st.write(sessao["resumo"])
                    for rotulo, campo in (("Queixa", "queixa_principal"), ("História", "historia_clinica"), ("Avaliação", "avaliacao"), ("Tratamento", "plano_tratamento"), ("Prescrição", "prescricao_orientacoes"), ("Observações", "observacoes")):
                        if sessao.get(campo):
                            st.markdown(f"**{rotulo}:** {sessao[campo]}")
            if r.get("retorno_em"):
                st.write(f"**Próximo retorno:** {formatar_data_br(r['retorno_em'], True)}")
            if r.get("retorno_orientacao"):
                st.write(f"**Orientação do retorno:** {r['retorno_orientacao']}")
            if r.get("prescricao_enviada"):
                st.success("Prescrição sinalizada como enviada.", icon=":material/medication:")
            if r.get("encaminhamento"):
                st.write(f"**Encaminhamento:** {r['encaminhamento']}")
            if r.get("status_acompanhamento") == "ENCERRADO":
                avaliacao_existente = obter_avaliacao_atendimento(r["id"], escolha)
                with st.expander("Avalie seu atendimento", expanded=avaliacao_existente is None, icon=":material/rate_review:"):
                    if avaliacao_existente:
                        st.success("Obrigado! Sua avaliação foi registrada.", icon=":material/check_circle:")
                    with st.form(f"avaliacao_atend_{r['id']}"):
                        nota = st.select_slider("Como foi o atendimento?", options=[1, 2, 3, 4, 5], value=(avaliacao_existente or {}).get("nota", 5), format_func=lambda x: {1: "1 · Muito ruim", 2: "2 · Ruim", 3: "3 · Regular", 4: "4 · Bom", 5: "5 · Muito bom"}[x])
                        comunicacao = st.select_slider("As orientações do médico ficaram claras?", options=[1, 2, 3, 4, 5], value=(avaliacao_existente or {}).get("comunicacao", 5), format_func=lambda x: {1: "1 · Nada claras", 2: "2 · Pouco claras", 3: "3 · Mais ou menos", 4: "4 · Claras", 5: "5 · Muito claras"}[x])
                        recomendaria = st.radio("Você recomendaria este atendimento?", ["Sim", "Não"], index=0 if (avaliacao_existente or {}).get("recomendaria", 1) else 1, horizontal=True)
                        comentario = st.text_area("Comentário (opcional)", value=(avaliacao_existente or {}).get("comentario") or "")
                        enviar_avaliacao = st.form_submit_button("Enviar avaliação", type="primary", icon=":material/send:")
                    if enviar_avaliacao:
                        try:
                            salvar_avaliacao_atendimento(r["id"], escolha, nota, comunicacao, recomendaria == "Sim", comentario)
                            st.success("Obrigado pela sua avaliação.", icon=":material/check_circle:")
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc), icon=":material/error:")
            docs = listar_arquivos(paciente_id=escolha)
            if docs:
                st.markdown("**Exames, receitas e documentos**")
                for doc in docs:
                    nome = doc.get("nome_original") or doc.get("tipo") or "Arquivo médico"
                    caminho = obter_caminho_arquivo(doc["url_arquivo"])
                    c1, c2 = st.columns([4, 1], vertical_alignment="center")
                    c1.caption(f"{doc['tipo']} · {nome} · {formatar_data_br(doc['criado_em'], True)}")
                    if caminho and caminho.exists():
                        c2.download_button("Baixar", data=caminho.read_bytes(), file_name=nome, key=f"acomp_dl_{doc['id']}", icon=":material/download:")
                    else:
                        c2.caption("Indisponível")
