# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · runtime de grafos sem dependências** — transforme fluxos de várias etapas que interrompem, precisam de aprovação e devem ser reproduzidos em programas de grafo confiáveis.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · **Português (Brasil)** · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Status**: todas as capacidades da v1.0 foram entregues; a linha de versão ainda é o
> marcador `0.0.x` e deixará essa linha no empacotamento da v1.0.

> **Implementação independente**: o freegraph é uma implementação independente e **não é um
> produto da LangChain Inc.** — não há afiliação, autorização ou parceria com LangChain /
> LangGraph / LangSmith. Esses nomes aparecem apenas para descrever o **alvo de compatibilidade de API**
> (APIs com o mesmo nome facilitam a migração) e não implicam afiliação; a matriz
> de equivalência por símbolo fica em **`COMPAT.md`** na raiz do repositório (fonte única da verdade).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Três promessas públicas:

| Promessa | Significado |
|---|---|
| **Zero conta** | não exige conta, chave de API nem chave de licença |
| **Zero saída de rede** | o próprio freegraph **nunca** inicia conexões de saída e nunca impede que o código do usuário se conecte à internet |
| **Zero dependências de terceiros em tempo de execução** | a instalação base não traz pacotes de terceiros — após `pip install freegraph`, o site-packages contém apenas o freegraph |

## Por que o freegraph

- **80% do valor está no runtime**: redutores de estado, roteamento condicional, fan-out paralelo,
  subgrafos, interrupção / retomada, persistência de checkpoints, viagem no tempo, retry / cache /
  timeout por nó, Store de memória de longo prazo e uma superfície assíncrona completa — não uma ferramenta de desenho, mas um
  kernel de execução interrompível, retomável e observável para fluxos de várias etapas.
- **Os dados são exportáveis e invocáveis**: a estrutura do grafo é exportada como texto mermaid / PNG local real /
  um formato de intercâmbio JSON; os fluxos de eventos e as trilhas do runtime são exportados para plataformas de terceiros
  (OTLP → Langfuse / Phoenix / OpenLIT); as APIs de histórico de estado e consulta de trilhas ficam
  para que terceiros construam suas próprias ferramentas de IDE / RPA.
- **Zero ônus**: zero dependências de terceiros em tempo de execução, zero saída de rede, zero conta;
  Python ≥ 3.11, apenas a biblioteca padrão.

| Você está construindo… | O freegraph oferece |
|---|---|
| Agent Loop | estado de mensagens, loops de ferramentas, aprovação humana, memória de sessão, saída em streaming |
| Ferramentas de RPA / automação | um kernel de orquestração confiável: retry / timeout / aprovação / retomada de ponto de interrupção / auditoria de reprodução |
| IDE visual de fluxos de trabalho | estrutura de grafo, fluxos de eventos ao vivo, histórico de estado, ganchos de consulta de trilhas e um formato de intercâmbio JSON |

## Arquitetura em um relance

```
freegraph.graph         ← the only public facade: StateGraph / START / END / Send / Command /
                          interrupt / RunConfig / get_stream_writer / MessagesState /
                          add_messages / get_store
freegraph.contracts     ← contracts layer: data carriers / Checkpointer / Store / Graph data
                          classes / stream projections / error families
freegraph.runtime       ← execution kernel: superstep loop · channels · routing · retry ·
                          interrupt · scheduling
freegraph.persistence   ← persistence: MemorySaver / SqliteSaver / AsyncSqliteSaver /
                          InMemoryStore / SqliteStore / AsyncSqliteStore
freegraph.observability ← observability: trace storage & query · OTLP export · model / tool
                          child spans
freegraph.rendering     ← rendering kernel: local SVG / PNG rendering (zero dependency · zero egress)
```

Os desenvolvedores importam apenas símbolos de fachada de `freegraph.graph`; importe do subpacote
correspondente quando precisar de classes de dados / persistência / observabilidade / renderização.

## 19 recursos principais (ilustrados um a um)

> Apresentados na ordem recomendada — **o loop de ferramentas do agente como destaque primeiro**, depois o restante
> das capacidades do runtime. Cada ilustração é desenhada pelo próprio renderizador local do freegraph (mesmo
> kernel SVG / PNG · zero saída de rede · zero dependências de terceiros); cada recurso inclui um script de prova executável
> que gera um relatório HTML. Execute todos:
> `python harness/demo/features/run_all.py` → abra `harness/demo/features/out/INDEX.html`.
> A documentação para desenvolvedores em `docs/` está atualmente escrita em chinês; as provas executáveis e os
> esquemas documentados são neutros em relação ao idioma.

| Ilustração | Recurso (introdução + documentação + script de prova) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Loop de ferramentas do agente**<br>O cenário principal: o nó do modelo emite `tool_calls` sob demanda, uma aresta condicional roteia para o nó de ferramentas, que executa e retorna uma ToolMessage, e então volta ao modelo até a resposta final; suporta streaming, checkpoints e permite inserir aprovação humana.<br>[docs](docs/features/19_agent_loop.md) · [proof](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Construção e validação de grafos**<br>Declare nós, arestas estáticas, arestas condicionais, arestas de junção multi-origem e açúcar de uma linha com o `StateGraph` idêntico ao upstream; a validação em tempo de construção falha explicitamente em entradas ilegais; nada é executado antes de `compile()`.<br>[docs](docs/features/01_graph_building.md) · [proof](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **Estado e redutores**<br>Esquemas TypedDict / dataclass / duck; redutores `Annotated` versus sobrescrita de campos simples; `MessagesState` + `add_messages` integrados para adicionar / substituir / excluir por id de mensagem.<br>[docs](docs/features/02_state_reducers.md) · [proof](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Roteamento condicional**<br>Escolha a próxima etapa a partir do estado em tempo de execução: o roteador vê as gravações recentes do nó de origem; `path_map` em três formas, retorne `END` para parar, retorne uma sequência para destinos paralelos na mesma rodada.<br>[docs](docs/features/03_conditional_routing.md) · [proof](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Streaming**<br>Sete `stream_mode`s (values / updates / checkpoints / tasks / debug / messages / custom), o envelope v2, `get_stream_writer()` para eventos personalizados dentro dos nós e projeções `stream_events()`.<br>[docs](docs/features/04_streaming.md) · [proof](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Checkpoints e sessões**<br>`MemorySaver` / `SqliteSaver` persistem e isolam snapshots por `thread_id`; `get_state` / `get_state_history`, cópia / exclusão de threads; o Sqlite sobrevive a reinicializações de processo; **serialização duck-typed genérica** (`TypeCodec` + `with_registered_types`) permite que tipos registrados (por ex., objetos de mensagens Pydantic) façam ida e volta para o disco — **zero dependência de pydantic · deserialização controlada (apenas consulta ao registro · nunca importa por caminho)**.<br>[docs](docs/features/05_checkpointing.md) · [proof](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Viagem no tempo**<br>Reproduza qualquer snapshot histórico; `update_state` reescreve o estado e bifurca uma nova linha do tempo sem poluir a original; `bulk_update_state` para cadeias ordenadas de supersteps.<br>[docs](docs/features/06_time_travel.md) · [proof](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **Human-in-the-loop**<br>`interrupt(payload)` suspende um nó e o persiste; retome de fora com `Command(resume=value)`; breakpoints estáticos e mapas de retomada por id para interrupções paralelas.<br>[docs](docs/features/07_hitl.md) · [proof](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Primitiva Command**<br>Um nó retorna `Command(update=..., goto=...)` para atualizar o estado e rotear em uma única etapa; listas de comandos para destinos paralelos; `Command(resume=...)` para retomar.<br>[docs](docs/features/08_command.md) · [proof](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Fan-out com Send**<br>Decida o paralelismo em tempo de execução: retorne `Send` / `list[Send]` para map-reduce e reduza os resultados; os descritores de 5 chaves das tarefas de fan-out podem ser reconstruídos a partir das trilhas + fluxos de tarefas.<br>[docs](docs/features/09_fanout.md) · [proof](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Subgrafos e cruzamento de camadas**<br>Reutilize um subgrafo compilado como nó pai compartilhando estado; `get_graph(xray=True)` o expande; interrupções filhas propagam-se ao pai; `Command.PARENT` devolve o controle para cima.<br>[docs](docs/features/10_subgraphs.md) · [proof](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **Finalizador global diferido (defer)**<br>`add_node(..., defer=True)` executa uma vez após todo o grafo ficar ocioso — para finais de resumo / limpeza / notificação; funciona com fan-out e ramificações paralelas.<br>[docs](docs/features/11_defer.md) · [proof](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Políticas de nó**<br>Seis palavras-chave de `add_node`: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[docs](docs/features/12_node_policies.md) · [proof](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Injeção de runtime e contexto**<br>Declare `runtime: Runtime` para receber injeção: `context` (convertido por duck typing via `context_schema`), `execution_info`, `store`, `stream_writer`; além de `get_store()` / `get_stream_writer()`.<br>[docs](docs/features/13_runtime_context.md) · [proof](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Memória de longo prazo com Store**<br>Memória chave-valor com namespaces: `InMemoryStore` / `SqliteStore` com busca, operações em lote e TTL; injete via `compile(store=...)` e use `runtime.store` / `get_store()`.<br>[docs](docs/features/14_store.md) · [proof](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Assincronia em toda parte**<br>Kernel asyncio nativo: `ainvoke` / `astream` / `astream_events`, métodos de estado assíncronos, fan-out assíncrono, timeouts impostos com heartbeat, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[docs](docs/features/15_async.md) · [proof](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Observabilidade**<br>Armazenamento local de trilhas / spans com `TraceQuery`; `invoke_model` / `invoke_tool` emitem spans filhos com semconv GenAI do OTel; `OtlpExporter` exporta para Langfuse / Phoenix / OpenLIT.<br>[docs](docs/features/16_observability.md) · [proof](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Visualização de grafos**<br>`get_graph().draw_mermaid()` é texto puro, zero saída de rede; `draw_mermaid_png()` é renderização local real (zero dependências); `xray` expande subgrafos; marcadores de metadados / defer / breakpoint são renderizados.<br>[docs](docs/features/17_visualization.md) · [proof](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **Intercâmbio de grafos em JSON**<br>Exporte o grafo para um JSON editável e amigável para editores (nós / arestas / rótulos condicionais / metadados) e reconstrua um `StateGraph` a partir dele — o protocolo de intercâmbio para ferramentas de IDE / RPA.<br>[docs](docs/features/18_json_exchange.md) · [proof](harness/demo/features/18_json_exchange.py) |

## Início rápido

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

Grafo mínimo:

```python
from typing import TypedDict
from freegraph.graph import END, START, StateGraph

class State(TypedDict):
    value: int

def add_one(state: State) -> dict:
    return {"value": state.get("value", 0) + 1}

graph = StateGraph(State)
graph.add_node("add_one", add_one)
graph.add_edge(START, "add_one")
graph.add_edge("add_one", END)
print(graph.compile().invoke({"value": 0}))   # {'value': 1}
```

A integração completa (estado / roteamento condicional / interrupção-retomada / viagem no tempo / streaming /
visualização / trilhas / assincronia) está em **[`docs/QuickStart.md`](docs/QuickStart.md)**.

## Documentação para desenvolvedores

| Documento | Conteúdo |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Visão geral do projeto: posicionamento / três promessas / arquitetura em camadas / mapa de recursos / três cenários / limites |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Início rápido: instalação → grafo mínimo → estado / roteamento / persistência / viagem no tempo / streaming / assincronia |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Guia de desenvolvimento de Agent Loop |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Guia de desenvolvimento de ferramentas de RPA visual |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Guia de desenvolvimento de IDE visual de fluxos de trabalho |
| [`docs/features/`](docs/README.md) | 19 documentos de recursos (um a um com os scripts de prova e a tabela de recursos de `COMPAT.md`) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Esquemas JSON documentados: intercâmbio de grafos / fluxo de eventos / histórico de estado / consulta de trilhas |

A documentação é Markdown simples, destinado a leitura direta por humanos e assistentes de programação com IA (Claude Code / Codex /
OpenCode / Cline …); o índice de entrada está em [`docs/README.md`](docs/README.md).

**O design e os princípios são totalmente públicos**: o repositório também contém a carta do projeto, relatórios de
pesquisa, a constituição do projeto e todas as especificações (`specs/`), além dos scripts de aceitação em
`harness/demo/` e dos 19 scripts de prova de recursos em `harness/demo/features/`.
**O pacote distribuído é limpo**: o freegraph do PyPI inclui apenas o código de `src/freegraph/` mais os
metadados necessários (README / LICENSE / pyproject.toml) — relatórios, prompts, documentos e scripts de aceitação
nunca são `import`ados; um gate de pureza verifica isso no pipeline de lançamento.

## Atributos de observabilidade

> Os nomes de atributos seguem as convenções semânticas GenAI do OpenTelemetry (Apache-2.0); por padrão
> apenas o **conjunto mínimo** abaixo é gravado — atributos de conteúdo (`gen_ai.input.messages` …) não
> são coletados.

| Nível de span | Atributos gravados | Notas |
|---|---|---|
| Nó | **mapa vazio** | a identidade do nó fica nos campos `name` / `node` |
| Modelo | `gen_ai.operation.name` (sempre `chat`) · `gen_ai.request.model` (quando legível) | origem do nome do modelo: `model_name` do objeto → `model`; omitido quando ilegível |
| Ferramenta | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (gravado mesmo quando vazio) · `gen_ai.tool.call.id` (quando o chamador o fornece não vazio) | formato do nome: `execute_tool <tool.name>` |
| Comum | `error.type` (gravado apenas em falha de modelo / ferramenta; valor `type(exc).__name__` / `_OTHER`) | spans de nó nunca gravam `error.type`, nem em caso de falha |

> Nome do span de modelo: `chat <model>` (quando existe um nome de modelo legível) ou `chat`; nome do span de nó =
> o nome interno do nó. A obsoleta `gen_ai.system` não é gravada; um futuro identificador de provedor
> usaria apenas `gen_ai.provider.name`.

## Exportação OTLP (`[otlp]` opcional)

Instalação: `pip install "freegraph[otlp]"`. Exporta o próprio `Span` do freegraph como **OTLP padrão** para
um endpoint / exportador **fornecido explicitamente pelo usuário**; desativado por padrão, sem endpoint padrão, sem leitura de variáveis de ambiente, e falhas de exportação nunca bloqueiam a execução do grafo.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` aceita apenas `host:port` (sem esquema de URL); `insecure=False` usa TLS por padrão.
- `headers` / `timeout` são apenas do modo endpoint; o modo exportador deixa TLS / autenticação para o objeto do usuário.
- `[otlp]` inclui apenas a implementação oficial do protocolo gRPC + o SDK do OTel; **não** inclui `certifi` /
  o metapacote do exportador HTTP.
- Três exemplos de backend: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**Divisão de trabalho / sobreposição**: o freegraph cobre o **diagnóstico local do runtime** (visões de grafo,
snapshots de estado, checkpoint / viagem no tempo, depuração interativa); OpenLIT / Langfuse / Phoenix
cobrem a **navegação / análise / avaliação / gestão de prompts de trilhas externas** — a sobreposição é
**complementaridade em camadas**, não substituição. **Três exemplos lado a lado; sem recomendação padrão.**

**Risco conhecido de desatualização**: o caminho antigo do OpenLIT `openlit.io/docs` retorna 404; a documentação atual está em
`https://docs.openlit.io/latest/overview` (em 2026-11-24). Mudanças de API / versão dos backends OTel
podem invalidar os exemplos; o exportador HTTP é uma **dependência do lado do usuário** (seu fechamento inclui
`certifi` (MPL-2.0), que não faz parte do `[otlp]` do freegraph); Phoenix é Elastic-2.0 ⇒
**apenas conectar, nunca incorporar**.

## Semântica do runtime e limites conhecidos

- **Valor de retorno de `invoke()`**: o conjunto de chaves é igual ao conjunto de chaves com valores (chaves sem valor são
  omitidas, assim como no LangGraph upstream) e é **seguro realimentar** como próxima entrada de `invoke()`;
  valores vazios por tipo de chaves com redutor (`[]` / `0`) são preservados como estão.
- **Persistência**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` persistem / isolam / restauram
  por `thread_id`; `get_state` / `get_state_history` / `update_state` alimentam a viagem no tempo e as bifurcações.
- **Limite de serialização do `SqliteSaver`**: JSON puro por padrão (zero dependências de terceiros; objetos não serializáveis ⇒ `TypeError` + escrita zero); **serialização duck-typed genérica** (`TypeCodec` + `with_registered_types` · incremento 2026-12-20) permite que tipos **explicitamente registrados** (por ex., objetos de mensagens Pydantic v2) façam ida e volta para o disco — os tipos registrados são codificados por um wrapper discriminado `{"__type_codec__": …}` e reconstruídos na leitura pela `type_id` registrada; **o lado que lê deve registrar a mesma `type_id`** (senão, `ValueError` explícito), **objetos não registrados seguem ⇒ `TypeError` + escrita zero**, e a deserialização **apenas consulta o registro da instância (nunca importa / executa por caminho JSON)**; ortogonal a `with_allowlist`, e o `MemorySaver` (deepcopy) não é afetado. Veja a linha legível por máquina do `SqliteSaver` no `COMPAT.md` e a seção de incremento `specs/b15f1-*`.
- **Memória de longo prazo**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`; os nós as usam via `Runtime.store` ou `get_store()`.
- **Streaming**: `stream()` suporta 7 modos; `version="v2"` usa o envelope unificado
  `{type, ns, data, ...}` (o modo values também carrega `interrupts`), todos os modos carregam
  `run_id` / `thread_id`; `subgraphs=True` produz `(ns, event)`; `stream_events()` retorna um
  `GraphRunStream` (projeção v3); **gravações de checkpoint ocorrem apenas quando `stream_mode` inclui
  `"checkpoints"`** (use `invoke` / `ainvoke` para persistência autoritativa).
- **Assincronia em toda parte**: `ainvoke` / `astream` / `astream_events` / métodos de estado assíncronos / savers e stores assíncronos;
  timeout imposto (`NodeTimeoutError`) e heartbeat são exclusivos do caminho assíncrono
  (grafos síncronos falham explicitamente).
- **Visualização**: o texto de `draw_mermaid()` e a renderização local real de `draw_mermaid_png()` são ambos
  zero saída de rede; `get_graph(xray=True)` expande subgrafos; o front-end de IDE interativo está fora do
  escopo (apenas plano de dados e ganchos).

## Capacidade → posicionamento do freegraph

> **o freegraph é e permanecerá um projeto livre e de código aberto (MIT) · zero dependências de terceiros em tempo de execução · sem níveis pagos e sem comercialização ou planos de monetização de qualquer tipo.**
> Na tabela abaixo, a coluna «LangGraph Platform» refere-se às capacidades de um **produto comercial de terceiros** (seus serviços geralmente exigem conta/nuvem) e está incluída apenas como referência de comparação, **sem relação com o freegraph**; a coluna direita é o manuseio local do freegraph (tudo grátis). A tabela espelha a carta do projeto §3.2 (em **2026-11-01**) e é atualizada a cada mudança de escopo.

| Capacidade | LangGraph Platform | freegraph v1 |
|---|---|---|
| Rastreamento / Monitoramento / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ fora do escopo (território de plataforma de avaliação) |
| Visualização local da estrutura do grafo (mermaid) | ✅ | ✅ concluído (zero saída de rede; kernel SVG/PNG integrado, `draw_mermaid_png` local real) |
| Registro local de trilhas / thread / trajetória | ✅ | ✅ concluído (armazenamento local) |
| Snapshots de estado + histórico de checkpoints + viagem no tempo | ✅ | ✅ concluído |
| IDE interativo do runtime de grafos (visão interativa de nós/arestas + fluxo de eventos ao vivo) | ✅ | ❌ fora do escopo: sem front-end de IDE interativo (apenas APIs invocáveis / fluxos de eventos / esquemas documentados) |
| **Camada de capacidades** de diagnóstico local do runtime de grafos (visões mermaid + consulta de trilhas + API de reprodução, sem código de UI de front-end) | ✅ | ✅ concluído (trio da v1, camada de capacidades primeiro) |
| Hospedagem e escalonamento de implantações / Engine / Insights / Tuned Evaluators / Exportação em massa | ✅ | ❌ nunca |
| Fleet / Sandboxes / LLM Gateway (gratuito, mas com saída de rede) | ✅ | ❌ nunca |

## Dependências

**Zero dependências na instalação base** — `pip install freegraph` tem `dependencies` vazio;
Python mínimo **3.11**. A **única** dependência opcional nos metadados de distribuição é
`[otlp]` (exportação OTLP gRPC, não instalada por padrão):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Outros quatro extras opcionais (esquema de estado estruturado / serialização de checkpoints /
> kernel de observabilidade / renderização PNG) concluíram a pré-validação de licenças no repositório e serão
> avaliados para os metadados de distribuição na v2.0; **nenhum deles é exigido pelo kernel**.

## Desenvolvimento e aceitação

> **A CI deve estar verde antes do merge** — uma matriz multiplataforma cobre a suíte de testes completa e 10
> gates de qualidade (scripts em `harness/scripts/gates/`).

```bash
uv venv --python 3.11
uv pip install --python .venv --group dev
uv pip install --python .venv -e .
uv run --no-project --python .venv python -m pytest tests/ -ra
uv run --no-project --python .venv python harness/scripts/gates/gate_G21_dependencies.py

# feature proof scripts (19 features · each emits an HTML report)
python harness/demo/features/run_all.py
# root acceptance scripts (graph kernel / agent loop / visualization / diagnostics)
python harness/demo/acceptance.py
```

- Inventário de scripts de prova de recursos e notas sobre o relatório HTML: [`harness/demo/README.md`](harness/demo/README.md);
- registros de aceitação manual e evidências: `harness/verification/`.

## Matriz de compatibilidade de API

> A **fonte única da verdade** para a matriz de compatibilidade por símbolo / por item está na raiz do repositório
> em [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> Este README mantém **apenas** esse ponteiro mais a tabela "Capacidade → posicionamento do freegraph", e
> nunca uma segunda matriz completa.
>
> **A intenção de compatibilidade é interoperabilidade, não afiliação** — o freegraph não tem afiliação,
> autorização ou parceria com LangChain / LangGraph / LangSmith, e não usa nenhuma de suas
> marcas registradas, logotipos, cores de marca ou textos oficiais.
>
> `COMPAT.md` também contém: a **tabela de recursos** (capacidade do desenvolvedor ↔ script de prova ↔ documento do desenvolvedor
> · 19 linhas um a um), o status de conclusão e o registro de entregas da v1, a tabela de cobertura Q3,
> linhas downstream, evidências e fontes, e regras de manutenção.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
