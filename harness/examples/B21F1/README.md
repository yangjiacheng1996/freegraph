# B21F1 · 后端最小对接示例（OpenLIT / Langfuse / Phoenix）

> 三个示例**并列、无默认推荐后端**；用户按自己的 OTel 栈选择。
> 本目录是**开发辅助材料**，不进 freegraph 发行包。

## 1. 前置安装

```bash
# freegraph 的合规 extra（只含 gRPC 协议实现 + OTel SDK）
pip install "freegraph[otlp]"

# OpenLIT / Langfuse 是 OTLP/HTTP 后端：HTTP exporter 是**用户侧依赖**，
# 不进 freegraph 的 [otlp] 闭包（其闭包含 certifi（MPL-2.0））。
pip install "opentelemetry-exporter-otlp-proto-http>=1.20"
```

三个脚本的 `--help` **不需要**安装用户侧 HTTP exporter；OpenLIT / Langfuse
只在真正执行导出时才惰性导入它（缺包时打印安装提示并以非零退出码结束）。

## 2. 三个后端

### Phoenix（gRPC · `endpoint=` · 本地明文）

- 来源：`https://arize.com/docs/phoenix` · **as-of 2026-11-24**（**2026-12-17 复核可达 ✓** · 仅刷新 as-of）。
- 协议 / 端口：gRPC OTLP · 默认 `4317`。
- 获取路径（环境侧 · 只连不嵌 · **2026-12-17 注记**）：docker 容器
  （`arizephoenix/phoenix` 镜像）或隔离 venv pip `arize-phoenix`（**环境侧包** ·
  不进 freegraph 依赖声明 · 实测 23.0.0 · 见 quickstart §11.2-A）。
- 命令：

```bash
python harness/examples/B21F1/phoenix.py --endpoint 127.0.0.1:4317
```

- 许可：**Elastic-2.0 ⇒ 只连不嵌**；免费不把 Phoenix 的代码 / 包 / 镜像放进 freegraph。
- 本地明文 MUST 显式 `insecure=True`（示例已内置）。

### OpenLIT（OTLP/HTTP · `exporter=`）

- 来源：`https://docs.openlit.io/latest/overview` + `https://github.com/openlit/openlit`
  · **as-of 2026-11-24**（**2026-12-17 复核**：现行 URL 可达 200 ✓ · 旧路径
  `https://openlit.io/docs` 仍 404 ✓ · 仅刷新 as-of）。
- **OpenLIT 旧路径 404**：`https://openlit.io/docs`（旧路径）；仓库 README 可作回退。
- 协议 / 端口：OTLP/HTTP · 默认 `4318`。
- 命令：

```bash
python harness/examples/B21F1/openlit.py --endpoint http://127.0.0.1:4318/v1/traces
```

### Langfuse（OTLP/HTTP + Basic auth · `exporter=`）

- 来源：`https://langfuse.com/docs` + `https://langfuse.com/self-hosting` ·
  **as-of 2026-11-24**。
- 协议 / 端口：OTLP/HTTP · 自托管默认 `3000`（以官方文档为准）。
- 认证：`Authorization: Basic base64(public_key:secret_key)`。
- 命令（`$LANGFUSE_*` 是 **shell 展开后作为 CLI 参数**传入，不是 freegraph 读 env）：

```bash
python harness/examples/B21F1/langfuse.py \
  --endpoint http://localhost:3000/api/public/otel/v1/traces \
  --public-key "$LANGFUSE_PUBLIC_KEY" \
  --secret-key "$LANGFUSE_SECRET_KEY"
```

> **📌 B35F1 增量注记（2026-12-11 · as-of 2026-12-11 补充取证）**：Langfuse **仅支持
> OTLP/HTTP（HTTP/JSON + HTTP/protobuf）· 不支持 gRPC**；其数据模型**无 span-event
> 摄取面**（"event" observation 类型实为带 `langfuse.observation.type=event` 的 span）
> ⇒ freegraph 的 fan-out 载体 = **专用 fan-out span**（span 属性是三后端唯一的公分母
> 摄取面 · B35F1 clarify 拍板）。摄取要求详见 §6.4。上方 as-of 2026-11-24 原文保留。
>
> **📌 2026-12-17 增量复核（T067 · 原则 XI · as-of 2026-12-17）**：官方文档现行 v4 ——
> ① **仅 OTLP/HTTP（不支持 gRPC）结论保持**（"Langfuse supports OTLP over HTTP with
> both HTTP/JSON and HTTP/protobuf. gRPC is not supported yet."）；② 端点：基础
> `/api/public/otel` · traces `/api/public/otel/v1/traces`（本地
> `http://localhost:3000/api/public/otel` · >= v3.22.0）；③ **认证口径已演进**：v4
> 文档推荐 `Authorization: Bearer sk-...` + `langfuse-project-id` 头 +
> `x-langfuse-ingestion-version: 4`（实时摄取；缺失可延迟至 10 分钟）；**本示例的
> Basic auth (`pk:sk`) 在 v4.99.0 实测仍被接受**（SC-017 真跑 export_errors=0 ·
> 10 observations 落库 · 见 manual-verification §6-5）；④ 摄取要求保持：root span
> 必需 · 每 span 发 start/end 时间戳 · `gen_ai.*` 支持 · `gen_ai.conversation.id`
> → sessionId；⑤ v4 `events_only` 模式：旧查询 API `/api/public/traces` 404 ⇒
> 查询用 `/api/public/v2/observations`。上游 as-of 原文保留（拆分而不删）。

## 3. 能力分工 / 重叠说明

| 能力 | freegraph（本仓库） | OpenLIT | Langfuse | Phoenix |
|---|---|---|---|---|
| 本地图视图 / mermaid | 是 | 只读调用图 | 只读调用图 | 只读调用图 |
| 本地状态快照 / checkpoint 历史 | 是 | 否 | 否 | 否 |
| interrupt / time-travel / 回放 | 是 | 否 | 否 | 否 |
| 交互式图运行时 IDE | 是 | 否 | 否 | 否 |
| 外部 trace 浏览 / 搜索 | 本地 `query()` | 是 | 是 | 是 |
| 成本 / 延迟 / 用量分析 | 否 | 是 | 是 | 是 |
| 评测 / 数据集 / Prompt 管理 | 否（永不做） | 是 | 是 | 是 |
| 部署 | 本地库 | 自托管 | 自托管 | 自托管 |
| 许可证 | MIT | Apache-2.0 | MIT 核心 + ee | Elastic-2.0 |

**结论**：重叠是**分层互补**，不是替代关系。freegraph 负责**本地运行时诊断 /
图交互 / 状态回溯**；外部后端负责**团队协作 / trace 分析 / 评测 / Prompt 管理**。
外部后端的 agent graph 是**从 trace 只读还原**，不能改 prompt、不能跑图、不能
time-travel。**三个示例并列，无默认推荐后端**；不使用「官方推荐 / 默认后端」措辞。

## 4. 已知失效风险

| # | 风险 | 处置 |
|---|---|---|
| X-1 | **OpenLIT 旧路径 404** | 用现行 `https://docs.openlit.io/latest/overview`；仓库 README 回退；标注 as-of |
| X-2 | OTel 后端 API / 版本变更 | 示例可能失效；标注 as-of；不承诺长期兼容 |
| X-3 | HTTP exporter 是用户侧依赖 | 需用户自装；其 `certifi`/MPL-2.0 不进 freegraph 闭包 |
| X-4 | 真实后端环境不可得 | 至少一个真实后端冒烟；其余用桩 / 最小接收端；manual-verification 写明原因与替代证据 |
| X-5 | Phoenix = Elastic-2.0 | **只连不嵌**；绝不把 Phoenix 代码 / 包 / 镜像放进 freegraph 发行包 |
| X-6 | 端点 / 认证路径变更 | 端点从 CLI 读；README 给出现行路径与 as-of；用户按自己的部署调整 |

## 5. 三个示例的共同约束

- 三个示例导出**同一份标准 OTLP 数据**；不为不同后端写不同映射 / 字段分支。
- 每个脚本从 **CLI** 读端点 / 认证；**不读环境变量**、不内置默认端点。
- 不 import `langchain` / `langchain-core` / `langsmith` / `langgraph*`。
- 不内嵌 Phoenix / Langfuse / OpenLIT 的代码或包。

## 6. B35F1 增量（2026-12-11）：fan-out 场景 + 5+1 键清单 + 第四方口径

> 本节是 B35F1（OTLP 生产验证与第三方对接）的增量文档；§1–§5 原文逐字保留。

### 6.1 fan-out 场景（示例图已含）

三个示例的图均为：`START → a（模型 + 工具演示）→ fan（1 生产者）→ 3 × Send → worker → END`。
跑完后在任意后端搜索 span 名 **`fanout`**（形如 `fanout worker`）即可看到每个 fan-out
任务的专用 span——它携带冻结的 `freegraph.fanout.*` 属性（§6.2）。这是 GAP-5
「本地 collector 实收 span，LangFuse 可见 5 个 fan-out 字段」的**用户侧自验路径**。

### 6.2 fan-out 5+1 键字段清单（B11F1 §C.4 冻结 · MUST NOT 改名 / 增删）

| 键 | 必需 | 值类型 / 口径 |
|---|---|---|
| `freegraph.fanout.producer_task_id` | ✅ | `str` 逐字（产生该 `Send` 的任务 id；`START` 条件边 = `"__start__"`） |
| `freegraph.fanout.target` | ✅ | `str` 逐字（目标节点名） |
| `freegraph.fanout.send_index` | ✅ | **`int` 原生**（产生者载荷内 0 起序号） |
| `freegraph.fanout.timeout` | ✅（键恒在） | **JSON 字符串**（`json.dumps(..., sort_keys=True)`；未提供 ⇒ `"null"`） |
| `freegraph.fanout.arg` | ✅ | **JSON 字符串**（`Send.arg` 的 best-effort 投影值的 JSON 序列化；**标量也序列化**：`"hello"` ⇒ `'"hello"'`） |
| `freegraph.fanout.producer_node` | 可选 | `str` 逐字；**描述符未带 ⇒ 属性省略（MUST NOT 伪造）** |

fan-out span 形态：父 = 该任务节点 span · 时间 = 节点 span 时间（join）· `kind = INTERNAL` ·
`status = UNSET` · **只有**上述 5+1 键（不携带 error 等额外属性）。标准任务（非 fan-out）
**不出现任何** `freegraph.fanout.*` 属性。

### 6.3 第四方通用口径（任何 OTel 兼容后端）

- freegraph 的导出面只依赖**标准 OTLP**：gRPC 端点（`endpoint=` 模式 · freegraph 自有
  wire 路径）或用户自装 HTTP exporter（`exporter=` 模式 · HTTP wire 在用户侧）。
- 属性键冻结清单：B18F1 `gen_ai.*` semconv 面（节点 / 模型 / 工具 span）+
  `freegraph.fanout.*` 5+1 键（fan-out span）；`checkpoint_id` v1 不导出（B21F1 锁定）。
- 验证落点：`tests/observability/test_b35f1_receiver.py`（第四方剖面 ≥ 1 例 ·
  `contracts/receiver-stub-contract.md` §4）——第四方剖面不依赖三后端私有口径。

### 6.4 三后端摄取剖面摘要（as-of 2026-12-11 · 2026-12-17 复核 · 实现轮按原则 XI 重核）

| 后端 | 协议 | 文档化摄取要求 | freegraph 满足方式 |
|---|---|---|---|
| **Phoenix** | OTLP gRPC · `4317` | 标准 OTLP（id / 父链 / 时间戳） | `endpoint=` 真 wire 直连（剖面验证 ✓ · **SC-016 真实例 wire 级验收 ✓** 见 manual-verification §6-3） |
| **Langfuse** | **仅 OTLP/HTTP**（不支持 gRPC）· 自托管 `3000` | 每 span 完整时间戳（「Send both fields on every span」）· 存在 root span · 属性值为标量或标量数组 · 无 span-event 摄取面（2026-12-17 复核保持；v4 认证 / 查询口径见上方 2026-12-17 注记） | `exporter=` + 用户侧 HTTP exporter；导出形态全满足（剖面验证 ✓）；fan-out 载体 = 专用 span（§6.2）；**SC-017 真实例 wire 级验收 ✓**（v4.99.0 · 10 observations · 见 manual-verification §6-5） |
| **OpenLIT** | OTLP/HTTP · `4318` | 标准 OTLP（时间戳 / 标量属性） | `exporter=` + 用户侧 HTTP exporter（剖面验证 ✓） |

**重核条款**：三后端口径演进时按宪法原则 XI「永远跟踪」重核并更新 as-of；漂移记入
§4 风险表（拆分而不删）。已知失效风险沿用 §4（X-1…X-6）。

### 6.5 退出码语义（B35F1 生产级打磨）

| 码 | 含义 |
|---|---|
| `0` | 成功（图完成 + 零导出错误） |
| `1` | 图完成但导出有错误（看 `export_errors` / `last_error`；失败隔离保证图不受影响） |
| `2` | 缺用户侧依赖（HTTP exporter 未装 · 打印安装提示） |
