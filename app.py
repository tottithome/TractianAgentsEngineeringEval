import os

import pandas as pd
import streamlit as st
from pydantic import SecretStr

from tractian_agent.agent import load_cases, run_investigation, save_run
from tractian_agent.config import Settings
from tractian_agent.evaluation import evaluate_run, evaluation_summary

st.set_page_config(
    page_title="Investigacao industrial",
    page_icon=":material/manufacturing:",
    layout="wide",
)


def reset_result():
    st.session_state.pop("result", None)
    st.session_state.pop("result_path", None)


cases = load_cases()
case_by_id = {case.id: case for case in cases}

with st.sidebar:
    st.header("Configuracao")
    api_key = st.text_input(
        "Chave do OpenRouter",
        value=os.getenv("OPENROUTER_API_KEY", ""),
        type="password",
    )
    model = st.text_input(
        "Modelo",
        value=os.getenv("OPENROUTER_MODEL", "google/gemini-2.5-flash"),
    )
    seed = st.selectbox(
        "Dados da API",
        ["complete", "degraded"],
        format_func=lambda value: {
            "complete": "Completos",
            "degraded": "Parciais",
        }[value],
    )

st.title("Investigacao industrial")
st.caption("Primeira versao: o agente consulta evidencias e recomenda o proximo passo.")

selected = st.selectbox(
    "Chamado",
    options=list(case_by_id),
    format_func=lambda case_id: (
        f"{case_by_id[case_id].ticket_id} | {case_by_id[case_id].asset_id}"
    ),
    on_change=reset_result,
)
case = case_by_id[selected]
st.info(case.message)

left, right = st.columns([1, 4])
with left:
    run_clicked = st.button(
        "Investigar",
        type="primary",
        icon=":material/search:",
        use_container_width=True,
        disabled=not bool(api_key.strip()),
        help=None if api_key.strip() else "Informe a chave do OpenRouter na configuracao.",
    )
with right:
    st.caption(f"Usuario: {case.user_id} | Ativo: {case.asset_id} | Seed: {seed}")

if run_clicked:
    settings = Settings(
        openrouter_api_key=SecretStr(api_key),
        openrouter_model=model,
        tractian_seed=seed,
    )
    with st.status("Investigando o chamado...", expanded=True) as status:
        result = run_investigation(case, settings)
        st.session_state.result = result
        st.session_state.result_path = save_run(result)
        status.update(
            label=(
                "Investigacao concluida"
                if result.status == "completed"
                else "Execucao limitada"
            ),
            state="complete" if result.status == "completed" else "error",
        )

result = st.session_state.get("result")
if result:
    answer_tab, calls_tab, eval_tab = st.tabs(["Resposta", "Consultas", "Avaliacao"])

    with answer_tab:
        if result.conclusion:
            st.subheader(result.conclusion.decision.replace("_", " ").title())
            st.write(result.conclusion.answer)
            if result.conclusion.limitations:
                st.markdown("**Limitacoes identificadas**")
                for item in result.conclusion.limitations:
                    st.markdown(f"- {item}")
            if result.conclusion.next_steps:
                st.markdown("**Proximos passos**")
                for item in result.conclusion.next_steps:
                    st.markdown(f"- {item}")
        else:
            st.error(result.error or "O agente nao produziu uma conclusao.")

    with calls_tab:
        st.metric("Consultas", len(result.calls))
        for call in result.calls:
            label = f"#{call.id} {call.method} {call.path or call.resource}"
            with st.expander(label, expanded=True):
                st.caption(call.reason)
                if call.error:
                    st.error(call.error)
                elif call.response:
                    mode = call.response.get("mode")
                    if mode:
                        st.write(f"Modo: **{mode}**")
                    st.json(call.response)
        rms_call = next(
            (call for call in result.calls if call.resource == "rms" and call.response),
            None,
        )
        if rms_call:
            samples = rms_call.response.get("data", {}).get("samples", [])
            if samples:
                frame = pd.DataFrame(samples).set_index("ts")
                st.line_chart(frame, y="value", x_label="Tempo", y_label="RMS (mm/s)")

    with eval_tab:
        evaluate_run(result)
        summary = evaluation_summary(result)
        cols = st.columns(3)
        for index, (name, value) in enumerate(summary.items()):
            shown = (
                f"{value:.0%}"
                if isinstance(value, float)
                else ("Sim" if value else "Nao")
            )
            cols[index % 3].metric(name, shown)
        st.caption(f"Trace salvo em {st.session_state.result_path}")
