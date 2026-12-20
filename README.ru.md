# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · графовая среда выполнения с нулевыми зависимостями** — превращайте многошаговые потоки, которые прерываются, требуют согласования и должны воспроизводиться, в надёжные графовые программы.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · **Русский** · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Статус**: все возможности v1.0 реализованы; ветка релизов всё ещё использует
> заглушку `0.0.x` и покинет её при упаковке v1.0.

> **Независимая реализация**: freegraph — это независимая реализация и **не продукт
> LangChain Inc.** — она не аффилирована с LangChain / LangGraph / LangSmith, не имеет их
> авторизации или партнёрства. Эти названия упоминаются только для описания **цели
> совместимости API** (одноимённые API упрощают миграцию) и не подразумевают аффилиации;
> матрица эквивалентности отдельных символов находится в **`COMPAT.md`** в корне репозитория
> (единственный источник истины).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Три публичных обещания:

| Обещание | Значение |
|---|---|
| **Без учётной записи** | учётная запись, API-ключ или лицензионный ключ не требуются |
| **Без исходящего трафика** | сам freegraph **никогда** не инициирует исходящие соединения и никогда не мешает пользовательскому коду выходить в сеть |
| **Без сторонних зависимостей среды выполнения** | базовая установка не привлекает сторонних пакетов — после `pip install freegraph` в site-packages находится только freegraph |

## Зачем freegraph

- **80% ценности — это среда выполнения**: редьюсеры состояния, условная маршрутизация,
  параллельное разветвление, подграфы, прерывание / возобновление, сохранение контрольных точек,
  путешествие во времени, повторные попытки / кэширование / тайм-ауты на уровне узлов,
  долговременная память Store и полноценный асинхронный интерфейс — не инструмент для рисования,
  а прерываемое, возобновляемое и наблюдаемое ядро выполнения многошаговых потоков.
- **Данные экспортируемы и вызываемы**: структура графа экспортируется в текст mermaid / настоящий
  локальный PNG / JSON-формат обмена; потоки событий среды выполнения и трассировки экспортируются
  на сторонние платформы (OTLP → Langfuse / Phoenix / OpenLIT); API истории состояний и запросов
  к трассировкам оставлены для сторонних разработчиков, создающих собственные IDE / RPA-инструменты.
- **Нулевая нагрузка**: ноль сторонних зависимостей среды выполнения, ноль исходящего трафика,
  ноль учётных записей; Python ≥ 3.11, только стандартная библиотека.

| Вы создаёте… | freegraph предоставляет |
|---|---|
| Agent Loop | состояние сообщений, циклы инструментов, согласование человеком, память сессии, потоковый вывод |
| RPA / инструменты автоматизации | надёжное ядро оркестрации: повтор / тайм-аут / согласование / возобновление с точки останова / аудит воспроизведения |
| Визуальная IDE для рабочих процессов | структуру графа, живые потоки событий, историю состояний, хуки для запросов к трассировкам и JSON-формат обмена |

## Архитектура в двух словах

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

Разработчики импортируют символы фасада только из `freegraph.graph`; импортируйте из
соответствующего подпакета, когда нужны классы данных / сохраняемость / наблюдаемость / рендеринг.

## 19 ключевых возможностей (каждая с иллюстрацией)

> Представлены в рекомендуемом порядке — **сначала главный цикл инструментов агента**, затем
> остальные возможности среды выполнения. Каждая иллюстрация нарисована собственным локальным
> рендерером freegraph (одно и то же ядро SVG / PNG · без исходящего трафика · без сторонних
> зависимостей); для каждой возможности есть запускаемый скрипт-доказательство, создающий
> HTML-отчёт. Запустите все:
> `python harness/demo/features/run_all.py` → откройте `harness/demo/features/out/INDEX.html`.
> Документация разработчика в `docs/` сейчас написана на китайском языке; запускаемые доказательства
> и документированные схемы не зависят от языка.

| Иллюстрация | Возможность (введение + документация + скрипт-доказательство) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Цикл инструментов агента**<br>Главный сценарий: узел модели по запросу формирует `tool_calls`, условное ребро направляет выполнение к узлу инструментов, который выполняет вызов и возвращает ToolMessage, после чего управление возвращается к модели до финального ответа; поддерживаются потоковая передача, сохранение контрольных точек и встраивание согласования человеком.<br>[документация](docs/features/19_agent_loop.md) · [проверка](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Построение и валидация графа**<br>Объявляйте узлы, статические рёбра, условные рёбра, рёбра соединения из нескольких источников и однострочные сокращения с помощью `StateGraph`, идентичного API вышестоящего проекта; валидация при сборке явно завершается ошибкой при недопустимом вводе; до `compile()` ничего не выполняется.<br>[документация](docs/features/01_graph_building.md) · [проверка](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **Состояние и редьюсеры**<br>Схемы TypedDict / dataclass / duck typing; редьюсеры `Annotated` в сравнении с перезаписью обычного поля; встроенные `MessagesState` + `add_messages` с добавлением / заменой / удалением по идентификатору сообщения.<br>[документация](docs/features/02_state_reducers.md) · [проверка](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Условная маршрутизация**<br>Выбирайте следующий шаг по состоянию во время выполнения: маршрутизатор видит свежие записи исходного узла; `path_map` в трёх формах, возврат `END` для остановки, возврат последовательности для параллельных целей в том же раунде.<br>[документация](docs/features/03_conditional_routing.md) · [проверка](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Потоковая передача**<br>Семь режимов `stream_mode` (values / updates / checkpoints / tasks / debug / messages / custom), конверт v2, `get_stream_writer()` для пользовательских событий внутри узлов и проекции `stream_events()`.<br>[документация](docs/features/04_streaming.md) · [проверка](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Контрольные точки и сессии**<br>`MemorySaver` / `SqliteSaver` сохраняют и изолируют снимки по `thread_id`; `get_state` / `get_state_history`, копирование / удаление потоков; Sqlite переживает перезапуск процесса; **универсальная duck-typed сериализация** (`TypeCodec` + `with_registered_types`) позволяет зарегистрированным типам (например, объектам сообщений Pydantic) совершать цикл записи на диск и чтения — **без зависимости от pydantic · контролируемая десериализация (только поиск по реестру · никогда не импортирует по пути)**.<br>[документация](docs/features/05_checkpointing.md) · [проверка](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Путешествие во времени**<br>Воспроизводите любой исторический снимок; `update_state` переписывает состояние и создаёт новую временную линию, не изменяя исходную; `bulk_update_state` для упорядоченных цепочек супершагов.<br>[документация](docs/features/06_time_travel.md) · [проверка](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **Участие человека в цикле (human-in-the-loop)**<br>`interrupt(payload)` приостанавливает узел и сохраняет его; возобновляйте извне с помощью `Command(resume=value)`; статические точки останова и карты возобновления по идентификатору для параллельных прерываний.<br>[документация](docs/features/07_hitl.md) · [проверка](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Примитив Command**<br>Узел возвращает `Command(update=..., goto=...)`, чтобы за один шаг обновить состояние и задать маршрут; списки команд для параллельных целей; `Command(resume=...)` для возобновления.<br>[документация](docs/features/08_command.md) · [проверка](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Разветвление через Send**<br>Определяйте параллелизм во время выполнения: возвращайте `Send` / `list[Send]` для map-reduce и агрегируйте результаты; дескрипторы задачи разветвления из пяти ключей можно восстановить из потоков трассировки и задач.<br>[документация](docs/features/09_fanout.md) · [проверка](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Подграфы и пересечение слоёв**<br>Повторно используйте скомпилированный подграф как родительский узел с общим состоянием; `get_graph(xray=True)` разворачивает его; прерывания дочерних графов передаются родителю; `Command.PARENT` возвращает управление наверх.<br>[документация](docs/features/10_subgraphs.md) · [проверка](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **Глобальный финализатор defer**<br>`add_node(..., defer=True)` выполняется один раз после того, как весь граф успокоится — для итогового суммирования / очистки / уведомлений; работает с разветвлением и параллельными ветвями.<br>[документация](docs/features/11_defer.md) · [проверка](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Политики узлов**<br>Шесть ключевых аргументов `add_node`: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[документация](docs/features/12_node_policies.md) · [проверка](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Внедрение среды выполнения и контекст**<br>Объявите `runtime: Runtime` для внедрения: `context` (приводится по duck typing с помощью `context_schema`), `execution_info`, `store`, `stream_writer`; плюс `get_store()` / `get_stream_writer()`.<br>[документация](docs/features/13_runtime_context.md) · [проверка](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Долговременная память Store**<br>Память «ключ — значение» с пространствами имён: `InMemoryStore` / `SqliteStore` с поиском, пакетными операциями и TTL; внедряйте через `compile(store=...)` и используйте `runtime.store` / `get_store()`.<br>[документация](docs/features/14_store.md) · [проверка](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Асинхронность повсюду**<br>Ядро на нативном asyncio: `ainvoke` / `astream` / `astream_events`, асинхронные методы состояния, асинхронное разветвление, принудительные тайм-ауты с heartbeat, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[документация](docs/features/15_async.md) · [проверка](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Наблюдаемость**<br>Локальное хранение трассировок / спанов с `TraceQuery`; `invoke_model` / `invoke_tool` создают дочерние спаны OTel GenAI semconv; `OtlpExporter` экспортирует в Langfuse / Phoenix / OpenLIT.<br>[документация](docs/features/16_observability.md) · [проверка](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Визуализация графа**<br>`get_graph().draw_mermaid()` — чистый текст, без исходящего трафика; `draw_mermaid_png()` — настоящий локальный рендеринг (без зависимостей); `xray` разворачивает подграфы; отображаются маркеры метаданных / defer / точек останова.<br>[документация](docs/features/17_visualization.md) · [проверка](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **Обмен графами в JSON**<br>Экспортируйте граф в удобный для редактирования JSON (узлы / рёбра / условные метки / метаданные) и восстанавливайте из него `StateGraph` — протокол обмена для IDE / RPA-инструментов.<br>[документация](docs/features/18_json_exchange.md) · [проверка](harness/demo/features/18_json_exchange.py) |

## Быстрый старт

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

Минимальный граф:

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

Полное руководство по началу работы (состояние / условная маршрутизация / прерывание и возобновление /
путешествие во времени / потоковая передача / визуализация / трассировка / асинхронность) находится
в **[`docs/QuickStart.md`](docs/QuickStart.md)**.

## Документация разработчика

| Документ | Содержание |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Обзор проекта: позиционирование / три обещания / слоистая архитектура / карта возможностей / три сценария / границы |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Быстрый старт: установка → минимальный граф → состояние / маршрутизация / сохраняемость / путешествие во времени / потоковая передача / асинхронность |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Руководство по разработке Agent Loop |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Руководство по разработке визуальных RPA-инструментов |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Руководство по разработке визуальной IDE для рабочих процессов |
| [`docs/features/`](docs/README.md) | 19 документов по возможностям (один к одному со скриптами-доказательствами и таблицей возможностей в `COMPAT.md`) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Документированные JSON-схемы: обмен графами / поток событий / история состояний / запрос трассировки |

Документация написана на обычном Markdown и предназначена для чтения людьми и ИИ-ассистентами
по программированию (Claude Code / Codex / OpenCode / Cline …) напрямую; входной индекс находится
в [`docs/README.md`](docs/README.md).

**Дизайн и принципы полностью публичны**: в репозитории также есть устав проекта, исследовательские
отчёты, конституция проекта и все спецификации (`specs/`), а также приёмочные скрипты в
`harness/demo/` и 19 скриптов-доказательств возможностей в `harness/demo/features/`.
**Распространяемый пакет чистый**: freegraph в PyPI содержит только код `src/freegraph/` и
необходимые метаданные (README / LICENSE / pyproject.toml) — отчёты, промпты, документация и
приёмочные скрипты никогда не `import`ируются; контроль чистоты проверяет это в конвейере релиза.

## Атрибуты наблюдаемости

> Имена атрибутов следуют семантическим соглашениям OpenTelemetry GenAI (Apache-2.0); по умолчанию
> записывается только **минимальный набор** ниже — атрибуты содержимого (`gen_ai.input.messages` …)
> не собираются.

| Уровень спана | Записываемые атрибуты | Примечания |
|---|---|---|
| Узел | **пустое отображение** | идентичность узла хранится в полях `name` / `node` |
| Модель | `gen_ai.operation.name` (всегда `chat`) · `gen_ai.request.model` (когда доступно) | источник имени модели: поле объекта `model_name` → `model`; опускается, если не читается |
| Инструмент | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (записывается даже пустым) · `gen_ai.tool.call.id` (когда вызывающий передаёт его непустым) | формат имени: `execute_tool <tool.name>` |
| Общие | `error.type` (записывается только при сбое модели / инструмента; значение `type(exc).__name__` / `_OTHER`) | спаны узлов никогда не записывают `error.type`, даже при сбое |

> Имя спана модели: `chat <model>` (когда доступно читаемое имя модели) или `chat`; имя спана
> узла = внутреннее имя узла. Устаревший `gen_ai.system` не записывается; будущий идентификатор
> провайдера будет использовать только `gen_ai.provider.name`.

## Экспорт OTLP (необязательный `[otlp]`)

Установка: `pip install "freegraph[otlp]"`. Экспортирует собственный `Span` freegraph как
**стандартный OTLP** на конечную точку / через экспортёр, **явно предоставленные пользователем**;
по умолчанию отключён, нет конечной точки по умолчанию, переменные среды не читаются, а сбои
экспорта никогда не блокируют выполнение графа.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` принимает только `host:port` (без схемы URL); `insecure=False` по умолчанию использует TLS.
- `headers` / `timeout` работают только в режиме конечной точки; режим экспортёра оставляет TLS / аутентификацию пользовательскому объекту.
- `[otlp]` включает только официальную реализацию протокола gRPC + OTel SDK; **без** `certifi` /
  метапакета HTTP-экспортёра.
- Три примера бэкендов: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**Разделение труда / пересечение**: freegraph охватывает **локальную диагностику среды выполнения**
(представления графа, снимки состояний, контрольные точки / путешествие во времени, интерактивная
отладка); OpenLIT / Langfuse / Phoenix охватывают **внешний просмотр / анализ / оценку трассировок
и управление промптами** — пересечение представляет собой **многоуровневую взаимодополняемость**,
а не замену. **Три примера рядом; рекомендация по умолчанию отсутствует.**

**Известный риск устаревания**: старый путь OpenLIT `openlit.io/docs` возвращает 404; актуальная
документация доступна по адресу `https://docs.openlit.io/latest/overview` (по состоянию на 2026-11-24).
Изменения API / версий бэкендов OTel могут сделать примеры неактуальными; HTTP-экспортёр является
**зависимостью на стороне пользователя** (его замыкание включает `certifi` (MPL-2.0), который не
входит в `[otlp]` freegraph); Phoenix распространяется по Elastic-2.0 ⇒ **только подключение,
никогда не встраивание**.

## Семантика среды выполнения и известные границы

- **Возвращаемое значение `invoke()`**: набор ключей равен набору ключей со значениями (ключи без
  значений опускаются, как в вышестоящем LangGraph) и **безопасен для повторной передачи** в качестве
  входных данных следующего `invoke()`; пустые по типу значения ключей редьюсеров (`[]` / `0`)
  сохраняются как есть.
- **Сохраняемость**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` сохраняют / изолируют / восстанавливают
  по `thread_id`; `get_state` / `get_state_history` / `update_state` обеспечивают путешествие во времени и ветвления.
- **Граница сериализации `SqliteSaver`**: по умолчанию чистый JSON (ноль сторонних зависимостей;
  несериализуемые объекты ⇒ `TypeError` + нулевая запись); **универсальная duck-typed сериализация**
  (`TypeCodec` + `with_registered_types` · инкремент 2026-12-20) позволяет **явно зарегистрированным** типам
  (например, объектам сообщений Pydantic v2) совершать цикл записи на диск и чтения — зарегистрированные типы
  кодируются через дискриминирующую обёртку `{"__type_codec__": …}` и восстанавливаются при чтении по
  зарегистрированному `type_id`; **читающая сторона должна зарегистрировать тот же `type_id`** (иначе явный
  `ValueError`), **нерегистрированные объекты по-прежнему ⇒ `TypeError` + нулевая запись**, а десериализация
  **обращается только к реестру экземпляра (никогда не импортирует / не выполняет eval по пути JSON)**;
  ортогональна `with_allowlist`, и `MemorySaver` (deepcopy) не затронут. См. машиночитаемую строку `SqliteSaver`
  в `COMPAT.md` и раздел инкремента `specs/b15f1-*`.
- **Долговременная память**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`; узлы используют их через `Runtime.store` или `get_store()`.
- **Потоковая передача**: `stream()` поддерживает 7 режимов; `version="v2"` использует единый конверт
  `{type, ns, data, ...}` (режим values также несёт `interrupts`), каждый режим несёт
  `run_id` / `thread_id`; `subgraphs=True` выдаёт `(ns, event)`; `stream_events()` возвращает
  `GraphRunStream` (проекция v3); **запись контрольных точек происходит только когда `stream_mode` включает
  `"checkpoints"`** (используйте `invoke` / `ainvoke` для авторитетного сохранения).
- **Асинхронность повсюду**: `ainvoke` / `astream` / `astream_events` / асинхронные методы состояния / асинхронные
  сохранения и хранилища; принудительный тайм-аут (`NodeTimeoutError`) и heartbeat существуют только в асинхронном
  пути (синхронные графы завершаются явной ошибкой).
- **Визуализация**: текст `draw_mermaid()` и настоящий локальный рендеринг `draw_mermaid_png()` оба
  работают без исходящего трафика; `get_graph(xray=True)` разворачивает подграфы; интерактивный интерфейс IDE
  выходит за рамки (только плоскость данных и хуки).

## Возможности → подход freegraph

> **freegraph остаётся и будет оставаться бесплатным проектом с открытым исходным кодом (MIT) · нулевые сторонние зависимости во время выполнения · никаких платных уровней и никаких планов коммерциализации или монетизации.**
> В таблице ниже столбец «LangGraph Platform» относится к возможностям **стороннего коммерческого продукта** (его сервисы обычно требуют аккаунта/облака) и приведён только как справочный для сравнения возможностей, **не связанный с freegraph**; правый столбец — локальная обработка freegraph (всё бесплатно). Таблица повторяет устав проекта §3.2 (по состоянию на **2026-11-01**) и обновляется при каждом изменении области работ.

| Возможность | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ вне области (территория платформ оценки) |
| Локальная визуализация структуры графа (mermaid) | ✅ | ✅ готово (без исходящего трафика; встроенное ядро SVG/PNG, настоящий локальный `draw_mermaid_png`) |
| Локальная запись трассировок / потоков / траекторий | ✅ | ✅ готово (локальное хранилище) |
| Снимки состояний + история контрольных точек + путешествие во времени | ✅ | ✅ готово |
| Интерактивная IDE среды выполнения графов (интерактивный просмотр узлов/рёбер + живой поток событий) | ✅ | ❌ вне области: без интерактивного интерфейса IDE (только вызываемые API / потоки событий / документированные схемы) |
| **Слой возможностей** локальной диагностики среды выполнения графов (представления mermaid + запрос трассировок + API воспроизведения, без кода интерфейса) | ✅ | ✅ готово (набор из трёх частей v1, сначала слой возможностей) |
| Хостинг развёртывания и масштабирование / Engine / Insights / Tuned Evaluators / массовый экспорт | ✅ | ❌ никогда |
| Fleet / Sandboxes / LLM Gateway (бесплатно, но с исходящим трафиком) | ✅ | ❌ никогда |

## Зависимости

**Ноль зависимостей в базовой установке** — у `pip install freegraph` пустое поле `dependencies`;
минимальная версия Python — **3.11**. **Единственная** необязательная зависимость в метаданных
дистрибутива — `[otlp]` (экспорт OTLP gRPC, не устанавливается по умолчанию):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Ещё четыре дополнительных расширения (структурированная схема состояния / сериализация контрольных
> точек / ядро наблюдаемости / рендеринг PNG) прошли предварительную проверку лицензий в репозитории
> и будут оценены для метаданных дистрибутива в v2.0; **ни одно из них не требуется ядру**.

## Разработка и приёмка

> **CI должен быть зелёным перед слиянием** — многоплатформенная матрица покрывает полный набор
> тестов и 10 ворот качества (скрипты в `harness/scripts/gates/`).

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

- Реестр скриптов-доказательств возможностей и примечания к HTML-отчётам: [`harness/demo/README.md`](harness/demo/README.md);
- записи и свидетельства ручной приёмки: `harness/verification/`.

## Матрица совместимости API

> **Единственный источник истины** — матрица совместимости по символам / элементам находится в корне
> репозитория в [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> Этот README хранит **только** эту ссылку плюс таблицу «Возможности → подход freegraph» и
> никогда не содержит вторую полную матрицу.
>
> **Цель совместимости — взаимодействие, а не аффилиация** — у freegraph нет аффилиации,
> авторизации или партнёрства с LangChain / LangGraph / LangSmith, и она не использует их
> товарные знаки, логотипы, фирменные цвета или официальные тексты.
>
> `COMPAT.md` также содержит: **таблицу возможностей** (возможность разработчика ↔ скрипт-доказательство ↔
> документ разработчика · 19 строк один к одному), статус завершения v1 и журнал поставки, таблицу покрытия Q3,
> строки нижестоящих проектов, свидетельства и источники, а также правила сопровождения.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
