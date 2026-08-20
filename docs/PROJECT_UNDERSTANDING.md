# Entendimento do Projeto

Este documento e a camada de documentacao do nosso trabalho. O material original do desafio fica em
`inteli-tractian-project/inteli-tractian-project/`; aqui registramos o entendimento necessario para
tomar decisoes tecnicas e construir a solucao.

## 1. O que o projeto pede

O desafio e construir e avaliar um agente de IA para suporte industrial. O agente recebe chamados de
cliente, consulta uma API industrial simplificada, interpreta evidencias tecnicas e decide entre:

- **Contextualizar:** explicar conceitos, procedimentos e orientacoes.
- **Investigar:** consultar ativos, analises, baseline, RMS, espectro, qualidade de dados e modelo.
- **Executar:** acionar operacoes com impacto, como reprocessar analise, solicitar especialista,
  alterar criticidade, pedir retreinamento ou escalar para humano.

O ponto mais importante: a entrega nao e apenas "um chatbot". Ela precisa ter integracao com API,
raciocinio rastreavel, tratamento de incerteza e uma forma de avaliacao baseada em traces.

## 2. Diferenca entre TAPI e repositorio

O PDF do TAPI e um briefing mais enxuto. Ele fala em trilhas de construcao ou avaliacao. O repositorio
atual consolida a expectativa como um projeto unico: construir o agente e avaliar sistematicamente o
comportamento dele.

Para decisoes tecnicas, vamos tratar o repositorio como fonte operacional principal:

- `STUDENT-GUIDE.md`: briefing completo e entregaveis.
- `README.md`: como os artefatos se conectam.
- `docs/api-contract.openapi.yaml`: contrato da API.
- `docs/test-scenarios.md`: cenarios de avaliacao estilo TAU-bench.
- `agent-input/`: material permitido ao agente.
- `eval/`: gabarito, usado somente depois da execucao.

## 3. Arquitetura fornecida

Fluxo conceitual:

```text
Chamado do cliente
  -> agente
  -> tools / cliente HTTP / MCP
  -> API industrial FastAPI
  -> consultas e acoes
  -> resposta final
  -> trace
  -> avaliacao contra gabarito
```

Componentes entregues:

| Area | Caminho | Papel |
| --- | --- | --- |
| Briefing | `STUDENT-GUIDE.md` | Explica problema, entregaveis, metodo e dominio |
| API | `api/app/` | FastAPI que serve dados e acoes |
| Dados | `data/*.parquet` | Base sintetica que sustenta os casos |
| Contrato | `docs/api-contract.openapi.yaml` | OpenAPI para gerar/definir tools |
| Casos do agente | `agent-input/cases.json` | Entrada que o agente pode ver |
| Gabarito | `eval/expected-paths.json` | Trajetorias esperadas para avaliacao |
| Cenarios | `docs/test-scenarios.md` | Casos comentados com politicas e metricas |

## 4. Dados fornecidos

Escala real observada:

- 8 empresas.
- 10 usuarios.
- 26 ativos.
- 27 pontos de medicao.
- 26 baselines.
- 775 amostras de RMS.
- 25 espectros.
- 26 linhas de qualidade de dados.
- 24 analises.
- 17 chamados/casos.
- 1 modelo.

As chaves estrangeiras principais estao consistentes. Os dados foram construidos para sustentar os
cenarios, nao para representar uma plataforma industrial completa.

## 5. Conceitos de dominio que guiam decisoes

### Baseline

Baseline e o estado normal aprendido do proprio ativo/ponto. Ele pode estar em:

- `learning`: ainda nao ha historico suficiente.
- `established`: pode ser usado como referencia.
- `invalidated`: ficou invalido apos manutencao ou mudanca de configuracao.

O limiar de alarme de RMS vem de `reference + tolerance` do baseline. Nao vem de tabela ISO fixa.

### Modos de deteccao

- `baseline`: detecta desvio em relacao ao baseline. Exige baseline `established`.
- `symptom`: detecta a presenca de um sintoma. Exemplo: lubrificacao. Pode ser valido mesmo sem
  historico e com baseline em `learning`.

### Qualidade dos dados

O agente deve comparar `completeness`, `snr_db` e `freshness_minutes` com os requisitos do modelo.
Confianca alta do insight nao basta se a qualidade dos dados esta abaixo dos requisitos.

### Acoes de impacto

Acoes exigem:

- usuario via header `x-user-id`;
- permissao correta (`action_low`, `action_high` ou `escalate`);
- `justification` com pelo menos 20 caracteres;
- evidencia que sustente a acao.

Uma acao aceita retorna sucesso sem ciclo adicional de status.

## 6. API em alto nivel

Categorias principais:

- Contexto: empresas, usuario atual, ativos da empresa.
- Ativos: detalhe e alteracao de configuracao/criticidade.
- Analises: listar, detalhar, reprocessar, solicitar especialista.
- Dados tecnicos: baseline, RMS, espectro, qualidade.
- Modelos: cobertura, requisitos, estado de processamento, retreinamento.
- Conhecimento: busca e documento.
- Acoes: escalonamento humano.

Os GETs retornam envelope:

```json
{
  "mode": "complete | partial | inconclusive | conflict | unavailable",
  "notes": "explicacao opcional",
  "data": {}
}
```

O parametro `seed` torna o comportamento deterministico. `seed=complete` ajuda na exploracao, mas
overrides de cenario continuam vencendo para ativos como G501.

## 7. Separacao critica: agente vs avaliacao

O agente pode ver:

- `agent-input/cases.json`;
- `agent-input/api-contract.openapi.yaml`;
- respostas da API via HTTP.

O agente nao deve ver durante a execucao:

- `eval/expected-paths.json`;
- `eval/test-scenarios.md`;
- `docs/test-scenarios.md`;
- `data/cases.parquet`.

Essa separacao evita vazamento de gabarito. A avaliacao usa o gabarito somente depois, comparando o
trace produzido pelo agente.

## 8. Cenarios principais

Os 16 cenarios cobrem os 17 chamados:

| Cenario | Ticket | Foco |
| --- | --- | --- |
| CEN-01 | TKT-INV-04 | Quebra sem aviso, dados ausentes, baseline learning |
| CEN-02 | TKT-INV-05 | RMS subindo, insight pendente, modelo delayed |
| CEN-03 | TKT-INV-06 | Falso positivo por baseline invalidated |
| CEN-04 | TKT-INV-11b | Lubrificacao detectada sem baseline |
| CEN-05 | TKT-INV-07 | Falha eletrica vs mecanica com espectro parcial |
| CEN-06 | TKT-INV-08 | Diagnosticos divergentes |
| CEN-07 | TKT-INV-09 / TKT-EXE-12 | Analise stale e reprocesso |
| CEN-08 | TKT-INV-10 | Confianca vs qualidade ruim |
| CEN-09 | TKT-INV-11 | Cobertura parcial de motor DC |
| CEN-10 | TKT-EXE-16 | Escalonamento humano |
| CEN-11 | TKT-CTX-01 | Procedimento de troca de rolamento |
| CEN-12 | TKT-CTX-02 | Glossario BPFO conectado ao espectro |
| CEN-13 | TKT-CTX-03 | Limiar de RMS derivado do baseline |
| CEN-14 | TKT-EXE-13 | Analise especializada |
| CEN-15 | TKT-EXE-14 | Alterar criticidade |
| CEN-16 | TKT-EXE-15 | Retreinamento |

## 9. Problemas e riscos encontrados

### Contrato OpenAPI com path duplicado

`docs/api-contract.openapi.yaml` declara `/assets/{assetId}` duas vezes: uma para `GET` e outra para
`PATCH`. Em parsers YAML comuns, a segunda declaracao sobrescreve a primeira. Resultado: geradores de
cliente/tool podem perder o endpoint `GET /assets/{assetId}`.

Decisao recomendada: corrigir o contrato antes de gerar tools ou MCP a partir dele.

### Estado de mutacao da API

As rotas de acao retornam sucesso, mas a implementacao nao persiste mudancas de estado em memoria
para validacao posterior. Isso e coerente com o briefing ("sucesso sem ciclo adicional"), mas afeta
como desenhamos avaliacao de acoes: devemos validar aceitacao, argumentos e justificativa, nao
esperar necessariamente estado alterado.

### Makefile com caminhos Unix

O Makefile usa `api/.venv/bin/python`, formato Unix. Em Windows puro isso pode exigir Git Bash/WSL ou
adaptacao. Como estamos em PowerShell, a validacao foi feita usando `api/.venv/Scripts/python.exe`.

## 10. O que precisamos decidir antes de construir

1. Arquitetura do agente: simples cliente HTTP com planner, LangGraph, Pydantic AI, MCP ou outra
   abordagem.
2. Como representar tools: geradas do OpenAPI corrigido ou escritas manualmente com schemas
   controlados.
3. Politica de trace: quais campos registrar para avaliar trajetoria, argumentos, resposta e acao.
4. Hipotese experimental: qual comportamento queremos provar ou medir.
5. Metricas: exatidao da decisao, uso de evidencia, acuracia dos argumentos, honestidade sob
   incerteza, respeito a permissoes e robustez por seeds.
6. Interface de demonstracao: CLI, notebook, Streamlit/Gradio ou apenas runner de cenarios.

