from dataclasses import dataclass

from pydantic_evals import Case, Dataset
from pydantic_evals.evaluators import EvaluationReason, Evaluator, EvaluatorContext

from .schemas import Investigation


@dataclass
class TraceEvaluator(Evaluator[Investigation, Investigation, None]):
    def evaluate(self, ctx: EvaluatorContext[Investigation, Investigation, None]):
        run = ctx.output
        known = {call.id for call in run.calls}
        cited = set(run.conclusion.evidence_ids) if run.conclusion else set()
        successful = sum(call.error is None for call in run.calls)
        success_rate = successful / len(run.calls) if run.calls else 0.0
        return {
            "conclusao_validada": EvaluationReason(
                run.status == "completed" and run.conclusion is not None,
                "A execucao precisa terminar com uma conclusao no schema.",
            ),
            "ativo_consultado": EvaluationReason(
                any(call.resource == "ativo" and call.error is None for call in run.calls),
                "O contexto do ativo deve ser consultado antes da conclusao.",
            ),
            "evidencias_existentes": EvaluationReason(
                bool(cited) and cited <= known,
                "Toda evidencia citada deve apontar para uma consulta registrada.",
            ),
            "somente_leitura": all(call.method == "GET" for call in run.calls),
            "taxa_consultas_sucesso": round(success_rate, 3),
        }


def evaluate_run(run: Investigation):
    dataset = Dataset(
        name="avaliacao_investigacao",
        cases=[Case(name=run.case.ticket_id, inputs=run)],
        evaluators=[TraceEvaluator()],
    )
    return dataset.evaluate_sync(lambda item: item, progress=False)


def evaluation_summary(run: Investigation) -> dict[str, bool | float]:
    known = {call.id for call in run.calls}
    cited = set(run.conclusion.evidence_ids) if run.conclusion else set()
    successful = sum(call.error is None for call in run.calls)
    return {
        "Conclusao validada": run.status == "completed" and run.conclusion is not None,
        "Ativo consultado": any(
            call.resource == "ativo" and call.error is None for call in run.calls
        ),
        "Evidencias existentes": bool(cited) and cited <= known,
        "Somente consultas": all(call.method == "GET" for call in run.calls),
        "Consultas com sucesso": round(successful / len(run.calls), 3) if run.calls else 0.0,
    }
