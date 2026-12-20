# freegraph

![freegraph logo](docs/assets/logo.svg)

> **freegraph · 零相依性的圖形執行環境** — 將會中斷、需要核准且必須重播的多步驟流程，轉化為可靠的圖形程式。

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · **繁體中文** · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **狀態**：所有 v1.0 能力皆已交付；發佈線目前仍是 `0.0.x`
> 佔位版本，會在 v1.0 封裝時離開該版本線。

> **獨立實作**：freegraph 是一項獨立實作，**並非
> LangChain Inc. 的產品**——與 LangChain / LangGraph / LangSmith 沒有任何關聯、授權或合作關係。這些名稱僅用於描述**API 相容性目標**
> （同名 API 可降低遷移成本），不表示任何隸屬關係；各符號的對等性矩陣
> 位於儲存庫根目錄的 **`COMPAT.md`**（單一真實來源）。

![freegraph overview: zero-dependency graph runtime](docs/assets/hero.svg)

三項公開承諾：

| 承諾 | 意義 |
|---|---|
| **零帳號** | 不需要帳號、API 金鑰或授權金鑰 |
| **零外傳** | freegraph **本身**絕不發起對外連線，也絕不阻止使用者程式碼連上網路 |
| **零第三方執行期相依性** | 基礎安裝不會引入任何第三方套件——執行 `pip install freegraph` 後，site-packages 中只有 freegraph |

## 為什麼選擇 freegraph

- **80% 的價值在於執行環境**：狀態歸約器、條件路由、平行扇出、
  子圖形、中斷／恢復、檢查點持久化、時間旅行、節點層級的重試／快取／
  逾時、長期記憶 Store，以及完整的非同步介面——它不是繪圖工具，而是
  可中斷、可恢復、可觀測的多步驟流程執行核心。
- **資料可匯出且可呼叫**：圖形結構可匯出為 mermaid 文字／真正的本機 PNG／
  JSON 交換格式；執行期事件串流與追蹤可匯出至第三方平台
  （OTLP → Langfuse / Phoenix / OpenLIT）；狀態歷史與追蹤查詢 API 則留給
  第三方自行建構 IDE／RPA 工具。
- **零負擔**：零第三方執行期相依性、零外傳、零帳號；
  Python ≥ 3.11，僅使用標準函式庫。

| 你正在建構… | freegraph 提供 |
|---|---|
| Agent Loop | 訊息狀態、工具迴圈、人工核准、工作階段記憶、串流輸出 |
| RPA／自動化工具 | 可靠的工作流程協調核心：重試／逾時／核准／從中斷點恢復／重播稽核 |
| 視覺化工作流程 IDE | 圖形結構、即時事件串流、狀態歷史、追蹤查詢掛鉤與 JSON 交換格式 |

## 架構總覽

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

開發者只從 `freegraph.graph` 匯入門面符號；需要資料類別／持久化／可觀測性／渲染時，
再從對應的子套件匯入。

## 19 項核心功能（逐一圖解）

> 依建議順序呈現——**先介紹主打功能 Agent 工具迴圈**，再說明其餘的
> 執行環境能力。每張圖解皆由 freegraph 自有的本機渲染器繪製（相同的
> SVG / PNG 核心 · 零外傳 · 零第三方相依性）；每項功能都附有可執行的驗證
> 腳本，會輸出 HTML 報告。執行全部：
> `python harness/demo/features/run_all.py` → 開啟 `harness/demo/features/out/INDEX.html`。
> `docs/` 下的開發者文件目前以中文撰寫；可執行的驗證與
> 文件化的結構描述皆與語言無關。

| 圖解 | 功能（簡介 + 文件 + 驗證腳本） |
|---|---|
| ![Agent tool loop](docs/assets/feature-19-agent-loop.svg) | ⭐ **Agent 工具迴圈**<br>主打情境：模型節點視需要發出 `tool_calls`，條件邊會路由至工具節點，由工具節點執行並傳回 ToolMessage，再回到模型，直到產生最終答案；支援串流、檢查點，並可插入人工核准。<br>[文件](docs/features/19_agent_loop.md) · [驗證](harness/demo/features/19_agent_loop.py) |
| ![Graph building](docs/assets/feature-01-graph-building.svg) | **圖形建構與驗證**<br>使用與上游一致的 `StateGraph` 宣告節點、靜態邊、條件邊、多來源匯合邊與一行式語法糖；建構時驗證會針對非法輸入明確失敗；在 `compile()` 之前不會執行任何內容。<br>[文件](docs/features/01_graph_building.md) · [驗證](harness/demo/features/01_graph_building.py) |
| ![State & reducers](docs/assets/feature-02-state-reducers.svg) | **狀態與歸約器**<br>TypedDict / dataclass / 鴨子型別結構描述；`Annotated` 歸約器與純欄位覆寫的對比；內建 `MessagesState` + `add_messages`，可依訊息 id 附加／取代／刪除。<br>[文件](docs/features/02_state_reducers.md) · [驗證](harness/demo/features/02_state_reducers.py) |
| ![Conditional routing](docs/assets/feature-03-conditional-routing.svg) | **條件路由**<br>依執行期狀態挑選下一步：路由器會看到來源節點最新寫入的內容；`path_map` 支援三種形式，傳回 `END` 即可停止，傳回序列則可指定同回合的平行目標。<br>[文件](docs/features/03_conditional_routing.md) · [驗證](harness/demo/features/03_conditional_routing.py) |
| ![Streaming](docs/assets/feature-04-streaming.svg) | **串流**<br>七種 `stream_mode`（values / updates / checkpoints / tasks / debug / messages / custom）、v2 封套、供節點內自訂事件使用的 `get_stream_writer()`，以及 `stream_events()` 投影。<br>[文件](docs/features/04_streaming.md) · [驗證](harness/demo/features/04_streaming.py) |
| ![Checkpoints & sessions](docs/assets/feature-05-checkpointing.svg) | **檢查點與工作階段**<br>`MemorySaver` / `SqliteSaver` 依 `thread_id` 持久化並隔離快照；支援 `get_state` / `get_state_history`、thread 複製／刪除；Sqlite 可在程序重新啟動後保留資料；**通用 duck-typed 序列化**（`TypeCodec` + `with_registered_types`）讓已登記類型（如 Pydantic 訊息物件）落盤往返——**零 pydantic 依賴 · 受控反序列化（只查登記表 · 絕不按路徑 import）**。<br>[文件](docs/features/05_checkpointing.md) · [驗證](harness/demo/features/05_checkpointing.py) |
| ![Time travel](docs/assets/feature-06-time-travel.svg) | **時間旅行**<br>重播任何歷史快照；`update_state` 會改寫狀態並分岔出新的時間線，而不汙染原始時間線；`bulk_update_state` 用於有序的超步鏈。<br>[文件](docs/features/06_time_travel.md) · [驗證](harness/demo/features/06_time_travel.py) |
| ![Human-in-the-loop](docs/assets/feature-07-hitl.svg) | **人工介入（Human-in-the-loop）**<br>`interrupt(payload)` 會暫停節點並將其持久化；可從外部以 `Command(resume=value)` 恢復；支援靜態中斷點，以及針對平行中斷的依 id 恢復對應表。<br>[文件](docs/features/07_hitl.md) · [驗證](harness/demo/features/07_hitl.py) |
| ![Command primitive](docs/assets/feature-08-command.svg) | **Command 原語**<br>節點可傳回 `Command(update=..., goto=...)`，一步完成狀態更新與路由；傳回命令清單可指定平行目標；以 `Command(resume=...)` 恢復執行。<br>[文件](docs/features/08_command.md) · [驗證](harness/demo/features/08_command.py) |
| ![Send fan-out](docs/assets/feature-09-fanout.svg) | **Send 扇出**<br>在執行期決定平行度：傳回 `Send` / `list[Send]` 以進行 map-reduce 並彙整結果；扇出任務的 5 鍵描述子可從 trace 與 tasks 串流重建。<br>[文件](docs/features/09_fanout.md) · [驗證](harness/demo/features/09_fanout.py) |
| ![Subgraphs](docs/assets/feature-10-subgraphs.svg) | **子圖形與跨層**<br>將已編譯的子圖形重用為共用狀態的父節點；`get_graph(xray=True)` 會展開子圖形；子節點的中斷會向上冒泡至父節點；`Command.PARENT` 可將控制權交還上游。<br>[文件](docs/features/10_subgraphs.md) · [驗證](harness/demo/features/10_subgraphs.py) |
| ![defer finalizer](docs/assets/feature-11-defer.svg) | **defer 全域終結器**<br>`add_node(..., defer=True)` 會在整張圖形不再有活動後執行一次——適合用於摘要／清理／通知等結尾；可與扇出及平行分支搭配運作。<br>[文件](docs/features/11_defer.md) · [驗證](harness/demo/features/11_defer.py) |
| ![Node policies](docs/assets/feature-12-node-policies.svg) | **節點策略**<br>六個 `add_node` 關鍵字：`retry_policy`、`cache_policy`、`error_handler`、`timeout`、`input_schema`、`trace_policy`。<br>[文件](docs/features/12_node_policies.md) · [驗證](harness/demo/features/12_node_policies.py) |
| ![Runtime injection](docs/assets/feature-13-runtime-context.svg) | **執行期注入與上下文**<br>宣告 `runtime: Runtime` 即可取得注入：`context`（依 `context_schema` 進行鴨子型別轉換）、`execution_info`、`store`、`stream_writer`；另有 `get_store()` / `get_stream_writer()`。<br>[文件](docs/features/13_runtime_context.md) · [驗證](harness/demo/features/13_runtime_context.py) |
| ![Store memory](docs/assets/feature-14-store.svg) | **Store 長期記憶**<br>具命名空間的鍵值記憶：`InMemoryStore` / `SqliteStore`，支援搜尋、批次操作與 TTL；透過 `compile(store=...)` 注入，並使用 `runtime.store` / `get_store()`。<br>[文件](docs/features/14_store.md) · [驗證](harness/demo/features/14_store.py) |
| ![Async](docs/assets/feature-15-async.svg) | **全面非同步**<br>原生 asyncio 核心：`ainvoke` / `astream` / `astream_events`、非同步狀態方法、非同步扇出、搭配心跳的強制逾時，以及 `AsyncSqliteSaver` / `AsyncSqliteStore`。<br>[文件](docs/features/15_async.md) · [驗證](harness/demo/features/15_async.py) |
| ![Observability](docs/assets/feature-16-observability.svg) | **可觀測性**<br>本機追蹤／Span 儲存，搭配 `TraceQuery`；`invoke_model` / `invoke_tool` 會發出遵循 OTel GenAI semconv 的子 Span；`OtlpExporter` 可匯出至 Langfuse / Phoenix / OpenLIT。<br>[文件](docs/features/16_observability.md) · [驗證](harness/demo/features/16_observability.py) |
| ![Visualization](docs/assets/feature-17-visualization.svg) | **圖形視覺化**<br>`get_graph().draw_mermaid()` 純文字、零外傳；`draw_mermaid_png()` 真正的本機渲染（零相依性）；`xray` 會展開子圖形；中繼資料／defer／中斷點標記皆會渲染。<br>[文件](docs/features/17_visualization.md) · [驗證](harness/demo/features/17_visualization.py) |
| ![JSON exchange](docs/assets/feature-18-json-exchange.svg) | **JSON 圖形交換**<br>將圖形匯出為便於編輯器使用的可編輯 JSON（節點／邊／條件標籤／中繼資料），並可從中重建回 `StateGraph`——這是 IDE／RPA 工具的圖形交換協定。<br>[文件](docs/features/18_json_exchange.md) · [驗證](harness/demo/features/18_json_exchange.py) |

## 快速開始

```bash
# base install (zero third-party runtime dependencies)
pip install freegraph

# optional: OTLP gRPC export (the only named extra)
pip install "freegraph[otlp]"
```

最小圖形：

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

完整的入門指南（狀態／條件路由／中斷與恢復／時間旅行／串流／
視覺化／追蹤／非同步）位於 **[`docs/QuickStart.md`](docs/QuickStart.md)**。

## 開發者文件

| 文件 | 內容 |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | 專案概覽：定位／三項承諾／分層架構／功能地圖／三個情境／邊界 |
| [`docs/QuickStart.md`](docs/QuickStart.md) | 快速開始：安裝 → 最小圖形 → 狀態／路由／持久化／時間旅行／串流／非同步 |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Agent Loop 開發指南 |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | 視覺化 RPA 工具開發指南 |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | 視覺化工作流程 IDE 開發指南 |
| [`docs/features/`](docs/README.md) | 19 篇功能文件（與驗證腳本及 `COMPAT.md` 功能表一一對應） |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | 文件化的 JSON 結構描述：圖形交換／事件串流／狀態歷史／追蹤查詢 |

文件為純 Markdown，供人類與 AI 程式設計助理（Claude Code / Codex /
OpenCode / Cline …）直接閱讀；入口索引位於 [`docs/README.md`](docs/README.md)。

**設計與原則完全公開**：儲存庫亦包含專案章程、研究
報告、專案憲章與所有規格書（`specs/`），以及 `harness/demo/` 中的驗收腳本
與 `harness/demo/features/` 中的 19 個功能驗證腳本。
**發佈的套件保持純淨**：PyPI 上的 freegraph 僅包含 `src/freegraph/` 程式碼與必要
的中繼資料（README / LICENSE / pyproject.toml）——報告、提示詞、文件與驗收
腳本從不會被 `import`；發佈流程中會由純淨性閘門驗證此事。

## 可觀測性屬性

> 屬性名稱遵循 OpenTelemetry GenAI 語意慣例（Apache-2.0）；預設僅寫入下列
> **最小集合**——不會收集內容屬性（`gen_ai.input.messages` …）。

| Span 層級 | 寫入的屬性 | 備註 |
|---|---|---|
| 節點 | **空對應表** | 節點身分位於 `name` / `node` 欄位 |
| 模型 | `gen_ai.operation.name`（固定為 `chat`）· `gen_ai.request.model`（可讀取時） | 模型名稱來源：物件 `model_name` → `model`；無法讀取時省略 |
| 工具 | `gen_ai.operation.name`（`execute_tool`）· `gen_ai.tool.name`（即使為空也會寫入）· `gen_ai.tool.call.id`（呼叫端提供非空值時） | 名稱格式：`execute_tool <tool.name>` |
| 通用 | `error.type`（僅於模型／工具失敗時寫入；值為 `type(exc).__name__` / `_OTHER`） | 節點 Span 即使失敗也絕不寫入 `error.type` |

> 模型 Span 名稱：`chat <model>`（存在可讀取的模型名稱時）或 `chat`；節點 Span 名稱 =
> 節點的內部名稱。已棄用的 `gen_ai.system` 不會寫入；未來的供應商
> 識別碼僅會使用 `gen_ai.provider.name`。

## OTLP 匯出（選用 `[otlp]`）

安裝：`pip install "freegraph[otlp]"`。會將 freegraph 自身的 `Span` 以**標準 OTLP** 匯出至
**由使用者明確提供**的端點／匯出器；預設停用、沒有預設端點、
不讀取環境變數，且匯出失敗絕不會阻擋圖形執行。

```python
from freegraph.observability import OtlpExporter

# endpoint mode (gRPC; local plaintext example)
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# exporter mode (e.g. the official HTTP exporter installed by the user)
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` 僅接受 `host:port`（不含 URL scheme）；`insecure=False` 預設使用 TLS。
- `headers` / `timeout` 僅適用於端點模式；匯出器模式會將 TLS／驗證交給使用者物件處理。
- `[otlp]` 僅包含官方 gRPC 協定實作 + OTel SDK；**不含** `certifi` /
  HTTP 匯出器中繼套件。
- 三個後端範例：[`harness/examples/`](harness/examples/)（OpenLIT / Langfuse / Phoenix）。

**分工／重疊**：freegraph 涵蓋**本機執行期診斷**（圖形檢視、
狀態快照、檢查點／時間旅行、互動式除錯）；OpenLIT / Langfuse / Phoenix
涵蓋**外部追蹤瀏覽／分析／評估／提示詞管理**——兩者的重疊屬於
**分層互補**，而非取代。**三個範例並列呈現；
沒有預設推薦。**

**已知的過時風險**：OpenLIT 的舊路徑 `openlit.io/docs` 會回傳 404；目前文件位於
`https://docs.openlit.io/latest/overview`（截至 2026-11-24）。OTel 後端 API／版本變更
可能使範例失效；HTTP 匯出器是**使用者端相依性**（其相依閉包包含
`certifi`（MPL-2.0），不屬於 freegraph 的 `[otlp]`）；Phoenix 採用 Elastic-2.0 ⇒
**僅可連線使用，絕不可內嵌**。

## 執行期語意與已知邊界

- **`invoke()` 傳回值**：鍵集合等於具有值的鍵集合（沒有值的鍵會被
  省略，與上游 LangGraph 相同），且**可安全回饋**為下一次 `invoke()` 的輸入；
  歸約器鍵的型別空值（`[]` / `0`）會原樣保留。
- **持久化**：`MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` 依 `thread_id` 持久化／隔離／還原；
  `get_state` / `get_state_history` / `update_state` 提供時間旅行與分岔能力。
- **`SqliteSaver` 序列化邊界**：預設純 JSON（零第三方依賴 · 不可序列化物件 `TypeError` + 零寫入）；
  **通用 duck-typed 序列化**（`TypeCodec` + `with_registered_types` · 2026-12-20 增量）讓**顯式登記**的
  類型（如 Pydantic v2 訊息物件）落盤往返——已登記類型經 `{"__type_codec__": …}` 判別包裝編碼、讀回按
  登記 `type_id` 重建；**讀側需登記同一 `type_id`**（否則顯式 `ValueError`）、**未登記物件仍 `TypeError`
  + 零寫入**、反序列化**只查實例登記表（絕不按 JSON 路徑 import / eval）**；與 `with_allowlist` 並行正交、
  `MemorySaver`（deepcopy）不受影響。詳見 `COMPAT.md` `SqliteSaver` 機讀行與 `specs/b15f1-*` 增量節。
- **長期記憶**：`compile(store=...)` + `InMemoryStore` / `SqliteStore` /
  `AsyncSqliteStore`；節點透過 `Runtime.store` 或 `get_store()` 使用。
- **串流**：`stream()` 支援 7 種模式；`version="v2"` 採用統一封套
  `{type, ns, data, ...}`（values 模式亦會攜帶 `interrupts`），每種模式都攜帶
  `run_id` / `thread_id`；`subgraphs=True` 會產生 `(ns, event)`；`stream_events()` 傳回
  `GraphRunStream`（v3 投影）；**僅當 `stream_mode` 包含
  `"checkpoints"` 時才會寫入檢查點**（如欲取得具權威性的持久化，請使用 `invoke` / `ainvoke`）。
- **全面非同步**：`ainvoke` / `astream` / `astream_events`／非同步狀態方法／非同步
  saver 與 store；強制逾時（`NodeTimeoutError`）與心跳僅適用於非同步路徑
  （同步圖形會明確失敗）。
- **視覺化**：`draw_mermaid()` 文字輸出與 `draw_mermaid_png()` 真正的本機渲染皆為
  零外傳；`get_graph(xray=True)` 會展開子圖形；互動式 IDE 前端不在
  範圍內（僅提供資料平面與掛鉤）。

## 能力 → freegraph 的處理定位

> **freegraph 是且永遠是免費開源專案（MIT）· 零第三方執行期依賴 · 沒有任何付費檔、沒有商業化或收費計劃。**
> 下表「LangGraph Platform」列指**第三方商業產品**的能力（其服務通常須綁定雲端／帳號），僅作能力對照參考、**與 freegraph 無關**；最右列才是 freegraph 的本地處置（全部免費）。表體復刻專案章程 §3.2 定稿（as-of **2026-11-01**），隨範圍變更更新。

| 能力 | LangGraph Platform | freegraph v1 |
|---|---|---|
| 追蹤／監控／評估／資料集／標註佇列／提示詞中樞／Studio | ✅ | ❌ 不在範圍內（評估平台領域） |
| 本機圖形結構視覺化（mermaid） | ✅ | ✅ 已完成（零外傳；內建 SVG/PNG 核心、真正的本機 `draw_mermaid_png`） |
| 本機追蹤記錄／thread／軌跡 | ✅ | ✅ 已完成（本機儲存） |
| 狀態快照 + 檢查點歷史 + 時間旅行 | ✅ | ✅ 已完成 |
| 互動式圖形執行環境 IDE（互動式節點／邊檢視 + 即時事件串流） | ✅ | ❌ 不在範圍內：沒有互動式 IDE 前端（僅提供可呼叫 API／事件串流／文件化結構描述） |
| 本機圖形執行環境診斷**能力層**（mermaid 檢視 + 追蹤查詢 + 重播 API，不含前端 UI 程式碼） | ✅ | ✅ 已完成（v1 三項組合，能力層優先） |
| 部署託管與擴展／Engine／Insights／Tuned Evaluators／批次匯出 | ✅ | ❌ 永不 |
| Fleet／Sandboxes／LLM Gateway（免費但會連外） | ✅ | ❌ 永不 |

## 相依性

**基礎安裝零相依性**——`pip install freegraph` 的 `dependencies` 為空；
最低 Python 版本為 **3.11**。發佈中繼資料中**唯一**的選用相依性為
`[otlp]`（OTLP gRPC 匯出，預設不安裝）：

```bash
pip install freegraph          # site-packages contains only freegraph
pip install "freegraph[otlp]"  # optional: OTLP gRPC export
```

> 另有四項選用額外功能（結構化狀態結構描述／檢查點序列化／
> 可觀測性核心／PNG 渲染）已在儲存庫內完成授權預先驗證，將於 v2.0
> 評估是否納入發佈中繼資料；**核心完全不需要其中任何一項**。

## 開發與驗收

> **合併前 CI 必須全部通過**——多平台矩陣涵蓋完整測試套件與 10
> 道品質閘門（腳本位於 `harness/scripts/gates/`）。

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

- 功能驗證腳本清單與 HTML 報告說明：[`harness/demo/README.md`](harness/demo/README.md)；
- 人工驗收紀錄與證據：`harness/verification/`。

## API 相容性矩陣

> 各符號／各項目的相容性矩陣之**單一真實來源**位於儲存庫根目錄的
> [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md)。
> 本 README **只**保留該指標與「能力 → freegraph 的處理定位」表格，
> 絕不重複維護第二份完整矩陣。
>
> **相容性的目的在於互通，而非隸屬關係**——freegraph 與 LangChain / LangGraph / LangSmith
> 沒有任何關聯、授權或合作關係，亦不使用其任何
> 商標、標誌、品牌色或官方文案。
>
> `COMPAT.md` 亦包含：**功能表**（開發者能力 ↔ 驗證腳本 ↔ 開發者
> 文件 · 19 列一一對應）、v1 完成狀態與交付清冊、Q3 涵蓋範圍表、
> 下游條目、證據與來源，以及維護規則。

License: MIT

![freegraph star history](docs/assets/star-history.svg)
