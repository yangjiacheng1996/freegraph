# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · بيئة تشغيل رسوم بيانية بلا تبعيات** — حوّل التدفقات متعددة الخطوات التي تنقطع وتحتاج إلى موافقة ويجب إعادة تشغيلها إلى برامج رسم بياني موثوقة.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · **العربية** · [فارسی](README.fa.md)

> **الحالة**: جميع قدرات v1.0 مُسلَّمة؛ لا يزال خط الإصدار على `0.0.x`
> كعنصر نائب وسيغادره عند تغليف v1.0.

> **تنفيذ مستقل**: freegraph تنفيذ مستقل و**ليس منتجًا من LangChain Inc.** — لا انتماء ولا
> تفويض ولا شراكة مع LangChain / LangGraph / LangSmith. تظهر تلك الأسماء فقط لوصف
> **هدف التوافق مع API** (تسهّل الواجهات المتطابقة الاسم الترحيل) ولا تعني أي انتماء؛ مصفوفة
> التكافؤ لكل رمز توجد في **`COMPAT.md`** في جذر المستودع (المصدر الوحيد للحقيقة).

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

ثلاثة وعود عامة:

| الوعد | المعنى |
|---|---|
| **صفر حساب** | لا حاجة إلى حساب أو مفتاح API أو مفتاح ترخيص |
| **صفر خروج** | freegraph **نفسه** لا يبدأ أبدًا أي اتصال صادر، ولا يمنع أبدًا كود المستخدم من الاتصال بالإنترنت |
| **صفر تبعيات وقت تشغيل من طرف ثالث** | التثبيت الأساسي لا يجلب أي حزم من طرف ثالث — بعد `pip install freegraph`، لا يحتوي site-packages إلا على freegraph |

## لماذا freegraph

- **80% من القيمة هي بيئة التشغيل**: مخفضات الحالة، التوجيه الشرطي، التوزيع المتوازي،
  الرسوم الفرعية، interrupt / resume، حفظ نقاط التحقق، السفر عبر الزمن، إعادة المحاولة / التخزين
  المؤقت / المهلة على مستوى العقدة، مخزن الذاكرة طويلة الأمد Store وسطح غير متزامن كامل — ليست
  أداة رسم، بل نواة تنفيذ قابلة للمقاطعة والاستئناف والمراقبة للتدفقات متعددة الخطوات.
- **البيانات قابلة للتصدير والاستدعاء**: تُصدَّر بنية الرسم إلى نص mermaid / ملف PNG محلي حقيقي /
  تنسيق تبادل JSON؛ وتُصدَّر تيارات أحداث وقت التشغيل والتتبعات إلى منصات طرف ثالث
  (OTLP → Langfuse / Phoenix / OpenLIT)؛ وتُترك واجهات تاريخ الحالة واستعلام التتبعات لأطراف
  ثالثة لبناء أدوات IDE / RPA الخاصة بها.
- **صفر عبء**: صفر تبعيات وقت تشغيل من طرف ثالث، صفر خروج، صفر حساب؛
  Python ≥ 3.11، والمكتبة القياسية فقط.

| ما الذي تبنيه… | ما يوفره freegraph |
|---|---|
| حلقة الوكيل (Agent Loop) | حالة الرسائل، حلقات الأدوات، موافقة الإنسان، ذاكرة الجلسة، مخرجات متدفقة |
| أدوات RPA / الأتمتة | نواة تنسيق موثوقة: إعادة المحاولة / المهلة / الموافقة / الاستئناف من نقطة التوقف / تدقيق إعادة التشغيل |
| بيئة تطوير مرئية لسير العمل (IDE) | بنية الرسم، تيارات الأحداث الحية، تاريخ الحالة، خطافات استعلام التتبعات وتنسيق تبادل JSON |

## نظرة سريعة على البنية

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

لا يستورد المطورون إلا رموز الواجهة من `freegraph.graph`؛ استورد من الحزمة الفرعية المطابقة
عندما تحتاج إلى فئات البيانات / الاستمرارية / المراقبة / العرض.

## 19 ميزة أساسية (موضحة واحدة تلو الأخرى)

> معروضة بالترتيب الموصى به — **حلقة الوكيل الرئيسية أولًا**، ثم بقية قدرات بيئة التشغيل.
> كل توضيح مرسوم بعارض freegraph المحلي الخاص (نفس نواة SVG / PNG · صفر خروج · صفر تبعيات من
> طرف ثالث)؛ كل ميزة تأتي مع نص برهاني قابل للتشغيل يُصدر تقرير HTML. شغّلها جميعًا:
> `python harness/demo/features/run_all.py` ← افتح `harness/demo/features/out/INDEX.html`.
> وثائق المطورين تحت `docs/` مكتوبة حاليًا بالصينية؛ أما البراهين القابلة للتشغيل والمخططات
> الموثقة فهي محايدة لغويًا.

| التوضيح | الميزة (مقدمة + وثائق + نص برهاني) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **حلقة أدوات الوكيل**<br>السيناريو الرئيسي: عقدة النموذج تُصدر `tool_calls` عند الحاجة، ومسار شرطي يوجّه إلى عقدة الأدوات التي تنفذ وتعيد ToolMessage، ثم يعود إلى النموذج حتى الإجابة النهائية؛ قابل للتدفق، وقابل لحفظ نقاط التحقق، ويمكن إدراج موافقة الإنسان.<br>[الوثائق](docs/features/19_agent_loop.md) · [البرهان](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **بناء الرسم البياني والتحقق منه**<br>عرّف العقد، والحواف الثابتة، والحواف الشرطية، وحواف الدمج متعددة المصادر، والسكر السطري الواحد باستخدام `StateGraph` المطابق للمصدر الأعلى؛ يفشل التحقق وقت البناء صراحةً عند إدخال غير صالح؛ لا يُنفَّذ شيء قبل `compile()`.<br>[الوثائق](docs/features/01_graph_building.md) · [البرهان](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **الحالة والمخفضات**<br>مخططات TypedDict / dataclass / duck؛ مخفضات `Annotated` مقابل الكتابة فوق الحقل العادي؛ `MessagesState` + `add_messages` المدمجة للإضافة / الاستبدال / الحذف حسب معرّف الرسالة.<br>[الوثائق](docs/features/02_state_reducers.md) · [البرهان](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **التوجيه الشرطي**<br>اختر الخطوة التالية من حالة وقت التشغيل: يرى الموجّه كتابات عقدة المصدر الطازجة؛ `path_map` بثلاث أشكال، أعد `END` للتوقف، وأعد متتالية لأهداف متوازية في الجولة نفسها.<br>[الوثائق](docs/features/03_conditional_routing.md) · [البرهان](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **التدفق**<br>سبعة `stream_mode` (values / updates / checkpoints / tasks / debug / messages / custom)، وغلاف v2، و`get_stream_writer()` للأحداث المخصصة داخل العقد، وإسقاطات `stream_events()`.<br>[الوثائق](docs/features/04_streaming.md) · [البرهان](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **نقاط التحقق والجلسات**<br>`MemorySaver` / `SqliteSaver` تحفظ اللقطات وتعزلها لكل `thread_id`؛ `get_state` / `get_state_history`، نسخ / حذف الخيط؛ وSqlite يصمد أمام إعادة تشغيل العملية؛ **تسلسل duck-typed عام** (`TypeCodec` + `with_registered_types`) يتيح للأنواع المسجلة (مثل كائنات رسائل Pydantic) الانتقال ذهابًا وإيابًا إلى القرص — **بدون أي اعتماد على pydantic · إلغاء تسلسل مُتحكم به (استعلام السجل فقط · لا يستورد أبدًا عبر المسار)**.<br>[الوثائق](docs/features/05_checkpointing.md) · [البرهان](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **السفر عبر الزمن**<br>أعد تشغيل أي لقطة تاريخية؛ `update_state` يعيد كتابة الحالة ويتشعب بخط زمني جديد دون تلويث الأصل؛ `bulk_update_state` لسلاسل الخطوات الفائقة المرتبة.<br>[الوثائق](docs/features/06_time_travel.md) · [البرهان](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **الإنسان في الحلقة**<br>`interrupt(payload)` يوقف عقدة مؤقتًا ويحفظها؛ استأنف من الخارج باستخدام `Command(resume=value)`؛ نقاط توقف ثابتة وخرائط استئناف لكل معرّف للمقاطعات المتوازية.<br>[الوثائق](docs/features/07_hitl.md) · [البرهان](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **البدائية Command**<br>تعيد العقدة `Command(update=..., goto=...)` لتحديث الحالة والتوجيه في خطوة واحدة؛ قوائم أوامر لأهداف متوازية؛ `Command(resume=...)` للاستئناف.<br>[الوثائق](docs/features/08_command.md) · [البرهان](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **توزيع Send**<br>حدّد التوازي في وقت التشغيل: أعد `Send` / `list[Send]` لـ map-reduce واختزل النتائج؛ وواصفات مهمة التوزيع ذات المفاتيح الخمسة قابلة لإعادة البناء من تتبعات + تيارات المهام.<br>[الوثائق](docs/features/09_fanout.md) · [البرهان](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **الرسوم الفرعية وعبور الطبقات**<br>أعد استخدام رسم فرعي مُصرَّف كعقدة أب تتقاسم الحالة؛ `get_graph(xray=True)` يوسّعه؛ مقاطعات الابن تتصاعد إلى الأب؛ `Command.PARENT` يعيد التحكم إلى المنبع.<br>[الوثائق](docs/features/10_subgraphs.md) · [البرهان](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **المنهي العام defer**<br>`add_node(..., defer=True)` يعمل مرة واحدة بعد أن يهدأ الرسم بأكمله — لنهايات التلخيص / التنظيف / الإشعار؛ يعمل مع التوزيع والفروع المتوازية.<br>[الوثائق](docs/features/11_defer.md) · [البرهان](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **سياسات العقد**<br>ست كلمات مفتاحية لـ `add_node`: `retry_policy`، `cache_policy`، `error_handler`، `timeout`، `input_schema`، `trace_policy`.<br>[الوثائق](docs/features/12_node_policies.md) · [البرهان](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **حقن وقت التشغيل والسياق**<br>صرّح بـ `runtime: Runtime` للحصول على الحقن: `context` (بتحويل duck عبر `context_schema`)، `execution_info`، `store`، `stream_writer`؛ إضافة إلى `get_store()` / `get_stream_writer()`.<br>[الوثائق](docs/features/13_runtime_context.md) · [البرهان](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **ذاكرة Store طويلة الأمد**<br>ذاكرة مفتاح-قيمة ذات نطاقات أسماء: `InMemoryStore` / `SqliteStore` مع البحث والعمليات الدفعية وTTL؛ احقن عبر `compile(store=...)` واستخدم `runtime.store` / `get_store()`.<br>[الوثائق](docs/features/14_store.md) · [البرهان](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **غير متزامن في كل مكان**<br>نواة asyncio أصلية: `ainvoke` / `astream` / `astream_events`، طرق الحالة غير المتزامنة، التوزيع غير المتزامن، مهل مفروضة مع نبض القلب، `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[الوثائق](docs/features/15_async.md) · [البرهان](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **المراقبة**<br>تخزين محلي للتتبعات / الامتدادات مع `TraceQuery`؛ `invoke_model` / `invoke_tool` يُصدران امتدادات فرعية وفق OTel GenAI semconv؛ `OtlpExporter` يصدّر إلى Langfuse / Phoenix / OpenLIT.<br>[الوثائق](docs/features/16_observability.md) · [البرهان](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **تصوّر الرسم البياني**<br>`get_graph().draw_mermaid()` نص خالص، صفر خروج؛ `draw_mermaid_png()` عرض محلي حقيقي (صفر تبعيات)؛ `xray` يوسّع الرسوم الفرعية؛ تُعرض علامات البيانات الوصفية / defer / نقاط التوقف.<br>[الوثائق](docs/features/17_visualization.md) · [البرهان](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **تبادل الرسم البياني بصيغة JSON**<br>صدّر الرسم البياني إلى JSON قابل للتحرير ومناسب للمحرر (العقد / الحواف / التسميات الشرطية / البيانات الوصفية) وأعد بناء `StateGraph` منه — بروتوكول التبادل لأدوات IDE / RPA.<br>[الوثائق](docs/features/18_json_exchange.md) · [البرهان](harness/demo/features/18_json_exchange.py) |

## بدء سريع

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

رسم بياني بسيط:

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

الدليل التمهيدي الكامل (الحالة / التوجيه الشرطي / interrupt-resume / السفر عبر الزمن / التدفق /
التصوّر / التتبع / غير المتزامن) موجود في **[`docs/QuickStart.md`](docs/QuickStart.md)**.

## وثائق المطورين

| الوثيقة | المحتويات |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | نظرة عامة على المشروع: التموضع / الوعود الثلاثة / البنية الطبقية / خريطة الميزات / ثلاثة سيناريوهات / الحدود |
| [`docs/QuickStart.md`](docs/QuickStart.md) | بدء سريع: التثبيت ← رسم بياني بسيط ← الحالة / التوجيه / الاستمرارية / السفر عبر الزمن / التدفق / غير المتزامن |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | دليل تطوير Agent Loop |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | دليل تطوير أدوات RPA المرئية |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | دليل تطوير بيئة IDE المرئية لسير العمل |
| [`docs/features/`](docs/README.md) | 19 وثيقة ميزة (واحد لواحد مع النصوص البرهانية وجدول الميزات في `COMPAT.md`) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | مخططات JSON موثقة: تبادل الرسم البياني / تيار الأحداث / تاريخ الحالة / استعلام التتبع |

الوثائق هي Markdown عادي مخصص للقراءة المباشرة من البشر ومساعدي البرمجة بالذكاء الاصطناعي (Claude Code / Codex /
OpenCode / Cline …)؛ فهرس المدخل في [`docs/README.md`](docs/README.md).

**التصميم والمبادئ متاحة للعموم بالكامل**: يحتوي المستودع أيضًا على ميثاق المشروع، وتقارير
البحث، ودستور المشروع وجميع المواصفات (`specs/`)، إضافة إلى نصوص القبول في
`harness/demo/` ونصوص البرهان الـ 19 للميزات في `harness/demo/features/`.
**الحزمة الموزعة نظيفة**: freegraph على PyPI لا تشحن إلا كود `src/freegraph/` مع البيانات
الوصفية اللازمة (README / LICENSE / pyproject.toml) — فالتقارير والمطالبات والوثائق ونصوص القبول
لا تُستورَد (`import`) أبدًا؛ وبوابة نقاء تتحقق من ذلك في خط الإصدار.

## سمات المراقبة

> تتبع أسماء السمات الاصطلاحات الدلالية لـ OpenTelemetry GenAI (Apache-2.0)؛ افتراضيًا
> تُكتب فقط **المجموعة الدنيا** أدناه — ولا تُجمع سمات المحتوى (`gen_ai.input.messages` …).

| مستوى الامتداد | السمات المكتوبة | ملاحظات |
|---|---|---|
| العقدة | **خريطة فارغة** | هوية العقدة موجودة في حقلي `name` / `node` |
| النموذج | `gen_ai.operation.name` (دائمًا `chat`) · `gen_ai.request.model` (عند إمكانية قراءته) | مصدر اسم النموذج: الكائن `model_name` ← `model`؛ يُحذف عند تعذّر قراءته |
| الأداة | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (يُكتب حتى لو كان فارغًا) · `gen_ai.tool.call.id` (عندما يوفره المستدعي غير فارغ) | صيغة الاسم: `execute_tool <tool.name>` |
| مشترك | `error.type` (يُكتب فقط عند فشل النموذج / الأداة؛ القيمة `type(exc).__name__` / `_OTHER`) | امتدادات العقد لا تكتب `error.type` أبدًا حتى عند الفشل |

> اسم امتداد النموذج: `chat <model>` (عند وجود اسم نموذج قابل للقراءة) أو `chat`؛ اسم امتداد العقدة =
> الاسم الداخلي للعقدة. لا يُكتب `gen_ai.system` المهمَل؛ وأي معرّف مزوّد مستقبلي
> سيستخدم `gen_ai.provider.name` فقط.

## تصدير OTLP (اختياري `[otlp]`)

التثبيت: `pip install "freegraph[otlp]"`. يصدّر `Span` الخاص بـ freegraph كـ **OTLP قياسي** إلى
نقطة نهاية / مُصدِّر **يقدمه المستخدم صراحةً**؛ معطّل افتراضيًا، بلا نقطة نهاية افتراضية، ولا
قراءة لمتغيرات البيئة، وفشل التصدير لا يوقف تنفيذ الرسم البياني أبدًا.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` يقبل `host:port` فقط (بلا مخطط URL)؛ و`insecure=False` يستخدم TLS افتراضيًا.
- `headers` / `timeout` لوضع نقطة النهاية فقط؛ أما وضع المُصدِّر فيترك TLS / المصادقة لكائن المستخدم.
- `[otlp]` يشحن فقط تنفيذ بروتوكول gRPC الرسمي + OTel SDK؛ **بلا** حزمة `certifi` /
  الوصفية لمُصدِّر HTTP.
- ثلاثة أمثلة خلفية: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**تقسيم العمل / التداخل**: يغطي freegraph **تشخيصات وقت التشغيل المحلية** (عروض الرسم البياني،
لقطات الحالة، نقطة التحقق / السفر عبر الزمن، التصحيح التفاعلي)؛ وتغطي OpenLIT / Langfuse / Phoenix
**تصفح التتبعات الخارجية / التحليل / التقييم / إدارة المطالبات** — والتداخل
**تكامل طبقى** لا استبدال. **ثلاثة أمثلة جنبًا إلى جنب؛ بلا توصية
افتراضية.**

**مخاطر التقادم المعروفة**: مسار OpenLIT القديم `openlit.io/docs` يعيد 404؛ والوثائق الحالية
على `https://docs.openlit.io/latest/overview` (حتى 2026-11-24). قد تُبطل تغييرات واجهة / إصدار
خلفية OTel الأمثلة؛ ومُصدِّر HTTP هو **تبعية من جهة المستخدم** (تتضمن حزمته `certifi` (MPL-2.0)،
وهي ليست جزءًا من `[otlp]` في freegraph)؛ وPhoenix مرخّص Elastic-2.0 ⇒
**اتصل فقط، ولا تضمّنه أبدًا**.

## دلالات وقت التشغيل والحدود المعروفة

- **قيمة إرجاع `invoke()`**: مجموعة المفاتيح تساوي مجموعة المفاتيح ذات القيم (تُحذف المفاتيح
  بلا قيم، مثل LangGraph الأعلى) و**آمنة لإعادة التغذية** كمدخل `invoke()` التالي؛ وتُحفظ
  القيم الفارغة نوعيًا لمفاتيح المخفضات (`[]` / `0`) كما هي.
- **الاستمرارية**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` تحفظ / تعزل / تستعيد
  لكل `thread_id`؛ و`get_state` / `get_state_history` / `update_state` تشغّل السفر عبر الزمن والتشعبات.
- **حد تسلسل `SqliteSaver`**: JSON نقي افتراضيًا (صفر تبعيات خارجية؛ الكائنات غير القابلة للتسلسل ⇒ `TypeError` + صفر كتابة)؛ **تسلسل duck-typed عام** (`TypeCodec` + `with_registered_types` · إضافة 2026-12-20) يتيح للأنواع **المسجلة صراحةً** (مثل كائنات رسائل Pydantic v2) الانتقال ذهابًا وإيابًا إلى القرص — تُرمز الأنواع المسجلة عبر غلاف تمييزي `{"__type_codec__": …}` وتُعاد بنيتها عند القراءة بواسطة `type_id` المسجل؛ **يجب على جانب القراءة تسجيل نفس `type_id`** (وإلا `ValueError` صريح)، **والكائنات غير المسجلة لا تزال ⇒ `TypeError` + صفر كتابة**، وإلغاء التسلسل **يستشير سجل النسخة فقط (لا يستورد / لا ينفذ أبدًا عبر مسار JSON)**؛ متوازٍ مع `with_allowlist` ومتعامد معه، و`MemorySaver` (deepcopy) غير متأثر. راجع صف `SqliteSaver` القابل للقراءة آليًا في `COMPAT.md` وقسم الإضافة `specs/b15f1-*`.
- **الذاكرة طويلة الأمد**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`؛ تستخدمها العقد عبر `Runtime.store` أو `get_store()`.
- **التدفق**: `stream()` يدعم 7 أوضاع؛ و`version="v2"` يستخدم الغلاف الموحد
  `{type, ns, data, ...}` (ووضع values يحمل أيضًا `interrupts`)، وكل وضع يحمل
  `run_id` / `thread_id`؛ و`subgraphs=True` يُنتج `(ns, event)`؛ و`stream_events()` يعيد
  `GraphRunStream` (إسقاط v3)؛ **لا تحدث كتابات نقاط التحقق إلا عندما يتضمن `stream_mode`
  القيمة `"checkpoints"`** (استخدم `invoke` / `ainvoke` للاستمرارية الموثوقة).
- **غير متزامن في كل مكان**: `ainvoke` / `astream` / `astream_events` / طرق الحالة غير المتزامنة /
  المخزّنات والمخازن غير المتزامنة؛ المهلة المفروضة (`NodeTimeoutError`) ونبض القلب في المسار
  غير المتزامن فقط (الرسوم المتزامنة تفشل صراحةً).
- **التصوّر**: نص `draw_mermaid()` والعرض المحلي الحقيقي لـ `draw_mermaid_png()` كلاهما
  بصفر خروج؛ `get_graph(xray=True)` يوسّع الرسوم الفرعية؛ وواجهة IDE التفاعلية خارج
  النطاق (مستوى البيانات والخطافات فقط).

## القدرة ← موقف freegraph

> **freegraph هو مشروع مجاني ومفتوح المصدر إلى الأبد (MIT) · صفر تبعيات تشغيل من أطراف ثالثة · لا توجد أي مستويات مدفوعة، ولا توجد أي خطط لتجاري أو تحقيق دخل.**
> في الجدول أدناه، يشير عمود 'LangGraph Platform' إلى قدرات **منتج تجاري من طرف ثالث** (تتطلب خدماته عادةً حسابًا/سحابة)، وأدرج فقط كمرجع للمقارنة من حيث القدرات و**لا علاقة له بـ freegraph**؛ العمود الأيمن هو التعامل المحلي من freegraph (كل شيء مجاني). يعكس الجدول ميثاق المشروع §3.2 (حتى **2026-11-01**) ويتم تحديثه مع كل تغيير في النطاق.

| القدرة | LangGraph Platform | freegraph v1 |
|---|---|---|
| التتبع / المراقبة / التقييمات / مجموعات البيانات / قائمة التعليقات / مركز المطالبات / Studio | ✅ | ❌ خارج النطاق (مجال منصة التقييم) |
| تصوّر بنية الرسم البياني محليًا (mermaid) | ✅ | ✅ مكتمل (صفر خروج؛ نواة SVG/PNG مدمجة، `draw_mermaid_png` محلي حقيقي) |
| تسجيل التتبعات محليًا / الخيط / المسار | ✅ | ✅ مكتمل (تخزين محلي) |
| لقطات الحالة + تاريخ نقاط التحقق + السفر عبر الزمن | ✅ | ✅ مكتمل |
| بيئة IDE تفاعلية لوقت تشغيل الرسم البياني (عرض تفاعلي للعقد/الحواف + تيار أحداث حي) | ✅ | ❌ خارج النطاق: لا واجهة IDE تفاعلية (واجهات API قابلة للاستدعاء / تيارات أحداث / مخططات موثقة فقط) |
| **طبقة قدرات** التشخيص المحلي لوقت تشغيل الرسم البياني (عروض mermaid + استعلام التتبع + API إعادة التشغيل، بلا كود واجهة أمامية) | ✅ | ✅ مكتمل (ثلاثية v1، طبقة القدرات أولًا) |
| استضافة النشر والتوسع / المحرك / الرؤى / المُقيِّمات المضبوطة / التصدير المجمّع | ✅ | ❌ أبدًا |
| الأسطول / بيئات العزل / بوابة LLM (مجانية لكنها تُخرج البيانات) | ✅ | ❌ أبدًا |

## التبعيات

**صفر تبعيات في التثبيت الأساسي** — `pip install freegraph` له `dependencies` فارغة؛
والحد الأدنى لـ Python هو **3.11**. التبعية الاختيارية **الوحيدة** في البيانات الوصفية للحزمة هي
`[otlp]` (تصدير OTLP gRPC، غير مثبّت افتراضيًا):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> أربع إضافات اختيارية أخرى (مخطط الحالة المنظم / تسلسل نقاط التحقق /
> نواة المراقبة / عرض PNG) أكملت التحقق المسبق من الترخيص داخل المستودع وستُقيَّم
> للبيانات الوصفية للحزمة في v2.0؛ **ولا تحتاج النواة إلى أيٍّ منها**.

## التطوير والقبول

> **يجب أن يكون CI أخضر قبل الدمج** — مصفوفة متعددة المنصات تغطي مجموعة الاختبارات الكاملة و10
> بوابات جودة (نصوص تحت `harness/scripts/gates/`).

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

- جرد نصوص البرهان للميزات وملاحظات تقرير HTML: [`harness/demo/README.md`](harness/demo/README.md);
- سجلات القبول اليدوي والأدلة: `harness/verification/`.

## مصفوفة توافق API

> **المصدر الوحيد للحقيقة** لمصفوفة التوافق لكل رمز / لكل بند موجود في جذر المستودع
> في [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md).
> يحتفظ هذا الـ README **فقط** بذلك المؤشر مع جدول "القدرة ← موقف freegraph"، ولا
> يحتوي أبدًا على مصفوفة كاملة ثانية.
>
> **نية التوافق هي التشغيل البيني، لا الانتماء** — ليس لـ freegraph أي انتماء أو
> تفويض أو شراكة مع LangChain / LangGraph / LangSmith، ولا يستخدم أيًا من علاماتهم
> التجارية أو شعاراتهم أو ألوان علامتهم أو نصوصهم الرسمية.
>
> يحتوي `COMPAT.md` أيضًا على: **جدول الميزات** (قدرة المطور ↔ نص برهاني ↔ وثيقة
> مطور · 19 صفًا واحدًا لواحد)، حالة اكتمال v1 وسجل التسليم، جدول تغطية Q3،
> صفوف المصب، الأدلة والمصادر، وقواعد الصيانة.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
