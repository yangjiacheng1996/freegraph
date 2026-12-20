# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · beroendefri grafkörmotor** — förvandla flerstegsflöden som avbryts, kräver godkännande och måste spelas upp igen till pålitliga grafprogram.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · **Svenska** · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Status**: alla v1.0-funktioner är levererade; versionslinjen är fortfarande
> platshållaren `0.0.x` och lämnar den linjen vid v1.0-packning.

> **Oberoende implementation**: freegraph är en oberoende implementation och **inte en
> LangChain Inc.-produkt** — ingen anknytning, auktorisation eller partnerskap med LangChain /
> LangGraph / LangSmith. Dessa namn förekommer endast för att beskriva **målet för API-kompatibilitet**
> (API:er med samma namn underlättar migrering) och innebär ingen anknytning; matrisen över
> ekvivalens per symbol finns i **`COMPAT.md`** i repots rot (en enda sanningskälla).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Tre offentliga löften:

| Löfte | Betydelse |
|---|---|
| **Noll konto** | inget konto, ingen API-nyckel eller licensnyckel krävs |
| **Noll utgående trafik** | freegraph **självt** initierar aldrig någon utgående anslutning och blockerar aldrig användarkod från att gå ut på nätet |
| **Noll tredjepartsberoenden i körtid** | basinstallationen drar inte in några tredjepartspaket — efter `pip install freegraph` innehåller site-packages endast freegraph |

## Varför freegraph

- **80 % av värdet är körtiden**: tillståndsreducerare, betingad routning, parallell fanout,
  underdiagram, avbrott / återupptagning, kontrollpunktspersistens, tidsresor, återförsök / cache /
  tidsgräns på nodnivå, Store för långtidsminne och en fullständig asynkron yta — inte ett rityverktyg,
  utan en kärna för körning av flerstegsflöden som kan avbrytas, återupptas och observeras.
- **Data är exporterbara och anropbara**: grafstrukturen exporteras till mermaid-text / riktig lokal PNG /
  ett JSON-utbytesformat; körningens händelseströmmar och spår exporteras till tredjepartsplattformar
  (OTLP → Langfuse / Phoenix / OpenLIT); API:er för tillståndshistorik och spårfrågor lämnas till
  tredjeparter så att de kan bygga sina egna IDE- / RPA-verktyg.
- **Noll belastning**: noll tredjepartsberoenden i körtid, noll utgående trafik, noll konto;
  Python ≥ 3.11, endast standardbiblioteket.

| Du bygger… | freegraph erbjuder |
|---|---|
| Agent Loop | meddelandetillstånd, verktygsslingor, mänskligt godkännande, sessionsminne, strömmande utdata |
| RPA / automatiseringsverktyg | en pålitlig orkestreringskärna: återförsök / tidsgräns / godkännande / återupptagning från brytpunkt / granskningsspårning |
| Visuell workflow-IDE | grafstruktur, direkta händelseströmmar, tillståndshistorik, frågekrokar för spår och ett JSON-utbytesformat |

## Överblick över arkitekturen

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

Utvecklare importerar endast fasadssymboler från `freegraph.graph`; importera från motsvarande
underpaket när du behöver dataklasser / persistens / observerbarhet / rendering.

## 19 kärnfunktioner (illustrerade en och en)

> Presenteras i rekommenderad ordning — **Agent-verktygsslingan som huvudnummer först**, därefter
> återstående körningsfunktioner. Varje illustration ritas av freegraphs egen lokala renderare
> (samma SVG-/PNG-kärna · noll utgående trafik · noll tredjepartsberoenden); varje funktion
> levereras med ett körbart bevis skript som genererar en HTML-rapport. Kör dem alla:
> `python harness/demo/features/run_all.py` → öppna `harness/demo/features/out/INDEX.html`.
> Utvecklardokumentationen under `docs/` är för närvarande skriven på kinesiska; de körbara
> bevisen och de dokumenterade schemana är språkoberoende.

| Illustration | Funktion (intro + dokumentation + bevis skript) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Agent-verktygsslinga**<br>Huvudscenariot: modellnoden skickar `tool_calls` vid behov, en betingad kant dirigerar till verktygsnoden som kör och returnerar ett ToolMessage, därefter tillbaka till modellen tills det slutliga svaret; strömningsbar, kontrollpunktsbar och mänskligt godkännande kan läggas in.<br>[dok](docs/features/19_agent_loop.md) · [bevis](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Grafbyggande och validering**<br>Deklarera noder, statiska kanter, betingade kanter, sammanfogningskanter med flera källor och enradigt syntaktiskt socker med den uppströmsidentiska `StateGraph`; validering vid byggtid misslyckas uttryckligen vid ogiltig indata; ingenting körs före `compile()`.<br>[dok](docs/features/01_graph_building.md) · [bevis](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **Tillstånd och reducerare**<br>TypedDict- / dataclass- / duck-scheman; `Annotated`-reducerare kontra överskrivning av vanliga fält; inbyggda `MessagesState` + `add_messages` för att lägga till / ersätta / ta bort via meddelande-id.<br>[dok](docs/features/02_state_reducers.md) · [bevis](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Betingad routning**<br>Välj nästa steg utifrån körtidstillståndet: routern ser källnodens nya skrivningar; `path_map` i tre former, returnera `END` för att stoppa, returnera en sekvens för parallella mål i samma omgång.<br>[dok](docs/features/03_conditional_routing.md) · [bevis](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Strömning**<br>Sju `stream_mode`:er (values / updates / checkpoints / tasks / debug / messages / custom), v2-kuvertet, `get_stream_writer()` för anpassade händelser i noder och `stream_events()`-projektioner.<br>[dok](docs/features/04_streaming.md) · [bevis](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Kontrollpunkter och sessioner**<br>`MemorySaver` / `SqliteSaver` bevarar och isolerar ögonblicksbilder per `thread_id`; `get_state` / `get_state_history`, kopiera / ta bort tråd; Sqlite överlever omstarter av processen; **generisk duck-typed serialisering** (`TypeCodec` + `with_registered_types`) låter registrerade typer (t.ex. Pydantic-meddelandeobjekt) åka till och från disk — **ingen pydantic-beroende · kontrollerad avserialisering (endast register-lookup · importerar aldrig via sökvägar)**.<br>[dok](docs/features/05_checkpointing.md) · [bevis](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Tidsresor**<br>Spela upp valfri historisk ögonblicksbild; `update_state` skriver om tillståndet och skapar en ny tidslinje utan att förorena originalet; `bulk_update_state` för ordnade superstegskedjor.<br>[dok](docs/features/06_time_travel.md) · [bevis](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **Människa i loopen**<br>`interrupt(payload)` pausar en nod och bevarar den; återuppta utifrån med `Command(resume=value)`; statiska brytpunkter och återupptagningskartor per id för parallella avbrott.<br>[dok](docs/features/07_hitl.md) · [bevis](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Kommandoprimitiv**<br>En nod returnerar `Command(update=..., goto=...)` för att uppdatera tillståndet och routa i ett steg; kommandolistor för parallella mål; `Command(resume=...)` för att återuppta.<br>[dok](docs/features/08_command.md) · [bevis](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Send-fanout**<br>Bestäm parallellitet vid körning: returnera `Send` / `list[Send]` för map-reduce och reducera resultaten; fanout-uppgifters descriptor med 5 nycklar kan rekonstrueras från trace + tasks-strömmarna.<br>[dok](docs/features/09_fanout.md) · [bevis](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Underdiagram och korsning av lager**<br>Återanvänd ett kompilerat underdiagram som en överordnad nod med delat tillstånd; `get_graph(xray=True)` expanderar det; barnavbrott bubblar upp till föräldern; `Command.PARENT` returnerar kontrollen uppströms.<br>[dok](docs/features/10_subgraphs.md) · [bevis](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **Global defer-slutbehandlare**<br>`add_node(..., defer=True)` körs en gång efter att hela grafen har tystnat — för sammanfatta / städa upp / avisera-avslut; fungerar med fanout och parallella grenar.<br>[dok](docs/features/11_defer.md) · [bevis](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Nodpolicyer**<br>Sex nyckelord för `add_node`: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[dok](docs/features/12_node_policies.md) · [bevis](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Körningsinjektion och kontext**<br>Deklarera `runtime: Runtime` för att få injektion: `context` (duck-tvingad av `context_schema`), `execution_info`, `store`, `stream_writer`; samt `get_store()` / `get_stream_writer()`.<br>[dok](docs/features/13_runtime_context.md) · [bevis](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Store för långtidsminne**<br>Nyckel-värde-minne med namnområden: `InMemoryStore` / `SqliteStore` med sökning, batchoperationer och TTL; injicera via `compile(store=...)` och använd `runtime.store` / `get_store()`.<br>[dok](docs/features/14_store.md) · [bevis](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Asynkront överallt**<br>Inbyggd asyncio-kärna: `ainvoke` / `astream` / `astream_events`, asynkrona tillståndsmetoder, asynkron fanout, tillämpade tidsgränser med hjärtslag, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[dok](docs/features/15_async.md) · [bevis](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Observerbarhet**<br>Lokal lagring av spår / spans med `TraceQuery`; `invoke_model` / `invoke_tool` avger underordnade OTel GenAI semconv-spans; `OtlpExporter` exporterar till Langfuse / Phoenix / OpenLIT.<br>[dok](docs/features/16_observability.md) · [bevis](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Grafvisualisering**<br>`get_graph().draw_mermaid()` ren text, noll utgående trafik; `draw_mermaid_png()` riktig lokal rendering (noll beroenden); `xray` expanderar underdiagram; metadata / defer / brytpunktsmarkörer renderas.<br>[dok](docs/features/17_visualization.md) · [bevis](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **JSON-grafutbyte**<br>Exportera grafen till redigerbar JSON anpassad för redigerare (noder / kanter / betingade etiketter / metadata) och bygg upp en `StateGraph` igen från den — utbytesprotokollet för IDE- / RPA-verktyg.<br>[dok](docs/features/18_json_exchange.md) · [bevis](harness/demo/features/18_json_exchange.py) |

## Snabbstart

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

Minsta graf:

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

Fullständig introduktion (tillstånd / betingad routning / avbrott-återupptagning / tidsresor /
strömning / visualisering / spår / asynkront) finns i **[`docs/QuickStart.md`](docs/QuickStart.md)**.

## Utvecklardokumentation

| Dok | Innehåll |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Projektöversikt: positionering / tre löften / lagerarkitektur / funktionskarta / tre scenarier / gränser |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Snabbstart: installera → minsta graf → tillstånd / routning / persistens / tidsresor / strömning / asynkront |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Utvecklingsguide för Agent Loop |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Utvecklingsguide för visuella RPA-verktyg |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Utvecklingsguide för visuell workflow-IDE |
| [`docs/features/`](docs/README.md) | 19 funktionsdokument (ett-till-ett med bevis skript och funktionstabellen i `COMPAT.md`) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Dokumenterade JSON-scheman: grafutbyte / händelseström / tillståndshistorik / spårfrågor |

Dokumentationen är ren Markdown avsedd att läsas direkt av människor och AI-kodassistenter (Claude Code /
Codex / OpenCode / Cline …); ingångsindex finns i [`docs/README.md`](docs/README.md).

**Design och principer är helt offentliga**: repot innehåller även projektstadgan, forskningsrapporter,
projektkonstitutionen och alla specifikationer (`specs/`), samt acceptansskripten i `harness/demo/`
och de 19 funktionsbevis skripten i `harness/demo/features/`.
**Det distribuerade paketet är rent**: freegraph på PyPI levererar endast koden i `src/freegraph/` plus
nödvändig metadata (README / LICENSE / pyproject.toml) — rapporter, prompter, dokumentation och
acceptansskript blir aldrig `import`erade; en renhetsgrind bekräftar detta i utgivningspipelinen.

## Attribut för observerbarhet

> Attributnamnen följer OpenTelemetry GenAIs semantiska konventioner (Apache-2.0); som standard
> skrivs endast den **minimala uppsättningen** nedan — innehållsattribut (`gen_ai.input.messages` …)
> samlas inte in.

| Span-nivå | Skrivna attribut | Anteckningar |
|---|---|---|
| Nod | **tom mappning** | nodidentiteten finns i fälten `name` / `node` |
| Modell | `gen_ai.operation.name` (alltid `chat`) · `gen_ai.request.model` (när läsbart) | källa för modellnamn: objektet `model_name` → `model`; utelämnas när det inte går att läsa |
| Verktyg | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (skrivs även när den är tom) · `gen_ai.tool.call.id` (när anroparen anger den icke-tom) | namnformat: `execute_tool <tool.name>` |
| Gemensam | `error.type` (skrivs endast vid modell- / verktygsfel; värde `type(exc).__name__` / `_OTHER`) | nodspans skriver aldrig `error.type`, inte ens vid fel |

> Modellspans namn: `chat <model>` (när ett läsbart modellnamn finns) eller `chat`; nodspans namn =
> nodens interna namn. Den föråldrade `gen_ai.system` skrivs inte; en framtida leverantörsidentifierare
> skulle endast använda `gen_ai.provider.name`.

## OTLP-export (valfritt `[otlp]`)

Installation: `pip install "freegraph[otlp]"`. Exporterar freegraphs egen `Span` som **standard-OTLP**
till en slutpunkt / exportör **som uttryckligen tillhandahålls av användaren**; inaktiverat som standard,
ingen standardslutpunkt, inga miljövariabler läses, och exportfel blockerar aldrig grafkörning.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` accepterar endast `host:port` (inget URL-schema); `insecure=False` använder TLS som standard.
- `headers` / `timeout` gäller endast slutpunktsläge; exportörsläget lämnar TLS / autentisering till användarobjektet.
- `[otlp]` levererar endast den officiella gRPC-protokollimplementationen + OTel SDK; **inget** `certifi` / HTTP-exportörmetapaket.
- Tre backend-exempel: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**Arbetsfördelning / överlappning**: freegraph täcker **lokal körtidsdiagnostik** (grafvyer,
tillståndsögonblicksbilder, kontrollpunkt / tidsresor, interaktiv felsökning); OpenLIT / Langfuse / Phoenix
täcker **extern spårbläddring / analys / utvärdering / prompt-hantering** — överlappningen är **skiktad
komplementaritet**, inte ersättning. **Tre exempel sida vid sida; ingen standardrekommendation.**

**Känd risk för inaktuell information**: OpenLITs gamla sökväg `openlit.io/docs` ger 404; den aktuella
dokumentationen finns på `https://docs.openlit.io/latest/overview` (per 2026-11-24). Ändringar i OTel-backends
API / version kan göra exemplen ogiltiga; HTTP-exportören är ett **beroende på användarsidan** (dess
beroendekedja inkluderar `certifi` (MPL-2.0), som inte ingår i freegraphs `[otlp]`); Phoenix är Elastic-2.0 ⇒
**anslut bara, bädda aldrig in**.

## Körtidssemantik och kända gränser

- **`invoke()`-returvärde**: nyckeluppsättningen är lika med uppsättningen nycklar med värden (värlösa
  nycklar utelämnas, precis som i uppströms LangGraph) och är **säker att skicka tillbaka** som nästa
  `invoke()`-indata; typ-tomma värden för reducerarnycklar (`[]` / `0`) bevaras som de är.
- **Persistens**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` bevarar / isolerar / återställer
  per `thread_id`; `get_state` / `get_state_history` / `update_state` driver tidsresor och förgreningar.
- **`SqliteSaver`-serialiseringsgräns**: ren JSON som standard (noll third-party-beroenden; icke-serialiserbara object ⇒ `TypeError` + noll writes); **generisk duck-typed serialisering** (`TypeCodec` + `with_registered_types` · increment 2026-12-20) låter **uttryckligen registrerade** typer (t.ex. Pydantic v2-meddelandeobjekt) åka till och från disk — registrerade typer kodas via en `{"__type_codec__": …}`-diskriminerande wrapper och återuppbyggs vid läsning via den registrerade `type_id`; **lässidan måste registrera samma `type_id`** (annars uttryckligt `ValueError`), **oregistrerade object förblir ⇒ `TypeError` + noll writes**, och avserialisering **konsulterar bara instansregistret (importerar / evaluerar aldrig via JSON-sökvägar)**; ortogonal mot `with_allowlist`, och `MemorySaver` (deepcopy) påverkas inte. Se `SqliteSaver`-maskinläsbara raden i `COMPAT.md` och increment-sektionen `specs/b15f1-*`.
- **Långtidsminne**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`; noder använder dem via `Runtime.store` eller `get_store()`.
- **Strömning**: `stream()` stöder 7 lägen; `version="v2"` använder det enhetliga kuvertet
  `{type, ns, data, ...}` (values-läget bär också `interrupts`), varje läge bär
  `run_id` / `thread_id`; `subgraphs=True` ger `(ns, event)`; `stream_events()` returnerar en
  `GraphRunStream` (v3-projektion); **kontrollpunktskrivningar sker endast när `stream_mode` innehåller
  `"checkpoints"`** (använd `invoke` / `ainvoke` för auktoritativ persistens).
- **Asynkront överallt**: `ainvoke` / `astream` / `astream_events` / asynkrona tillståndsmetoder /
  asynkrona savers och stores; påtvingad tidsgräns (`NodeTimeoutError`) och hjärtslag finns endast på
  den asynkrona vägen (synkrona grafer misslyckas uttryckligen).
- **Visualisering**: `draw_mermaid()` i text och `draw_mermaid_png()` som riktig lokal rendering är båda
  utan utgående trafik; `get_graph(xray=True)` expanderar underdiagram; den interaktiva IDE-fronten ligger
  utanför omfånget (endast dataplan och krokar).

## Förmåga → freegraphs hållning

> **freegraph är och förblir ett gratis och öppet projekt (MIT) · noll third-party-beroenden vid körning · inga betalnivåer och inga kommersialiserings- eller monetiseringsplaner.**
> I tabellen nedan hänvisar kolumnen «LangGraph Platform» till förmågorna hos en **kommersiell tredjepartsprodukt** (dess tjänster kräver vanligtvis konto/moln) och tas med endast som jämförelsereferens, **inte relaterad till freegraph**; den högra kolumnen är freegraphs lokala hantering (allt gratis). Tabellen återspeglar projektstadgan §3.2 (per **2026-11-01**) och uppdateras vid varje omfångsändring.

| Förmåga | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ utanför omfånget (utvärderingsplattformarnas område) |
| Lokal visualisering av grafstruktur (mermaid) | ✅ | ✅ klart (noll utgående trafik; inbyggd SVG-/PNG-kärna, riktig lokal `draw_mermaid_png`) |
| Lokal spårinspelning / tråd / bana | ✅ | ✅ klart (lokal lagring) |
| Tillståndsögonblicksbilder + kontrollpunktshistorik + tidsresor | ✅ | ✅ klart |
| Interaktiv IDE för grafkörning (interaktiv nod-/kantvy + direkt händelseström) | ✅ | ❌ utanför omfånget: ingen interaktiv IDE-front (endast anropbara API:er / händelseströmmar / dokumenterade scheman) |
| **Kapabilitetslager** för lokal grafkörtidsdiagnostik (mermaid-vyer + spårfrågor + uppspelnings-API, ingen frontend-kod) | ✅ | ✅ klart (v1-trippeln, kapabilitetslagret först) |
| Distributionshosting och skalning / Engine / Insights / Tuned Evaluators / massiv export | ✅ | ❌ aldrig |
| Fleet / Sandboxes / LLM Gateway (gratis men genererar utgående trafik) | ✅ | ❌ aldrig |

## Beroenden

**Noll beroenden i basinstallationen** — `pip install freegraph` har tomma `dependencies`; minsta
Python-version **3.11**. Det **enda** valfria beroendet i distributionsmetadatan är `[otlp]`
(OTLP gRPC-export, installeras inte som standard):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Ytterligare fyra valfria tillägg (strukturerat tillståndsschema / serialisering av kontrollpunkter /
> observerbarhetskärna / PNG-rendering) har slutfört förhandsvalidering av licens i repot och kommer
> att utvärderas för distributionsmetadatan i v2.0; **inget av dem krävs av kärnan**.

## Utveckling och acceptans

> **CI måste vara grön innan sammanslagning** — en flerplattformsmatris täcker hela testsviten och 10
> kvalitetsgrindar (skript under `harness/scripts/gates/`).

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

- Förteckning över funktionsbevis skript och anteckningar om HTML-rapporten: [`harness/demo/README.md`](harness/demo/README.md);
- manuella acceptansprotokoll och bevis: `harness/verification/`.

## API-kompatibilitetsmatris

> Matrisen med **en enda sanningskälla** per symbol / per post för kompatibilitet finns i repots rot
> i [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> Denna README behåller **endast** den hänvisningen plus tabellen "Förmåga → freegraphs hållning", och
> aldrig en andra fullständig matris.
>
> **Kompatibilitetsavsikten är interoperabilitet, inte anknytning** — freegraph har ingen anknytning,
> auktorisation eller partnerskap med LangChain / LangGraph / LangSmith och använder inga av deras
> varumärken, logotyper, varumärkesfärger eller officiella texter.
>
> `COMPAT.md` innehåller också: **funktionstabellen** (utvecklarkapabilitet ↔ bevis skript ↔ utvecklardok ·
> 19 rader ett-till-ett), v1:s slutförandestatus och leveransliggare, Q3-täckningstabellen,
> nedströmsrader, bevis och källor samt underhållsregler.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
