import httpx
from langchain_core.messages import AIMessage

from tractian_agent.agent import run_investigation
from tractian_agent.config import Settings
from tractian_agent.evaluation import evaluate_run, evaluation_summary
from tractian_agent.schemas import SupportCase


class FakePlanner:
    def __init__(self):
        self.responses = [
            {
                "raw": AIMessage(
                    content="",
                    usage_metadata={
                        "input_tokens": 10,
                        "output_tokens": 5,
                        "total_tokens": 15,
                    },
                ),
                "parsed": {
                    "step": {
                        "kind": "consultar",
                        "resource": "ativo",
                        "reason": "Conhecer o ativo.",
                    }
                },
                "parsing_error": None,
            },
            {
                "raw": AIMessage(
                    content="",
                    usage_metadata={
                        "input_tokens": 20,
                        "output_tokens": 10,
                        "total_tokens": 30,
                    },
                ),
                "parsed": {
                    "step": {
                        "kind": "concluir",
                        "decision": "orientar",
                        "answer": (
                            "O ativo foi consultado; ainda faltam dados para diagnosticar."
                        ),
                        "evidence_ids": [1],
                        "limitations": ["Sem sinal tecnico."],
                        "next_steps": ["Consultar dados tecnicos."],
                    }
                },
                "parsing_error": None,
            },
        ]

    def invoke(self, _):
        return self.responses.pop(0)


def test_fluxo_langgraph_termina_com_trace_avaliavel():
    case = SupportCase(
        id="case_1",
        ticket_id="TKT-1",
        company_id="company_1",
        user_id="user_1",
        asset_id="asset_1",
        message="Investigue.",
    )

    def handler(request: httpx.Request):
        assert request.url.path == "/assets/asset_1"
        return httpx.Response(
            200,
            json={
                "mode": "complete",
                "notes": None,
                "data": {"id": "asset_1", "points": []},
            },
        )

    result = run_investigation(
        case,
        Settings(openrouter_api_key="teste", tractian_api_url="http://api"),
        planner=FakePlanner(),
        transport=httpx.MockTransport(handler),
    )

    assert result.status == "completed"
    assert result.conclusion
    assert result.conclusion.evidence_ids == [1]
    assert len(result.calls) == 1
    report = evaluate_run(result)
    assert not report.failures
    checks = evaluation_summary(result)
    assert all(value is True for key, value in checks.items() if key != "Consultas com sucesso")
    assert checks["Consultas com sucesso"] == 1.0
