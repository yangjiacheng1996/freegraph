# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · graph-runtime zonder afhankelijkheden** — verander meerstapsflows die onderbreken, goedkeuring nodig hebben en opnieuw moeten worden afgespeeld in betrouwbare grafprogramma's.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · **Nederlands** · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Status**: alle v1.0-capaciteiten zijn geleverd; de release-lijn is nog steeds de `0.0.x`-placeholder en zal die lijn verlaten bij de v1.0-verpakking.

> **Onafhankelijke implementatie**: freegraph is een onafhankelijke implementatie en **geen product van LangChain Inc.** — geen affiliatie, autorisatie of partnerschap met LangChain / LangGraph / LangSmith. Die namen verschijnen alleen om het **API-compatibiliteitsdoel** te beschrijven (API's met dezelfde naam vergemakkelijken migratie) en impliceren geen affiliatie; de equivalentiematrix per symbool staat in **`COMPAT.md`** in de root van de repository (enige bron van waarheid).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Drie publieke beloften:

| Belofte | Betekenis |
|---|---|
| **Geen account** | geen account, API-sleutel of licentiesleutel vereist |
| **Geen egress** | freegraph **zelf** initieert nooit een uitgaande verbinding en blokkeert nooit dat gebruikerscode online gaat |
| **Geen runtime-afhankelijkheden van derden** | de basisinstallatie haalt geen pakketten van derden binnen — na `pip install freegraph` bevat site-packages alleen freegraph |

## Waarom freegraph

- **80% van de waarde zit in de runtime**: state-reducers, voorwaardelijke routering, parallelle fan-out, subgraphs, interrupt / resume, checkpoint-persistentie, time travel, herhaling / cache / timeout op knooppuntniveau, een Store voor langetermijngeheugen en een volledig asynchroon oppervlak — geen tekenhulpmiddel, maar een onderbreekbare, hervatbare, observeerbare uitvoeringskern voor meerstapsflows.
- **Data is exporteerbaar en aanroepbaar**: de graafstructuur exporteert naar mermaid-tekst / echte lokale PNG / een JSON-uitwisselingsformaat; runtime-eventstreams en traces exporteren naar platformen van derden (OTLP → Langfuse / Phoenix / OpenLIT); API's voor statusgeschiedenis en trace-query's blijven over aan derden om hun eigen IDE- / RPA-hulpmiddelen te bouwen.
- **Nul ballast**: nul runtime-afhankelijkheden van derden, nul egress, nul account; Python ≥ 3.11, alleen de standaardbibliotheek.

| Je bouwt… | freegraph biedt |
|---|---|
| Agent Loop | berichtstatus, tool-loops, menselijke goedkeuring, sessiegeheugen, streaming-uitvoer |
| RPA- / automatiseringshulpmiddelen | een betrouwbare orkestratiekern: herhaling / timeout / goedkeuring / hervatten vanaf breekpunt / replay-audit |
| Visuele workflow-IDE | graafstructuur, live eventstreams, statusgeschiedenis, trace-query-hooks en een JSON-uitwisselingsformaat |

## Architectuur in één oogopslag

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

Ontwikkelaars importeren alleen facade-symbolen uit `freegraph.graph`; importeer uit het bijbehorende subpakket wanneer je dataklassen / persistentie / observability / rendering nodig hebt.

## 19 kernfuncties (stuk voor stuk geïllustreerd)

> Gepresenteerd in aanbevolen volgorde — **eerst de centrale Agent-tool-loop**, daarna de overige runtime-capaciteiten. Elke illustratie wordt getekend door freegraphs eigen lokale renderer (dezelfde SVG- / PNG-kern · nul egress · nul afhankelijkheden van derden); elke functie wordt geleverd met een uitvoerbaar bewijsscript dat een HTML-rapport genereert. Voer ze allemaal uit:
> `python harness/demo/features/run_all.py` → open `harness/demo/features/out/INDEX.html`.
> Ontwikkelaarsdocumentatie onder `docs/` is momenteel in het Chinees geschreven; de uitvoerbare bewijzen en de gedocumenteerde schema's zijn taalonafhankelijk.

| Illustratie | Functie (intro + docs + bewijsscript) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Agent-tool-loop**<br>Het centrale scenario: het modelknooppunt geeft op verzoek `tool_calls` uit, een voorwaardelijke rand routeert naar het tools-knooppunt dat een ToolMessage uitvoert en retourneert, en dan terug naar het model tot het definitieve antwoord; streambaar, checkpointbaar en menselijke goedkeuring kan worden ingevoegd.<br>[docs](docs/features/19_agent_loop.md) · [proof](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Grafopbouw & validatie**<br>Declareer knooppunten, statische randen, voorwaardelijke randen, multi-source-join-randen en one-liner-syntax met de upstream-identieke `StateGraph`; validatie tijdens het bouwen faalt expliciet bij ongeldige invoer; er wordt niets uitgevoerd vóór `compile()`.<br>[docs](docs/features/01_graph_building.md) · [proof](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **Status & reducers**<br>TypedDict- / dataclass- / duck-schema's; `Annotated`-reducers vs. overschrijven van gewone velden; ingebouwde `MessagesState` + `add_messages` toevoegen / vervangen / verwijderen op bericht-id.<br>[docs](docs/features/02_state_reducers.md) · [proof](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Voorwaardelijke routering**<br>Kies de volgende stap op basis van de runtimestatus: de router ziet de verse schrijfacties van het bronknooppunt; `path_map` in drie vormen, retourneer `END` om te stoppen, retourneer een reeks voor parallelle doelen in dezelfde ronde.<br>[docs](docs/features/03_conditional_routing.md) · [proof](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Streaming**<br>Zeven `stream_mode`-waarden (values / updates / checkpoints / tasks / debug / messages / custom), de v2-envelope, `get_stream_writer()` voor aangepaste events binnen knooppunten en `stream_events()`-projecties.<br>[docs](docs/features/04_streaming.md) · [proof](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Checkpoints & sessies**<br>`MemorySaver` / `SqliteSaver` persisteren en isoleren snapshots per `thread_id`; `get_state` / `get_state_history`, thread kopiëren / verwijderen; Sqlite overleeft herstarts van processen; **generieke duck-typed serialisatie** (`TypeCodec` + `with_registered_types`) laat geregistreerde types (zoals Pydantic-berichtobjecten) naar schijf round-trippen — **geen pydantic-afhankelijkheid · gecontroleerde deserialisatie (alleen register-lookup · nooit importeert via paden)**.<br>[docs](docs/features/05_checkpointing.md) · [proof](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Time travel**<br>Speel elke historische snapshot opnieuw af; `update_state` herschrijft de status en splitst een nieuwe tijdlijn af zonder het origineel te vervuilen; `bulk_update_state` voor geordende superstep-ketens.<br>[docs](docs/features/06_time_travel.md) · [proof](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **Human-in-the-loop**<br>`interrupt(payload)` schorst een knooppunt en persisteert het; hervat van buitenaf met `Command(resume=value)`; statische breekpunten en resume-maps per id voor parallelle interrupts.<br>[docs](docs/features/07_hitl.md) · [proof](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Command-primitief**<br>Een knooppunt retourneert `Command(update=..., goto=...)` om de status bij te werken en in één stap te routeren; commandolijsten voor parallelle doelen; `Command(resume=...)` om te hervatten.<br>[docs](docs/features/08_command.md) · [proof](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Send-fan-out**<br>Bepaal paralleliteit tijdens de uitvoering: retourneer `Send` / `list[Send]` voor map-reduce en reduceer de resultaten; 5-sleutelbeschrijvingen van fan-out-taken zijn reconstrueerbaar uit trace- + tasks-streams.<br>[docs](docs/features/09_fanout.md) · [proof](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Subgraphs & lagen overschrijden**<br>Hergebruik een gecompileerde subgraph als bovenliggend knooppunt met gedeelde status; `get_graph(xray=True)` klapt hem uit; interrupts van kinderen borrelen op naar de bovenliggende graaf; `Command.PARENT` geeft de controle stroomopwaarts terug.<br>[docs](docs/features/10_subgraphs.md) · [proof](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **defer globale finalizer**<br>`add_node(..., defer=True)` wordt één keer uitgevoerd nadat de hele graaf tot rust is gekomen — voor samenvattings- / opruimings- / meldingsafsluitingen; werkt met fan-out en parallelle takken.<br>[docs](docs/features/11_defer.md) · [proof](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Node-beleid**<br>Zes `add_node`-sleutelwoorden: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[docs](docs/features/12_node_policies.md) · [proof](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Runtime-injectie & context**<br>Declareer `runtime: Runtime` om injectie te krijgen: `context` (duck-coerced door `context_schema`), `execution_info`, `store`, `stream_writer`; plus `get_store()` / `get_stream_writer()`.<br>[docs](docs/features/13_runtime_context.md) · [proof](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Store-geheugen op lange termijn**<br>Namespaced key-value-geheugen: `InMemoryStore` / `SqliteStore` met zoeken, batchbewerkingen en TTL; injecteer via `compile(store=...)` en gebruik `runtime.store` / `get_store()`.<br>[docs](docs/features/14_store.md) · [proof](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Async overal**<br>native asyncio-kern: `ainvoke` / `astream` / `astream_events`, asynchrone statusmethoden, asynchrone fan-out, afgedwongen time-outs met heartbeat, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[docs](docs/features/15_async.md) · [proof](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Observability**<br>Lokale trace- / span-opslag met `TraceQuery`; `invoke_model` / `invoke_tool` genereren OTel GenAI semconv-child-spans; `OtlpExporter` exporteert naar Langfuse / Phoenix / OpenLIT.<br>[docs](docs/features/16_observability.md) · [proof](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Grafvisualisatie**<br>`get_graph().draw_mermaid()` pure tekst, nul egress; `draw_mermaid_png()` echte lokale weergave (nul afhankelijkheden); `xray` klapt subgraphs uit; metadata- / defer- / breekpuntmarkeringen worden weergegeven.<br>[docs](docs/features/17_visualization.md) · [proof](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **JSON-graafuitwisseling**<br>Exporteer de graaf naar bewerkbare JSON die vriendelijk is voor editors (knooppunten / randen / voorwaardelijke labels / metadata) en bouw er weer een `StateGraph` van — het uitwisselingsprotocol voor IDE- / RPA-hulpmiddelen.<br>[docs](docs/features/18_json_exchange.md) · [proof](harness/demo/features/18_json_exchange.py) |

## Snelstart

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

Minimale graaf:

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

De volledige onboarding (status / voorwaardelijke routering / interrupt-resume / time travel / streaming / visualisatie / trace / async) staat in **[`docs/QuickStart.md`](docs/QuickStart.md)**.

## Ontwikkelaarsdocumentatie

| Document | Inhoud |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Projectoverzicht: positionering / drie beloften / gelaagde architectuur / functiekaart / drie scenario's / grenzen |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Snelstart: installatie → minimale graaf → status / routering / persistentie / time travel / streaming / async |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Ontwikkelgids voor Agent Loop |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Ontwikkelgids voor visuele RPA-hulpmiddelen |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Ontwikkelgids voor een visuele workflow-IDE |
| [`docs/features/`](docs/README.md) | 19 functiedocumenten (één-op-één met bewijsscripten en de `COMPAT.md`-functietabel) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Gedocumenteerde JSON-schema's: graafuitwisseling / eventstream / statusgeschiedenis / trace-query |

Documentatie is gewone Markdown die bedoeld is om direct te worden gelezen door mensen en AI-codeerassistenten (Claude Code / Codex / OpenCode / Cline …); ingangsindex op [`docs/README.md`](docs/README.md).

**Ontwerp en principes zijn volledig openbaar**: de repository bevat ook het projecthandvest, onderzoeksrapporten, de projectconstitutie en alle specificaties (`specs/`), plus de acceptatiescripts in `harness/demo/` en de 19 functiebewijsscripts in `harness/demo/features/`.
**Het gedistribueerde pakket is schoon**: freegraph op PyPI levert alleen `src/freegraph/`-code plus de benodigde metadata (README / LICENSE / pyproject.toml) — rapporten, prompts, documentatie en acceptatiescripts worden nooit `import`ed; een purity-gate controleert dit in de release-pipeline.

## Attributen voor observability

> Attribuutnamen volgen de OpenTelemetry GenAI-semantische conventies (Apache-2.0); standaard wordt alleen de onderstaande **minimale set** geschreven — inhoudsattributen (`gen_ai.input.messages` …) worden niet verzameld.

| Span-niveau | Geschreven attributen | Opmerkingen |
|---|---|---|
| Knooppunt | **lege mapping** | knooppuntidentiteit leeft in de velden `name` / `node` |
| Model | `gen_ai.operation.name` (altijd `chat`) · `gen_ai.request.model` (indien leesbaar) | bron van modelnaam: object `model_name` → `model`; weggelaten wanneer niet leesbaar |
| Tool | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (zelfs geschreven wanneer leeg) · `gen_ai.tool.call.id` (wanneer de aanroeper deze niet-leeg aanlevert) | naamformaat: `execute_tool <tool.name>` |
| Algemeen | `error.type` (alleen geschreven bij model- / toolfout; waarde `type(exc).__name__` / `_OTHER`) | knooppunt-spans schrijven nooit `error.type`, zelfs niet bij een fout |

> Naam van model-span: `chat <model>` (wanneer een leesbare modelnaam bestaat) of `chat`; naam van knooppunt-span = de interne naam van het knooppunt. Het verouderde `gen_ai.system` wordt niet geschreven; een toekomstige provider-identificatie zou uitsluitend `gen_ai.provider.name` gebruiken.

## OTLP-export (optionele `[otlp]`)

Installatie: `pip install "freegraph[otlp]"`. Exporteert freegraphs eigen `Span` als **standaard OTLP** naar een endpoint / exporter die **expliciet door de gebruiker wordt opgegeven**; standaard uitgeschakeld, geen standaard-endpoint, er worden geen omgevingsvariabelen gelezen, en exportfouten blokkeren nooit de uitvoering van de graaf.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` accepteert alleen `host:port` (geen URL-schema); `insecure=False` gebruikt standaard TLS.
- `headers` / `timeout` gelden alleen in de endpointmodus; de exportermode laat TLS / authenticatie over aan het gebruikersobject.
- `[otlp]` levert alleen de officiële gRPC-protocolimplementatie + OTel SDK; **geen** `certifi` / HTTP-exporter-metapakket.
- Drie backendvoorbeelden: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**Taakverdeling / overlap**: freegraph dekt **lokale runtimediagnostiek** (graafweergaven, statussnapshots, checkpoint / time travel, interactief debuggen); OpenLIT / Langfuse / Phoenix dekken **extern trace browsen / analyseren / evalueren / promptbeheer** — de overlap is **gelaagde complementariteit**, geen vervanging. **Drie voorbeelden naast elkaar; geen standaardaanbeveling.**

**Bekend verouderingsrisico**: OpenLIT's oude pad `openlit.io/docs` geeft 404; de actuele documentatie staat op `https://docs.openlit.io/latest/overview` (peildatum 2026-11-24). Wijzigingen in de OTel-backend-API / -versie kunnen voorbeelden ongeldig maken; de HTTP-exporter is een **afhankelijkheid aan gebruikerszijde** (de closure bevat `certifi` (MPL-2.0), dat geen deel is van freegraphs `[otlp]`); Phoenix is Elastic-2.0 ⇒ **alleen verbinden, nooit insluiten**.

## Runtimesemantiek & bekende grenzen

- **Retourwaarde van `invoke()`**: de sleutelset komt overeen met de set sleutels met waarden (waardeloze sleutels worden weggelaten, net als bij de upstream LangGraph) en is **veilig om terug te voeren** als invoer voor de volgende `invoke()`; type-lege waarden van reducer-sleutels (`[]` / `0`) blijven ongewijzigd behouden.
- **Persistentie**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` persisteren / isoleren / herstellen per `thread_id`; `get_state` / `get_state_history` / `update_state` drijven time travel en forks aan.
- **`SqliteSaver`-serialisatiegrens**: standaard puur JSON (nul third-party-afhankelijkheden; niet-serialiseerbare objecten ⇒ `TypeError` + nul writes); **generieke duck-typed serialisatie** (`TypeCodec` + `with_registered_types` · increment 2026-12-20) laat **expliciet geregistreerde** types (zoals Pydantic-v2-berichtobjecten) naar schijf round-trippen — geregistreerde types worden gecodeerd via een `{"__type_codec__": …}`-discriminerende wrapper en bij het lezen weer opgebouwd via de geregistreerde `type_id`; **de kant die leest moet dezelfde `type_id` registreren** (anders expliciete `ValueError`), **niet-geregistreerde objecten blijven ⇒ `TypeError` + nul writes**, en deserialisatie **consultert alleen het instantie-register (nooit import / eval via JSON-paden)**; orthogonaal ten opzichte van `with_allowlist`, en `MemorySaver` (deepcopy) blijft onaangetast. Zie de door-machines-leesbare regel van `SqliteSaver` in `COMPAT.md` en het increment-sectie `specs/b15f1-*`.
- **Langetermijngeheugen**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` / `AsyncSqliteStore`; knooppunten gebruiken ze via `Runtime.store` of `get_store()`.
- **Streaming**: `stream()` ondersteunt 7 modi; `version="v2"` gebruikt de uniforme envelope `{type, ns, data, ...}` (de values-modus draagt ook `interrupts`), elke modus draagt `run_id` / `thread_id`; `subgraphs=True` levert `(ns, event)` op; `stream_events()` retourneert een `GraphRunStream` (v3-projectie); **checkpoint-schrijfacties gebeuren alleen wanneer `stream_mode` `"checkpoints"` bevat** (gebruik `invoke` / `ainvoke` voor gezaghebbende persistentie).
- **Async overal**: `ainvoke` / `astream` / `astream_events` / asynchrone statusmethoden / asynchrone savers & stores; afgedwongen time-out (`NodeTimeoutError`) en heartbeat gelden alleen voor het async-pad (sync-grafen falen expliciet).
- **Visualisatie**: `draw_mermaid()`-tekst en `draw_mermaid_png()` echte lokale weergave zijn beide nul-egress; `get_graph(xray=True)` klapt subgraphs uit; de interactieve IDE-frontend valt buiten scope (alleen dataplane en hooks).

## Capaciteit → freegraph-indeling

> **freegraph is en blijft een gratis en open-source project (MIT) · nul third-party-runtime-afhankelijkheden · geen betaalniveaus en geen commercialisatie- of monetisatieplannen.**
> In de onderstaande tabel verwijst de kolom «LangGraph Platform» naar de mogelijkheden van een **commercieel product van een derde** (de diensten vereisen meestal een account/cloud) en is alleen opgenomen als vergelijkingreferentie, **niet gerelateerd aan freegraph**; de rechterkolom is freegraphs lokale afhandeling (alles gratis). De tabel weerspiegelt het projecthandvest §3.2 (peildatum **2026-11-01**) en wordt bij elke scopewijziging bijgewerkt.

| Capaciteit | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ buiten scope (territorium van evaluatieplatform) |
| Lokale visualisatie van de graafstructuur (mermaid) | ✅ | ✅ klaar (nul egress; ingebouwde SVG/PNG-kern, echte lokale `draw_mermaid_png`) |
| Lokale trace-opname / thread / traject | ✅ | ✅ klaar (lokale opslag) |
| Statussnapshots + checkpointgeschiedenis + time-travel | ✅ | ✅ klaar |
| Interactieve graph-runtime-IDE (interactieve node-/randweergave + live eventstream) | ✅ | ❌ buiten scope: geen interactieve IDE-frontend (alleen aanroepbare API's / eventstreams / gedocumenteerde schema's) |
| Lokale diagnostiek-**capaciteitslaag** voor graph-runtime (mermaid-weergaven + trace-query + replay-API, geen frontend-UI-code) | ✅ | ✅ klaar (v1-drieluik, capaciteitslaag eerst) |
| Deploymenthosting & schaling / Engine / Insights / Tuned Evaluators / Bulk-export | ✅ | ❌ nooit |
| Fleet / Sandboxes / LLM-Gateway (gratis maar met egress) | ✅ | ❌ nooit |

## Afhankelijkheden

**Nul afhankelijkheden bij de basisinstallatie** — `pip install freegraph` heeft lege `dependencies`; minimaal Python **3.11**. De **enige** optionele afhankelijkheid in de distributiemetadata is `[otlp]` (OTLP-gRPC-export, standaard niet geïnstalleerd):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Vier verdere optionele extra's (gestructureerd statusschema / checkpoint-serialisatie / observability-kern / PNG-rendering) hebben de licentie-voorvalidatie in de repository afgerond en worden bij v2.0 beoordeeld voor de distributiemetadata; **geen ervan is vereist door de kern**.

## Ontwikkeling & acceptatie

> **CI moet groen zijn vóór merge** — een multiplatformmatrix dekt de volledige testsuite en 10 kwaliteitsgates (scripts onder `harness/scripts/gates/`).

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

- Inventaris van functiebewijsscripts & notities bij het HTML-rapport: [`harness/demo/README.md`](harness/demo/README.md);
- handmatige acceptatierecords & bewijs: `harness/verification/`.

## API-compatibiliteitsmatrix

> De **enige bron van waarheid** voor de compatibiliteitsmatrix per symbool / per item staat in de root van de repository in [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> Deze README bevat **alleen** die verwijzing plus de tabel "Capaciteit → freegraph-indeling", en nooit een tweede volledige matrix.
>
> **Compatibiliteitsintentie is interoperabiliteit, geen affiliatie** — freegraph heeft geen affiliatie, autorisatie of partnerschap met LangChain / LangGraph / LangSmith en gebruikt geen van hun handelsmerken, logo's, merkkleuren of officiële teksten.
>
> `COMPAT.md` bevat ook: de **functietabel** (ontwikkelaarscapaciteit ↔ bewijsscript ↔ ontwikkelaarsdoc · 19 één-op-één-rijen), de v1-voltooiingsstatus & leveringsadministratie, de Q3-dekkingstabel, downstream-rijen, bewijs & bronnen, en onderhoudsregels.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
