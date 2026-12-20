# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · środowisko uruchomieniowe grafów bez zależności** — zamieniaj wieloetapowe przepływy, które się przerywają, wymagają zatwierdzenia i muszą być odtwarzane, w niezawodne programy grafowe.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · **Polski** · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Status**: wszystkie możliwości v1.0 zostały dostarczone; linia wydań nadal jest
> zastępczą linią `0.0.x` i opuści ją przy pakowaniu v1.0.

> **Niezależna implementacja**: freegraph jest niezależną implementacją i **nie jest
> produktem LangChain Inc.** — nie ma powiązań, autoryzacji ani partnerstwa z LangChain /
> LangGraph / LangSmith. Te nazwy pojawiają się wyłącznie w celu opisania **docelowej
> zgodności API** (API o tych samych nazwach ułatwiają migrację) i nie implikują powiązań;
> macierz równoważności poszczególnych symboli znajduje się w **`COMPAT.md`** w katalogu
> głównym repozytorium (jedno źródło prawdy).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Trzy publiczne obietnice:

| Obietnica | Znaczenie |
|---|---|
| **Zero konta** | konto, klucz API ani klucz licencyjny nie są wymagane |
| **Zero ruchu wychodzącego** | sam freegraph **nigdy** nie inicjuje połączeń wychodzących i nigdy nie blokuje kodu użytkownika przed dostępem do sieci |
| **Zero zależności środowiskowych od firm trzecich** | podstawowa instalacja nie pobiera żadnych pakietów firm trzecich — po `pip install freegraph` w site-packages znajduje się wyłącznie freegraph |

## Dlaczego freegraph

- **80% wartości to środowisko uruchomieniowe**: reduktory stanu, routing warunkowy, równoległe
  rozgałęzianie, podgrafy, przerwanie / wznowienie, utrwalanie punktów kontrolnych, podróż w czasie,
  ponawianie / buforowanie / limity czasu na poziomie węzłów, pamięć długotrwała Store i pełna
  powierzchnia asynchroniczna — nie narzędzie do rysowania, lecz przerywalne, wznawialne i obserwowalne
  jądro wykonawcze dla wieloetapowych przepływów.
- **Dane można eksportować i wywoływać**: struktura grafu eksportuje się do tekstu mermaid / prawdziwego
  lokalnego PNG / formatu wymiany JSON; strumienie zdarzeń środowiska uruchomieniowego i ślady eksportują
  się do platform firm trzecich (OTLP → Langfuse / Phoenix / OpenLIT); API historii stanów i zapytań
  o ślady pozostawiono firmom trzecim do budowy własnych narzędzi IDE / RPA.
- **Zero obciążenia**: zero zależności środowiskowych od firm trzecich, zero ruchu wychodzącego, zero kont;
  Python ≥ 3.11, wyłącznie biblioteka standardowa.

| Co budujesz… | Co zapewnia freegraph |
|---|---|
| Agent Loop | stan wiadomości, pętle narzędzi, zatwierdzanie przez człowieka, pamięć sesji, wyjście strumieniowe |
| RPA / narzędzia automatyzacji | niezawodne jądro orkiestracji: ponawianie / limit czasu / zatwierdzanie / wznowienie od punktu przerwania / audyt odtwarzania |
| Wizualne IDE przepływów pracy | strukturę grafu, strumienie zdarzeń na żywo, historię stanów, hooki zapytań o ślady i format wymiany JSON |

## Architektura w skrócie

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

Programiści importują symbole fasady wyłącznie z `freegraph.graph`; importuj z odpowiedniego
podpakietu, gdy potrzebujesz klas danych / utrwalania / obserwowalności / renderowania.

## 19 kluczowych funkcji (każda z ilustracją)

> Przedstawiono w zalecanej kolejności — **najpierw główna pętla narzędzi agenta**, potem pozostałe
> możliwości środowiska uruchomieniowego. Każda ilustracja jest rysowana przez własny lokalny
> renderer freegraph (to samo jądro SVG / PNG · zero ruchu wychodzącego · zero zależności firm
> trzecich); do każdej funkcji dołączony jest uruchamialny skrypt dowodowy generujący raport HTML.
> Uruchom wszystkie:
> `python harness/demo/features/run_all.py` → otwórz `harness/demo/features/out/INDEX.html`.
> Dokumentacja dla programistów w `docs/` jest obecnie napisana po chińsku; uruchamialne dowody i
> udokumentowane schematy są niezależne od języka.

| Ilustracja | Funkcja (wprowadzenie + dokumentacja + skrypt dowodowy) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Pętla narzędzi agenta**<br>Główny scenariusz: węzeł modelu na żądanie emituje `tool_calls`, krawędź warunkowa kieruje wykonanie do węzła narzędzi, który wykonuje wywołanie i zwraca ToolMessage, a następnie sterowanie wraca do modelu aż do końcowej odpowiedzi; obsługiwane są strumieniowanie, punkty kontrolne i możliwość wstawienia zatwierdzenia przez człowieka.<br>[dokumentacja](docs/features/19_agent_loop.md) · [weryfikacja](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Budowanie i walidacja grafu**<br>Deklaruj węzły, krawędzie statyczne, krawędzie warunkowe, krawędzie łączące wielu źródeł oraz jednolinijkowe skróty za pomocą `StateGraph` identycznego z nadrzędnym API; walidacja w czasie budowy zgłasza jawny błąd dla niedozwolonych danych wejściowych; nic nie jest wykonywane przed `compile()`.<br>[dokumentacja](docs/features/01_graph_building.md) · [weryfikacja](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **Stan i reduktory**<br>Schematy TypedDict / dataclass / duck typing; reduktory `Annotated` kontra nadpisywanie zwykłego pola; wbudowane `MessagesState` + `add_messages` z dodawaniem / zastępowaniem / usuwaniem według identyfikatora wiadomości.<br>[dokumentacja](docs/features/02_state_reducers.md) · [weryfikacja](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Routing warunkowy**<br>Wybieraj następny krok na podstawie stanu w czasie działania: router widzi świeże zapisy węzła źródłowego; `path_map` w trzech wariantach, zwróć `END`, aby zatrzymać, zwróć sekwencję dla równoległych celów w tej samej rundzie.<br>[dokumentacja](docs/features/03_conditional_routing.md) · [weryfikacja](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Strumieniowanie**<br>Siedem trybów `stream_mode` (values / updates / checkpoints / tasks / debug / messages / custom), koperta v2, `get_stream_writer()` do zdarzeń niestandardowych wewnątrz węzłów oraz projekcje `stream_events()`.<br>[dokumentacja](docs/features/04_streaming.md) · [weryfikacja](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Punkty kontrolne i sesje**<br>`MemorySaver` / `SqliteSaver` zapisują i izolują migawki według `thread_id`; `get_state` / `get_state_history`, kopiowanie / usuwanie wątków; Sqlite przetrwa ponowne uruchomienie procesu; **generyczna serializacja duck-typed** (`TypeCodec` + `with_registered_types`) pozwala zarejestrowanym typom (np. obiektom wiadomości Pydantic) na transport powrotny na dysk — **zero zależności od pydantic · kontrolowana deserializacja (tylko wyszukiwanie w rejestrze · nigdy nie importuje przez ścieżkę)**.<br>[dokumentacja](docs/features/05_checkpointing.md) · [weryfikacja](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Podróż w czasie**<br>Odtwarzaj dowolną migawkę historyczną; `update_state` przepisuje stan i tworzy nową oś czasu bez zanieczyszczania oryginalnej; `bulk_update_state` dla uporządkowanych łańcuchów superkroków.<br>[dokumentacja](docs/features/06_time_travel.md) · [weryfikacja](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **Udział człowieka w pętli (human-in-the-loop)**<br>`interrupt(payload)` wstrzymuje węzeł i utrwala go; wznawiaj z zewnątrz za pomocą `Command(resume=value)`; statyczne punkty przerwania i mapy wznowienia według identyfikatora dla równoległych przerwań.<br>[dokumentacja](docs/features/07_hitl.md) · [weryfikacja](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Prymityw Command**<br>Węzeł zwraca `Command(update=..., goto=...)`, aby w jednym kroku zaktualizować stan i wyznaczyć trasę; listy poleceń dla równoległych celów; `Command(resume=...)` do wznowienia.<br>[dokumentacja](docs/features/08_command.md) · [weryfikacja](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Rozgałęzianie przez Send**<br>Decyduj o równoległości w czasie działania: zwracaj `Send` / `list[Send]` dla map-reduce i redukuj wyniki; pięciokluczowe deskryptory zadań rozgałęzienia można odtworzyć ze strumieni trace i tasks.<br>[dokumentacja](docs/features/09_fanout.md) · [weryfikacja](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Podgrafy i przekraczanie warstw**<br>Używaj ponownie skompilowanego podgrafu jako węzła nadrzędnego ze wspólnym stanem; `get_graph(xray=True)` go rozwija; przerwania węzłów podrzędnych propagują się do nadrzędnego; `Command.PARENT` zwraca sterowanie w górę.<br>[dokumentacja](docs/features/10_subgraphs.md) · [weryfikacja](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **Globalny finalizator defer**<br>`add_node(..., defer=True)` uruchamia się raz, gdy cały graf ucichnie — do zakończeń podsumowujących / porządkujących / powiadamiających; działa z rozgałęzianiem i równoległymi gałęziami.<br>[dokumentacja](docs/features/11_defer.md) · [weryfikacja](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Polityki węzłów**<br>Sześć słów kluczowych `add_node`: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[dokumentacja](docs/features/12_node_policies.md) · [weryfikacja](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Wstrzykiwanie środowiska uruchomieniowego i kontekst**<br>Zadeklaruj `runtime: Runtime`, aby uzyskać wstrzykiwanie: `context` (konwertowany po duck typingu przez `context_schema`), `execution_info`, `store`, `stream_writer`; dodatkowo `get_store()` / `get_stream_writer()`.<br>[dokumentacja](docs/features/13_runtime_context.md) · [weryfikacja](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Pamięć długotrwała Store**<br>Pamięć klucz-wartość z przestrzeniami nazw: `InMemoryStore` / `SqliteStore` z wyszukiwaniem, operacjami wsadowymi i TTL; wstrzykuj przez `compile(store=...)` i używaj `runtime.store` / `get_store()`.<br>[dokumentacja](docs/features/14_store.md) · [weryfikacja](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Asynchroniczność wszędzie**<br>Jądro na natywnym asyncio: `ainvoke` / `astream` / `astream_events`, asynchroniczne metody stanu, asynchroniczne rozgałęzianie, wymuszane limity czasu z heartbeatem, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[dokumentacja](docs/features/15_async.md) · [weryfikacja](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Obserwowalność**<br>Lokalne przechowywanie śladów / spanów z `TraceQuery`; `invoke_model` / `invoke_tool` emitują podrzędne spany OTel GenAI semconv; `OtlpExporter` eksportuje do Langfuse / Phoenix / OpenLIT.<br>[dokumentacja](docs/features/16_observability.md) · [weryfikacja](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Wizualizacja grafu**<br>`get_graph().draw_mermaid()` czysty tekst, zero ruchu wychodzącego; `draw_mermaid_png()` rzeczywiste lokalne renderowanie (zero zależności); `xray` rozwija podgrafy; renderowane są znaczniki metadanych / defer / punktów przerwania.<br>[dokumentacja](docs/features/17_visualization.md) · [weryfikacja](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **Wymiana grafu w JSON**<br>Eksportuj graf do edytowalnego JSON przyjaznego edytorom (węzły / krawędzie / etykiety warunkowe / metadane) i odbuduj z niego `StateGraph` — protokół wymiany dla narzędzi IDE / RPA.<br>[dokumentacja](docs/features/18_json_exchange.md) · [weryfikacja](harness/demo/features/18_json_exchange.py) |

## Szybki start

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

Minimalny graf:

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

Pełny przewodnik wdrożeniowy (stan / routing warunkowy / przerwanie-wznowienie / podróż w czasie /
strumieniowanie / wizualizacja / śledzenie / asynchroniczność) znajduje się w
**[`docs/QuickStart.md`](docs/QuickStart.md)**.

## Dokumentacja dla programistów

| Dokument | Zawartość |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Przegląd projektu: pozycjonowanie / trzy obietnice / architektura warstwowa / mapa funkcji / trzy scenariusze / granice |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Szybki start: instalacja → minimalny graf → stan / routing / utrwalanie / podróż w czasie / strumieniowanie / asynchroniczność |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Przewodnik po tworzeniu Agent Loop |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Przewodnik po tworzeniu wizualnych narzędzi RPA |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Przewodnik po tworzeniu wizualnego IDE przepływów pracy |
| [`docs/features/`](docs/README.md) | 19 dokumentów funkcji (jeden do jednego ze skryptami dowodowymi i tabelą funkcji w `COMPAT.md`) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Udokumentowane schematy JSON: wymiana grafu / strumień zdarzeń / historia stanów / zapytanie o ślady |

Dokumentacja to zwykły Markdown przeznaczony do bezpośredniego czytania przez ludzi i asystentów
programistycznych AI (Claude Code / Codex / OpenCode / Cline …); indeks wejściowy znajduje się w
[`docs/README.md`](docs/README.md).

**Projekt i zasady są w pełni publiczne**: repozytorium zawiera także kartę projektu, raporty
badawcze, konstytucję projektu i wszystkie specyfikacje (`specs/`), a także skrypty akceptacyjne
w `harness/demo/` oraz 19 skryptów dowodowych funkcji w `harness/demo/features/`.
**Dystrybuowany pakiet jest czysty**: freegraph w PyPI dostarcza wyłącznie kod `src/freegraph/` oraz
niezbędne metadane (README / LICENSE / pyproject.toml) — raporty, prompty, dokumentacja i skrypty
akceptacyjne nigdy nie są `import`owane; bramka czystości zaświadcza to w potoku wydania.

## Atrybuty obserwowalności

> Nazwy atrybutów są zgodne z konwencjami semantycznymi OpenTelemetry GenAI (Apache-2.0); domyślnie
> zapisywany jest wyłącznie **minimalny zestaw** poniżej — atrybuty treści (`gen_ai.input.messages` …)
> nie są zbierane.

| Poziom spanu | Zapisywane atrybuty | Uwagi |
|---|---|---|
| Węzeł | **pusta mapa** | tożsamość węzła żyje w polach `name` / `node` |
| Model | `gen_ai.operation.name` (zawsze `chat`) · `gen_ai.request.model` (gdy czytelny) | źródło nazwy modelu: pole obiektu `model_name` → `model`; pomijane, gdy nieczytelne |
| Narzędzie | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (zapisywane nawet gdy puste) · `gen_ai.tool.call.id` (gdy wywołujący poda je jako niepuste) | format nazwy: `execute_tool <tool.name>` |
| Wspólne | `error.type` (zapisywane tylko przy awarii modelu / narzędzia; wartość `type(exc).__name__` / `_OTHER`) | spany węzłów nigdy nie zapisują `error.type`, nawet przy awarii |

> Nazwa spanu modelu: `chat <model>` (gdy istnieje czytelna nazwa modelu) lub `chat`; nazwa spanu
> węzła = wewnętrzna nazwa węzła. Przestarzały `gen_ai.system` nie jest zapisywany; przyszły
> identyfikator dostawcy będzie używał wyłącznie `gen_ai.provider.name`.

## Eksport OTLP (opcjonalny `[otlp]`)

Instalacja: `pip install "freegraph[otlp]"`. Eksportuje własny `Span` freegraph jako **standardowy OTLP**
do punktu końcowego / przez eksporter **jawnie podany przez użytkownika**; domyślnie wyłączony, bez
domyślnego punktu końcowego, bez odczytu zmiennych środowiskowych, a błędy eksportu nigdy nie blokują
wykonania grafu.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` akceptuje wyłącznie `host:port` (bez schematu URL); `insecure=False` domyślnie używa TLS.
- `headers` / `timeout` działają tylko w trybie punktu końcowego; tryb eksportera pozostawia TLS / uwierzytelnianie obiektowi użytkownika.
- `[otlp]` dostarcza wyłącznie oficjalną implementację protokołu gRPC + OTel SDK; **bez** `certifi` /
  metapakietu eksportera HTTP.
- Trzy przykłady backendów: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**Podział pracy / nakładanie się**: freegraph obejmuje **lokalną diagnostykę środowiska uruchomieniowego**
(widoki grafu, migawki stanów, punkty kontrolne / podróż w czasie, interaktywne debugowanie);
OpenLIT / Langfuse / Phoenix obejmują **zewnętrzne przeglądanie / analizę / ocenę śladów oraz zarządzanie
promptami** — nakładanie się to **warstwowa komplementarność**, a nie zastępstwo. **Trzy przykłady
obok siebie; brak domyślnej rekomendacji.**

**Znane ryzyko dezaktualizacji**: stara ścieżka OpenLIT `openlit.io/docs` zwraca 404; aktualna
dokumentacja znajduje się pod `https://docs.openlit.io/latest/overview` (stan na 2026-11-24). Zmiany
API / wersji backendów OTel mogą unieważnić przykłady; eksporter HTTP jest **zależnością po stronie
użytkownika** (jego zamknięcie obejmuje `certifi` (MPL-2.0), którego nie ma w `[otlp]` freegraph);
Phoenix jest na Elastic-2.0 ⇒ **tylko połączenie, nigdy osadzanie**.

## Semantyka środowiska uruchomieniowego i znane ograniczenia

- **Wartość zwracana `invoke()`**: zbiór kluczy równa się zbiorowi kluczy z wartościami (klucze bez
  wartości są pomijane, tak jak w nadrzędnym LangGraph) i jest **bezpieczny do ponownego podania** jako
  dane wejściowe następnego `invoke()`; puste pod względem typu wartości kluczy reduktorów (`[]` / `0`)
  są zachowywane bez zmian.
- **Utrwalanie**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` utrwalają / izolują / przywracają
  według `thread_id`; `get_state` / `get_state_history` / `update_state` napędzają podróż w czasie i rozgałęzienia.
- **Granica serializacji `SqliteSaver`**: domyślnie czysty JSON (zero zależności od osób trzecich; obiekty nieserializowalne ⇒ `TypeError` + zerowy zapis); **generyczna serializacja duck-typed** (`TypeCodec` + `with_registered_types` · inkrement 2026-12-20) pozwala **jawnie zarejestrowanym** typom (np. obiektom wiadomości Pydantic v2) na transport powrotny na dysk — zarejestrowane typy są kodowane przez dyskryminujący wrapper `{"__type_codec__": …}` i odtwarzane przy odczycie przez zarejestrowany `type_id`; **strona czytająca musi zarejestrować ten sam `type_id`** (inaczej jawny `ValueError`), **niezarejestrowane obiekty nadal ⇒ `TypeError` + zerowy zapis**, a deserializacja **odwołuje się tylko do rejestru instancji (nigdy nie importuje / nie ewaluuje przez ścieżkę JSON)**; ortogonalna do `with_allowlist`, a `MemorySaver` (deepcopy) nie jest dotknięty. Zobacz maszynowo czytelny wiersz `SqliteSaver` w `COMPAT.md` i sekcję inkrementu `specs/b15f1-*`.
- **Pamięć długotrwała**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`; węzły korzystają z nich przez `Runtime.store` lub `get_store()`.
- **Strumieniowanie**: `stream()` obsługuje 7 trybów; `version="v2"` używa ujednoliconej koperty
  `{type, ns, data, ...}` (tryb values niesie też `interrupts`), każdy tryb niesie
  `run_id` / `thread_id`; `subgraphs=True` zwraca `(ns, event)`; `stream_events()` zwraca
  `GraphRunStream` (projekcja v3); **zapisy punktów kontrolnych następują tylko wtedy, gdy `stream_mode`
  zawiera `"checkpoints"`** (używaj `invoke` / `ainvoke` do autorytatywnego utrwalania).
- **Asynchroniczność wszędzie**: `ainvoke` / `astream` / `astream_events` / asynchroniczne metody stanu / asynchroniczne
  utrwalacze i magazyny; wymuszany limit czasu (`NodeTimeoutError`) i heartbeat istnieją wyłącznie na ścieżce
  asynchronicznej (grafy synchroniczne kończą się jawnym błędem).
- **Wizualizacja**: tekst `draw_mermaid()` i prawdziwe lokalne renderowanie `draw_mermaid_png()` są
  pozbawione ruchu wychodzącego; `get_graph(xray=True)` rozwija podgrafy; interaktywny interfejs IDE jest poza
  zakresem (tylko płaszczyzna danych i hooki).

## Możliwości → podejście freegraph

> **freegraph jest i pozostanie darmowym projektem open source (MIT) · zero zależności od osób trzecich w czasie wykonania · żadne płatne poziomy i żadne plany komercjalizacji lub monetyzacji.**
> W poniższej tabeli kolumna «LangGraph Platform» odnosi się do możliwości **komercyjnego produktu strony trzeciej** (jego usługi zwykle wymagają konta/chmury) i została ujęta tylko jako odniesienie do porównania, **niesiąca związku z freegraph**; kolumna po prawej to lokalna obsługa freegraph (wszystko za darmo). Tabela odzwierciedla kartę projektu §3.2 (stan na **2026-11-01**) i jest aktualizowana przy każdej zmianie zakresu.

| Możliwość | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ poza zakresem (terytorium platform oceny) |
| Lokalna wizualizacja struktury grafu (mermaid) | ✅ | ✅ gotowe (zero ruchu wychodzącego; wbudowane jądro SVG/PNG, prawdziwy lokalny `draw_mermaid_png`) |
| Lokalne rejestrowanie śladów / wątków / trajektorii | ✅ | ✅ gotowe (lokalny magazyn) |
| Migawki stanów + historia punktów kontrolnych + podróż w czasie | ✅ | ✅ gotowe |
| Interaktywne IDE środowiska uruchomieniowego grafów (interaktywny widok węzłów/krawędzi + strumień zdarzeń na żywo) | ✅ | ❌ poza zakresem: brak interaktywnego interfejsu IDE (tylko wywoływalne API / strumienie zdarzeń / udokumentowane schematy) |
| **Warstwa możliwości** lokalnej diagnostyki środowiska uruchomieniowego grafów (widoki mermaid + zapytania o ślady + API odtwarzania, bez kodu interfejsu) | ✅ | ✅ gotowe (zestaw trzech elementów v1, najpierw warstwa możliwości) |
| Hosting wdrożeń i skalowanie / Engine / Insights / Tuned Evaluators / eksport masowy | ✅ | ❌ nigdy |
| Fleet / Sandboxes / LLM Gateway (darmowe, ale z ruchem wychodzącym) | ✅ | ❌ nigdy |

## Zależności

**Zero zależności w podstawowej instalacji** — `pip install freegraph` ma puste `dependencies`;
minimalna wersja Pythona to **3.11**. **Jedyną** opcjonalną zależnością w metadanych dystrybucji jest
`[otlp]` (eksport OTLP gRPC, instalowany domyślnie bez niego):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Cztery kolejne opcjonalne rozszerzenia (ustrukturyzowany schemat stanu / serializacja punktów
> kontrolnych / jądro obserwowalności / renderowanie PNG) przeszły wstępną weryfikację licencji w
> repozytorium i zostaną ocenione pod kątem metadanych dystrybucji w v2.0; **żadne z nich nie jest
> wymagane przez jądro**.

## Rozwój i akceptacja

> **CI musi być zielone przed scaleniem** — wieloplatformowa macierz obejmuje pełny zestaw testów
> i 10 bramek jakości (skrypty w `harness/scripts/gates/`).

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

- Wykaz skryptów dowodowych funkcji i uwagi do raportów HTML: [`harness/demo/README.md`](harness/demo/README.md);
- zapisy i dowody ręcznej akceptacji: `harness/verification/`.

## Macierz zgodności API

> **Jedno źródło prawdy** — macierz zgodności poszczególnych symboli / elementów znajduje się w katalogu
> głównym repozytorium w [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> Ten README przechowuje **wyłącznie** to odwołanie oraz tabelę „Możliwości → podejście freegraph” i
> nigdy nie zawiera drugiej pełnej macierzy.
>
> **Intencją zgodności jest interoperacyjność, a nie powiązanie** — freegraph nie ma powiązań,
> autoryzacji ani partnerstwa z LangChain / LangGraph / LangSmith i nie używa żadnych ich
> znaków towarowych, logotypów, kolorów marki ani oficjalnych tekstów.
>
> `COMPAT.md` zawiera również: **tabelę funkcji** (możliwość programisty ↔ skrypt dowodowy ↔ dokumentacja
> programisty · 19 wierszy jeden do jednego), status ukończenia v1 i rejestr dostarczenia, tabelę pokrycia Q3,
> wiersze downstream, dowody i źródła oraz zasady utrzymania.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
