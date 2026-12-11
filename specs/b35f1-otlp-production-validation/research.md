# Phase 0 Research: B35F1 · OTLP 生产验证与第三方对接

**Date**: 2026-12-11 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

> 本文件收敛 plan Technical Context 的全部未知项。所有决策基于 **2026-12-11 对当前代码（`main` @ `7434105`）的实测取证** + spec clarify 轮三项拍板（载体 = 专用 fan-out span · stub = gRPC 主力 + 进程内补充 · checkpoint_id 维持不导出）+ Q1=A（FR-000 本 feature 承接）。格式：Decision / Rationale（含证据锚点）/ Alternatives considered。

---

## R-0 取证基线（实测 · 2026-12-11）

| # | 取证 | 结果 | 锚点 |
|---|---|---|---|
| E-1 | 全量测试基线 | `3230 passed, 12 skipped, 16 warnings in 177.29s` | `.venv/bin/python -m pytest -q --tb=no` 实跑 |
| E-2 | B11F1 预写 skip 测试 | `test_b11f1_export_integration.py` ×3 skip（reason「B19F1 尚未落地 TraceRecord.fanout」）——断言内容：14 字段 / 既有 13 名不改 / `to_jsonable()` 原样 / `fanout=` 关键字构造 / 标准任务 `None` | `tests/runtime/test_b11f1_export_integration.py:31-88` |
| E-3 | L2 时序 | `_bind` 内顺序：`build_trace_payload`（:1617）→ `tracer.on_trace_record(payload)`（:1620-1628）→ `end_node_span(tracer, start)`（:1629 · **无条件**）⇒ **record 恒先于 span end** | `src/freegraph/runtime/superstep.py:1605-1632` |
| E-4 | 鸭子扩展点 | `SpanProducer.__init__` 缓存 `_wants_trace_records = getattr(receiver, "on_trace_record", None) is not None`；`on_trace_record` 经 `getattr(self._receiver, "on_trace_record")` 转发且异常隔离 | `src/freegraph/observability/_producer.py:93-95, 210-238` |
| E-5 | L2 payload 恒含 fanout 键 | `build_trace_payload` 输出 `"fanout": meta.fanout`（docstring：「键恒在 ⇒ L5 直接读取」）；fan-out `input_state` 已经 `_project_arg` 投影（I-EXPORT-6 · L2 侧已实现） | `src/freegraph/runtime/_span_hook.py:84-101` |
| E-6 | L5 断点 | `TraceRecord` 13 字段无 `fanout`；`_producer.on_trace_record` 不读 `payload["fanout"]`；`to_jsonable()` 13 键；`record_to_dict` = `{"kind": …, **to_jsonable()}` | `_record.py:82-124` · `_producer.py:214-228` · `_payloads.py:45-47` |
| E-7 | 查询白名单断点 | `RECORD_FIELDS` = kind + 13 字段（无 `fanout`）；`finalize` 按白名单投影 ⇒ 查询结果丢 `fanout` | `src/freegraph/observability/_query.py:47-62, 184` |
| E-8 | SQLite 存储 | `on_trace_record` → `record_to_dict` → `payload` TEXT 列（JSON 直通 · 无类型化列）⇒ **无 schema 变更** | `src/freegraph/observability/_sqlite_store.py:143-161, 49-62` |
| E-9 | B21F1 守卫：映射模块禁触 TraceRecord | AST 扫描 `_otlp_mapping.py`：禁 `Name == "TraceRecord"` / `Attribute == "on_trace_record"` | `tests/contracts/test_b21f1_contracts.py:159-166` |
| E-10 | B21F1 守卫：exporter 负向断言 | `assert not hasattr(OtlpExporter, 'on_trace_record')`（契约测试 :80）+ `test_trace_record_is_not_exported` 同款（:97） | `test_b21f1_contracts.py:80` · `test_b21f1_export.py:95-98` |
| E-11 | B21F1 守卫：字段数 | `assert len(fields(TraceRecord)) == 13`（:98）；`TraceSink` 协议无 `on_trace_record`（:93 · **本 feature 不动协议 ⇒ 该断言保持**） | `test_b21f1_contracts.py:87-102` |
| E-12 | B20F1/B20F2 严格键集断言 | `RECORD_FIELDS` 常量 + `set(objs[0]) == RECORD_FIELDS`（JSONL 行）；SQLite 侧同款常量 | `test_b20f1_format.py:29-44, 70` · `test_b20f2_sqlite_write.py:32` |
| E-13 | gRPC 接收端先例 | B21F1 已有能跑的最小 servicer（`_Servicer(trace_service_pb2_grpc.TraceServiceServicer)` · 真 wire protobuf 断言 · `linux_only`+`full_install` 标记 · 临时端口 `:0`）；`acceptance.py` 有内联 Servicer 先例 | `tests/observability/test_b21f1_transport.py:35-41, 66-102` · `harness/verification/B21F1/acceptance.py:222-261` |
| E-14 | 进程内 stub 先例 | `RecordingSpanExporter`（`tests/observability/conftest.py`）+ B21F1 export 测试用它断言 `exporter.export()` 收到的 `ReadableSpan`（名称 / 属性 / 父子 / resource / scope） | `tests/observability/conftest.py` · `test_b21f1_export.py:45-79` |
| E-15 | 惰性 import 手法 | `OtlpExporter.__init__` 经 `_import_otlp_module("mapping"/"transport")` 惰性加载（缺 extra ⇒ 带安装提示的 `ImportError`）；`_otlp_mapping.py` 顶层 import OTel SDK（仅在该模块被加载时） | `_otlp_exporter.py:83-94, 141, 158-159` |
| E-16 | 门禁例外名单 | B19F1 gates：`otlp_files = {"_otlp_mapping.py", "_otlp_transport.py", "_otlp_exporter.py"}`（OTel/grpc 具名例外）+ paths 清单 + 网络扫描清单；architecture：L5 OTel 例外（:121-123）+ `SIGNED_SOURCE_FILES`（:159-161） | `test_b19f1_gates.py:42-99` · `test_architecture.py:121-161` |
| E-17 | B21F1 映射常量/helpers（可复用） | `_RESOURCE = Resource({"service.name": "freegraph"})` · `_SCOPE` · `_TRACE_FLAGS = TraceFlags(SAMPLED)` · `trace_id_for(run_id)` · `span_id_for(id)` · `_normalize_value`（None⇒"null" · 标量透传 · `json.dumps(sort_keys=True)` 兜底） | `_otlp_mapping.py:50-92` |
| E-18 | 零出站测试手法 | B21F1 default-off：subprocess + `sys.modules` 断言（`opentelemetry` / `grpc` 不在）+ 缺 extra `ImportError` 时机断言 | `test_b21f1_default_off.py:25-113` |
| E-19 | 三后端口径（clarify 轮取证 · as-of 2026-12-11） | Langfuse：仅 OTLP/HTTP（HTTP/JSON + HTTP/protobuf · **不支持 gRPC**）；数据模型无 span-event 摄取面（其 "event" observation = 带 `langfuse.observation.type=event` 的 span）；要求 root span + 每 span 完整时间戳 + 标量属性。Phoenix：OTLP gRPC 4317。OpenLIT：OTLP/HTTP 4318 | langfuse.com/integrations/native/opentelemetry（web 取证 2026-12-11）· B21F1 README（as-of 2026-11-24） |
| E-20 | fan-out 描述符形状（L2 已交付） | `TaskTraceMeta.fanout: Mapping[str, Any] \| None`；描述符 6 键（5 必需 + 可选 `producer_node`）；`timeout` = dict/null · `arg` = JSON-safe 投影值；`fan-out task_id = f"{node}:{TaskId}"`（I-EXPORT-4） | `_span_hook.py:50-66` · B11F1 spec §C.1 |

---

## D-01 FR-000 链路补齐落点：L5 三文件（`_record.py` / `_producer.py` / `_query.py`）

- **Decision**：`TraceRecord` += `fanout: Mapping[str, Any] | None = None`（位置在既有 13 字段之后 · E-2 预写测试断言此位置）；`to_jsonable()` 输出 dict += `"fanout": self.fanout`（原样 · 不再投影）；`_producer.on_trace_record` 构造时读 `payload["fanout"]`（键恒在 · E-5）；`_query.RECORD_FIELDS` += `"fanout"`。store（JSONL/SQLite）与 `_payloads.py` **零改动**（payload 直通 · E-8）。
- **Rationale**：契约已登记（B19F1 spec 2026-12-04 delta · B11F1 T104 · B20F1 spec :270「行含 14/14 字段」· B20F2 spec :21-22「按 14 重读」）；Q1=A 拍板本 feature 承接；SC-000 要求「JSONL / 查询结果的 `fanout` 原样出现」⇒ `_query.py` 白名单不改则查询侧断链（E-7）。预写 skip 测试（E-2）即验收判据，落地转绿。
- **Alternatives considered**：① 不改 `_query.py` —— 拒绝：查询结果丢 `fanout`，SC-000 / A5 前置失败；② 给 SQLite 加类型化列 —— 拒绝：payload TEXT 直通已满足，无 schema 收益且动 B20F2 schema；③ 拆独立 feature（Q1 选项 B）—— 已被发起者拍板否决（Q1=A）。

## D-02 fan-out 映射落点：新模块 `_otlp_fanout.py`

- **Decision**：新增 `src/freegraph/observability/_otlp_fanout.py`（纯映射：`fanout` 描述符 + 节点 span 身份/时间 → fan-out `ReadableSpan`）；`_otlp_mapping.py` **零改动**（helpers 只读复用 · E-17）。
- **Rationale**：E-9（B21F1 守卫 AST 禁止 `_otlp_mapping.py` 引用 `TraceRecord` / `on_trace_record`）⇒ fan-out 映射（必须消费 `TraceRecord.fanout`）不能进该模块；独立模块使 B21F1「Span 映射无私有前缀」纪律对 `map_span` 继续成立，fan-out span 的 `freegraph.fanout.*` 键作为 B11F1 §C.4 冻结的**具名例外**单独成契约。新模块顶层 import OTel SDK（随 exporter 构造惰性加载 · E-15）⇒ 进 B19F1/architecture 具名例外名单（D-11）。
- **Alternatives considered**：① 塞进 `_otlp_mapping.py` —— 拒绝：破 E-9 守卫 + 该模块 docstring「不解析 TraceRecord」纪律；② 塞进 `_otlp_exporter.py` —— 拒绝：纯映射与 I/O/锁混杂，难单测；③ 放 L2 —— 拒绝：OTLP 导出是 L5 职责（分层）。

## D-03 fan-out span 身份派生

- **Decision**：`trace_id = trace_id_for(record.run_id)`（复用 B21F1 helper ⇒ 与节点 span **同 trace**）；`span_id = int.from_bytes(sha256(b"freegraph:fanout:" + task_id.encode())[:8], "big")`（新前缀 · 本模块内新 helper `fanout_span_id_for(task_id)`）；`parent = SpanContext(trace_id, span_id_for(record.span_id), is_remote=False, SAMPLED)`（= 节点 span 的 context · `record.span_id` 与节点 span `id` 同源 · E-5 `payload["span_id"] = start.id`）。
- **Rationale**：复用 B21F1 D-05 模式（稳定 / 跨进程一致 / 不依赖随机状态）；`task_id` 每任务唯一（I-EXPORT-4 · fan-out = `f"{node}:{TaskId}"`）⇒ fan-out span id 稳定唯一；**新前缀**避免与节点 span 的 `"freegraph:span:"` 哈希域混淆（8 字节截断下域分离是零成本保险）。
- **Alternatives considered**：① `span_id_for(task_id)`（复用既有前缀）—— 拒绝：两个语义域共用哈希前缀，理论上可碰撞且难诊断；② 随机 `span_id` —— 拒绝：跨进程 / 重跑不稳定，破坏 stub 断言；③ 用 `record.span_id` 直接当 fan-out id —— 拒绝：与节点 span id 相同 ⇒ span_id 冲突。

## D-04 fan-out span 的 name / kind / status / 常量

- **Decision**：`name = f"fanout {target}"`；`kind = SpanKind.INTERNAL`；`status = Status(StatusCode.UNSET)`；`resource = _RESOURCE` / `instrumentation_scope = _SCOPE` / `TraceFlags.SAMPLED`（全部复用 E-17 常量）。
- **Rationale**：命名对齐 B18F1 既有模式（节点 span = 节点名 · 模型 = `chat {model}` · 工具 = `execute_tool {tool}` ⇒ fan-out = `fanout {target}`，生产侧封闭约定一致）；B21F1 kind 规则（无 `gen_ai.operation.name` ⇒ INTERNAL）；冻结 5+1 键不含 error 信息 ⇒ status 不映射 error（**MUST NOT** 超 B11F1 §C.4 字段清单——节点执行失败仍由节点 span 的 `error.type`/status 承载）。
- **Alternatives considered**：① name 用 `task_id`（如 `fanout worker:0`）—— 拒绝：可读性差于 target；task_id 已在属性里；② name 恒 `"fanout"` —— 拒绝：同节点多 fan-out 任务无法目视区分；③ status 映射 `record.error` —— 拒绝：超冻结字段清单 + 与节点 span 错误语义重复。

## D-05 `timeout` / `arg` 属性值 = 强制 JSON 字符串

- **Decision**：`freegraph.fanout.timeout` 与 `freegraph.fanout.arg` 的属性值 = `json.dumps(v, ensure_ascii=False, sort_keys=True)`（`v` = 描述符中的值 · 已经 L2 best-effort 投影为 JSON-safe）；序列化异常 ⇒ `str(v)` 兜底（对齐 B21F1 `_normalize_value` 惯例 · 绝不抛出）。`None` ⇒ `"null"`（`json.dumps(None)` 天然满足 I-EXPORT-2「键恒在」）。`send_index` **保持 int**（B11F1 §C.1 类型 int · 未标注 JSON 字符串 · OTel KV 原生支持 int）；`producer_task_id` / `target` / `producer_node` **保持 str**（逐字）。
- **Rationale**：B11F1 §C.4 冻结口径「`.timeout`（JSON 字符串）/ `.arg`（JSON 字符串）」；统一强制 JSON 字符串 ⇒ 第三方一律 `json.loads` 单分支解析（混合类型会强迫下游双分支）；`sort_keys=True` 对齐 B21F1 `_normalize_value` 的 `json.dumps` 惯例（E-17）。逐类型对照表见 data-model.md。
- **Alternatives considered**：① 标量原生透传（`arg="hello"` ⇒ 属性 `"hello"`）—— 拒绝：dict 走字符串、标量走原生的混合类型，下游解析双分支且易错；② `str(v)`（Python repr）—— 拒绝：非 JSON、不可互操作；③ `arg` 不导出只导 `timeout` —— 拒绝：`arg` 是 5 必需键之一（冻结）。

## D-06 `OtlpExporter` 消费 `TraceRecord`：`on_trace_record` 钩子 + 缓冲 + join 门控

- **Decision**：
  1. `OtlpExporter` 新增 `on_trace_record(self, record)` 方法（**具名扩展** · spec FR-003 预授权）：仅当 `record.fanout is not None` 时缓冲 `self._pending_fanout[record.span_id] = record`（实例锁内 · dict）；标准任务即时 no-op；方法体 try/except `Exception` 兜底（绝不向 L2 抛出 · 与 B21F1 失败隔离口径一致）。
  2. `on_span_end(span)` 扩展：现有节点 span 映射/导出流程之后，`record = self._pending_fanout.pop(span.id, None)`；**仅当节点 span 成功导出**（endpoint 模式 `export_spans` 未抛 / exporter 模式未返 FAILURE 且无 skip）⇒ 构造 fan-out `ReadableSpan`（D-03/D-04/D-05）并**独立导出调用**（D-07）；节点 span 被跳过（`skip_reason` / `no_export` / 导出失败）⇒ **丢弃**缓冲条目 + `logging.WARNING`（防孤儿）。
  3. 缓冲不变量：L2 保证 record 恒先于 span end 且 `end_node_span` 无条件调用（E-3）⇒ 条目必被消费；异常中断的残留无害（uuid 键不再匹配 · 文档化）。
- **Rationale**：E-4（鸭子扩展点已存在 · L2/L5 管道零改动）+ E-3（时序确定性）；门控防第三方后端孤儿父引用（Langfuse 要求 root/parent 链完整 · E-19）；`SpanProducer.on_trace_record` 已有接收端异常隔离（E-4）⇒ 双层防护。
- **Alternatives considered**：① 无条件导出 fan-out span —— 拒绝：节点 span 缺失时产生孤儿（后端断链）；② 独立缓冲锁 —— 拒绝：B21F1 单锁惯例（每实例一把锁串行化导出），双锁无收益且引入死锁面；③ 缓冲全部 `TraceRecord` —— 拒绝：标准任务占绝大多数，内存浪费；④ 在 `on_trace_record` 内直接导出 fan-out span —— 拒绝：此时节点 span 尚未 end（E-3 时序），拿不到节点身份/时间，且顺序颠倒会孤儿。

## D-07 fan-out span = 独立导出调用

- **Decision**：fan-out span 单独一次导出：endpoint 模式 `export_spans([fanout_readable], endpoint=…, insecure=…, headers=…, timeout=…)`；exporter 模式 `self._exporter.export([fanout_readable])`；同款四路失败隔离（`export_errors` / `last_error` / `on_error` / WARNING）；不重试。
- **Rationale**：保持 B21F1「逐 span 隔离」语义（节点与 fan-out 失败互不耦合 · SC-004 / spec Edge「导出部分失败」）；短生命周期 channel 是 B21F1 既有 v1 取舍（其 plan R-7 先例：连接开销可接受 · 无 `close()`）。
- **Alternatives considered**：① 节点 + fan-out 批量一个 `export_spans([node, fanout])` —— 拒绝：失败耦合（一次失败两者皆失）· 改变隔离语义；② 复用同一 channel 两次 RPC —— 拒绝：B21F1 锁定「每次导出短生命周期 channel · finally 关闭」，不缓存。

## D-08 stub 基础设施：`tests/observability/_b35f1_receiver.py` + 故障注入四模式

- **Decision**：共享 helper 模块（非测试文件 · `test_` 前缀外）提供：
  1. **gRPC stub server**：复用 B21F1 `_Servicer` 模式（E-13 · `trace_service_pb2_grpc.TraceServiceServicer` · 临时端口 `:0` · `ThreadPoolExecutor`）+ 请求记录（展平 span 列表 helper）+ **故障注入开关**：`unreachable`（不启动 / 关闭端口）· `timeout`（servicer 阻塞于 `threading.Event` · exporter 用短 `timeout=`）· `reject_after(n)`（第 n 个请求起返回 `grpc.StatusCode.RESOURCE_EXHAUSTED` / INTERNAL 错误）· `raise_midway`（servicer 内 raise ⇒ gRPC UNKNOWN status）。
  2. **进程内 stub exporter**：`RecordingSpanExporter` 模式（E-14 · `.export()` 记录 + 返回 SUCCESS / 可注入 FAILURE）。
  3. **剖面断言函数**（D-09）：输入 = 实收 span 集合，输出 = 逐条断言结果。
  - `acceptance.py` **内联** Servicer 与断言（B21F1 先例 E-13 · 独立脚本可单跑）。
- **Rationale**：clarify Q2 拍板（gRPC 主力 + 进程内补充）；E-13/E-14 先例 ⇒ 增量成本低；四模式覆盖 FR-005 四形态且全部 wire 级。
- **Alternatives considered**：① wire-HTTP stub server —— 拒绝：clarify Q2 已否（验的是用户侧代码）；② 每测试文件内联 servicer —— 拒绝：5 处重复；③ 用真实 collector 产品 —— 拒绝：违「缺组件不 pip」+ MUST NOT 内置 collector。

## D-09 三后端摄取验证 = 数据级断言剖面

- **Decision**：四个剖面函数（`_b35f1_receiver.py` 内 · 数据级）：
  - **Phoenix 剖面**（`endpoint=` gRPC 真 wire 实收）：5+1 键在 fan-out span 属性可见 + trace/span id 有效 + 父链可解析 + 时间戳完整（Phoenix 原生 OTLP gRPC · as-of 2026-11-24）。
  - **Langfuse 剖面**（`exporter=` 进程内实收）：每 span `start_time`/`end_time` 齐全（E-19「Send both fields on every span」）+ run 存在 root span（E-19「requires that a root span is sent」）+ 属性值为标量或标量数组（E-19「scalar values and arrays of scalar values」）+ 5+1 键可见。
  - **OpenLIT 剖面**（`exporter=` 进程内实收）：OTLP 标准形态（同 Langfuse 的时间/标量项）+ 5+1 键可见。
  - **第四方剖面**：纯 OTLP 标准基线（OTel spec：有效 trace/span id · 父上下文一致 · KV 值类型合规）+ 5+1 键可见。
- **Rationale**：clarify Q2 拍板 + E-19（Langfuse 仅 HTTP ⇒ 逐后端 wire 模拟无意义；HTTP 端到端 = Q4 可选人工冒烟）；剖面断言的是「freegraph 交出的数据满足该后端文档化摄取要求」——这正是 freegraph 产品代码可控的部分。
- **Alternatives considered**：① 逐后端 wire stub（模拟各后端私有协议细节）—— 拒绝：Langfuse/OpenLIT 的 HTTP wire 在用户侧 exporter 内，freegraph 不拥有该代码路径；② 只做 Phoenix（唯一 gRPC 后端）—— 拒绝：SC-003 要求三后端各 ≥ 1 例；③ 剖面写死在单测内 —— 拒绝：acceptance.py 需复用同口径（内联副本）。

## D-10 示例升级范围

- **Decision**：`harness/examples/B21F1/{langfuse,phoenix,openlit}.py` 三脚本：① 图升级含 **fan-out 场景**（1 生产者 → N 个 `Send` · 用户在自己后端可见 5 键 ⇒ GAP-5 用户侧自验路径）；② 生产级打磨（错误处理 / 退出码 / `--help` 文案含端点形态与凭证占位）；③ 共同约束不变（CLI 读端点/认证 · 不读 env · 无默认端点 · HTTP exporter 惰性导入 + 缺包提示 · 并列无默认推荐）。README 增：**fan-out 5+1 键字段清单**（含值类型与 JSON 字符串口径）+ **第四方通用口径** + as-of 更新 + 已知失效风险沿用（拆分而不删）。
- **Rationale**：FR-004「生产级」= 真实端点形态 + 摄取口径说明 + 用户可自验；fan-out 场景是定义②「5 个字段可见」的用户侧兑现。
- **Alternatives considered**：① 只改文档不改示例图 —— 拒绝：用户无法在真实后端看到 5 键；② 新建 `harness/examples/B35F1/` —— 拒绝：spec 原文是「升级现有 `harness/examples/B21F1/`」；③ 示例读 env  convenience —— 拒绝：违 B21F1 示例纪律（CLI only）。

## D-11 门禁更新 = 只增具名例外（零放宽）

- **Decision**：`test_b19f1_gates.py`：paths 清单 += `_otlp_fanout.py` · `otlp_files` 例外集 += `_otlp_fanout.py` · 网络扫描清单 += `_otlp_fanout.py`（断言无 socket/requests）；`test_architecture.py`：L5 OTel import 例外名单（:121-123）+= `_otlp_fanout.py` · `SIGNED_SOURCE_FILES`（:159-161）+= `src/freegraph/observability/_otlp_fanout.py`。**G3 / G23 / G26 / CI / `extras-v2.toml` / `THIRD_PARTY_NOTICES` 零变化**（零新增依赖 · 新模块无网络）。
- **Rationale**：E-16（例外名单结构）；「只增不改」是 B21F1 先例（其 plan 冻结面表）；追认落 manual-verification（合入前完成）。
- **Alternatives considered**：① 放宽扫描域 —— 拒绝：门禁失效；② 不加例外硬闯 —— 拒绝：B-6/B-7 变红且无治理依据。

## D-12 零出站 / 零 env 复验手法

- **Decision**：`test_b35f1_default_off.py` 复用 E-18 手法（subprocess + `sys.modules` 断言）：① `import freegraph.observability`（含新模块存在的前提下）不加载 OTel/grpc；② 未注入 tracer 跑含 fan-out 的图 ⇒ 零记录 / 零出站 / 行为差异 0；③ 设置 `OTEL_*` / `LANGSMITH_*` env ⇒ 行为不变；④ 注入 exporter 但图无 fan-out ⇒ 标准任务零 fan-out 导出（缓冲 no-op）。另：G28 断网门禁复跑（CI 既有）。
- **Rationale**：FR-006 / SC-005；B21F1 A4 判据在生产验证语境复验是 spec 原文。
- **Alternatives considered**：① 只依赖 G28 —— 拒绝：G28 是静态门禁，不覆盖运行时 fan-out 路径；② mock socket 计数 —— 拒绝：E-18 手法已足够且是既有惯例。

## D-13 skip 纪律与测试分档

- **Decision**：gRPC wire / 故障注入 / 剖面用例标 `@pytest.mark.linux_only` + `@pytest.mark.full_install`（E-13 先例）；`test_b35f1_fanout_mapping.py`（纯映射 · 需 OTel SDK 构造 `ReadableSpan`）随 full 环境跑（B21F1 mapping 测试同档）；FR-000 链路用例（`_record`/`_producer`/`_query` · 纯 stdlib）全平台跑；`[otlp]` 缺席 ⇒ wire/SDK 相关用例 skip（**不把 extra 变必需** · clarify Q2 ⑥）。
- **Rationale**：CI 稳定性（B21F1 R-8 先例）；判据覆盖不减。
- **Alternatives considered**：① 全平台强跑 gRPC —— 拒绝：端口/线程稳定性风险；② extra 缺席时降级为 mock —— 拒绝：违「缺席即 skip」纪律（B21F1 口径）。

---

## 未决项

**无。** spec 的全部 [NEEDS CLARIFICATION] 已在 specify/clarify 轮闭合（Q1=A · 载体 · stub 形态 · checkpoint_id）；本 research 的 D-01…D-13 全部有实测证据或拍板依据，无遗留 NEEDS CLARIFICATION。
