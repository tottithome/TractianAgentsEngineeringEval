# Registro de Decisoes Tecnicas

Este arquivo registra decisoes que vamos tomando. A ideia e evitar decisao solta em conversa e
manter um rastro claro para README, apresentacao e avaliacao.

## Decisoes tomadas

### D001 - Repositorio remoto

- **Status:** decidido.
- **Decisao:** conectar o projeto ao GitHub em
  `https://github.com/tottithome/TractianAgentsEngineeringEval.git`.
- **Implementacao:** remote `origin` configurado, branch `main`, commit inicial enviado.
- **Motivo:** garantir versionamento desde o inicio e permitir documentar/iterar com seguranca.

### D002 - Separar documentacao nossa do material original

- **Status:** decidido.
- **Decisao:** criar documentacao propria em `docs/`, na raiz do repositorio.
- **Motivo:** o material original e insumo do desafio. Nossa documentacao precisa explicar o
  entendimento, as decisoes, a arquitetura escolhida e o experimento sem misturar com o pacote
  fornecido.

### D003 - Nao expor gabarito ao agente

- **Status:** decidido.
- **Decisao:** durante a execucao do agente, usar somente `agent-input/` e a API. Manter `eval/`,
  `docs/test-scenarios.md` e `data/cases.parquet` fora do contexto do agente.
- **Motivo:** preservar validade da avaliacao. O gabarito so entra depois, no avaliador.

## Decisoes pendentes

### P001 - Arquitetura do agente

Opcoes provaveis:

- Cliente HTTP + orquestracao propria simples.
- LangGraph para fluxo com estados e politicas.
- Pydantic AI ou LangChain tools.
- MCP server expondo a API como ferramentas.

Recomendacao inicial: comecar com uma arquitetura explicavel e testavel, com tools manuais ou geradas
de um contrato corrigido, trace estruturado e runner de cenarios. Framework so deve entrar se ajudar
na avaliacao e rastreabilidade.

### P002 - Corrigir OpenAPI antes de gerar tools

Problema: `/assets/{assetId}` esta duplicado no YAML. Precisamos unir `get` e `patch` no mesmo path.

Impacto se nao corrigir:

- gerador de cliente pode perder o `GET /assets/{assetId}`;
- agente pode ficar sem ferramenta basica de contexto do ativo;
- avaliacao fica instavel porque a trajetoria esperada usa esse endpoint.

### P003 - Hipotese experimental

Exemplos de hipoteses possiveis:

- "Checar baseline antes de confiar em insights reduz falsos positivos."
- "Comparar qualidade dos dados com requisitos do modelo reduz acoes indevidas."
- "Um agente com politica explicita de permissoes executa menos acoes invalidas."

A hipotese deve guiar tanto a arquitetura quanto as metricas.

### P004 - Schema de trace

Campos candidatos:

- `case_id`, `ticket_id`, `seed`, `user_id`, `asset_id`;
- lista de chamadas: metodo, path, parametros, headers relevantes, status, modo, resumo da resposta;
- decisoes intermediarias;
- acao final: orientar, agir, escalar;
- justificativa enviada em POST/PATCH;
- resposta final ao usuario;
- erros e retries.

### P005 - Metricas de avaliacao

Metricas candidatas:

- cobertura da trajetoria esperada;
- acuracia dos argumentos;
- uso correto de evidencias;
- respeito a permissoes;
- qualidade da justificativa;
- honestidade sob incerteza;
- decisao orientar vs agir vs escalar;
- robustez por variacao de `seed`.

