from time import perf_counter

import httpx
from pydantic import ValidationError

from .schemas import Consultation, Envelope, SupportCase, ToolEvent

ASSET_PATHS = {
    "ativo": "", "baseline": "/baseline", "rms": "/rms",
    "qualidade": "/data-quality", "espectro": "/spectrum", "analises": "/analyses",
}


class IndustrialClient:
    def __init__(self, http: httpx.Client, case: SupportCase, seed: str):
        self.http, self.case, self.seed = http, case, seed
        self.events: list[ToolEvent] = []
        self.observed = {"analise": set(), "modelo": set(), "documento": set(), "ponto": set()}

    def _route(self, query: Consultation) -> tuple[str, dict[str, str]]:
        params = {"seed": self.seed}
        if query.resource in ASSET_PATHS:
            path = f"/assets/{self.case.asset_id}{ASSET_PATHS[query.resource]}"
            if query.point_id:
                if query.resource not in {"baseline", "rms", "qualidade", "espectro"}:
                    raise ValueError("Esta consulta nao aceita point_id.")
                if query.point_id not in self.observed["ponto"]:
                    raise ValueError("Consulte o ativo para identificar seus pontos primeiro.")
                params["point_id"] = query.point_id
            if query.status:
                if query.resource != "analises":
                    raise ValueError("O filtro status so se aplica a lista de analises.")
                params["status"] = query.status
            return path, params
        if query.resource == "usuario":
            return "/users/me", {}
        if query.resource == "buscar_conhecimento":
            if not query.query or not query.query.strip():
                raise ValueError("Informe um termo de busca.")
            return "/knowledge/search", {**params, "q": query.query.strip()}
        if query.identifier not in self.observed[query.resource]:
            raise ValueError("ID nao observado. Consulte a listagem ou o ativo primeiro.")
        prefix = {"analise": "analyses", "modelo": "models", "documento": "knowledge"}
        return f"/{prefix[query.resource]}/{query.identifier}", params

    def _remember(self, payload: object) -> None:
        if isinstance(payload, dict):
            for key, value in payload.items():
                if key == "id" and isinstance(value, str):
                    for prefix, resource in (("an_", "analise"), ("mdl_", "modelo"),
                                             ("pt_", "ponto"), ("kb_", "documento")):
                        if value.startswith(prefix):
                            self.observed[resource].add(value)
                for field, resource in (("model_id", "modelo"), ("point_id", "ponto")):
                    if key == field and isinstance(value, str):
                        self.observed[resource].add(value)
                self._remember(value)
        elif isinstance(payload, list):
            for item in payload:
                self._remember(item)

    def consult(self, query: Consultation) -> ToolEvent:
        started = perf_counter()
        event = ToolEvent(id=len(self.events) + 1, resource=query.resource,
                          reason=query.reason, path="", params={})
        try:
            event.path, event.params = self._route(query)
            response = self.http.get(event.path, params=event.params,
                                     headers={"x-user-id": self.case.user_id})
            event.status_code = response.status_code
            response.raise_for_status()
            payload = response.json()
            if query.resource == "usuario":
                if not isinstance(payload, dict) or payload.get("id") != self.case.user_id:
                    raise ValueError("Resposta de usuario invalida.")
            else:
                payload = Envelope.model_validate(payload).model_dump()
            event.response = payload
            self._remember(payload)
        except httpx.HTTPStatusError as exc:
            event.error = f"API industrial retornou HTTP {exc.response.status_code}."
        except httpx.RequestError:
            event.error = "API industrial indisponivel ou tempo limite excedido."
        except ValidationError:
            event.error = "Resposta da API fora do contrato esperado."
        except ValueError as exc:
            event.error = str(exc) if event.status_code is None else "Resposta da API invalida."
        event.duration_ms = round((perf_counter() - started) * 1000)
        self.events.append(event)
        return event
