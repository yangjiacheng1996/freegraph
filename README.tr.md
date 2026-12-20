# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · sıfır bağımlılıklı graf çalışma zamanı** — kesintiye uğrayan, onay gerektiren ve yeniden oynatılması gereken çok adımlı akışları güvenilir graf programlarına dönüştürün.

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · **Türkçe** · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **Durum**: tüm v1.0 yetenekleri teslim edildi; sürüm hattı hâlâ `0.0.x`
> yer tutucusudur ve v1.0 paketlemesinde bu hattan ayrılacaktır.

> **Bağımsız uygulama**: freegraph bağımsız bir uygulamadır ve **LangChain Inc. ürünü
> değildir** — LangChain / LangGraph / LangSmith ile hiçbir bağlantısı, yetkilendirmesi veya
> ortaklığı yoktur. Bu adlar yalnızca **API uyumluluk hedefini** tanımlamak için geçer
> (aynı adlı API'ler geçişi kolaylaştırır) ve hiçbir bağlantı ima etmez; sembol bazlı denklik
> matrisi depo kökündeki **`COMPAT.md`** dosyasında (tek doğruluk kaynağı) yer alır.

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

Üç kamuya açık vaat:

| Vaat | Anlamı |
|---|---|
| **Sıfır hesap** | hesap, API anahtarı veya lisans anahtarı gerekmez |
| **Sıfır dışa çıkış** | freegraph **kendisi** asla giden bir bağlantı başlatmaz ve kullanıcı kodunun çevrimiçi olmasını asla engellemez |
| **Sıfır üçüncü taraf çalışma zamanı bağımlılığı** | temel kurulum hiçbir üçüncü taraf paketi çekmez — `pip install freegraph` sonrasında site-packages yalnızca freegraph içerir |

## Neden freegraph

- **Değerin %80'i çalışma zamanıdır**: durum indirgeyicileri, koşullu yönlendirme, paralel
  yayılım, alt grafikler, interrupt / resume, kontrol noktası kalıcılığı, zamanda yolculuk,
  düğüm düzeyinde yeniden deneme / önbellek / zaman aşımı, uzun süreli bellek Store ve tam bir
  asenkron yüzey — bir çizim aracı değil, çok adımlı akışlar için kesintiye uğratılabilir,
  sürdürülebilir ve gözlemlenebilir bir yürütme çekirdeği.
- **Veri dışa aktarılabilir ve çağrılabilirdir**: graf yapısı mermaid metnine / gerçek yerel PNG'ye /
  bir JSON değişim biçimine aktarılır; çalışma zamanı olay akışları ve izleri üçüncü taraf
  platformlara aktarılır (OTLP → Langfuse / Phoenix / OpenLIT); durum geçmişi ve iz sorgulama
  API'leri, üçüncü tarafların kendi IDE / RPA araçlarını oluşturması için bırakılmıştır.
- **Sıfır yük**: sıfır üçüncü taraf çalışma zamanı bağımlılığı, sıfır dışa çıkış, sıfır hesap;
  Python ≥ 3.11, yalnızca standart kütüphane.

| Oluşturduğunuz şey… | freegraph'ın sağladığı |
|---|---|
| Agent döngüsü | mesaj durumu, araç döngüleri, insan onayı, oturum belleği, akış çıktısı |
| RPA / otomasyon araçları | güvenilir bir düzenleme çekirdeği: yeniden deneme / zaman aşımı / onay / kesme noktasından sürdürme / yeniden oynatma denetimi |
| Görsel iş akışı IDE'si | graf yapısı, canlı olay akışları, durum geçmişi, iz sorgulama kancaları ve bir JSON değişim biçimi |

## Bir bakışta mimari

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

Geliştiriciler yalnızca `freegraph.graph` içinden cephe sembollerini içe aktarır; veri sınıfları /
kalıcılık / gözlemlenebilirlik / işleme gerektiğinde ilgili alt paketten içe aktarın.

## 19 temel özellik (tek tek örneklendirilmiş)

> Önerilen sırayla sunulmuştur — **ilk sırada öne çıkan Agent araç döngüsü**, ardından çalışma
> zamanının geri kalan yetenekleri. Her gösterim freegraph'ın kendi yerel işleyicisi tarafından
> çizilir (aynı SVG / PNG çekirdeği · sıfır dışa çıkış · sıfır üçüncü taraf bağımlılığı); her
> özellik bir HTML raporu üreten çalıştırılabilir bir kanıt betiğiyle birlikte gelir. Hepsini
> çalıştırın: `python harness/demo/features/run_all.py` → `harness/demo/features/out/INDEX.html`
> dosyasını açın.
> `docs/` altındaki geliştirici belgeleri şu anda Çince yazılmıştır; çalıştırılabilir kanıtlar ve
> belgelenmiş şemalar dilden bağımsızdır.

| Gösterim | Özellik (giriş + belgeler + kanıt betiği) |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Agent araç döngüsü**<br>Öne çıkan senaryo: model düğümü talep üzerine `tool_calls` yayar, koşullu bir kenar araç düğümüne yönlendirir; bu düğüm çalıştırır ve bir ToolMessage döndürür, ardından nihai yanıta kadar modele geri döner; akışla iletilebilir, kontrol noktası alınabilir ve insan onayı eklenebilir.<br>[belgeler](docs/features/19_agent_loop.md) · [kanıt](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **Graf oluşturma ve doğrulama**<br>Düğümleri, statik kenarları, koşullu kenarları, çok kaynaklı birleştirme kenarlarını ve üst kaynakla birebir aynı `StateGraph` ile tek satırlık kısayolu tanımlayın; derleme zamanı doğrulaması geçersiz girdide açıkça başarısız olur; `compile()` öncesinde hiçbir şey yürütülmez.<br>[belgeler](docs/features/01_graph_building.md) · [kanıt](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **Durum ve indirgeyiciler**<br>TypedDict / dataclass / duck şemaları; `Annotated` indirgeyicileri ile düz alan üzerine yazma arasındaki fark; yerleşik `MessagesState` + `add_messages` ile mesaj kimliğine göre ekleme / değiştirme / silme.<br>[belgeler](docs/features/02_state_reducers.md) · [kanıt](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **Koşullu yönlendirme**<br>Sonraki adımı çalışma zamanı durumundan seçin: yönlendirici kaynak düğümün yeni yazmalarını görür; `path_map` üç biçimde, durdurmak için `END` döndürün, aynı turdaki paralel hedefler için bir dizi döndürün.<br>[belgeler](docs/features/03_conditional_routing.md) · [kanıt](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **Akış**<br>Yedi `stream_mode` (values / updates / checkpoints / tasks / debug / messages / custom), v2 zarfı, düğümler içinde özel olaylar için `get_stream_writer()` ve `stream_events()` projeksiyonları.<br>[belgeler](docs/features/04_streaming.md) · [kanıt](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **Kontrol noktaları ve oturumlar**<br>`MemorySaver` / `SqliteSaver` anlık görüntüleri `thread_id` başına kalıcı hale getirir ve izole eder; `get_state` / `get_state_history`, iş parçacığı kopyalama / silme; Sqlite süreç yeniden başlatmalarından sağ çıkar; **genel duck-typed serileştirme** (`TypeCodec` + `with_registered_types`) kayıtlı türlerin (ör. Pydantic mesaj nesneleri) diske gidiş-dönüş yapmasını sağlar — **pydantic bağımlılığı yok · kontrollü serileştirme çözme (yalnızca kayıt defteri sorgusu · asla yol üzerinden import etmez)**.<br>[belgeler](docs/features/05_checkpointing.md) · [kanıt](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **Zamanda yolculuk**<br>Herhangi bir geçmiş anlık görüntüyü yeniden oynatın; `update_state` durumu yeniden yazar ve orijinali kirletmeden yeni bir zaman çizelgesi çatallar; sıralı süper adım zincirleri için `bulk_update_state`.<br>[belgeler](docs/features/06_time_travel.md) · [kanıt](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **İnsan döngüde**<br>`interrupt(payload)` bir düğümü askıya alır ve kalıcı hale getirir; dışarıdan `Command(resume=value)` ile devam edin; statik kesme noktaları ve paralel kesintiler için kimlik başına devam haritaları.<br>[belgeler](docs/features/07_hitl.md) · [kanıt](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Command temeli**<br>Bir düğüm durumu güncellemek ve tek adımda yönlendirmek için `Command(update=..., goto=...)` döndürür; paralel hedefler için komut listeleri; devam etmek için `Command(resume=...)`.<br>[belgeler](docs/features/08_command.md) · [kanıt](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Send yayılımı**<br>Paralelliği çalışma zamanında belirleyin: map-reduce için `Send` / `list[Send]` döndürün ve sonuçları indirgeyin; yayılan görevin 5 anahtarlı tanımlayıcıları iz + görev akışlarından yeniden oluşturulabilir.<br>[belgeler](docs/features/09_fanout.md) · [kanıt](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **Alt grafikler ve katmanlar arası geçiş**<br>Derlenmiş bir alt grafiği durumu paylaşan bir üst düğüm olarak yeniden kullanın; `get_graph(xray=True)` bunu genişletir; alt kesintiler üste kabarcık yapar; `Command.PARENT` kontrolü yukarı akışa geri döndürür.<br>[belgeler](docs/features/10_subgraphs.md) · [kanıt](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **defer genel sonlandırıcı**<br>`add_node(..., defer=True)` tüm graf sessizleştikten sonra bir kez çalışır — özetleme / temizleme / bildirim sonları için; yayılım ve paralel dallarla çalışır.<br>[belgeler](docs/features/11_defer.md) · [kanıt](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **Düğüm politikaları**<br>Altı `add_node` anahtar kelimesi: `retry_policy`, `cache_policy`, `error_handler`, `timeout`, `input_schema`, `trace_policy`.<br>[belgeler](docs/features/12_node_policies.md) · [kanıt](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **Çalışma zamanı enjeksiyonu ve bağlam**<br>Enjeksiyon almak için `runtime: Runtime` bildirin: `context` (`context_schema` ile duck dönüştürme), `execution_info`, `store`, `stream_writer`; ayrıca `get_store()` / `get_stream_writer()`.<br>[belgeler](docs/features/13_runtime_context.md) · [kanıt](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Store uzun süreli bellek**<br>Ad alanlı anahtar-değer belleği: arama, toplu işlemler ve TTL içeren `InMemoryStore` / `SqliteStore`; `compile(store=...)` ile enjekte edin ve `runtime.store` / `get_store()` kullanın.<br>[belgeler](docs/features/14_store.md) · [kanıt](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **Her yerde asenkron**<br>yerel asyncio çekirdeği: `ainvoke` / `astream` / `astream_events`, asenkron durum yöntemleri, asenkron yayılım, kalp atışı ile zorunlu kılınan zaman aşımları, `AsyncSqliteSaver` / `AsyncSqliteStore`.<br>[belgeler](docs/features/15_async.md) · [kanıt](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **Gözlemlenebilirlik**<br>`TraceQuery` ile yerel iz / span depolama; `invoke_model` / `invoke_tool` OTel GenAI semconv alt span'ları yayar; `OtlpExporter` Langfuse / Phoenix / OpenLIT'e dışa aktarır.<br>[belgeler](docs/features/16_observability.md) · [kanıt](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **Graf görselleştirme**<br>`get_graph().draw_mermaid()` saf metin, sıfır dışa çıkış; `draw_mermaid_png()` gerçek yerel işleme (sıfır bağımlılık); `xray` alt grafikleri genişletir; meta veri / defer / kesme noktası işaretleri işlenir.<br>[belgeler](docs/features/17_visualization.md) · [kanıt](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **JSON graf değişimi**<br>Grafiği düzenleyici dostu düzenlenebilir JSON'a dışa aktarın (düğümler / kenarlar / koşullu etiketler / meta veriler) ve ondan bir `StateGraph` yeniden oluşturun — IDE / RPA araçları için değişim protokolü.<br>[belgeler](docs/features/18_json_exchange.md) · [kanıt](harness/demo/features/18_json_exchange.py) |

## Hızlı başlangıç

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

Minimal graf:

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

Tam başlangıç kılavuzu (durum / koşullu yönlendirme / interrupt-resume / zamanda yolculuk / akış /
görselleştirme / iz / asenkron) **[`docs/QuickStart.md`](docs/QuickStart.md)** içinde yer alır.

## Geliştirici belgeleri

| Belge | İçeriği |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | Proje genel bakışı: konumlandırma / üç vaat / katmanlı mimari / özellik haritası / üç senaryo / sınırlar |
| [`docs/QuickStart.md`](docs/QuickStart.md) | Hızlı başlangıç: kurulum → minimal graf → durum / yönlendirme / kalıcılık / zamanda yolculuk / akış / asenkron |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Agent Loop geliştirme kılavuzu |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | Görsel RPA araç geliştirme kılavuzu |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | Görsel iş akışı IDE geliştirme kılavuzu |
| [`docs/features/`](docs/README.md) | 19 özellik belgesi (kanıt betikleri ve `COMPAT.md` özellik tablosuyla bire bir) |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | Belgelenmiş JSON şemaları: graf değişimi / olay akışı / durum geçmişi / iz sorgusu |

Belgeler, insanların ve yapay zekâ kodlama asistanlarının (Claude Code / Codex /
OpenCode / Cline …) doğrudan okuyabilmesi için düz Markdown olarak yazılmıştır; giriş dizini
[`docs/README.md`](docs/README.md) adresindedir.

**Tasarım ve ilkeler tamamen kamuya açıktır**: depo ayrıca proje tüzüğünü, araştırma raporlarını,
proje anayasasını ve tüm spesifikasyonları (`specs/`), ayrıca `harness/demo/` içindeki kabul
betiklerini ve `harness/demo/features/` içindeki 19 özellik kanıt betiğini içerir.
**Dağıtılan paket temizdir**: PyPI'daki freegraph yalnızca `src/freegraph/` kodunu ve gerekli meta
verileri (README / LICENSE / pyproject.toml) içerir — raporlar, istemler, belgeler ve kabul
betikleri asla `import` edilmez; bir saflık kapısı bunu sürüm hattında doğrular.

## Gözlemlenebilirlik öznitelikleri

> Öznitelik adları OpenTelemetry GenAI anlamsal kurallarını (Apache-2.0) izler; varsayılan olarak
> yalnızca aşağıdaki **minimal küme** yazılır — içerik öznitelikleri (`gen_ai.input.messages` …)
> toplanmaz.

| Span düzeyi | Yazılan öznitelikler | Notlar |
|---|---|---|
| Düğüm | **boş eşleme** | düğüm kimliği `name` / `node` alanlarında yer alır |
| Model | `gen_ai.operation.name` (her zaman `chat`) · `gen_ai.request.model` (okunabildiğinde) | model adı kaynağı: nesne `model_name` → `model`; okunamazsa atlanır |
| Araç | `gen_ai.operation.name` (`execute_tool`) · `gen_ai.tool.name` (boş olsa bile yazılır) · `gen_ai.tool.call.id` (çağıran boş olmayan bir değer sağladığında) | ad biçimi: `execute_tool <tool.name>` |
| Ortak | `error.type` (yalnızca model / araç başarısızlığında yazılır; değer `type(exc).__name__` / `_OTHER`) | düğüm span'ları başarısızlıkta bile `error.type` yazmaz |

> Model span adı: `chat <model>` (okunabilir bir model adı varsa) veya `chat`; düğüm span adı =
> düğümün iç adı. Kullanımdan kaldırılmış `gen_ai.system` yazılmaz; gelecekteki bir sağlayıcı
> tanımlayıcısı yalnızca `gen_ai.provider.name` kullanacaktır.

## OTLP dışa aktarımı (isteğe bağlı `[otlp]`)

Kurulum: `pip install "freegraph[otlp]"`. freegraph'ın kendi `Span`'ını, kullanıcı tarafından
**açıkça sağlanan** bir uç noktaya / dışa aktarıcıya **standart OTLP** olarak aktarır; varsayılan
olarak devre dışıdır, varsayılan uç noktası yoktur, ortam değişkenleri okunmaz ve dışa aktarma
hataları graf yürütmesini asla engellemez.

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` yalnızca `host:port` kabul eder (URL şeması yok); `insecure=False` varsayılan olarak TLS kullanır.
- `headers` / `timeout` yalnızca uç nokta modundadır; dışa aktarıcı modu TLS / kimlik doğrulamayı kullanıcı nesnesine bırakır.
- `[otlp]` yalnızca resmi gRPC protokol uygulamasını + OTel SDK'yı içerir; `certifi` /
  HTTP dışa aktarıcı meta paketi **yoktur**.
- Üç arka uç örneği: [`harness/examples/`](harness/examples/) (OpenLIT / Langfuse / Phoenix).

**İş bölümü / örtüşme**: freegraph **yerel çalışma zamanı tanılamalarını** kapsar (graf görünümleri,
durum anlık görüntüleri, kontrol noktası / zamanda yolculuk, etkileşimli hata ayıklama); OpenLIT / Langfuse / Phoenix
**harici iz tarama / analiz / değerlendirme / istem yönetimini** kapsar — örtüşme
**katmanlı tamamlayıcılıktır**, yerine geçme değildir. **Üç örnek yan yana; varsayılan
öneri yok.**

**Bilinen bayatlama riski**: OpenLIT'in eski yolu `openlit.io/docs` 404 döndürür; güncel belgeler
`https://docs.openlit.io/latest/overview` adresindedir (2026-11-24 itibarıyla). OTel arka uç API / sürüm
değişiklikleri örnekleri geçersiz kılabilir; HTTP dışa aktarıcı bir **kullanıcı tarafı bağımlılığıdır**
(kapanışı `certifi` (MPL-2.0) içerir, bu freegraph'ın `[otlp]` paketinin parçası değildir); Phoenix
Elastic-2.0'lıdır ⇒ **yalnızca bağlanın, asla gömme yapmayın**.

## Çalışma zamanı semantiği ve bilinen sınırlar

- **`invoke()` dönüş değeri**: anahtar kümesi, değeri olan anahtarların kümesine eşittir (değersiz
  anahtarlar atlanır, üst kaynak LangGraph ile aynı) ve sonraki `invoke()` girdisi olarak **geri
  beslemek güvenlidir**; indirgeyici anahtarlarının tür boş değerleri (`[]` / `0`) olduğu gibi korunur.
- **Kalıcılık**: `MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` her `thread_id` için kalıcı hale
  getirir / izole eder / geri yükler; `get_state` / `get_state_history` / `update_state` zamanda
  yolculuğu ve çatallamayı destekler.
- **`SqliteSaver` serileştirme sınırı**: varsayılan olarak saf JSON (üçüncü taraf bağımlılığı yok;
  serileştirilemeyen nesneler ⇒ `TypeError` + sıfır yazma); **genel duck-typed serileştirme** (`TypeCodec` +
  `with_registered_types` · 2026-12-20 eklemesi) **açıkça kayıtlı** türlerin (ör. Pydantic v2 mesaj nesneleri)
  diske gidiş-dönüş yapmasını sağlar — kayıtlı türler `{"__type_codec__": …}` ayırt edici sarmalayıcı ile
  kodlanır ve okumada kayıtlı `type_id` ile yeniden oluşturulur; **okuyan taraf da aynı `type_id`'yi
  kaydetmelidir** (aksi halde açık `ValueError`), **kayıtsız nesneler yine ⇒ `TypeError` + sıfır yazma** ve
  serileştirme çözme **yalnızca örnek kayıt defterini sorgular (JSON yolu üzerinden asla import / eval etmez)**;
  `with_allowlist` ile paralel ve ortogonal, `MemorySaver` (deepcopy) etkilenmez. Ayrıntılar için `COMPAT.md`'deki
  `SqliteSaver` makine-okunur satırına ve `specs/b15f1-*` ekleme bölümüne bakın.
- **Uzun süreli bellek**: `compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`; düğümler bunları `Runtime.store` veya `get_store()` aracılığıyla kullanır.
- **Akış**: `stream()` 7 modu destekler; `version="v2"` birleşik zarfı kullanır
  `{type, ns, data, ...}` (values modu ayrıca `interrupts` taşır), her mod
  `run_id` / `thread_id` taşır; `subgraphs=True` `(ns, event)` üretir; `stream_events()` bir
  `GraphRunStream` (v3 projeksiyonu) döndürür; **kontrol noktası yazmaları yalnızca `stream_mode`
  `"checkpoints"` içerdiğinde gerçekleşir** (yetkili kalıcılık için `invoke` / `ainvoke` kullanın).
- **Her yerde asenkron**: `ainvoke` / `astream` / `astream_events` / asenkron durum yöntemleri /
  asenkron kaydediciler ve depolar; zorunlu kılınan zaman aşımı (`NodeTimeoutError`) ve kalp atışı
  yalnızca asenkron yoldadır (senkron graflar açıkça başarısız olur).
- **Görselleştirme**: `draw_mermaid()` metni ve `draw_mermaid_png()` gerçek yerel işlemesi her ikisi
  de sıfır dışa çıkışlıdır; `get_graph(xray=True)` alt grafikleri genişletir; etkileşimli IDE ön yüzü
  kapsam dışıdır (yalnızca veri düzlemi ve kancalar).

## Yetenek → freegraph tutumu

> **freegraph ücretsiz ve açık kaynak bir proje olarak kalacaktır (MIT) · sıfır üçüncü taraf çalışma zamanı bağımlılığı · hiçbir ücretli kademe ve hiçbir ticarileştirme veya para kazanma planı yok.**
> Aşağıdaki tabloda 'LangGraph Platform' sütunu, **üçüncü taraf ticari bir ürünün** yeteneklerini belirtir (hizmetleri genellikle hesap/bulut gerektirir) ve yalnızca bir karşılaştırma referansı olarak yer alır, **freegraph ile ilgisi yoktur**; en sağ sütun freegraph'ın yerel ele alımıdır (hepsi ücretsiz). Tablo, proje tüzüğünün §3.2 bölümünü yansıtır (2026-11-01 itibarıyla) ve her kapsam değişikliğinde güncellenir.

| Yetenek | LangGraph Platform | freegraph v1 |
|---|---|---|
| İzleme / İzleme (Monitoring) / Değerlendirmeler / Veri Kümeleri / Açıklama Kuyruğu / İstem Merkezi / Studio | ✅ | ❌ kapsam dışı (değerlendirme platformu alanı) |
| Yerel graf yapısı görselleştirmesi (mermaid) | ✅ | ✅ tamamlandı (sıfır dışa çıkış; yerleşik SVG/PNG çekirdeği, gerçek yerel `draw_mermaid_png`) |
| Yerel iz kaydı / iş parçacığı / yörünge | ✅ | ✅ tamamlandı (yerel depolama) |
| Durum anlık görüntüleri + kontrol noktası geçmişi + zamanda yolculuk | ✅ | ✅ tamamlandı |
| Etkileşimli graf-çalışma zamanı IDE'si (etkileşimli düğüm/kenar görünümü + canlı olay akışı) | ✅ | ❌ kapsam dışı: etkileşimli IDE ön yüzü yok (yalnızca çağrılabilir API'ler / olay akışları / belgelenmiş şemalar) |
| Yerel graf-çalışma zamanı tanılama **yetenek katmanı** (mermaid görünümleri + iz sorgusu + yeniden oynatma API'si, ön yüz UI kodu yok) | ✅ | ✅ tamamlandı (v1 üçlü set, önce yetenek katmanı) |
| Dağıtım barındırma ve ölçekleme / Motor / İçgörüler / Ayarlanmış Değerlendiriciler / Toplu dışa aktarma | ✅ | ❌ asla |
| Filo / Korumalı Alanlar / LLM Ağ Geçidi (ücretsiz ama dışa çıkışlı) | ✅ | ❌ asla |

## Bağımlılıklar

**Temel kurulumda sıfır bağımlılık** — `pip install freegraph` boş `dependencies` içerir;
minimum Python **3.11**. Dağıtım meta verilerindeki **tek** isteğe bağlı bağımlılık
`[otlp]`'dir (OTLP gRPC dışa aktarımı, varsayılan olarak yüklenmez):

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> Dört ilave isteğe bağlı ek (yapılandırılmış durum şeması / kontrol noktası serileştirmesi /
> gözlemlenebilirlik çekirdeği / PNG işleme) depo içinde lisans ön doğrulamasını tamamlamıştır ve
> v2.0'da dağıtım meta verileri için değerlendirilecektir; **hiçbiri çekirdek tarafından gerekli
> değildir**.

## Geliştirme ve kabul

> **Birleştirmeden önce CI yeşil olmalıdır** — çok platformlu bir matris tüm test paketini ve 10
> kalite kapısını (`harness/scripts/gates/` altındaki betikler) kapsar.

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

- Özellik kanıt betiği envanteri ve HTML rapor notları: [`harness/demo/README.md`](harness/demo/README.md);
- manuel kabul kayıtları ve kanıtlar: `harness/verification/`.

## API uyumluluk matrisi

> Sembol bazlı / madde bazlı uyumluluk matrisinin **tek doğruluk kaynağı** depo kökünde
> [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md) dosyasında yer
> alır.
> Bu README **yalnızca** o işaretçiyi ve "Yetenek → freegraph tutumu" tablosunu korur, asla
> ikinci bir tam matris içermez.
>
> **Uyumluluk niyeti birlikte çalışabilirliktir, bağlantı değildir** — freegraph'ın LangChain /
> LangGraph / LangSmith ile hiçbir bağlantısı, yetkilendirmesi veya ortaklığı yoktur ve onların
> hiçbir ticari markasını, logosunu, marka rengini veya resmi metnini kullanmaz.
>
> `COMPAT.md` ayrıca şunları içerir: **özellik tablosu** (geliştirici yeteneği ↔ kanıt betiği ↔ geliştirici
> belgesi · 19 bire bir satır), v1 tamamlanma durumu ve teslim defteri, Q3 kapsam tablosu,
> alt akış satırları, kanıtlar ve kaynaklar ile bakım kuralları.

License: MIT

![freegraph star history](docs/assets/star-history.svg)
