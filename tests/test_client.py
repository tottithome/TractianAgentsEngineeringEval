import httpx

from tractian_agent.client import IndustrialClient
from tractian_agent.schemas import Consultation, SupportCase


def test_client_fixa_ativo_usuario_e_registra_trace():
    case = SupportCase(
        id="case_1",
        ticket_id="TKT-1",
        company_id="company_1",
        user_id="user_1",
        asset_id="asset_1",
        message="Investigue o ativo.",
    )

    def handler(request: httpx.Request):
        assert request.url.path == "/assets/asset_1"
        assert request.headers["x-user-id"] == "user_1"
        assert request.url.params["seed"] == "complete"
        return httpx.Response(
            200,
            json={
                "mode": "complete",
                "notes": None,
                "data": {"id": "asset_1", "points": [{"id": "pt_1"}]},
            },
        )

    with httpx.Client(
        base_url="http://api", transport=httpx.MockTransport(handler)
    ) as http:
        client = IndustrialClient(http, case, "complete")
        event = client.consult(
            Consultation(resource="ativo", reason="Conhecer o ativo antes de responder.")
        )

    assert event.error is None
    assert event.id == 1
    assert event.path == "/assets/asset_1"
    assert client.observed["ponto"] == {"pt_1"}


def test_client_recusa_id_que_nao_foi_observado():
    case = SupportCase(
        id="case_1",
        ticket_id="TKT-1",
        company_id="company_1",
        user_id="user_1",
        asset_id="asset_1",
        message="Investigue.",
    )
    with httpx.Client(
        base_url="http://api",
        transport=httpx.MockTransport(lambda _: httpx.Response(500)),
    ) as http:
        client = IndustrialClient(http, case, "complete")
        event = client.consult(
            Consultation(
                resource="analise",
                identifier="an_inventada",
                reason="Consultar analise.",
            )
        )
    assert event.error == "ID nao observado. Consulte a listagem ou o ativo primeiro."
    assert event.status_code is None
