from datetime import datetime, timezone
from typing import Annotated, Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Identifier = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]+$", max_length=100)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SupportCase(StrictModel):
    id: Identifier
    ticket_id: Identifier
    company_id: Identifier
    user_id: Identifier
    asset_id: Identifier
    message: Text


class Consultation(StrictModel):
    kind: Literal["consultar"] = "consultar"
    resource: Literal[
        "usuario", "ativo", "baseline", "rms", "qualidade", "espectro",
        "analises", "analise", "modelo", "buscar_conhecimento", "documento",
    ]
    identifier: Identifier | None = Field(
        default=None, description="ID ja observado para analise, modelo ou documento."
    )
    query: str | None = Field(default=None, max_length=200, description="Termo de busca.")
    status: str | None = Field(default=None, max_length=50, description="Filtro de analises.")
    point_id: Identifier | None = Field(default=None, description="Ponto do ativo ja observado.")
    reason: Text = Field(description="Objetivo curto da consulta, ligado ao chamado.")


class Conclusion(StrictModel):
    kind: Literal["concluir"] = "concluir"
    decision: Literal["orientar", "recomendar_acao", "recomendar_escalonamento", "inconclusivo"]
    answer: Text = Field(description="Resposta em portugues, baseada nas consultas.")
    evidence_ids: list[int] = Field(min_length=1, description="Numeros das consultas usadas.")
    limitations: list[str] = Field(description="Informacoes ausentes, conflitos e limites.")
    next_steps: list[str] = Field(description="Proximos passos recomendados, ainda nao executados.")


class NextStep(StrictModel):
    step: Annotated[Consultation | Conclusion, Field(discriminator="kind")]


class Envelope(StrictModel):
    mode: Literal["complete", "partial", "inconclusive", "conflict", "unavailable"]
    notes: str | None = None
    data: dict[str, Any]


class ToolEvent(StrictModel):
    id: int
    resource: str
    reason: str
    method: Literal["GET"] = "GET"
    path: str
    params: dict[str, str]
    status_code: int | None = None
    response: dict[str, Any] | None = None
    error: str | None = None
    duration_ms: int = 0


class ModelEvent(StrictModel):
    step: int
    usage: dict[str, Any] = Field(default_factory=dict)
    output: NextStep | None = None
    error: str | None = None


class Investigation(StrictModel):
    schema_version: str = "1"
    prompt_version: str = "1"
    run_id: str = Field(default_factory=lambda: uuid4().hex)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    case: SupportCase
    model: str
    seed: str
    status: Literal["completed", "limited", "error"] = "error"
    conclusion: Conclusion | None = None
    calls: list[ToolEvent] = Field(default_factory=list)
    model_calls: list[ModelEvent] = Field(default_factory=list)
    error: str | None = None
    duration_ms: int = 0
