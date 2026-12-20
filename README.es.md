# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · runtime de grafos sin dependencias** — convierte flujos de varios pasos que se interrumpen, requieren aprobación y deben reproducirse en programas de grafo fiables.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · **Español** · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Estado**: todas las capacidades de la v1.0 están entregadas; la línea de versión sigue siendo el
> marcador de posición `0.0.x` y abandonará esa línea con el empaquetado de la v1.0.

> **Implementación independiente**: freegraph es una implementación independiente y **no es un
> producto de LangChain Inc.** — no existe afiliación, autorización ni asociación con LangChain /
> LangGraph / LangSmith. Esos nombres aparecen solo para describir el **objetivo de compatibilidad de API**
> (las API con el mismo nombre facilitan la migración) y no implican ninguna afiliación; la matriz
> de equivalencia por símbolo vive en **`COMPAT.md`** en la raíz del repositorio (única fuente de verdad).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Tres promesas públicas:

| Promesa | Significado |
|---|---|
| **Cuenta cero** | no se requiere cuenta, clave de API ni clave de licencia |
| **Salida de red cero** | freegraph **en sí mismo** nunca inicia conexiones salientes y nunca bloquea que el código de usuario se conecte a internet |
| **Cero dependencias de terceros en tiempo de ejecución** | la instalación base no incorpora paquetes de terceros: tras `pip install freegraph`, site-packages contiene solo freegraph |

## Por qué freegraph

- **El 80 % del valor es el runtime**: reductores de estado, enrutamiento condicional, fan-out
  paralelo, subgrafos, interrupción / reanudación, persistencia de checkpoints, viaje en el tiempo,
  reintento / caché / timeout a nivel de nodo, Store de memoria a largo plazo y una superficie
  asíncrona completa — no una herramienta de dibujo, sino un núcleo de ejecución interrumpible,
  reanudable y observable para flujos de varios pasos.
- **Los datos son exportables e invocables**: la estructura del grafo se exporta como texto mermaid /
  PNG local real / formato de intercambio JSON; los flujos de eventos y las trazas del runtime se
  exportan a plataformas de terceros (OTLP → Langfuse / Phoenix / OpenLIT); las API de historial de
  estado y consulta de trazas quedan para que terceros construyan sus propias herramientas IDE / RPA.
- **Cero carga**: cero dependencias de terceros en tiempo de ejecución, cero salida de red, cero
  cuenta; Python ≥ 3.11, solo la biblioteca estándar.

| Estás construyendo… | freegraph proporciona |
|---|---|
| Agent Loop | estado de mensajes, bucles de herramientas, aprobación humana, memoria de sesión, salida en streaming |
| Herramientas RPA / de automatización | un núcleo de orquestación fiable: reintento / timeout / aprobación / reanudación desde punto de control / auditoría de reproducción |
| IDE visual de flujos de trabajo | estructura de grafo, flujos de eventos en vivo, historial de estado, ganchos de consulta de trazas y un formato de intercambio JSON |

## Arquitectura de un vistazo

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

Los desarrolladores solo importan símbolos de fachada desde `freegraph.graph`; importa desde el
subpaquete correspondiente cuando necesites clases de datos / persistencia / observabilidad / renderizado.

## 19 características principales (ilustradas una a una)

> Presentadas en el orden recomendado — **el bucle de herramientas del agente como titular primero**, y después el resto de
> las capacidades del runtime. Cada ilustración está dibujada por el propio renderizador local de freegraph (mismo
> núcleo SVG / PNG · cero salida de red · cero dependencias de terceros); cada característica incluye un script de prueba ejecutable
> que genera un informe HTML. Ejecútalos todos:
> `python harness/demo/features/run_all.py` → abre `harness/demo/features/out/INDEX.html`.
> La documentación para desarrolladores en `docs/` está escrita actualmente en chino; las pruebas ejecutables y los
> esquemas documentados son independientes del idioma.

| Ilustración | Característica (introducción + documentación + script de prueba) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Bucle de herramientas del agente**<br>El escenario principal: el nodo del modelo emite `tool_calls` bajo demanda, una arista condicional enruta al nodo de herramientas, que ejecuta y devuelve un ToolMessage, y luego vuelve al modelo hasta la respuesta final; admite streaming, checkpoints y se puede insertar aprobación humana.<br>[docs](docs/features/19_agent_loop.md) · [proof](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Construcción y validación de grafos**<br>Declara nodos, aristas estáticas, aristas condicionales, aristas de unión de múltiples fuentes y azúcar de una línea con el `StateGraph` idéntico al upstream; la validación en tiempo de construcción falla explícitamente ante entradas ilegales; nada se ejecuta antes de `compile()`.<br>[docs](docs/features/01_graph_building.md) · [proof](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **Estado y reductores**<br>Esquemas TypedDict / dataclass / duck; reductores `Annotated` frente a sobrescritura de campos simples; `MessagesState` + `add_messages` integrados para añadir / reemplazar / eliminar por id de mensaje.<br>[docs](docs/features/02_state_reducers.md) · [proof](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Enrutamiento condicional**<br>Elige el siguiente paso a partir del estado en tiempo de ejecución: el enrutador ve las escrituras recientes del nodo origen; `path_map` en tres formas, devuelve `END` para detener, devuelve una secuencia para destinos paralelos en la misma ronda.<br>[docs](docs/features/03_conditional_routing.md) · [proof](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Streaming**<br>Siete `stream_mode`s (values / updates / checkpoints / tasks / debug / messages / custom), el sobre v2, `get_stream_writer()` para eventos personalizados dentro de los nodos y proyecciones `stream_events()`.<br>[docs](docs/features/04_streaming.md) · [proof](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Checkpoints y sesiones**<br>`MemorySaver` / `SqliteSaver` persisten y aíslan instantáneas por `thread_id`; `get_state` / `get_state_history`, copia / eliminación de hilos; Sqlite sobrevive a reinicios de proceso; **serialización duck-typed genérica** (`TypeCodec` + `with_registered_types`) permite que los tipos registrados (p. ej. objetos de mensajes de Pydantic) viajen de ida y vuelta al disco — **sin dependencia de pydantic · deserialización controlada (solo búsqueda en el registro · nunca importa por ruta)**.<br>[docs](docs/features/05_checkpointing.md) · [proof](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Viaje en el tiempo**<br>Reproduce cualquier instantánea histórica; `update_state` reescribe el estado y bifurca una nueva línea temporal sin contaminar la original; `bulk_update_state` para cadenas ordenadas de supersteps.<br>[docs](docs/features/06_time_travel.md) · [proof](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **Intervención humana (human-in-the-loop)**<br>`interrupt(payload)` suspende un nodo y lo persiste; reanuda desde fuera con `Command(resume=value)`; breakpoints estáticos y mapas de reanudación por id para interrupciones paralelas.<br>[docs](docs/features/07_hitl.md) · [proof](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Primitiva Command**<br>Un nodo devuelve `Command(update=..., goto=...)` para actualizar el estado y enrutar en un solo paso; listas de comandos para destinos paralelos; `Command(resume=...)` para reanudar.<br>[docs](docs/features/08_command.md) · [proof](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Fan-out con Send**<br>Decide el paralelismo en tiempo de ejecución: devuelve `Send` / `list[Send]` para map-reduce y reduce los resultados; los descriptores de 5 claves de las tareas de fan-out se pueden reconstruir a partir de los flujos de trazas + tareas.<br>[docs](docs/features/09_fanout.md) · [proof](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Subgrafos y cruce de capas**<br>Reutiliza un subgrafo compilado como nodo padre que comparte estado; `get_graph(xray=True)` lo expande; las interrupciones hijas se propagan al padre; `Command.PARENT` devuelve el control aguas arriba.<br>[docs](docs/features/10_subgraphs.md) · [proof](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **Finalizador global diferido (defer)**<br>`add_node(..., defer=True)` se ejecuta una vez cuando todo el grafo queda en silencio — para finales de resumen / limpieza / notificación; funciona con fan-out y ramas paralelas.<br>[docs](docs/features/11_defer.md) · [proof](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Políticas de nodo**<br>Seis palabras clave de `add_node`: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[docs](docs/features/12_node_policies.md) · [proof](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Inyección de runtime y contexto**<br>Declara `runtime: Runtime` para obtener la inyección: `context` (coaccionado por duck typing mediante `context_schema`), `execution_info`, `store`, `stream_writer`; además de `get_store()` / `get_stream_writer()`.<br>[docs](docs/features/13_runtime_context.md) · [proof](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Memoria a largo plazo con Store**<br>Memoria clave-valor con espacios de nombres: `InMemoryStore` / `SqliteStore` con búsqueda, operaciones por lotes y TTL; inyéctala mediante `compile(store=...)` y usa `runtime.store` / `get_store()`.<br>[docs](docs/features/14_store.md) · [proof](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Asincronía en todas partes**<br>Núcleo asyncio nativo: `ainvoke` / `astream` / `astream_events`, métodos de estado asíncronos, fan-out asíncrono, timeouts aplicados con heartbeat, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[docs](docs/features/15_async.md) · [proof](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Observabilidad**<br>Almacenamiento local de trazas / spans con `TraceQuery`; `invoke_model` / `invoke_tool` emiten spans hijos con semconv GenAI de OTel; `OtlpExporter` exporta a Langfuse / Phoenix / OpenLIT.<br>[docs](docs/features/16_observability.md) · [proof](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Visualización de grafos**<br>`get_graph().draw_mermaid()` es texto puro, cero salida de red; `draw_mermaid_png()` es renderizado local real (cero dependencias); `xray` expande subgrafos; se renderizan marcadores de metadatos / defer / breakpoint.<br>[docs](docs/features/17_visualization.md) · [proof](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **Intercambio de grafos en JSON**<br>Exporta el grafo a un JSON editable y amigable para editores (nodos / aristas / etiquetas condicionales / metadatos) y reconstruye un `StateGraph` a partir de él — el protocolo de intercambio para herramientas IDE / RPA.<br>[docs](docs/features/18_json_exchange.md) · [proof](harness/demo/features/18_json_exchange.py) |

## Inicio rápido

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

La incorporación completa (estado / enrutamiento condicional / interrupt-resume / viaje en el tiempo / streaming /
visualización / trazas / asincronía) está en **[`docs/QuickStart.md`](docs/QuickStart.md)**.

## Documentación para desarrolladores

| Documento | Contenido |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Descripción general del proyecto: posicionamiento / tres promesas / arquitectura por capas / mapa de características / tres escenarios / límites |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Inicio rápido: instalación → grafo mínimo → estado / enrutamiento / persistencia / viaje en el tiempo / streaming / asincronía |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Guía de desarrollo de Agent Loop |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Guía de desarrollo de herramientas RPA visuales |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Guía de desarrollo de IDE visual de flujos de trabajo |
| [`docs/features/`](docs/README.md) | 19 documentos de características (uno a uno con los scripts de prueba y la tabla de características de `COMPAT.md`) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Esquemas JSON documentados: intercambio de grafos / flujo de eventos / historial de estado / consulta de trazas |

La documentación es Markdown plano pensado para que lo lean directamente humanos y asistentes de programación con IA (Claude Code / Codex /
OpenCode / Cline …); el índice de entrada está en [`docs/README.md`](docs/README.md).

**El diseño y los principios son completamente públicos**: el repositorio también contiene la carta del proyecto, informes de
investigación, la constitución del proyecto y todas las especificaciones (`specs/`), además de los scripts de aceptación en
`harness/demo/` y los 19 scripts de prueba de características en `harness/demo/features/`.
**El paquete distribuido es limpio**: el freegraph de PyPI incluye solo el código de `src/freegraph/` más los
metadatos necesarios (README / LICENSE / pyproject.toml) — los informes, prompts, documentos y scripts de aceptación
nunca se `import`an; una puerta de pureza lo verifica en el pipeline de publicación.

## Atributos de observabilidad

> Los nombres de atributos siguen las convenciones semánticas GenAI de OpenTelemetry (Apache-2.0); por defecto
> solo se escriben el **conjunto mínimo** indicado abajo — los atributos de contenido (`gen_ai.input.messages` …)
> no se recopilan.

| Nivel de span | Atributos escritos | Notas |
|---|---|---|
| Nodo | **mapa vacío** | la identidad del nodo reside en los campos `name` / `node` |
| Modelo | `gen_ai.operation.name` (siempre `chat`) · `gen_ai.request.model` (cuando es legible) | origen del nombre del modelo: `model_name` del objeto → `model`; se omite cuando no es legible |
| Herramienta | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (se escribe incluso cuando está vacío) · `gen_ai.tool.call.id` (cuando el llamador lo proporciona no vacío) | formato del nombre: `execute_tool <tool.name>` |
| Común | `error.type` (se escribe solo ante fallo del modelo / la herramienta; valor `type(exc).__name__` / `_OTHER`) | los spans de nodo nunca escriben `error.type`, ni siquiera ante un fallo |

> Nombre del span de modelo: `chat <model>` (cuando existe un nombre de modelo legible) o `chat`; nombre del span de nodo =
> el nombre interno del nodo. La obsoleta `gen_ai.system` no se escribe; un futuro identificador de proveedor
> usaría únicamente `gen_ai.provider.name`.

## Exportación OTLP (`[otlp]` opcional)

Instalación: `pip install "freegraph[otlp]"`. Exporta el propio `Span` de freegraph como **OTLP estándar** a
un endpoint / exportador **proporcionado explícitamente por el usuario**; desactivado por defecto, sin endpoint predeterminado, sin lectura de variables de entorno, y los fallos de exportación nunca bloquean la ejecución del grafo.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` acepta solo `host:port` (sin esquema de URL); `insecure=False` usa TLS por defecto.
- `headers` / `timeout` son solo para el modo endpoint; el modo exportador deja TLS / autenticación en manos del objeto del usuario.
- `[otlp]` incluye solo la implementación oficial del protocolo gRPC + el SDK de OTel; **no** incluye `certifi` /
  el metapaquete del exportador HTTP.
- Tres ejemplos de backend: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**División del trabajo / solapamiento**: freegraph cubre el **diagnóstico local del runtime** (vistas de grafo,
instantáneas de estado, checkpoint / viaje en el tiempo, depuración interactiva); OpenLIT / Langfuse / Phoenix
cubren la **navegación / el análisis / la evaluación / la gestión de prompts de trazas externas** — el solapamiento es una
**complementariedad por capas**, no un reemplazo. **Tres ejemplos lado a lado; sin recomendación predeterminada.**

**Riesgo conocido de obsolescencia**: la antigua ruta de OpenLIT `openlit.io/docs` devuelve 404; la documentación actual está en
`https://docs.openlit.io/latest/overview` (a fecha de 2026-11-24). Los cambios de API / versión de los backends OTel
pueden invalidar los ejemplos; el exportador HTTP es una **dependencia del lado del usuario** (su cierre incluye
`certifi` (MPL-2.0), que no forma parte del `[otlp]` de freegraph); Phoenix es Elastic-2.0 ⇒
**solo conectar, nunca incrustar**.

## Semántica del runtime y límites conocidos

- **Valor de retorno de `invoke()`**: el conjunto de claves es igual al conjunto de claves con valores (las claves sin valor se
  omiten, igual que en el LangGraph upstream) y es **seguro reinyectarlo** como siguiente entrada de `invoke()`;
  los valores vacíos por tipo de las claves con reductor (`[]` / `0`) se conservan tal cual.
- **Persistencia**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` persisten / aíslan / restauran
  por `thread_id`; `get_state` / `get_state_history` / `update_state` impulsan el viaje en el tiempo y las bifurcaciones.
- **Límite de serialización de `SqliteSaver`**: JSON puro de forma predeterminada (cero dependencias de terceros; objetos no serializables ⇒ `TypeError` + escritura cero); **serialización duck-typed genérica** (`TypeCodec` + `with_registered_types` · incremento 2026-12-20) permite que los tipos **explícitamente registrados** (p. ej. objetos de mensajes de Pydantic v2) viajen de ida y vuelta al disco — los tipos registrados se codifican mediante un wrapper discriminado `{"__type_codec__": …}` y se reconstruyen al leer mediante la `type_id` registrada; **el lado que lee debe registrar la misma `type_id`** (si no, `ValueError` explícito), **los objetos no registrados siguen ⇒ `TypeError` + escritura cero**, y la deserialización **solo consulta el registro de la instancia (nunca importa / evalúa por ruta JSON)**; ortogonal a `with_allowlist`, y `MemorySaver` (deepcopy) no se ve afectado. Ver la fila legible por máquina de `SqliteSaver` en `COMPAT.md` y la sección de incremento `specs/b15f1-*`.
- **Memoria a largo plazo**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`; los nodos las usan mediante `Runtime.store` o `get_store()`.
- **Streaming**: `stream()` admite 7 modos; `version="v2"` usa el sobre unificado
  `{type, ns, data, ...}` (el modo values también incluye `interrupts`), cada modo incluye
  `run_id` / `thread_id`; `subgraphs=True` produce `(ns, event)`; `stream_events()` devuelve un
  `GraphRunStream` (proyección v3); **las escrituras de checkpoint ocurren solo cuando `stream_mode` incluye
  `"checkpoints"`** (usa `invoke` / `ainvoke` para una persistencia autoritativa).
- **Asincronía en todas partes**: `ainvoke` / `astream` / `astream_events` / métodos de estado asíncronos / savers y stores asíncronos;
  el timeout aplicado (`NodeTimeoutError`) y el heartbeat son exclusivos de la ruta asíncrona
  (los grafos síncronos fallan explícitamente).
- **Visualización**: el texto de `draw_mermaid()` y el renderizado local real de `draw_mermaid_png()` son ambos
  de cero salida de red; `get_graph(xray=True)` expande subgrafos; el frontend de IDE interactivo está fuera
  de alcance (solo plano de datos y ganchos).

## Capacidad → disposición de freegraph

> **freegraph es y seguirá siendo un proyecto libre y de código abierto (MIT) · cero dependencias de terceros en tiempo de ejecución · sin niveles de pago y sin comercialización ni planes de monetización de ningún tipo.**
> En la tabla siguiente, la columna «LangGraph Platform» se refiere a las capacidades de un **producto comercial de terceros** (sus servicios normalmente requieren cuenta/nube) y se incluye solo como referencia de comparación, **ajena a freegraph**; la columna derecha es la disposición local de freegraph (todo gratis). La tabla refleja la carta del proyecto §3.2 (a fecha de **2026-11-01**) y se actualiza en cada cambio de alcance.

| Capacidad | LangGraph Platform | freegraph v1 |
|---|---|---|
| Trazado / Monitorización / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ fuera de alcance (territorio de plataforma de evaluación) |
| Visualización local de la estructura del grafo (mermaid) | ✅ | ✅ hecho (cero salida de red; núcleo SVG/PNG integrado, `draw_mermaid_png` local real) |
| Registro local de trazas / hilo / trayectoria | ✅ | ✅ hecho (almacenamiento local) |
| Instantáneas de estado + historial de checkpoints + viaje en el tiempo | ✅ | ✅ hecho |
| IDE interactivo del runtime de grafos (vista interactiva de nodos/aristas + flujo de eventos en vivo) | ✅ | ❌ fuera de alcance: sin frontend de IDE interactivo (solo API invocables / flujos de eventos / esquemas documentados) |
| **Capa de capacidades** de diagnóstico local del runtime de grafos (vistas mermaid + consulta de trazas + API de reproducción, sin código de UI de frontend) | ✅ | ✅ hecho (trío de la v1, primero la capa de capacidades) |
| Alojamiento e escalado de despliegues / Engine / Insights / Tuned Evaluators / Exportación masiva | ✅ | ❌ nunca |
| Fleet / Sandboxes / LLM Gateway (gratis pero con salida de red) | ✅ | ❌ nunca |

## Dependencias

**Cero dependencias en la instalación base** — `pip install freegraph` tiene `dependencies` vacío;
Python mínimo **3.11**. La **única** dependencia opcional en los metadatos de distribución es
`[otlp]` (exportación OTLP gRPC, no instalada por defecto):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Otros cuatro extras opcionales (esquema de estado estructurado / serialización de checkpoints /
> núcleo de observabilidad / renderizado PNG) han completado la prevalidación de licencias en el repositorio y se
> evaluarán para los metadatos de distribución en la v2.0; **ninguno de ellos es requerido por el núcleo**.

## Desarrollo y aceptación

> **La CI debe estar en verde antes del merge** — una matriz multiplataforma cubre la suite de pruebas completa y 10
> puertas de calidad (scripts en `harness/scripts/gates/`).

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

- Inventario de scripts de prueba de características y notas sobre el informe HTML: [`harness/demo/README.md`](harness/demo/README.md);
- registros de aceptación manual y evidencias: `harness/verification/`.

## Matriz de compatibilidad de API

> La matriz de compatibilidad por símbolo / por ítem, **única fuente de verdad**, vive en la raíz del repositorio
> en [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> Este README conserva **solo** ese enlace más la tabla "Capacidad → disposición de freegraph", y
> nunca una segunda matriz completa.
>
> **La intención de compatibilidad es interoperabilidad, no afiliación** — freegraph no tiene afiliación,
> autorización ni asociación con LangChain / LangGraph / LangSmith, y no usa ninguna de sus
> marcas registradas, logotipos, colores de marca ni textos oficiales.
>
> `COMPAT.md` también contiene: la **tabla de características** (capacidad del desarrollador ↔ script de prueba ↔ documento del desarrollador
> · 19 filas uno a uno), el estado de finalización y el registro de entregas de la v1, la tabla de cobertura Q3,
> filas posteriores, evidencias y fuentes, y reglas de mantenimiento.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
