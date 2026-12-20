# freegraph

![freegraph ロゴ](docs/assets/logo.svg)

> **freegraph（飞瓜）· ゼロ依存のグラフ・ランタイム（Graph Runtime）** —— 中断され、承認を要し、再生が必要な多段フローを、信頼できるグラフ・プログラムとして記述します。

![freegraph badges](docs/assets/badges.svg)

[简体中文](README.md) · [繁體中文](README.zh-TW.md) · [English](README.en.md) · **日本語** · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [Русский](README.ru.md) · [Polski](README.pl.md) · [Nederlands](README.nl.md) · [Svenska](README.sv.md) · [Türkçe](README.tr.md) · [العربية](README.ar.md) · [فارسی](README.fa.md)

> **状態**：v1.0 の機能はすべて提供済みです。リリース系は依然 `0.0.x` プレースホルダーであり、v1.0 パッケージング時にその系を離れます。

> **独立実装の声明**：freegraph は独立実装であり、**LangChain Inc. の製品ではありません** ——
> LangChain / LangGraph / LangSmith との提携・授権・合作関係はありません。文中の各名称は
> **API 互換目标**（同名 API による移行の容易さ）を示すためのみのものであり、提携を示すものではありません。
> 記号単位の等価行列はリポジトリ ルートの **`COMPAT.md`**（唯一の権威）を参照してください。

![freegraph 全体像：ゼロ依存グラフ・ランタイム](docs/assets/hero.svg)

三つの公約：

| 公約 | 意味 |
|---|---|
| **ゼロアカウント** | アカウント・API key・license key は不要 |
| **ゼロ出站（egress ゼロ）** | freegraph **自身**は外部接続を能動的に開かず、ユーザーコードの外部接続も妨害しません |
| **ゼロサードパーティ実行時依存** | ベースインストールはサードパーティ パッケージを一切入れません —— `pip install freegraph` 後の site-packages には freegraph 自身のみ |

## なぜ freegraph か

- **価値の 80% はランタイム**：状態リデューサー・条件ルーティング・並列ファンアウト・サブグラフ・
  中断／再開・チェックポイント永続化・タイムトラベル・ノード単位のリトライ／キャッシュ／タイムアウト・
  長期記憶 Store・完全な async 面。描画ツールではなく、中断可能・再開可能・観測可能な多段フロー実行カーネルです。
- **データはエクスポート可能・呼び出し可能**：グラフ構造は mermaid テキスト／ローカル実 PNG／JSON 交換形式へ、
  実行時イベントストリームとトレースはサードパーティ基盤へ（OTLP → Langfuse / Phoenix / OpenLIT）。
  状態履歴とトレスクエリ API は、サードパーティが独自の IDE / RPA ツールを作るためのフックです。
- **ゼロ負荷**：サードパーティ実行時依存ゼロ・egress ゼロ・アカウントゼロ；Python ≥ 3.11、標準ライブラリのみ。

| 作っているもの… | freegraph が提供すること |
|---|---|
| Agent Loop | メッセージ状態・ツールループ・人間承認・セッション記憶・ストリーミング出力 |
| RPA / 自動化ツール | 信頼できるオーケストレーションカーネル：リトライ／タイムアウト／承認／途中再開／再生監査 |
| ビジュアルワークフロー IDE | グラフ構造・ライブイベントストリーム・状態履歴・トレスクエリ フック・JSON 交換形式 |

## アーキテクチャ一覧

```
freegraph.graph         ← 唯一の公開ファサード：StateGraph / START / END / Send / Command /
                          interrupt / RunConfig / get_stream_writer / MessagesState /
                          add_messages / get_store
freegraph.contracts     ← 契約層：データキャリア / Checkpointer / Store / Graph データクラス /
                          ストリーム投影 / エラー族
freegraph.runtime       ← 実行カーネル：superstep ループ · チャンネル · ルーティング · リトライ ·
                          中断 · スケジューリング
freegraph.persistence   ← 永続化：MemorySaver / SqliteSaver / AsyncSqliteSaver /
                          InMemoryStore / SqliteStore / AsyncSqliteStore
freegraph.observability ← 観測：トレース保存とクエリ · OTLP エクスポート · モデル／ツール子スパン
freegraph.rendering     ← レンダリングカーネル：ローカル SVG / PNG レンダリング（ゼロ依存 · ゼロ egress）
```

開発者は `freegraph.graph` からファサード記号だけ(import)します。データクラス／永続化／観測／
レンダリングが必要になったときだけ、対応するサブパッケージを import してください。

## 19 のコア機能（図解つきで一つずつ）

> 推奨順に紹介します —— **まず目玉の Agent ツールループ**、続きがランタイムの各機能です。
> 各図は freegraph 自带のローカルレンダラーが直接描画（SVG / PNG 同一カーネル · ゼロ egress ·
> ゼロサードパーティ依存）；各機能に実行可能な証明スクリプト（HTML レポート出力）が付属します。
> 一括実行：`python harness/demo/features/run_all.py` → `harness/demo/features/out/INDEX.html` を開く。
> `docs/` 配下の開発者ドキュメントは現状中文優先です。証明スクリプトと_schema_ は言語中立です。

| 図 | 機能（紹介 + ドキュメント + 証明スクリプト） |
|---|---|
| ![Agent ツールループ](docs/assets/feature-19-agent-loop.svg) | ⭐ **Agent ツールループ**<br>中核シナリオ：モデルノードが `tool_calls` を必要に応じて発行し、条件辺がツールノードへルーティングして実行・ToolMessage を返却し、モデルへ戻って最終回答に至るまで繰り返します。ストリーミング観測・チェックポイント永続化・人間承認の挿入が可能。<br>[docs](docs/features/19_agent_loop.md) · [proof](harness/demo/features/19_agent_loop.py) |
| ![グラフ構築](docs/assets/feature-01-graph-building.svg) | **グラフ構築と検証**<br>上流と同名の `StateGraph` でノード・静的辺・条件辺・多ソース合流辺・ワンライナーを宣言。ビルド時検証と不正入力の明示的失敗；`compile()` まではノードを実行しません。<br>[docs](docs/features/01_graph_building.md) · [proof](harness/demo/features/01_graph_building.py) |
| ![状態とリデューサー](docs/assets/feature-02-state-reducers.svg) | **状態とリデューサー**<br>TypedDict / dataclass / ダック型 schema；`Annotated` リデューサーと通常フィールドの上書き；内蔵 `MessagesState` + `add_messages` でメッセージ id 単位の追加／置換／削除。<br>[docs](docs/features/02_state_reducers.md) · [proof](harness/demo/features/02_state_reducers.py) |
| ![条件ルーティング](docs/assets/feature-03-conditional-routing.svg) | **条件ルーティング**<br>実行時状態から次ステップを選択：ルーターはソースノードの fresh 書き込みを参照。`path_map` は三形态、`END` 返却で終端、序列返却で同轮多ターゲット並列。<br>[docs](docs/features/03_conditional_routing.md) · [proof](harness/demo/features/03_conditional_routing.py) |
| ![ストリーミング](docs/assets/feature-04-streaming.svg) | **ストリーミング**<br>7 種の `stream_mode`（values / updates / checkpoints / tasks / debug / messages / custom）、v2 統一エンベロープ、ノード内 `get_stream_writer()` によるカスタムイベント、`stream_events()` 投影。<br>[docs](docs/features/04_streaming.md) · [proof](harness/demo/features/04_streaming.py) |
| ![チェックポイントとセッション](docs/assets/feature-05-checkpointing.svg) | **チェックポイントとマルチセッション**<br>`MemorySaver` / `SqliteSaver` が `thread_id` 単位でスナップショットを永続化・隔離。`get_state` / `get_state_history`、スレッドのコピー／削除；Sqlite はプロセスをまたいで復元可能；**汎用 duck-typed シリアライズ**（`TypeCodec` + `with_registered_types`）で登録済み型（例：Pydantic メッセージオブジェクト）をディスクへラウンドトリップ——**pydantic 依存ゼロ · 制御されたデシリアライズ（レジストリ参照のみ · パス経由の import はしない）**。<br>[docs](docs/features/05_checkpointing.md) · [proof](harness/demo/features/05_checkpointing.py) |
| ![タイムトラベル](docs/assets/feature-06-time-travel.svg) | **タイムトラベル**<br>任意の履歴スナップショットを再生；`update_state` で状態を書き換えて新タイムラインを分岐し、元の履歴を汚しません。`bulk_update_state` は superstep 順Chain の一括更新。<br>[docs](docs/features/06_time_travel.md) · [proof](harness/demo/features/06_time_travel.py) |
| ![人間参加](docs/assets/feature-07-hitl.svg) | **人間参加（interrupt / resume）**<br>ノード内 `interrupt(payload)` で一時停止し永続化；外部から `Command(resume=value)` で再開。静的ブレークポイントと、並列多重中断を id 単位で指す resume map に対応。<br>[docs](docs/features/07_hitl.md) · [proof](harness/demo/features/07_hitl.py) |
| ![Command 原級](docs/assets/feature-08-command.svg) | **Command 原級**<br>ノードが `Command(update=..., goto=...)` を返し、状態更新と動的ルーティングを一回で完了。コマンドリスト（多ターゲット並列）と `Command(resume=...)` 再開に対応。<br>[docs](docs/features/08_command.md) · [proof](harness/demo/features/08_command.py) |
| ![Send ファンアウト](docs/assets/feature-09-fanout.svg) | **Send 動的ファンアウト**<br>並列分岐数を実行時に決定：`Send` / `list[Send]` で map-reduceし、結果をリデューサーで集約。fan-out タスクの 5 キー記述子は trace + tasks ストリームから再構築可能。<br>[docs](docs/features/09_fanout.md) · [proof](harness/demo/features/09_fanout.py) |
| ![サブグラフ](docs/assets/feature-10-subgraphs.svg) | **サブグラフと層を跨ぐ制御**<br>コンパイル済みサブグラフを親ノードとして再利用し同名状態を共有。`get_graph(xray=True)` で展開；子グラフの `interrupt` は親層へ bubbling；`Command.PARENT` で制御を親へ戻します。<br>[docs](docs/features/10_subgraphs.md) · [proof](harness/demo/features/10_subgraphs.py) |
| ![defer 終端](docs/assets/feature-11-defer.svg) | **defer グローバル終端**<br>`add_node(..., defer=True)` のノードはグラフ全体が静かになってから一度だけ実行。集計／クリーンアップ／通知などの終端に向き、ファンアウトや並列分岐と併用可能。<br>[docs](docs/features/11_defer.md) · [proof](harness/demo/features/11_defer.py) |
| ![ノード戦略](docs/assets/feature-12-node-policies.svg) | **ノード戦略**<br>`add_node` の 6 キーワード：`retry_policy` リトライ、`cache_policy` キャッシュ、`error_handler` 失敗接管、`timeout` タイムアウト、`input_schema` 入力絞込、`trace_policy` 記録裁剪。<br>[docs](docs/features/12_node_policies.md) · [proof](harness/demo/features/12_node_policies.py) |
| ![Runtime 注入](docs/assets/feature-13-runtime-context.svg) | **Runtime 注入とコンテキスト**<br>ノードが `runtime: Runtime` を宣言すると注入：今回の呼び出しの `context`（`context_schema` のダック coerce）、`execution_info`、`store`、`stream_writer`。`get_store()` / `get_stream_writer()` のアクセサーも提供。<br>[docs](docs/features/13_runtime_context.md) · [proof](harness/demo/features/13_runtime_context.py) |
| ![Store 長期記憶](docs/assets/feature-14-store.svg) | **Store 長期記憶**<br>名前空間付き key-value 長期記憶：`InMemoryStore` / `SqliteStore` が検索・一括 ops・TTL に対応。`compile(store=...)` で注入し、ノードから `runtime.store` / `get_store()` で使用。<br>[docs](docs/features/14_store.md) · [proof](harness/demo/features/14_store.py) |
| ![async](docs/assets/feature-15-async.svg) | **async 一式**<br>native-asyncio 実行カーネル：`ainvoke` / `astream` / `astream_events`、非同期状態メソッド、async fan-out、タイムアウト強制と heartbeat、`AsyncSqliteSaver` / `AsyncSqliteStore`。<br>[docs](docs/features/15_async.md) · [proof](harness/demo/features/15_async.py) |
| ![観測可能性](docs/assets/feature-16-observability.svg) | **観測可能性**<br>ローカル trace / span 保存と `TraceQuery` クエリ；`invoke_model` / `invoke_tool` が OTel GenAI semconv 子スパンを生成；`OtlpExporter` が Langfuse / Phoenix / OpenLIT へエクスポート。<br>[docs](docs/features/16_observability.md) · [proof](harness/demo/features/16_observability.py) |
| ![可視化](docs/assets/feature-17-visualization.svg) | **グラフ可視化**<br>`get_graph().draw_mermaid()` は纯テキストで egress ゼロ；`draw_mermaid_png()` はローカル実レンダリング（ゼロ依存）；`xray` でサブグラフ展开；ノード metadata / defer / 静的ブレークポイント标记も描画。<br>[docs](docs/features/17_visualization.md) · [proof](harness/demo/features/17_visualization.py) |
| ![JSON 交換](docs/assets/feature-18-json-exchange.svg) | **グラフ記述 JSON 交換形式**<br>グラフ構造を編集者に優しい可編集 JSON（ノード／辺／条件辺ラベル／metadata）へエクスポートし、JSON から `StateGraph` へ逆構築。IDE / RPA ツール向け交換プロトコル。<br>[docs](docs/features/18_json_exchange.md) · [proof](harness/demo/features/18_json_exchange.py) |

## クイックスタート

```bash
# ベースインストール（サードパーティ実行時依存ゼロ）
pip install freegraph

# 任意：OTLP gRPC エクスポート（唯一の名前付き extra）
pip install "freegraph[otlp]"
```

最小グラフ：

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

完全な入門（状態／条件ルーティング／中断再開／タイムトラベル／ストリーミング／可視化／trace／async）は
**[`docs/QuickStart.md`](docs/QuickStart.md)** を参照してください。

## 開発者ドキュメント

| ドキュメント | 内容 |
|---|---|
| [`docs/OverView.md`](docs/OverView.md) | プロジェクト総覧：位置づけ／三つの公約／層構造／機能全景／三シナリオ／境界 |
| [`docs/QuickStart.md`](docs/QuickStart.md) | クイックスタート：インストール → 最小グラフ → 状態／ルーティング／永続化／タイムトラベル／ストリーミング／async |
| [`docs/guides/agent-loop.md`](docs/guides/agent-loop.md) | Agent Loop 開発ガイド |
| [`docs/guides/rpa-tooling.md`](docs/guides/rpa-tooling.md) | ビジュアル RPA ツール開発ガイド |
| [`docs/guides/workflow-ide.md`](docs/guides/workflow-ide.md) | ビジュアルワークフロー IDE 開発ガイド |
| [`docs/features/`](docs/README.md) | 19 の機能ドキュメント（証明スクリプト・`COMPAT.md` 機能表と一対一対応） |
| [`docs/schemas/`](docs/schemas/graph-exchange.md) | ドキュメント化 JSON schema：グラフ交換／イベントストリーム／状態履歴／トレスクエリ |

ドキュメントは Markdown 素地のまま、人間と AI コーディングアシスタント（Claude Code / Codex /
OpenCode / Cline など）が直接読めるようにしています。入口は [`docs/README.md`](docs/README.md)。

**設計と原理はすべて公開**：リポジトリには起案書・調査レポート・プロジェクト憲法・全 spec（`specs/`）、
`harness/demo/` の検収スクリプトと `harness/demo/features/` の 19 の機能証明スクリプトも含まれます。
**配布パッケージはクリーン**：PyPI の freegraph は `src/freegraph/` のコードと必要メタデータ
（README / LICENSE / pyproject.toml）のみ含み、レポート・プロンプト・ドキュメント・検収スクリプトは
`import` されません。リリースパイプラインに純度ゲートがあります。

## 観測属性

> 属性名は OpenTelemetry GenAI semantic conventions（Apache-2.0）に準拠；既定では以下の
> **最小セット**のみを書き込み、内容属性（`gen_ai.input.messages` など）は収集しません。

| スパン層 | 書き込む属性 | 説明 |
|---|---|---|
| ノード | **空マップ** | ノード識別は `name` / `node` フィールドが表現 |
| モデル | `gen_ai.operation.name`（常に `chat`）· `gen_ai.request.model`（読み取れる時） | モデル名ソース：オブジェクト `model_name` → `model`；読めなければ省略 |
| ツール | `gen_ai.operation.name`（`execute_tool`）· `gen_ai.tool.name`（空でも書き込み）· `gen_ai.tool.call.id`（呼び出し側が非空で明示した時） | 名称形式：`execute_tool <tool.name>` |
| 共通 | `error.type`（モデル／ツール失敗時のみ；値は `type(exc).__name__` / `_OTHER`） | ノードスパンは失敗時も `error.type` を書きません |

> モデルスパン名：`chat <model>`（読み取れるモデル名がある時）または `chat`；ノードスパン名 =
> ノード内部名。非推奨の `gen_ai.system` は書きません。将来の provider 識別は
> `gen_ai.provider.name` のみを使用します。

## OTLP エクスポート（任意 `[otlp]`）

インストール：`pip install "freegraph[otlp]"`。freegraph 自带の `Span` を**標準 OTLP** として、
ユーザーが**明示的に提供**したエンドポイント／エクスポーターへエクスポートします。既定オフ・
既定エンドポイントなし・環境変数を読まない・エクスポート失敗はグラフ実行を妨げません。

```python
from freegraph.observability import OtlpExporter

# エンドポイントモード（gRPC；ローカル平文例）
exporter = OtlpExporter(endpoint="127.0.0.1:4317", insecure=True)
graph = builder.compile(tracer=exporter)

# エクスポーターモード（ユーザーが公式 HTTP exporter を入れた例）
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
exporter = OtlpExporter(exporter=OTLPSpanExporter(endpoint="http://127.0.0.1:4318/v1/traces"))
```

- `endpoint=` は `host:port` のみ受け付け（URL scheme 不可）；`insecure=False` で既定 TLS。
- `headers` / `timeout` はエンドポイントモードのみ；エクスポーターモードの TLS / 認証はユーザーオブジェクト任せ。
- `[otlp]` は公式 gRPC プロトコル実装 + OTel SDK のみ；`certifi` / HTTP exporter メタパッケージは**含まない**。
- 3 つのバックエンド例：[`harness/examples/`](harness/examples/)（OpenLIT / Langfuse / Phoenix）。

**能力分担／重複の説明**：freegraph は**ローカル実行時診断**（グラフビュー・状態スナップショット・
チェックポイント／タイムトラベル・対話デバッグ）を担い、OpenLIT / Langfuse / Phoenix は**外部 trace
閲覧／分析／評価／Prompt 管理**を担います —— 重複は**階層的補完**であり代替関係ではありません。
**3例並置・既定推奨なし。**

**既知の失効リスク**：OpenLIT の旧パス `openlit.io/docs` は 404 で、現行ドキュメントは
`https://docs.openlit.io/latest/overview`（as-of 2026-11-24）。OTel バックエンド API／バージョン変更で
例が無効になる可能性；HTTP exporter は**ユーザー側依存**（そのクロージャは `certifi`（MPL-2.0）を含み、
freegraph の `[otlp]` には入れない）；Phoenix は Elastic-2.0 ⇒ **接続のみ・組み込まない**。

## 実行時セマンティクスと既知の境界

- **`invoke()` の戻り値**：キー集合 = 値を持つキー集合（値なしキーは省略・上流 LangGraph と同じ）で、
  次回の `invoke()` 入力に**安全に再投入**できます。リデューサーキーの型空値（`[]` / `0`）はそのまま保持。
- **永続化**：`MemorySaver` / `SqliteSaver` / `AsyncSqliteSaver` が `thread_id` 単位で永続化／隔離／復元；
  `get_state` / `get_state_history` / `update_state` でタイムトラベルと分岐が可能。
- **`SqliteSaver` シリアライズ境界**：デフォルトは純 JSON（サードパーティ依存ゼロ · シリアライズ不能な
  オブジェクトは `TypeError` + ゼロ書き込み）；**汎用 duck-typed シリアライズ**（`TypeCodec` +
  `with_registered_types` · 2026-12-20 増分）で、**明示的に登録した**型（例：Pydantic v2 メッセージ
  オブジェクト）をディスクへラウンドトリップ——登録済み型は `{"__type_codec__": …}` 判別ラッパーで
  エンコードし、読み戻しは登録 `type_id` で復元；**読み取り側も同一の `type_id` を登録する必要があります**
  （さもないと明示的な `ValueError`）、**未登録のオブジェクトは引き続き `TypeError` + ゼロ書き込み**、
  デシリアライズは**インスタンスのレジストリのみを参照（JSON パス経由の import / eval はしない）**；
  `with_allowlist` と並行して直交し、`MemorySaver`（deepcopy）は影響を受けません。詳細は `COMPAT.md` の
  `SqliteSaver` 機械可読行と `specs/b15f1-*` 増分節を参照してください。
- **長期記憶**：`compile(store=...)` + `InMemoryStore` / `SqliteStore` / `AsyncSqliteStore`；
  ノードは `Runtime.store` または `get_store()` から使用。
- **ストリーミング**：`stream()` は 7 mode 対応；`version="v2"` は統一エンベロープ
  `{type, ns, data, ...}`（values は `interrupts` も添える）で全 mode が `run_id` / `thread_id` を保持；
  `subgraphs=True` は `(ns, event)` を返す；`stream_events()` は `GraphRunStream`（v3 投影）を返す；
  **チェックポイント書き込みは `stream_mode` に `"checkpoints"` を含む時のみ**（正式な永続化は
  `invoke` / `ainvoke` を使用）。
- **async 一式**：`ainvoke` / `astream` / `astream_events` / 非同期状態メソッド / 非同期 saver と store；
  タイムアウト強制（`NodeTimeoutError`）と heartbeat は async パス専用（同期グラフは明示的に拒否）。
- **可視化**：`draw_mermaid()` テキストと `draw_mermaid_png()` ローカル実レンダリングはどちらも egress ゼロ；
  `get_graph(xray=True)` でサブグラフ展开；対話型 IDE フロント本体は範囲外（データ面とフックのみ）。

## 能力 → freegraph の处置

> **freegraph は永久に無料のオープンソース・プロジェクトです（MIT）· サードパーティのランタイム依存ゼロ · 有料プランは一切なく、商業化や収益化の計画もありません。**
> 以下の表の「LangGraph Platform」列は**サードパーティの商業製品**の能力を指し（そのサービスは通常アカウント／クラウド必須）、能力比較の参考としてのみの掲載で、**freegraph とは無関係**です；最右列が freegraph のローカル処理です（すべて無料）。表は起案書 §3.2 の確定版を再現しており（as-of **2026-11-01**）、スコープ変更ごとに更新されます。

| 能力 | LangGraph Platform | freegraph v1 |
|---|---|---|
| Tracing / Monitoring / Evals / Datasets / Annotation Queue / Prompt Hub / Studio | ✅ | ❌ 実施しない（評価プラットフォーム領域） |
| ローカル グラフ構造可視化（mermaid） | ✅ | ✅ 実施（egress ゼロ；内蔵 SVG/PNG カーネル、`draw_mermaid_png` ローカル実レンダリング） |
| ローカル trace 記録 / thread / trajectory | ✅ | ✅ 実施（ローカル保存） |
| 状態スナップショット + checkpoint 履歴 + time-travel | ✅ | ✅ 実施 |
| 対話型グラフ・ランタイム IDE（ノード／辺の対話ビュー + ライフイベントストリーム連動） | ✅ | ❌ 実施しない：対話型 IDE フロント本体は作らない（呼び出し可能 API／イベントストリーム／ドキュメント化 schema のみ） |
| ローカル グラフ・ランタイム診断**能力層**（mermaid ビュー + トレスクエリ + 再生 API、フロント UI コードなし） | ✅ | ✅ 実施（v1 の三件套、能力層優先） |
| Deployment ホスティングとスケール / Engine / Insights / Tuned Evaluators / Bulk export | ✅ | ❌ 永久に実施しない |
| Fleet / Sandboxes / LLM Gateway（無料だが egress 必須） | ✅ | ❌ 永久に実施しない |

## 依存関係

**ベースインストールは依存ゼロ** —— `pip install freegraph` の `dependencies` は空；最低 Python **3.11**。
配布メタデータで**唯一**の任意依存は `[otlp]`（OTLP gRPC エクスポート、既定インストールしない）：

```bash
pip install freegraph          # site-packages には freegraph 自身のみ
pip install "freegraph[otlp]"  # 任意：OTLP gRPC エクスポート
```

> さらに 4 つの任意 extra（構造化状態 schema / checkpoint シリアライズ / 観測カーネル / PNG
> レンダリング）はリポジトリ内でライセンス予備検証済みで、v2.0 で配布メタデータへの投入を評価します；
> **いずれもカーネルの必須条件ではありません**。

## 開発と検収

> **マージ前に CI が_green_でなければなりません** —— マルチプラットフォーム行列が全テストスイートと
> 10 の品質ゲートをカバー（スクリプトは `harness/scripts/gates/`）。

```bash
uv venv --python 3.11
uv pip install --python .venv --group dev
uv pip install --python .venv -e .
uv run --no-project --python .venv python -m pytest tests/ -ra
uv run --no-project --python .venv python harness/scripts/gates/gate_G21_dependencies.py

# 機能証明スクリプト（19 機能 · それぞれ HTML レポートを生成）
python harness/demo/features/run_all.py
# ルート検収スクリプト（グラフカーネル / Agent Loop / 可視化 / 診断）
python harness/demo/acceptance.py
```

- 機能証明スクリプト一覧と HTML レポート説明：[`harness/demo/README.md`](harness/demo/README.md)；
- 人手検収記録と証拠：`harness/verification/`。

## API 互換行列

> 記号単位／項目単位の互換行列の**唯一の権威**はリポジトリ ルートの
> [`COMPAT.md`](https://github.com/yangjiacheng1996/freegraph/blob/main/COMPAT.md) です。
> 本 README は**そのポインタと「能力 → freegraph 处置」表のみ**を保持し、完全な行列の複製はmaintainしません。
>
> **互換の意図は相互運用であり、affiliation ではありません** —— freegraph は LangChain /
> LangGraph / LangSmith と提携・授権・合作関係を持たず、その商標・ロゴ・ブランド色・公式コピーも使用しません。
>
> `COMPAT.md` には的还有：**機能表**（開発者能力 ↔ 証明スクリプト ↔ 開発者ドキュメント · 19 行の一対一）、
> v1 完了状態と納品台帳、Q3 カバレッジ表、下流承接行、証拠と出所、メンテナンス規則。

License: MIT

![freegraph star history](docs/assets/star-history.svg)
