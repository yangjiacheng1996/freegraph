# Contract: 验证接收端 / stub 基础设施（FR-001 / FR-004 / FR-005）

**Feature**: B35F1 · **Date**: 2026-12-11 · **Spec**: [../spec.md](../spec.md)

> 本契约锁定**源码内置验证接收端**的形态、接口、故障注入模式、断言剖面与 skip 纪律。
> 形态已拍板（clarify Q2）：**gRPC stub 主力 + 进程内 stub 补充 + 三后端数据级断言剖面**。
> 核心红线：**缺组件不 pip**（COMPAT 设计决定 4）——全部验证代码只落 `tests/` / `harness/`，
> 不入发行包；`grpcio` / `opentelemetry-proto` 均已在 `[otlp]` 闭包内 ⇒ **零新增依赖声明**。

---

## 1. 组件清单与落点

| 组件 | 落点 | 形态 |
|---|---|---|
| gRPC stub server（主力） | `tests/observability/_b35f1_receiver.py`（测试侧共享 helper · 非 `test_` 前缀） | `trace_service_pb2_grpc.TraceServiceServicer` 子类（B21F1 `test_b21f1_transport.py:35-41` 模式）+ 故障注入开关 |
| 进程内 stub exporter（补充） | 同上 | `RecordingSpanExporter` 模式（`.export()` 记录 · 可注入 FAILURE / raise） |
| 数据级断言剖面 | 同上（profile 函数 ×4） | Phoenix / Langfuse / OpenLIT / 第四方 |
| acceptance 内联副本 | `harness/verification/B35F1/acceptance.py` | 独立脚本可单跑（B21F1 `acceptance.py:222-261` 内联 Servicer 先例） |

## 2. gRPC stub server 接口（测试侧约定）

```text
StubReceiver()
  .start() -> port            # grpc.server(ThreadPoolExecutor) + add_insecure_port("127.0.0.1:0")
  .stop()                     # finally 必调（server.stop(0).wait()）
  .spans() -> list            # requests 逐层展平（resource_spans → scope_spans → spans）
  .fault = "none" | "unreachable" | "timeout" | f"reject_after:{n}" | "raise_midway"
```

### 故障注入四模式（FR-005 · wire 级）

| 模式 | 注入手法 | 验证点 |
|---|---|---|
| `unreachable` | exporter 指向未监听端口（或 server 已 `stop()`） | gRPC UNAVAILABLE ⇒ 图照常跑完 · `export_errors` 增长 · 终态不变 |
| `timeout` | servicer `Export` 阻塞于 `threading.Event`（测试 finally 释放）+ exporter 短 `timeout=`（如 0.1s） | deadline 超时 ⇒ 同上；**阻塞不得泄漏线程**（Event 必释放） |
| `reject_after(n)` | 第 n 个请求起 servicer 返回错误 status（如 `RESOURCE_EXHAUSTED`） | 前半成功 + 后半失败 ⇒ 逐 span 隔离 · `export_errors` 计数准确 · 图照常跑完 |
| `raise_midway` | servicer 内 raise ⇒ gRPC UNKNOWN status | 同 reject_after 的隔离判据 |

**通用判据**（四模式共用 · SC-004）：运行成功率 100% · 终态与无故障基线差异 0 · 无异常泄漏到用户面 ·
失败仅记录（`on_error` / `export_errors` / `last_error` / 日志）· `BaseException` 不被吞（B21F1 锁定）。

## 3. 进程内 stub exporter 接口

```text
RecordingStubExporter()
  .spans -> list[ReadableSpan]     # export() 收到的对象（B21F1 RecordingSpanExporter 同款）
  .result = SUCCESS | FAILURE      # 可注入
  .raise_on_export = None | Exception
```

验证 `exporter=` 模式数据契约：freegraph 交给用户 exporter 的 `ReadableSpan`（节点 span + **fan-out span**）
的名称 / 属性 / 父子 / 时间 / resource / scope —— 即 Langfuse / OpenLIT（HTTP 后端）路径上
freegraph 产品代码的**唯一可验段**（HTTP wire 在用户侧 exporter 内 · clarify Q2 取证）。

## 4. 数据级断言剖面（FR-004 / SC-003 · 各 ≥ 1 例 + 第四方 ≥ 1）

| 剖面 | 实收路径 | 断言要点（按后端公开文档 · as-of 见 backend-integration-contract） |
|---|---|---|
| **Phoenix** | `endpoint=` gRPC 真 wire | 5+1 键在 fan-out span 属性可见 · trace/span id 有效 · 父链可解析 · 时间戳完整 |
| **Langfuse** | `exporter=` 进程内 | 每 span `start`/`end` 齐全（「Send both fields on every span」）· run 存在 root span（「requires that a root span is sent」）· 属性值标量或标量数组 · 5+1 键可见 |
| **OpenLIT** | `exporter=` 进程内 | OTLP 标准形态（时间 / 标量）+ 5+1 键可见 |
| **第四方** | 任一 | 纯 OTLP 标准基线（id 有效 / 父上下文一致 / KV 类型合规）+ 5+1 键可见 |

**剖面语义**：断言「freegraph 交出的数据满足该后端**文档化**摄取要求」——不模拟后端私有协议、
不验证用户侧 exporter（两者都不是 freegraph 产品代码）。真实后端端到端 = Q4 可选人工冒烟。

## 5. span 正确性断言套件（FR-002 / A2 · 实收数据通用）

1. **名称 / kind / 时间结构**：节点 span name = 节点名；kind 规则（`gen_ai.operation.name` ∈ {chat, execute_tool} ⇒ CLIENT · 否则 INTERNAL）；纳秒时间 · `end >= start`。
2. **必带四项导出对应物**（clarify 拍板口径）：`run_id` ⇒ `trace_id` 稳定派生（同 run 同 trace）· `thread_id` ⇒ `gen_ai.conversation.id`（str 时）· `node` ⇒ 节点 span name · `checkpoint_id` ⇒ **不导出（负向守卫）**。
3. **semconv 核对**：`gen_ai.*` 与 `error.type` 原样保留 · 不增删不改名（B18F1 口径）。
4. **父子 / 序列对照**：与 `stream` 事件或本地 trace 记录对照 · 差异 0。
5. **负向**：节点 span 本体无 `freegraph.*` 属性（B18F1 空属性口径）；标准任务无 `freegraph.fanout.*`；fan-out span 只有 5+1 键。

## 6. skip 纪律与标记（D-13）

| 用例档 | 标记 | 说明 |
|---|---|---|
| gRPC wire / 故障注入 / Phoenix 剖面 | `@pytest.mark.linux_only` + `@pytest.mark.full_install` | B21F1 transport 先例；临时端口 `:0` |
| 进程内 stub / 映射单测 | 随 full 环境（需 OTel SDK · `OtlpExporter` 构造依赖） | B21F1 export/mapping 测试同档 |
| FR-000 链路用例（纯 stdlib） | 全平台 | `_record`/`_producer`/`_query` 无 OTel 依赖 |
| `[otlp]` 缺席 | 相关用例 skip | **缺席即 skip · 不把 extra 变必需**（clarify Q2 ⑥） |

## 7. 红线核对（A1 判定方式）

- 依赖声明 diff == 0（`pyproject.toml` 零改动 · `test_b35f1_gates.py` 断言）。
- 零 pip：不安装任何后端 SDK / collector 产品；验证代码不进发行包（`harness/` + `tests/` 定位）。
- 不内置开源软件：不 vendor HTTP exporter / collector（certifi/MPL-2.0 红线 + Go 产品 · clarify Q2）。
- stub 只绑定 `127.0.0.1`（回环）；测试结束必 `stop()`（资源不泄漏）。
