# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · Graph-Runtime ohne Abhängigkeiten** — verwandeln Sie mehrstufige Abläufe, die unterbrochen werden, eine Genehmigung benötigen und erneut abgespielt werden müssen, in zuverlässige Graph-Programme.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · **Deutsch** · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Status**: Alle Funktionen von v1.0 sind geliefert; die Release-Reihe ist noch der Platzhalter `0.0.x` und wird diese Reihe mit der v1.0-Paketierung verlassen.

> **Unabhängige Implementierung**: freegraph ist eine unabhängige Implementierung und **kein Produkt von LangChain Inc.** — keine Verbindung, Autorisierung oder Partnerschaft mit LangChain / LangGraph / LangSmith. Diese Namen erscheinen nur zur Beschreibung des **API-Kompatibilitätsziels** (gleichnamige APIs erleichtern die Migration) und implizieren keine Verbindung; die Äquivalenzmatrix pro Symbol befindet sich in **`COMPAT.md`** im Repository-Stamm (einzige Quelle der Wahrheit).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Drei öffentliche Versprechen:

| Versprechen | Bedeutung |
|---|---|
| **Kein Konto** | kein Konto, API-Schlüssel oder Lizenzschlüssel erforderlich |
| **Kein Egress** | freegraph **selbst** initiiert niemals eine ausgehende Verbindung und blockiert niemals, dass Benutzercode online geht |
| **Keine Laufzeitabhängigkeiten von Drittanbietern** | die Basisinstallation zieht keine Pakete von Drittanbietern ein — nach `pip install freegraph` enthält site-packages nur freegraph |

## Warum freegraph

- **80 % des Werts liegen in der Laufzeit**: State-Reducer, bedingtes Routing, paralleles Fan-out, Untergraphen, Interrupt / Resume, Checkpoint-Persistenz, Time Travel, Wiederholung / Cache / Timeout auf Knotenebene, langfristiger Speicher Store und eine vollständige asynchrone Oberfläche — kein Zeichenwerkzeug, sondern ein unterbrechbarer, fortsetzbarer, beobachtbarer Ausführungskern für mehrstufige Abläufe.
- **Daten sind exportierbar und aufrufbar**: die Graphstruktur wird als Mermaid-Text / echtes lokales PNG / JSON-Austauschformat exportiert; Laufzeit-Ereignisströme und Traces werden an Drittplattformen exportiert (OTLP → Langfuse / Phoenix / OpenLIT); Zustandsverlaufs- und Trace-Abfrage-APIs bleiben Dritten überlassen, damit sie eigene IDE- / RPA-Werkzeuge bauen können.
- **Null Belastung**: null Laufzeitabhängigkeiten von Drittanbietern, null Egress, null Konto; Python ≥ 3.11, nur Standardbibliothek.

| Sie bauen… | freegraph bietet |
|---|---|
| Agent Loop | Nachrichtenzustand, Tool-Schleifen, menschliche Genehmigung, Sitzungsspeicher, Streaming-Ausgabe |
| RPA- / Automatisierungswerkzeuge | einen zuverlässigen Orchestrierungskern: Wiederholung / Timeout / Genehmigung / Fortsetzen ab Haltepunkt / Replay-Prüfung |
| Visuelle Workflow-IDE | Graphstruktur, Live-Ereignisströme, Zustandsverlauf, Trace-Abfrage-Hooks und ein JSON-Austauschformat |

## Architektur auf einen Blick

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

Entwickler importieren nur Fassadensymbole aus `freegraph.graph`; importieren Sie aus dem passenden Unterpaket, wenn Sie Datenklassen / Persistenz / Beobachtbarkeit / Rendering benötigen.

## 19 Kernfunktionen (einzeln illustriert)

> In empfohlener Reihenfolge präsentiert — **zuerst die zentrale Agent-Tool-Schleife**, dann die übrigen Laufzeitfunktionen. Jede Illustration wird vom eigenen lokalen Renderer von freegraph gezeichnet (derselbe SVG-/PNG-Kern · null Egress · null Abhängigkeiten von Drittanbietern); jede Funktion liefert ein ausführbares Nachweisskript, das einen HTML-Bericht erzeugt. Alle ausführen:
> `python harness/demo/features/run_all.py` → `harness/demo/features/out/INDEX.html` öffnen.
> Die Entwicklerdokumentation unter `docs/` ist derzeit auf Chinesisch verfasst; die ausführbaren Nachweise und die dokumentierten Schemas sind sprachneutral.

| Illustration | Funktion (Einführung + Doku + Nachweisskript) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Agent-Tool-Schleife**<br>Das zentrale Szenario: Der Modellknoten gibt bei Bedarf `tool_calls` aus, eine bedingte Kante leitet zum Tool-Knoten, der ein ToolMessage ausführt und zurückgibt, dann zurück zum Modell bis zur endgültigen Antwort; streamfähig, checkpointfähig und menschliche Genehmigung kann eingefügt werden.<br>[docs](docs/features/19_agent_loop.md) · [proof](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Graphaufbau & Validierung**<br>Deklarieren Sie Knoten, statische Kanten, bedingte Kanten, Multi-Source-Join-Kanten und Einzeiler-Syntax mit dem zum Upstream identischen `StateGraph`; die Validierung zur Erstellungszeit schlägt bei ungültiger Eingabe explizit fehl; nichts wird vor `compile()` ausgeführt.<br>[docs](docs/features/01_graph_building.md) · [proof](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **Zustand & Reducer**<br>TypedDict- / dataclass- / Duck-Schemas; `Annotated`-Reducer vs. Überschreiben einfacher Felder; eingebautes `MessagesState` + `add_messages` Anhängen / Ersetzen / Löschen nach Nachrichten-ID.<br>[docs](docs/features/02_state_reducers.md) · [proof](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Bedingtes Routing**<br>Den nächsten Schritt anhand des Laufzeitzustands wählen: Der Router sieht die frischen Schreibzugriffe des Quellknotens; `path_map` in drei Formen, `END` zurückgeben zum Stoppen, eine Sequenz für parallele Ziele in derselben Runde zurückgeben.<br>[docs](docs/features/03_conditional_routing.md) · [proof](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Streaming**<br>Sieben `stream_mode`s (values / updates / checkpoints / tasks / debug / messages / custom), der v2-Umschlag, `get_stream_writer()` für benutzerdefinierte Ereignisse innerhalb von Knoten und `stream_events()`-Projektionen.<br>[docs](docs/features/04_streaming.md) · [proof](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Checkpoints & Sitzungen**<br>`MemorySaver` / `SqliteSaver` persistieren und isolieren Snapshots pro `thread_id`; `get_state` / `get_state_history`, Kopieren / Löschen von Threads; Sqlite übersteht Prozessneustarts; **generische duck-typisierte Serialisierung** (`TypeCodec` + `with_registered_types`) lässt registrierte Typen (z. B. Pydantic-Nachrichtenobjekte) auf die Platte round-trippen — **keine pydantic-Abhängigkeit · kontrollierte Deserialisierung (nur Registry-Lookup · importiert niemals über Pfade)**.<br>[docs](docs/features/05_checkpointing.md) · [proof](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Time Travel**<br>Jeden historischen Snapshot erneut abspielen; `update_state` schreibt den Zustand um und gabelt eine neue Zeitachse ab, ohne das Original zu verunreinigen; `bulk_update_state` für geordnete Superstep-Ketten.<br>[docs](docs/features/06_time_travel.md) · [proof](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **Human-in-the-loop**<br>`interrupt(payload)` setzt einen Knoten aus und persistiert ihn; von außen mit `Command(resume=value)` fortsetzen; statische Haltepunkte und Resume-Maps pro ID für parallele Interrupts.<br>[docs](docs/features/07_hitl.md) · [proof](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Command-Primitiv**<br>Ein Knoten gibt `Command(update=..., goto=...)` zurück, um Zustand zu aktualisieren und in einem Schritt zu routen; Befehlslisten für parallele Ziele; `Command(resume=...)` zum Fortsetzen.<br>[docs](docs/features/08_command.md) · [proof](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Send-Fan-out**<br>Parallelität zur Laufzeit entscheiden: `Send` / `list[Send]` für Map-Reduce zurückgeben und die Ergebnisse reduzieren; 5-Schlüssel-Deskriptoren von Fan-out-Aufgaben sind aus Trace- + Tasks-Streams rekonstruierbar.<br>[docs](docs/features/09_fanout.md) · [proof](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Untergraphen & Schichtübergreifung**<br>Einen kompilierten Untergraphen als übergeordneten Knoten mit gemeinsamem Zustand wiederverwenden; `get_graph(xray=True)` expandiert ihn; Interrupts von Kindern blubbern zum übergeordneten Graphen hoch; `Command.PARENT` gibt die Kontrolle stromaufwärts zurück.<br>[docs](docs/features/10_subgraphs.md) · [proof](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **defer globaler Finalizer**<br>`add_node(..., defer=True)` läuft einmal, nachdem der gesamte Graph zur Ruhe gekommen ist — für Zusammenfassungs- / Aufräum- / Benachrichtigungsabschlüsse; funktioniert mit Fan-out und parallelen Zweigen.<br>[docs](docs/features/11_defer.md) · [proof](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Knotenrichtlinien**<br>Sechs `add_node`-Schlüsselwörter: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[docs](docs/features/12_node_policies.md) · [proof](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Laufzeitinjektion & Kontext**<br>`runtime: Runtime` deklarieren, um Injektion zu erhalten: `context` (durch `context_schema` duck-koerziert), `execution_info`, `store`, `stream_writer`; plus `get_store()` / `get_stream_writer()`.<br>[docs](docs/features/13_runtime_context.md) · [proof](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Store-Speicher für langfristige Erinnerung**<br>Namensraum-basierter Schlüssel-Wert-Speicher: `InMemoryStore` / `SqliteStore` mit Suche, Batch-Operationen und TTL; über `compile(store=...)` injizieren und `runtime.store` / `get_store()` verwenden.<br>[docs](docs/features/14_store.md) · [proof](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Async überall**<br>nativer asyncio-Kern: `ainvoke` / `astream` / `astream_events`, asynchrone Zustandsmethoden, asynchrones Fan-out, erzwungene Timeouts mit Heartbeat, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[docs](docs/features/15_async.md) · [proof](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Beobachtbarkeit**<br>Lokale Trace- / Span-Speicherung mit `TraceQuery`; `invoke_model` / `invoke_tool` erzeugen OTel-GenAI-Semconv-Child-Spans; `OtlpExporter` exportiert nach Langfuse / Phoenix / OpenLIT.<br>[docs](docs/features/16_observability.md) · [proof](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Graphvisualisierung**<br>`get_graph().draw_mermaid()` reiner Text, null Egress; `draw_mermaid_png()` echte lokale Darstellung (null Abhängigkeiten); `xray` expandiert Untergraphen; Metadaten- / defer-/ Haltepunkt-Marker werden gerendert.<br>[docs](docs/features/17_visualization.md) · [proof](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **JSON-Graphaustausch**<br>Den Graphen in ein editorfreundliches, bearbeitbares JSON exportieren (Knoten / Kanten / bedingte Beschriftungen / Metadaten) und daraus wieder einen `StateGraph` aufbauen — das Austauschprotokoll für IDE- / RPA-Werkzeuge.<br>[docs](docs/features/18_json_exchange.md) · [proof](harness/demo/features/18_json_exchange.py) |

## Schnellstart

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

Minimaler Graph:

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

Die vollständige Einführung (Zustand / bedingtes Routing / Interrupt-Resume / Time Travel / Streaming / Visualisierung / Trace / Async) befindet sich in **[`docs/QuickStart.md`](docs/QuickStart.md)**.

## Entwicklerdokumentation

| Dokument | Inhalt |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Projektübersicht: Positionierung / drei Versprechen / geschichtete Architektur / Funktionskarte / drei Szenarien / Grenzen |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Schnellstart: Installation → minimaler Graph → Zustand / Routing / Persistenz / Time Travel / Streaming / Async |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Entwicklungsleitfaden für Agent Loop |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Entwicklungsleitfaden für visuelle RPA-Werkzeuge |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Entwicklungsleitfaden für visuelle Workflow-IDE |
| [`docs/features/`](docs/README.md) | 19 Funktionsdokumentationen (eins zu eins mit Nachweisskripten und der `COMPAT.md`-Funktionstabelle) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Dokumentierte JSON-Schemas: Graphaustausch / Ereignisstrom / Zustandsverlauf / Trace-Abfrage |

Die Dokumentation besteht aus reinem Markdown, das für Menschen und KI-Programmierassistenten (Claude Code / Codex / OpenCode / Cline …) zum direkten Lesen gedacht ist; Einstiegsindex unter [`docs/README.md`](docs/README.md).

**Design und Prinzipien sind vollständig öffentlich**: Das Repository enthält außerdem die Projektcharta, Forschungsberichte, die Projektverfassung und alle Spezifikationen (`specs/`) sowie die Abnahmeskripte in `harness/demo/` und die 19 Funktionsnachweisskripte in `harness/demo/features/`.
**Das verteilte Paket ist sauber**: Das PyPI-Paket freegraph enthält nur `src/freegraph/`-Code plus die notwendigen Metadaten (README / LICENSE / pyproject.toml) — Berichte, Prompts, Dokumentation und Abnahmeskripte werden niemals `import`iert; ein Reinheits-Gate stellt dies in der Release-Pipeline sicher.

## Attribute der Beobachtbarkeit

> Die Attributnamen folgen den OpenTelemetry-GenAI-Semantikkonventionen (Apache-2.0); standardmäßig wird nur die untenstehende **Minimalmenge** geschrieben — Inhaltsattribute (`gen_ai.input.messages` …) werden nicht erfasst.

| Span-Ebene | Geschriebene Attribute | Hinweise |
|---|---|---|
| Knoten | **leeres Mapping** | Knotenidentität liegt in den Feldern `name` / `node` |
| Modell | `gen_ai.operation.name` (immer `chat`) · `gen_ai.request.model` (wenn lesbar) | Modellnamenquelle: Objekt `model_name` → `model`; weggelassen, wenn nicht lesbar |
| Tool | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (auch bei leerem Wert geschrieben) · `gen_ai.tool.call.id` (wenn der Aufrufer sie nicht leer bereitstellt) | Namensformat: `execute_tool <tool.name>` |
| Allgemein | `error.type` (nur bei Modell- / Toolfehler geschrieben; Wert `type(exc).__name__` / `_OTHER`) | Knoten-Spans schreiben niemals `error.type`, auch nicht bei Fehlern |

> Name des Modell-Spans: `chat <model>` (wenn ein lesbarer Modellname existiert) oder `chat`; Name des Knoten-Spans = der interne Name des Knotens. Das veraltete `gen_ai.system` wird nicht geschrieben; eine künftige Provider-Kennung würde ausschließlich `gen_ai.provider.name` verwenden.

## OTLP-Export (optionales `[otlp]`)

Installation: `pip install "freegraph[otlp]"`. Exportiert freegraphs eigenen `Span` als **Standard-OTLP** an einen Endpunkt / Exporter, der **vom Benutzer explizit bereitgestellt** wird; standardmäßig deaktiviert, kein Standardendpunkt, keine Umgebungsvariablen werden gelesen, und Exportfehler blockieren niemals die Graphausführung.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` akzeptiert nur `host:port` (kein URL-Schema); `insecure=False` ist standardmäßig TLS.
- `headers` / `timeout` gelten nur im Endpunktmodus; der Exporter-Modus überlässt TLS / Authentifizierung dem Benutzerobjekt.
- `[otlp]` liefert nur die offizielle gRPC-Protokollimplementierung + das OTel SDK; **kein** `certifi` / HTTP-Exporter-Metapaket.
- Drei Backend-Beispiele: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**Arbeitsteilung / Überschneidung**: freegraph deckt **lokale Laufzeitdiagnose** ab (Graphansichten, Zustandssnapshots, Checkpoint / Time Travel, interaktives Debugging); OpenLIT / Langfuse / Phoenix decken **externes Trace-Browsen / -Analysieren / -Evaluieren / Prompt-Management** ab — die Überschneidung ist **geschichtete Komplementarität**, kein Ersatz. **Drei Beispiele nebeneinander; keine Standardempfehlung.**

**Bekanntes Veraltungsrisiko**: OpenLITs alter Pfad `openlit.io/docs` liefert 404; die aktuellen Docs liegen unter `https://docs.openlit.io/latest/overview` (Stand 2026-11-24). Änderungen an OTel-Backend-API / -Version können Beispiele ungültig machen; der HTTP-Exporter ist eine **benutzerseitige Abhängigkeit** (sein Closure enthält `certifi` (MPL-2.0), das nicht Teil von freegraphs `[otlp]` ist); Phoenix ist Elastic-2.0 ⇒ **nur verbinden, niemals einbetten**.

## Laufzeitsemantik & bekannte Grenzen

- **Rückgabewert von `invoke()`**: Die Schlüsselmenge entspricht der Menge der Schlüssel mit Werten (wertlose Schlüssel werden weggelassen, genau wie beim Upstream LangGraph) und ist **sicher als Eingabe** für das nächste `invoke()` wiederverwendbar; typenleere Werte von Reducer-Schlüsseln (`[]` / `0`) bleiben unverändert erhalten.
- **Persistenz**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` persistieren / isolieren / stellen pro `thread_id` wieder her; `get_state` / `get_state_history` / `update_state` betreiben Time Travel und Abzweigungen.
- **`SqliteSaver`-Serialisierungsgrenze**: standardmäßig reines JSON (keine Third-Party-Abhängigkeiten; nicht serialisierbare Objekte ⇒ `TypeError` + Null Writes); **generische duck-typisierte Serialisierung** (`TypeCodec` + `with_registered_types` · Increment 2026-12-20) lässt **explizit registrierte** Typen (z. B. Pydantic-v2-Nachrichtenobjekte) auf die Platte round-trippen — registrierte Typen werden über einen `{"__type_codec__": …}`-Diskriminanten-Wrapper kodiert und beim Lesen anhand der registrierten `type_id` wiederhergestellt; **die lesende Seite muss dieselbe `type_id` registrieren** (sonst explizites `ValueError`), **nicht registrierte Objekte weiterhin ⇒ `TypeError` + Null Writes**, und die Deserialisierung **befragt nur die Instanz-Registry (niemals Import / Eval über JSON-Pfade)**; orthogonal zu `with_allowlist`, und `MemorySaver` (deepcopy) bleibt unberührt. Siehe die `SqliteSaver`-maschinenlesbare Zeile in `COMPAT.md` und den Increment-Abschnitt `specs/b15f1-*`.
- **Langfristiger Speicher**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` / `AsyncSqliteStore`; Knoten verwenden sie über `Runtime.store` oder `get_store()`.
- **Streaming**: `stream()` unterstützt 7 Modi; `version="v2"` verwendet den einheitlichen Umschlag `{type, ns, data, ...}` (der values-Modus trägt auch `interrupts`), jeder Modus trägt `run_id` / `thread_id`; `subgraphs=True` liefert `(ns, event)`; `stream_events()` gibt einen `GraphRunStream` zurück (v3-Projektion); **Checkpoint-Schreibvorgänge erfolgen nur, wenn `stream_mode` `"checkpoints"` enthält** (für verbindliche Persistenz `invoke` / `ainvoke` verwenden).
- **Async überall**: `ainvoke` / `astream` / `astream_events` / asynchrone Zustandsmethoden / asynchrone Saver & Stores; erzwungener Timeout (`NodeTimeoutError`) und Heartbeat gelten nur für den asynchronen Pfad (synchrone Graphen schlagen explizit fehl).
- **Visualisierung**: `draw_mermaid()`-Text und `draw_mermaid_png()`-Echtrendering lokal sind beide null-Egress; `get_graph(xray=True)` expandiert Untergraphen; das interaktive IDE-Frontend liegt außerhalb des Geltungsbereichs (nur Datenebene und Hooks).

## Fähigkeit → freegraph-Einordnung

> **freegraph ist und bleibt ein freies Open-Source-Projekt (MIT) · keine Third-Party-Laufzeitabhängigkeiten · keine Preisklassen, keine Kommerzialisierungs- oder Monetarisierungspläne.**
> Die Spalte „LangGraph Platform" in der Tabelle unten bezeichnet die Fähigkeiten eines **Drittanbieter-Produkts** (seine Dienste erfordern üblicherweise Konto/Cloud) und dient nur als Vergleichsreferenz – **unabhängig von freegraph**; die rechte Spalte ist freegraphs lokale Handhabung (alles kostenlos). Die Tabelle spiegelt die Projektcharta §3.2 (Stand **2026-11-01**) und wird bei jeder Umfangsänderung aktualisiert.

| Fähigkeit | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ außerhalb des Geltungsbereichs (Territorium der Evaluierungsplattform) |
| Lokale Visualisierung der Graphstruktur (mermaid) | ✅ | ✅ erledigt (null Egress; eingebauter SVG/PNG-Kern, echtes lokales `draw_mermaid_png`) |
| Lokale Trace-Aufzeichnung / Thread / Trajektorie | ✅ | ✅ erledigt (lokaler Speicher) |
| Zustandssnapshots + Checkpoint-Verlauf + Time-Travel | ✅ | ✅ erledigt |
| Interaktives Graph-Runtime-IDE (interaktive Knoten-/Kantenansicht + Live-Ereignisstrom) | ✅ | ❌ außerhalb des Geltungsbereichs: kein interaktives IDE-Frontend (nur aufrufbare APIs / Ereignisströme / dokumentierte Schemas) |
| Lokale Graph-Runtime-Diagnose-**Funktionsschicht** (mermaid-Ansichten + Trace-Abfrage + Replay-API, kein Frontend-UI-Code) | ✅ | ✅ erledigt (v1-Dreierpäckchen, Funktionsschicht zuerst) |
| Bereitstellungs-Hosting & Skalierung / Engine / Insights / Tuned Evaluators / Bulk-Export | ✅ | ❌ niemals |
| Fleet / Sandboxes / LLM-Gateway (kostenlos, aber mit Egress) | ✅ | ❌ niemals |

## Abhängigkeiten

**Keine Abhängigkeiten bei der Basisinstallation** — `pip install freegraph` hat leere `dependencies`; minimales Python **3.11**. Die **einzige** optionale Abhängigkeit in den Verteilungsmetadaten ist `[otlp]` (OTLP-gRPC-Export, standardmäßig nicht installiert):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Vier weitere optionale Extras (strukturiertes Zustandsschema / Checkpoint-Serialisierung / Beobachtbarkeitskern / PNG-Rendering) haben die Lizenzvorprüfung im Repository abgeschlossen und werden bei v2.0 für die Verteilungsmetadaten bewertet; **keines von ihnen wird vom Kern benötigt**.

## Entwicklung & Abnahme

> **CI muss vor dem Merge grün sein** — eine Multi-Plattform-Matrix deckt die vollständige Testsuite und 10 Qualitätsgates ab (Skripte unter `harness/scripts/gates/`).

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

- Inventar der Funktionsnachweisskripte & Hinweise zum HTML-Bericht: [`harness/demo/README.md`](harness/demo/README.md);
- manuelle Abnahmeaufzeichnungen & Nachweise: `harness/verification/`.

## API-Kompatibilitätsmatrix

> Die **einzige Quelle der Wahrheit** für die Kompatibilitätsmatrix pro Symbol / pro Eintrag liegt im Repository-Stamm in [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> Diese README enthält **nur** diesen Verweis plus die Tabelle „Fähigkeit → freegraph-Einordnung“ und niemals eine zweite vollständige Matrix.
>
> **Kompatibilitätsabsicht ist Interoperabilität, keine Verbindung** — freegraph hat keine Verbindung, Autorisierung oder Partnerschaft mit LangChain / LangGraph / LangSmith und verwendet keine deren Marken, Logos, Markenfarben oder offiziellen Texte.
>
> `COMPAT.md` enthält außerdem: die **Funktionstabelle** (Entwicklerfähigkeit ↔ Nachweisskript ↔ Entwicklerdoku · 19 eins-zu-eins-Zeilen), den v1-Abschlussstatus & Liefernachweis, die Q3-Abdeckungstabelle, Downstream-Zeilen, Nachweise & Quellen sowie Wartungsregeln.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
