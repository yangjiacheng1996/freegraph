# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · zero-dependency graph runtime** — turn multi-step flows that interrupt, need approval and must be replayed into reliable graph programs.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · **English** · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Status**: all v1.0 capabilities are delivered; the release line is still the `0.0.x`
> placeholder and will leave that line at the v1.0 packaging.

> **Independent implementation**: freegraph is an independent implementation and **not a
> LangChain Inc. product** — no affiliation, authorization or partnership with LangChain /
> LangGraph / LangSmith. Those names appear only to describe the **API compatibility target**
> (same-name APIs ease migration) and imply no affiliation; the per-symbol equivalence matrix
> lives in **`COMPAT.md`** at the repo root (single source of truth).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Three public promises:

| Promise | Meaning |
|---|---|
| **Zero account** | no account, API key or license key required |
| **Zero egress** | freegraph **itself** never initiates an outbound connection, and never blocks user code from going online |
| **Zero third-party runtime dependencies** | the base install pulls in no third-party packages — after `pip install freegraph`, site-packages contains only freegraph |

## Why freegraph

- **80% of the value is the runtime**: state reducers, conditional routing, parallel fan-out,
  subgraphs, interrupt / resume, checkpoint persistence, time travel, node-level retry / cache /
  timeout, long-term memory Store and a full async surface — not a drawing tool, but an
  interruptible, resumable, observable execution kernel for multi-step flows.
- **Data is exportable and callable**: graph structure exports to mermaid text / real local PNG /
  a JSON exchange format; runtime event streams and traces export to third-party platforms
  (OTLP → Langfuse / Phoenix / OpenLIT); state-history and trace-query APIs are left for
  third parties to build their own IDE / RPA tools.
- **Zero burden**: zero third-party runtime dependencies, zero egress, zero account;
  Python ≥ 3.11, stdlib only.

| You are building… | freegraph provides |
|---|---|
| Agent Loop | message state, tool loops, human approval, session memory, streaming output |
| RPA / automation tools | a reliable orchestration kernel: retry / timeout / approval / resume-from-breakpoint / replay audit |
| Visual workflow IDE | graph structure, live event streams, state history, trace-query hooks and a JSON exchange format |

## Architecture at a glance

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

Developers only import facade symbols from `freegraph.graph`; import from the matching
subpackage when you need data classes / persistence / observability / rendering.

## 19 core features (illustrated one by one)

> Presented in recommended order — **the headline Agent tool loop first**, then the rest of the
> runtime capabilities. Every illustration is drawn by freegraph's own local renderer (same
> SVG / PNG kernel · zero egress · zero third-party deps); every feature ships a runnable proof
> script that emits an HTML report. Run them all:
> `python harness/demo/features/run_all.py` → open `harness/demo/features/out/INDEX.html`.
> Developer docs under `docs/` are currently written in Chinese; the runnable proofs and the
> documented schemas are language-neutral.

| Illustration | Feature (intro + docs + proof script) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Agent tool loop**<br>The headline scenario: the model node emits `tool_calls` on demand, a conditional edge routes to the tools node which executes and returns a ToolMessage, then back to the model until the final answer; streamable, checkpointable, and human approval can be inserted.<br>[docs](docs/features/19_agent_loop.md) · [proof](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Graph building & validation**<br>Declare nodes, static edges, conditional edges, multi-source join edges and one-line sugar with the upstream-identical `StateGraph`; build-time validation fails explicitly on illegal input; nothing executes before `compile()`.<br>[docs](docs/features/01_graph_building.md) · [proof](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **State & reducers**<br>TypedDict / dataclass / duck schemas; `Annotated` reducers vs plain-field overwrite; built-in `MessagesState` + `add_messages` append / replace / delete by message id.<br>[docs](docs/features/02_state_reducers.md) · [proof](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Conditional routing**<br>Pick the next step from runtime state: the router sees the source node's fresh writes; `path_map` in three shapes, return `END` to stop, return a sequence for same-round parallel targets.<br>[docs](docs/features/03_conditional_routing.md) · [proof](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Streaming**<br>Seven `stream_mode`s (values / updates / checkpoints / tasks / debug / messages / custom), the v2 envelope, `get_stream_writer()` for custom events inside nodes, and `stream_events()` projections.<br>[docs](docs/features/04_streaming.md) · [proof](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Checkpoints & sessions**<br>`MemorySaver` / `SqliteSaver` persist and isolate snapshots per `thread_id`; `get_state` / `get_state_history`, thread copy / delete; Sqlite survives process restarts; **generic duck-typed serialization** (`TypeCodec` + `with_registered_types`) lets registered types (e.g. Pydantic message objects) round-trip to disk — **zero pydantic dependency · controlled deserialization (registry lookup only · never imports by path)**.<br>[docs](docs/features/05_checkpointing.md) · [proof](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Time travel**<br>Replay any historical snapshot; `update_state` rewrites state and forks a new timeline without polluting the original; `bulk_update_state` for ordered superstep chains.<br>[docs](docs/features/06_time_travel.md) · [proof](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **Human-in-the-loop**<br>`interrupt(payload)` suspends a node and persists it; resume from outside with `Command(resume=value)`; static breakpoints and per-id resume maps for parallel interrupts.<br>[docs](docs/features/07_hitl.md) · [proof](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Command primitive**<br>A node returns `Command(update=..., goto=...)` to update state and route in one step; command lists for parallel targets; `Command(resume=...)` to resume.<br>[docs](docs/features/08_command.md) · [proof](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Send fan-out**<br>Decide parallelism at runtime: return `Send` / `list[Send]` for map-reduce and reduce the results; fan-out task 5-key descriptors are reconstructable from trace + tasks streams.<br>[docs](docs/features/09_fanout.md) · [proof](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Subgraphs & crossing layers**<br>Reuse a compiled subgraph as a parent node sharing state; `get_graph(xray=True)` expands it; child interrupts bubble to the parent; `Command.PARENT` returns control upstream.<br>[docs](docs/features/10_subgraphs.md) · [proof](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **defer global finalizer**<br>`add_node(..., defer=True)` runs once after the whole graph goes quiet — for summarize / cleanup / notify endings; works with fan-out and parallel branches.<br>[docs](docs/features/11_defer.md) · [proof](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Node policies**<br>Six `add_node` keywords: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[docs](docs/features/12_node_policies.md) · [proof](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Runtime injection & context**<br>Declare `runtime: Runtime` to get injection: `context` (duck-coerced by `context_schema`), `execution_info`, `store`, `stream_writer`; plus `get_store()` / `get_stream_writer()`.<br>[docs](docs/features/13_runtime_context.md) · [proof](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Store long-term memory**<br>Namespaced key-value memory: `InMemoryStore` / `SqliteStore` with search, batch ops and TTL; inject via `compile(store=...)` and use `runtime.store` / `get_store()`.<br>[docs](docs/features/14_store.md) · [proof](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Async everywhere**<br>native-asyncio kernel: `ainvoke` / `astream` / `astream_events`, async state methods, async fan-out, enforced timeouts with heartbeat, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[docs](docs/features/15_async.md) · [proof](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Observability**<br>Local trace / span storage with `TraceQuery`; `invoke_model` / `invoke_tool` emit OTel GenAI semconv child spans; `OtlpExporter` exports to Langfuse / Phoenix / OpenLIT.<br>[docs](docs/features/16_observability.md) · [proof](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Graph visualization**<br>`get_graph().draw_mermaid()` pure text, zero egress; `draw_mermaid_png()` real local rendering (zero deps); `xray` expands subgraphs; metadata / defer / breakpoint markers render.<br>[docs](docs/features/17_visualization.md) · [proof](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **JSON graph exchange**<br>Export the graph to an editor-friendly editable JSON (nodes / edges / conditional labels / metadata) and rebuild a `StateGraph` back from it — the exchange protocol for IDE / RPA tools.<br>[docs](docs/features/18_json_exchange.md) · [proof](harness/demo/features/18_json_exchange.py) |

## Quick start

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

Minimal graph:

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

Full onboarding (state / conditional routing / interrupt-resume / time travel / streaming /
visualization / trace / async) lives in **[`docs/QuickStart.md`](docs/QuickStart.md)**.

## Developer docs

| Doc | Contents |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Project overview: positioning / three promises / layered architecture / feature map / three scenarios / boundaries |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Quick start: install → minimal graph → state / routing / persistence / time travel / streaming / async |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Agent Loop development guide |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Visual RPA tooling development guide |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Visual workflow IDE development guide |
| [`docs/features/`](docs/README.md) | 19 feature docs (one-to-one with proof scripts and the `COMPAT.md` feature table) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Documented JSON schemas: graph exchange / event stream / state history / trace query |

Docs are plain Markdown meant for humans and AI coding assistants (Claude Code / Codex /
OpenCode / Cline …) to read directly; entry index at [`docs/README.md`](docs/README.md).

**Design and principles are fully public**: the repo also contains the project charter, research
reports, the project constitution and all specs (`specs/`), plus the acceptance scripts in
`harness/demo/` and the 19 feature proof scripts in `harness/demo/features/`.
**The distributed package is clean**: PyPI's freegraph ships only `src/freegraph/` code plus the
necessary metadata (README / LICENSE / pyproject.toml) — reports, prompts, docs and acceptance
scripts never get `import`ed; a purity gate asserts this in the release pipeline.

## Observability attributes

> Attribute names follow the OpenTelemetry GenAI semantic conventions (Apache-2.0); by default
> only the **minimal set** below is written — content attributes (`gen_ai.input.messages` …) are
> not collected.

| Span level | Attributes written | Notes |
|---|---|---|
| Node | **empty mapping** | node identity lives in the `name` / `node` fields |
| Model | `gen_ai.operation.name` (always `chat`) · `gen_ai.request.model` (when readable) | model name source: object `model_name` → `model`; omitted when unreadable |
| Tool | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (written even when empty) · `gen_ai.tool.call.id` (when the caller provides it non-empty) | name format: `execute_tool <tool.name>` |
| Common | `error.type` (written only on model / tool failure; value `type(exc).__name__` / `_OTHER`) | node spans never write `error.type`, even on failure |

> Model span name: `chat <model>` (when a readable model name exists) or `chat`; node span name =
> the node's internal name. The deprecated `gen_ai.system` is not written; a future provider
> identifier would use `gen_ai.provider.name` only.

## OTLP export (optional `[otlp]`)

Install: `pip install "freegraph[otlp]"`. Exports freegraph's own `Span` as **standard OTLP** to
an endpoint / exporter **explicitly provided by the user**; disabled by default, no default
endpoint, no environment variables read, and export failures never block graph execution.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` accepts `host:port` only (no URL scheme); `insecure=False` defaults to TLS.
- `headers` / `timeout` are endpoint-mode only; exporter mode leaves TLS / auth to the user object.
- `[otlp]` ships only the official gRPC protocol implementation + OTel SDK; **no** `certifi` /
  HTTP exporter meta-package.
- Three backend examples: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**Division of labour / overlap**: freegraph covers **local runtime diagnostics** (graph views,
state snapshots, checkpoint / time travel, interactive debugging); OpenLIT / Langfuse / Phoenix
cover **external trace browsing / analysis / evaluation / prompt management** — the overlap is
**layered complementarity**, not replacement. **Three examples side by side; no default
recommendation.**

**Known staleness risk**: OpenLIT's old path `openlit.io/docs` 404s; the current docs live at
`https://docs.openlit.io/latest/overview` (as-of 2026-11-24). OTel backend API / version changes
may invalidate examples; the HTTP exporter is a **user-side dependency** (its closure includes
`certifi` (MPL-2.0), which is not part of freegraph's `[otlp]`); Phoenix is Elastic-2.0 ⇒
**connect only, never embed**.

## Runtime semantics & known boundaries

- **`invoke()` return value**: the key set equals the set of keys with values (value-less keys are
  omitted, same as upstream LangGraph) and is **safe to feed back** as the next `invoke()` input;
  type-empty values of reducer keys (`[]` / `0`) are preserved as-is.
- **Persistence**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` persist / isolate / restore
  per `thread_id`; `get_state` / `get_state_history` / `update_state` power time travel and forks.
- **`SqliteSaver` serialization boundary**: pure JSON by default (zero third-party deps; non-serializable
  objects ⇒ `TypeError` + zero writes); **generic duck-typed serialization** (`TypeCodec` +
  `with_registered_types` · 2026-12-20 increment) lets **explicitly registered** types (e.g. Pydantic v2
  message objects) round-trip to disk — registered types are encoded via a `{"__type_codec__": …}`
  discriminated wrapper and rebuilt on read by the registered `type_id`; **the reading side must register
  the same `type_id`** (else an explicit `ValueError`), **unregistered objects still ⇒ `TypeError` + zero
  writes**, and deserialization **only consults the instance registry (never imports / evals by JSON
  path)**; orthogonal to `with_allowlist`, and `MemorySaver` (deepcopy) is unaffected. See the `COMPAT.md`
  `SqliteSaver` machine-readable row and the `specs/b15f1-*` increment section.
- **Long-term memory**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`; nodes use them via `Runtime.store` or `get_store()`.
- **Streaming**: `stream()` supports 7 modes; `version="v2"` uses the unified envelope
  `{type, ns, data, ...}` (the values mode also carries `interrupts`), every mode carries
  `run_id` / `thread_id`; `subgraphs=True` yields `(ns, event)`; `stream_events()` returns a
  `GraphRunStream` (v3 projection); **checkpoint writes happen only when `stream_mode` includes
  `"checkpoints"`** (use `invoke` / `ainvoke` for authoritative persistence).
- **Async everywhere**: `ainvoke` / `astream` / `astream_events` / async state methods / async
  savers & stores; enforced timeout (`NodeTimeoutError`) and heartbeat are async-path only
  (sync graphs fail explicitly).
- **Visualization**: `draw_mermaid()` text and `draw_mermaid_png()` real local rendering are both
  zero-egress; `get_graph(xray=True)` expands subgraphs; the interactive IDE front end is out of
  scope (data plane and hooks only).

## Capability → freegraph disposition

> **freegraph is and will remain a free, open-source project (MIT) · zero third-party runtime dependencies · no paid tiers and no commercialization or monetization plans of any kind.**
> In the table below, the "LangGraph Platform" column refers to the capabilities of a **third-party commercial product** (its services usually require an account/cloud) and is included only as a comparison reference, **unrelated to freegraph**; the rightmost column is freegraph's own local disposition (all free). The table mirrors charter §3.2 (as-of **2026-11-01**) and is updated on every scope change.

| Capability | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ out of scope (evaluation-platform territory) |
| Local graph-structure visualization (mermaid) | ✅ | ✅ done (zero egress; built-in SVG/PNG kernel, real local `draw_mermaid_png`) |
| Local trace recording / thread / trajectory | ✅ | ✅ done (local storage) |
| State snapshots + checkpoint history + time-travel | ✅ | ✅ done |
| Interactive graph-runtime IDE (interactive node/edge view + live event stream) | ✅ | ❌ out of scope: no interactive IDE front end (callable APIs / event streams / documented schemas only) |
| Local graph-runtime diagnostics **capability layer** (mermaid views + trace query + replay API, no front-end UI code) | ✅ | ✅ done (v1 three-piece set, capability layer first) |
| Deployment hosting & scaling / Engine / Insights / Tuned Evaluators / Bulk export | ✅ | ❌ never |
| Fleet / Sandboxes / LLM Gateway (free but egressing) | ✅ | ❌ never |

## Dependencies

**Zero dependencies on the base install** — `pip install freegraph` has empty `dependencies`;
minimum Python **3.11**. The **only** optional dependency in the distribution metadata is
`[otlp]` (OTLP gRPC export, not installed by default):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Four further optional extras (structured state schema / checkpoint serialization /
> observability kernel / PNG rendering) have completed license pre-validation in-repo and will be
> evaluated for the distribution metadata at v2.0; **none of them is required by the kernel**.

## Development & acceptance

> **CI must be green before merge** — a multi-platform matrix covers the full test suite and 10
> quality gates (scripts under `harness/scripts/gates/`).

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

- Feature proof script inventory & HTML report notes: [`harness/demo/README.md`](harness/demo/README.md);
- manual acceptance records & evidence: `harness/verification/`.

## API compatibility matrix

> The **single source of truth** per-symbol / per-item compatibility matrix lives at the repo root
> in [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> This README keeps **only** that pointer plus the "Capability → freegraph disposition" table, and
> never a second full matrix.
>
> **Compatibility intent is interoperability, not affiliation** — freegraph has no affiliation,
> authorization or partnership with LangChain / LangGraph / LangSmith, and uses none of their
> trademarks, logos, brand colors or official copy.
>
> `COMPAT.md` also contains: the **feature table** (developer capability ↔ proof script ↔ developer
> doc · 19 one-to-one rows), the v1 completion status & delivery ledger, the Q3 coverage table,
> downstream rows, evidence & sources, and maintenance rules.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
