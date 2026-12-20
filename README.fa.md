# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · محیط اجرای گراف بدون وابستگی** — جریان‌های چندمرحله‌ای را که متوقف می‌شوند، به تأیید نیاز دارند و باید دوباره پخش شوند، به برنامه‌های گراف قابل‌اعتماد تبدیل کنید.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · **فارسی**

> **وضعیت**: همه قابلیت‌های v1.0 تحویل داده شده‌اند؛ خط انتشار هنوز جایگزین `0.0.x` است
> و در بسته‌بندی v1.0 از آن خط خارج خواهد شد.

> **پیاده‌سازی مستقل**: freegraph یک پیاده‌سازی مستقل است و **محصول LangChain Inc. نیست** —
> هیچ وابستگی، مجوز یا مشارکتی با LangChain / LangGraph / LangSmith ندارد. این نام‌ها فقط برای
> توصیف **هدف سازگاری API** آمده‌اند (APIهای هم‌نام مهاجرت را آسان می‌کنند) و به معنای وابستگی نیستند؛
> ماتریس هم‌ارزی هر نماد در **`COMPAT.md`** در ریشهٔ مخزن قرار دارد (منبع واحد حقیقت).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

سه وعدهٔ عمومی:

| وعده | معنا |
|---|---|
| **بدون حساب کاربری** | نیازی به حساب، کلید API یا کلید مجوز نیست |
| **بدون خروج داده** | خودِ freegraph هرگز اتصال خروجی برقرار نمی‌کند و هرگز کد کاربر را از اتصال به اینترنت منع نمی‌کند |
| **بدون وابستگی زمان اجرای شخص ثالث** | نصب پایه هیچ بستهٔ شخص ثالثی را وارد نمی‌کند — پس از `pip install freegraph`، پوشهٔ site-packages فقط شامل freegraph است |

## چرا freegraph

- **۸۰٪ ارزش در محیط اجراست**: کاهش‌دهنده‌های حالت، مسیریابی شرطی، انشعاب موازی،
  زیرگراف‌ها، توقف / ازسرگیری، ماندگاری ایست‌نقطه، سفر در زمان، تلاش مجدد / حافظه نهان /
  مهلت زمانی در سطح گره، حافظهٔ بلندمدت Store و سطح کامل ناهمگام — نه یک ابزار ترسیم، بلکه
  یک هستهٔ اجرای قابل‌توقف، قابل‌ازسرگیری و قابل‌رصد برای جریان‌های چندمرحله‌ای.
- **داده‌ها قابل صدور و فراخوانی هستند**: ساختار گراف به متن mermaid / PNG واقعی و محلی /
  قالب تبادل JSON صادر می‌شود؛ جریان‌های رویداد و ردهای زمان اجرا به پلتفرم‌های شخص ثالث
  صادر می‌شوند (OTLP → Langfuse / Phoenix / OpenLIT)؛ APIهای تاریخچهٔ حالت و پرس‌وجوی رد
  برای ساخت IDE / ابزارهای RPA اختصاصی در اختیار شخص ثالث قرار دارند.
- **بدون هیچ بار اضافی**: صفر وابستگی زمان اجرای شخص ثالث، صفر خروج داده، صفر حساب کاربری؛
  Python ≥ 3.11، فقط کتابخانهٔ استاندارد.

| در حال ساختن… | freegraph ارائه می‌دهد |
|---|---|
| حلقهٔ عامل (Agent Loop) | حالت پیام‌ها، حلقه‌های ابزار، تأیید انسانی، حافظهٔ نشست، خروجی جریانی |
| ابزارهای RPA / خودکارسازی | هستهٔ هماهنگ‌سازی قابل‌اعتماد: تلاش مجدد / مهلت زمانی / تأیید / ازسرگیری از نقطهٔ توقف / ممیزی بازپخش |
| IDE بصری جریان کار | ساختار گراف، جریان رویدادهای زنده، تاریخچهٔ حالت، قلاب‌های پرس‌وجوی رد و قالب تبادل JSON |

## معماری در یک نگاه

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

توسعه‌دهندگان فقط نمادهای فاساد را از `freegraph.graph` وارد می‌کنند؛ هنگامی که به کلاس‌های داده /
ماندگاری / رصدپذیری / رندر نیاز دارید، از زیربستهٔ مربوطه وارد کنید.

## ۱۹ قابلیت اصلی (هر یک با نمایش تصویری)

> به ترتیب پیشنهادی ارائه شده‌اند — **ابتدا حلقهٔ اصلی ابزار عامل**، سپس بقیهٔ
> قابلیت‌های زمان اجرا. همهٔ تصویرها توسط رندرکنندهٔ محلی خود freegraph ترسیم شده‌اند (همان
> هستهٔ SVG / PNG · صفر خروج داده · صفر وابستگی شخص ثالث)؛ هر قابلیت یک اسکریپت اثبات قابل‌اجرا دارد
> که یک گزارش HTML تولید می‌کند. همه را اجرا کنید:
> `python harness/demo/features/run_all.py` → فایل `harness/demo/features/out/INDEX.html` را باز کنید.
> مستندات توسعه‌دهنده زیر `docs/` در حال حاضر به زبان چینی نوشته شده‌اند؛ اثبات‌های قابل‌اجرا و
> طرح‌واره‌های مستندشده مستقل از زبان هستند.

| تصویر | قابلیت (معرفی + مستندات + اسکریپت اثبات) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **حلقهٔ ابزار عامل**<br>سناریوی اصلی: گرهٔ مدل در صورت نیاز `tool_calls` تولید می‌کند، یک یال شرطی به گرهٔ ابزارها مسیریابی می‌کند که آن‌ها را اجرا و یک ToolMessage برمی‌گرداند، و سپس به مدل بازمی‌گردد تا پاسخ نهایی؛ قابل‌پخش جریانی، قابل‌ذخیره در ایست‌نقطه و می‌توان تأیید انسانی را در آن قرار داد.<br>[مستندات](docs/features/19_agent_loop.md) · [اثبات](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **ساخت و اعتبارسنجی گراف**<br>گره‌ها، یال‌های ایستا، یال‌های شرطی، یال‌های اتصال چندمنبعی و میان‌بر یک‌خطی را با `StateGraph` هم‌نام با بالادست تعریف کنید؛ اعتبارسنجی زمان ساخت روی ورودی نامعتبر به‌صراحت خطا می‌دهد؛ هیچ‌چیز پیش از `compile()` اجرا نمی‌شود.<br>[مستندات](docs/features/01_graph_building.md) · [اثبات](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **حالت و کاهش‌دهنده‌ها**<br>طرح‌واره‌های TypedDict / dataclass / duck؛ کاهش‌دهنده‌های `Annotated` در برابر بازنویسی فیلد ساده؛ `MessagesState` + `add_messages` داخلی برای افزودن / جایگزینی / حذف بر اساس شناسهٔ پیام.<br>[مستندات](docs/features/02_state_reducers.md) · [اثبات](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **مسیریابی شرطی**<br>گام بعدی را از حالت زمان اجرا انتخاب کنید: مسیریاب نوشته‌های تازهٔ گرهٔ مبدأ را می‌بیند؛ `path_map` در سه شکل، بازگرداندن `END` برای توقف، بازگرداندن یک دنباله برای هدف‌های موازی در همان دور.<br>[مستندات](docs/features/03_conditional_routing.md) · [اثبات](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **جریانی‌سازی**<br>هفت `stream_mode` (values / updates / checkpoints / tasks / debug / messages / custom)، پوشش v2، `get_stream_writer()` برای رویدادهای سفارشی درون گره‌ها، و برون‌نمایی‌های `stream_events()`.<br>[مستندات](docs/features/04_streaming.md) · [اثبات](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **ایست‌نقطه‌ها و نشست‌ها**<br>`MemorySaver` / `SqliteSaver` نمای فوری‌ها را برای هر `thread_id` ذخیره و جدا نگه می‌دارند؛ `get_state` / `get_state_history`، کپی / حذف رشته؛ Sqlite پس از راه‌اندازی مجدد فرآیند باقی می‌ماند؛ **تسلسل duck-typed عمومی** (`TypeCodec` + `with_registered_types`) به انواع ثبت‌شده (مانند اشیاء پیام Pydantic) اجازه رفت‌وبرگشت به دیسک می‌دهد — **بدون وابستگی pydantic · غیرسازی‌شناسی کنترل‌شده (فقط جستجوی رجیستری · هرگز واردات از طریق مسیر)**.<br>[مستندات](docs/features/05_checkpointing.md) · [اثبات](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **سفر در زمان**<br>هر نمای فوری تاریخی را دوباره پخش کنید؛ `update_state` حالت را بازنویسی و یک خط زمانی جدید منشعب می‌کند بدون آلوده کردن خط اصلی؛ `bulk_update_state` برای زنجیره‌های مرتب گام‌های فوق‌سنگین.<br>[مستندات](docs/features/06_time_travel.md) · [اثبات](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **انسان در حلقه**<br>`interrupt(payload)` یک گره را معلق و ماندگار می‌کند؛ از بیرون با `Command(resume=value)` ازسر بگیرید؛ نقاط توقف ایستا و نقشه‌های ازسرگیری به‌ازای شناسه برای توقف‌های موازی.<br>[مستندات](docs/features/07_hitl.md) · [اثبات](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **مبتدای Command**<br>یک گره `Command(update=..., goto=...)` را برمی‌گرداند تا حالت را به‌روزرسانی و در یک گام مسیریابی کند؛ فهرست‌های دستور برای هدف‌های موازی؛ `Command(resume=...)` برای ازسرگیری.<br>[مستندات](docs/features/08_command.md) · [اثبات](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **انشعاب Send**<br>موازی‌سازی را در زمان اجرا تصمیم بگیرید: `Send` / `list[Send]` را برای map-reduce برگردانید و نتایج را کاهش دهید؛ توصیف‌گرهای ۵کلیدی وظیفهٔ انشعاب از جریان‌های trace + tasks قابل بازسازی هستند.<br>[مستندات](docs/features/09_fanout.md) · [اثبات](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **زیرگراف‌ها و عبور از لایه‌ها**<br>یک زیرگراف کامپایل‌شده را به‌عنوان گرهٔ والد با حالت مشترک دوباره استفاده کنید؛ `get_graph(xray=True)` آن را باز می‌کند؛ توقف‌های فرزند به والد حباب می‌کنند؛ `Command.PARENT` کنترل را به بالادست برمی‌گرداند.<br>[مستندات](docs/features/10_subgraphs.md) · [اثبات](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **پایان‌بخش سراسری defer**<br>`add_node(..., defer=True)` یک‌بار پس از آرام شدن کل گراف اجرا می‌شود — برای پایان‌های خلاصه‌سازی / پاک‌سازی / اطلاع‌رسانی؛ با انشعاب و شاخه‌های موازی کار می‌کند.<br>[مستندات](docs/features/11_defer.md) · [اثبات](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **سیاست‌های گره**<br>شش کلیدواژهٔ `add_node`: `retry_policy`، `cache_policy`، `error_handler`، `timeout`، `input_schema`، `trace_policy`.<br>[مستندات](docs/features/12_node_policies.md) · [اثبات](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **تزریق زمان اجرا و زمینه**<br>`runtime: Runtime` را اعلام کنید تا تزریق دریافت کنید: `context` (تبدیل‌شده به duck توسط `context_schema`)، `execution_info`، `store`، `stream_writer`؛ به‌علاوه `get_store()` / `get_stream_writer()`.<br>[مستندات](docs/features/13_runtime_context.md) · [اثبات](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **حافظهٔ بلندمدت Store**<br>حافظهٔ کلید-مقدار فضای‌نام‌دار: `InMemoryStore` / `SqliteStore` با جست‌وجو، عملیات دسته‌ای و TTL؛ از طریق `compile(store=...)` تزریق کنید و از `runtime.store` / `get_store()` استفاده کنید.<br>[مستندات](docs/features/14_store.md) · [اثبات](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **ناهمگام در همه‌جا**<br>هستهٔ native-asyncio: `ainvoke` / `astream` / `astream_events`، متدهای حالت ناهمگام، انشعاب ناهمگام، مهلت‌های زمانی اعمال‌شده با ضربان، `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[مستندات](docs/features/15_async.md) · [اثبات](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **رصدپذیری**<br>ذخیره‌سازی محلی trace / span با `TraceQuery`؛ `invoke_model` / `invoke_tool` زیرspanهای OTel GenAI semconv تولید می‌کنند؛ `OtlpExporter` به Langfuse / Phoenix / OpenLIT صادر می‌کند.<br>[مستندات](docs/features/16_observability.md) · [اثبات](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **تصویرسازی گراف**<br>`get_graph().draw_mermaid()` متن خالص، صفر خروج داده؛ `draw_mermaid_png()` رندر واقعی و محلی (صفر وابستگی)؛ `xray` زیرگراف‌ها را باز می‌کند؛ نشانگرهای فراداده / defer / نقطهٔ توقف رندر می‌شوند.<br>[مستندات](docs/features/17_visualization.md) · [اثبات](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **تبادل JSON گراف**<br>گراف را به JSON قابل‌ویرایش و مناسب ویرایشگر صادر کنید (گره‌ها / یال‌ها / برچسب‌های شرطی / فراداده) و یک `StateGraph` را از آن بازسازی کنید — پروتکل تبادل برای ابزارهای IDE / RPA.<br>[مستندات](docs/features/18_json_exchange.md) · [اثبات](harness/demo/features/18_json_exchange.py) |

## شروع سریع

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

گراف حداقلی:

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

راهنمای کامل شروع (حالت / مسیریابی شرطی / توقف-ازسرگیری / سفر در زمان / جریانی‌سازی /
تصویرسازی / ردگیری / ناهمگام) در **[`docs/QuickStart.md`](docs/QuickStart.md)** قرار دارد.

## مستندات توسعه‌دهنده

| سند | محتوا |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | نمای کلی پروژه: جایگاه‌یابی / سه وعده / معماری لایه‌ای / نقشهٔ قابلیت‌ها / سه سناریو / مرزها |
| [`docs/QuickStart.md`](docs/QuickStart.md) | شروع سریع: نصب → گراف حداقلی → حالت / مسیریابی / ماندگاری / سفر در زمان / جریانی‌سازی / ناهمگام |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | راهنمای توسعهٔ حلقهٔ عامل (Agent Loop) |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | راهنمای توسعهٔ ابزارهای RPA بصری |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | راهنمای توسعهٔ IDE بصری جریان کار |
| [`docs/features/`](docs/README.md) | ۱۹ سند قابلیت (یک‌به‌یک با اسکریپت‌های اثبات و جدول قابلیت‌های `COMPAT.md`) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | طرح‌واره‌های JSON مستندشده: تبادل گراف / جریان رویداد / تاریخچهٔ حالت / پرس‌وجوی رد |

مستندات به صورت Markdown ساده هستند و برای خواندن مستقیم توسط انسان‌ها و دستیارهای کدنویسی هوش مصنوعی
(Claude Code / Codex / OpenCode / Cline …) در نظر گرفته شده‌اند؛ فهرست ورودی در
[`docs/README.md`](docs/README.md).

**طراحی و اصول کاملاً عمومی هستند**: مخزن همچنین شامل منشور پروژه، گزارش‌های پژوهشی،
قانون اساسی پروژه و همهٔ مشخصات (`specs/`) است، به‌علاوه اسکریپت‌های پذیرش در
`harness/demo/` و ۱۹ اسکریپت اثبات قابلیت در `harness/demo/features/`.
**بستهٔ توزیع‌شده پاک است**: freegraph در PyPI فقط کد `src/freegraph/` به‌همراه فرادادهٔ
لازم (README / LICENSE / pyproject.toml) را ارسال می‌کند — گزارش‌ها، پرامپت‌ها، مستندات و اسکریپت‌های
پذیرش هرگز `import` نمی‌شوند؛ یک دروازهٔ خلوص این را در خط لولهٔ انتشار تضمین می‌کند.

## ویژگی‌های رصدپذیری

> نام ویژگی‌ها از قراردادهای معنایی GenAI در OpenTelemetry (Apache-2.0) پیروی می‌کنند؛ به صورت پیش‌فرض
> فقط **مجموعهٔ حداقلی** زیر نوشته می‌شود — ویژگی‌های محتوا (`gen_ai.input.messages` …)
> جمع‌آوری نمی‌شوند.

| سطح Span | ویژگی‌های نوشته‌شده | یادداشت‌ها |
|---|---|---|
| Node | **نگاشت خالی** | هویت گره در فیلدهای `name` / `node` قرار دارد |
| Model | `gen_ai.operation.name` (همیشه `chat`) · `gen_ai.request.model` (وقتی قابل خواندن باشد) | منبع نام مدل: شیء `model_name` → `model`؛ در صورت عدم خوانایی حذف می‌شود |
| Tool | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (حتی وقتی خالی است هم نوشته می‌شود) · `gen_ai.tool.call.id` (وقتی فراخوان‌کننده مقدار غیرخالی ارائه دهد) | قالب نام: `execute_tool <tool.name>` |
| Common | `error.type` (فقط در شکست مدل / ابزار نوشته می‌شود؛ مقدار `type(exc).__name__` / `_OTHER`) | spanهای گره هرگز `error.type` را حتی در شکست نمی‌نویسند |

> نام span مدل: `chat <model>` (وقتی نام مدل قابل خواندنی وجود دارد) یا `chat`؛ نام span گره =
> نام داخلی گره. `gen_ai.system` منسوخ نوشته نمی‌شود؛ یک شناسهٔ ارائه‌دهندهٔ آینده فقط از
> `gen_ai.provider.name` استفاده خواهد کرد.

## صادرات OTLP (اختیاری `[otlp]`)

نصب: `pip install "freegraph[otlp]"`. `Span` خود freegraph را به صورت **OTLP استاندارد** به
یک نقطهٔ پایانی / صادرکننده‌ای که **صریحاً توسط کاربر ارائه شده** صادر می‌کند؛ به صورت پیش‌فرض غیرفعال است،
نقطهٔ پایانی پیش‌فرض ندارد، متغیرهای محیطی را نمی‌خواند و خطاهای صادرات هرگز اجرای گراف را مسدود نمی‌کنند.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` فقط `host:port` را می‌پذیرد (بدون طرح URL)؛ `insecure=False` به صورت پیش‌فرض TLS است.
- `headers` / `timeout` فقط مخصوص حالت endpoint هستند؛ حالت exporter، TLS / احراز هویت را به شیء کاربر واگذار می‌کند.
- `[otlp]` فقط پیاده‌سازی رسمی پروتکل gRPC + OTel SDK را ارائه می‌دهد؛ **بدون** `certifi` /
  متابستهٔ صادرکنندهٔ HTTP.
- سه نمونهٔ پشتیبان: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**تقسیم کار / هم‌پوشانی**: freegraph **تشخیص محلی زمان اجرا** را پوشش می‌دهد (نمای گراف‌ها،
نمای فوری‌های حالت، ایست‌نقطه / سفر در زمان، اشکال‌زدایی تعاملی)؛ OpenLIT / Langfuse / Phoenix
**مرور / تحلیل / ارزیابی / مدیریت پرامپت رد خارجی** را پوشش می‌دهند — هم‌پوشانی
**مکمل‌بودن لایه‌ای** است، نه جایگزینی. **سه نمونه در کنار هم؛ بدون توصیهٔ پیش‌فرض.**

**خطر شناخته‌شدهٔ کهنگی**: مسیر قدیمی OpenLIT یعنی `openlit.io/docs` خطای ۴۰۴ می‌دهد؛ مستندات فعلی در
`https://docs.openlit.io/latest/overview` قرار دارند (به‌روز تا 2026-11-24). تغییرات API / نسخهٔ پشتیبان OTel
ممکن است نمونه‌ها را بی‌اعتبار کند؛ صادرکنندهٔ HTTP یک **وابستگی سمت کاربر** است (بستار آن شامل
`certifi` (MPL-2.0) است که بخشی از `[otlp]` در freegraph نیست)؛ Phoenix با Elastic-2.0 است ⇒
**فقط اتصال، هرگز جاسازی نکنید**.

## معناشناسی زمان اجرا و مرزهای شناخته‌شده

- **مقدار بازگشتی `invoke()`**: مجموعهٔ کلیدها برابر مجموعهٔ کلیدهای دارای مقدار است (کلیدهای بدون مقدار
  حذف می‌شوند، مانند LangGraph بالادست) و **برای بازخورد به‌عنوان ورودی `invoke()` بعدی امن است**؛
  مقادیر خالی نوعی برای کلیدهای کاهش‌دهنده (`[]` / `0`) همان‌گونه حفظ می‌شوند.
- **ماندگاری**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` برای هر `thread_id` ذخیره / جدا /
  بازیابی می‌کنند؛ `get_state` / `get_state_history` / `update_state` سفر در زمان و انشعاب‌ها را پشتیبانی می‌کنند.
- **مرز تسلسل `SqliteSaver`**: به‌طور پیش‌فرض JSON خالص (بدون وابستگی به شخص ثالث؛ اشیاء غیرقابل تسلسل ⇒ `TypeError` + نوشتن صفر)؛ **تسلسل duck-typed عمومی** (`TypeCodec` + `with_registered_types` · افزودهٔ 2026-12-20) به انواع **به‌صراحت ثبت‌شده** (مانند اشیاء پیام Pydantic v2) اجازه رفت‌وبرگشت به دیسک می‌دهد — انواع ثبت‌شده از طریق یک بستهٔ ممیز `{"__type_codec__": …}` کدگذاری می‌شوند و هنگام خواندن با `type_id` ثبت‌شده بازسازی می‌شوند؛ **طرف خواننده باید همان `type_id` را ثبت کند** (در غیر این صورت `ValueError` صریح)، **اشیاء ثبت‌نشده همچنان ⇒ `TypeError` + نوشتن صفر**، و غیرسازی‌شناسی **فقط به رجیستری نمونه مراجعه می‌کند (هرگز از طریق مسیر JSON واردات / eval نمی‌کند)**؛ موازی و متعامد با `with_allowlist`، و `MemorySaver` (deepcopy) بی‌تأثیر می‌ماند. برای جزئیات به سطر ماشین‌خوان `SqliteSaver` در `COMPAT.md` و بخش افزودهٔ `specs/b15f1-*` مراجعه کنید.
- **حافظهٔ بلندمدت**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`؛ گره‌ها از طریق `Runtime.store` یا `get_store()` از آن استفاده می‌کنند.
- **جریانی‌سازی**: `stream()` از ۷ حالت پشتیبانی می‌کند؛ `version="v2"` از پوشش یکپارچهٔ
  `{type, ns, data, ...}` استفاده می‌کند (حالت values همچنین `interrupts` را حمل می‌کند)، هر حالت
  `run_id` / `thread_id` را حمل می‌کند؛ `subgraphs=True` مقدار `(ns, event)` تولید می‌کند؛ `stream_events()`
  یک `GraphRunStream` برمی‌گرداند (برون‌نمایی v3)؛ **نوشتن ایست‌نقطه فقط زمانی رخ می‌دهد که `stream_mode` شامل
  `"checkpoints"` باشد** (برای ماندگاری معتبر از `invoke` / `ainvoke` استفاده کنید).
- **ناهمگام در همه‌جا**: `ainvoke` / `astream` / `astream_events` / متدهای حالت ناهمگام / ذخیره‌سازها و انبارهای
  ناهمگام؛ مهلت زمانی اعمال‌شده (`NodeTimeoutError`) و ضربان فقط در مسیر ناهمگام وجود دارند
  (گراف‌های همگام به‌صراحت خطا می‌دهند).
- **تصویرسازی**: متن `draw_mermaid()` و رندر واقعی محلی `draw_mermaid_png()` هر دو
  بدون خروج داده هستند؛ `get_graph(xray=True)` زیرگراف‌ها را باز می‌کند؛ رابط کاربری IDE تعاملی خارج از
  دامنه است (فقط صفحهٔ داده و قلاب‌ها).

## قابلیت ← جایگاه در freegraph

> **freegraph یک پروژه رایگان و متن‌باز (MIT) است و خواهد ماند · صفر وابستگی زمان اجرا از شخص ثالث · هیچ رده پولی و هیچ برنامه تجاری‌سازی یا درآمدزایی.**
> در جدول زیر، ستون 'LangGraph Platform' به قابلیت‌های **یک محصول تجاری شخص ثالث** اشاره دارد (خدمات آن معمولاً به حساب/ابر نیاز دارد) و فقط به عنوان مرجع مقایسه قابلیت‌ها گنجانده شده و **هیچ ارتباطی با freegraph ندارد**؛ ستون راست، رسیدگی محلی freegraph است (همه رایگان). جدول بازتاب‌دهنده مندرجات §3.2 طرح پروژه (تا **2026-11-01**) است و با هر تغییر دامنه به‌روزرسانی می‌شود.

| قابلیت | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ خارج از دامنه (قلمرو پلتفرم ارزیابی) |
| تصویرسازی محلی ساختار گراف (mermaid) | ✅ | ✅ انجام‌شده (صفر خروج داده؛ هستهٔ SVG/PNG داخلی، `draw_mermaid_png` واقعی و محلی) |
| ضبط محلی رد / رشته / مسیر | ✅ | ✅ انجام‌شده (ذخیره‌سازی محلی) |
| نمای فوری حالت + تاریخچهٔ ایست‌نقطه + سفر در زمان | ✅ | ✅ انجام‌شده |
| IDE تعاملی زمان اجرای گراف (نمای تعاملی گره/یال + جریان رویداد زنده) | ✅ | ❌ خارج از دامنه: بدون رابط IDE تعاملی (فقط APIهای قابل‌فراخوانی / جریان‌های رویداد / طرح‌واره‌های مستند) |
| **لایهٔ قابلیت** تشخیص محلی زمان اجرای گراف (نمای mermaid + پرس‌وجوی رد + API بازپخش، بدون کد رابط کاربری) | ✅ | ✅ انجام‌شده (مجموعهٔ سه‌تکهٔ v1، ابتدا لایهٔ قابلیت) |
| میزبانی استقرار و مقیاس‌پذیری / Engine / Insights / Tuned Evaluators / صادرات انبوه | ✅ | ❌ هرگز |
| Fleet / Sandboxes / LLM Gateway (رایگان اما با خروج داده) | ✅ | ❌ هرگز |

## وابستگی‌ها

**صفر وابستگی در نصب پایه** — `pip install freegraph` دارای `dependencies` خالی است؛
حداقل Python برابر **3.11** است. **تنها** وابستگی اختیاری در فرادادهٔ توزیع
`[otlp]` است (صادرات OTLP gRPC، به صورت پیش‌فرض نصب نمی‌شود):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> چهار افزونهٔ اختیاری دیگر (طرح‌وارهٔ ساختارمند حالت / سریال‌سازی ایست‌نقطه /
> هستهٔ رصدپذیری / رندر PNG) پیش‌اعتبارسنجی مجوز را درون مخزن تکمیل کرده‌اند و
> در v2.0 از نظر فرادادهٔ توزیع ارزیابی خواهند شد؛ **هیچ‌یک برای هسته الزامی نیست**.

## توسعه و پذیرش

> **CI پیش از ادغام باید سبز باشد** — یک ماتریس چندسکویی کل مجموعهٔ آزمون‌ها و ۱۰
> دروازهٔ کیفیت را پوشش می‌دهد (اسکریپت‌ها در `harness/scripts/gates/`).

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

- فهرست اسکریپت‌های اثبات قابلیت و یادداشت‌های گزارش HTML: [`harness/demo/README.md`](harness/demo/README.md)؛
- سوابق پذیرش دستی و شواهد: `harness/verification/`.

## ماتریس سازگاری API

> **منبع واحد حقیقت** ماتریس سازگاری هر نماد / هر آیتم در ریشهٔ مخزن
> در [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md) قرار دارد.
> این README **فقط** همان اشاره‌گر به‌همراه جدول «قابلیت ← جایگاه در freegraph» را نگه می‌دارد و
> هرگز ماتریس کامل دوم را ندارد.
>
> **نیت سازگاری interoperable بودن است، نه وابستگی** — freegraph هیچ وابستگی، مجوز یا مشارکتی
> با LangChain / LangGraph / LangSmith ندارد و از هیچ‌یک از علائم تجاری، لوگوها، رنگ‌های برند یا متن
> رسمی آن‌ها استفاده نمی‌کند.
>
> `COMPAT.md` همچنین شامل: **جدول قابلیت‌ها** (قابلیت توسعه‌دهنده ↔ اسکریپت اثبات ↔ سند
> توسعه‌دهنده · ۱۹ ردیف یک‌به‌یک)، وضعیت تکمیل v1 و دفتر تحویل، جدول پوشش Q3،
> ردیف‌های پایین‌دستی، شواهد و منابع، و قوانین نگهداری است.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
