#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B25F1 · 增量真实模型轮（A10 · 2026-12-18 增量 · Q3 = B 硬判据）。

四段探针（plan D-16）：
1. 子图（编译图作节点）× 真实模型 agent 循环；
2. Store 持久化：`SqliteStore` **真实 db 文件** + `InMemoryStore` 往返；
3. OTLP × 真实轮（默认 `exporter=` 记录型 · 可选 `endpoint=` 本地 gRPC）；
4. 节点策略（retry / timeout）× 真实模型组合。

**不改** `real_round.py`（复用其接入识别 / 模型构造 / 工具 / 记录型 exporter 工具函数）；
**MUST NOT** 修改 `harness/demo/target.py`（只读基准）。
框架出站断言 == 0（G27 归因 · 用户出站记录）。
无凭据 / 断网 ⇒ 登记**环境偏离**（已完成 / 未完成范围）且**增量验收阻断**（退出码 2）。

退出码：0 = PASS · 1 = 断言 / 运行失败 · 2 = 环境未就绪。
最后一行 MUST 打印 ``B25F1 real round increment: PASS|FAIL|ENV``。
"""

from __future__ import annotations

import argparse
import asyncio
import json
import operator
import os
import platform
import sys
import tempfile
import warnings
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any, TypedDict

REPO_ROOT = Path(__file__).resolve().parents[3]
SRC_DIR = REPO_ROOT / "src"
B25F1_DIR = Path(__file__).resolve().parent
GATES_DIR = REPO_ROOT / "harness" / "scripts" / "gates"
for _path in (SRC_DIR, B25F1_DIR, GATES_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

from real_round import (  # noqa: E402
    RecordingSpanExporter,
    _agent_graph,
    _detect_access,
    _make_model,
    _message_view,
)

EVIDENCE: dict[str, Any] = {}
FAILURES: list[str] = []


class _AgentState(TypedDict, total=False):
    messages: Annotated[list[Any], operator.add]
    llm_calls: int


class _PolicyState(TypedDict, total=False):
    reply: str
    llm_calls: int
    attempts: int


def record_section(name: str, payload: Any) -> None:
    EVIDENCE[name] = payload
    print(f"\n[{name}]")
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


def fail(label: str, detail: Any = "") -> None:
    FAILURES.append(label + (f" — {detail}" if detail else ""))
    print(f"[FAIL] {label}" + (f" — {detail}" if detail else ""))


def _clean_env() -> None:
    for key in list(os.environ):
        if key.startswith("LANGSMITH_"):
            del os.environ[key]


def segment_subgraph(model: Any) -> None:
    """段 ①：子图（编译图作节点）× 真实模型 agent 循环。"""
    import _gatekit
    from freegraph.graph import END, START, StateGraph
    from langchain.messages import HumanMessage

    sub = _agent_graph(model).compile()
    parent_builder = StateGraph(_AgentState)
    parent_builder.add_node("agent", sub)
    parent_builder.add_edge(START, "agent")
    parent_builder.add_edge("agent", END)
    parent = parent_builder.compile()

    records: list[_gatekit.EgressRecord] = []
    with _gatekit.record_egress(records):
        result = parent.invoke(
            {"messages": [HumanMessage(content="Add 3 and 4.")], "llm_calls": 0}
        )
    framework = [item for item in records if item.attribution == "framework"]
    user = [item for item in records if item.attribution == "user"]
    if framework:
        fail("段 ① 子图×真实模型 框架出站 != 0", [item.target for item in framework])
    messages = list(result.get("messages") or [])
    if result.get("llm_calls") != 2:
        fail("段 ① 子图×真实模型 llm_calls != 2", result.get("llm_calls"))
    tool_results = [
        getattr(message, "content", None)
        for message in messages
        if type(message).__name__ == "ToolMessage"
    ]
    if not any(str(value).strip() == "7" for value in tool_results):
        fail("段 ① 子图×真实模型 工具结果未含 7", tool_results)
    record_section(
        "segment1_subgraph_real_model",
        {
            "subgraph_form": "编译子图直接作节点",
            "messages": _message_view(messages),
            "llm_calls": result.get("llm_calls"),
            "tool_results": tool_results,
            "framework_egress": len(framework),
            "user_egress": [item.target for item in user],
        },
    )


def segment_store() -> None:
    """段 ②：Store 持久化（SqliteStore 真实 db 文件 + InMemoryStore 往返）。"""
    from freegraph.persistence import InMemoryStore, SqliteStore

    memory_store = InMemoryStore()
    memory_store.put(("b25f1", "increment"), "k", {"v": 1})
    memory_item = memory_store.get(("b25f1", "increment"), "k")
    if memory_item is None or memory_item.value != {"v": 1}:
        fail("段 ② InMemoryStore 往返失败", memory_item)

    with tempfile.TemporaryDirectory() as raw:
        db_path = Path(raw) / "b25f1-increment-store.sqlite3"
        with SqliteStore.from_conn_string(str(db_path)) as sqlite_store:
            sqlite_store.put(("b25f1", "increment"), "k", {"v": 2})
            sqlite_item = sqlite_store.get(("b25f1", "increment"), "k")
        db_size = db_path.stat().st_size if db_path.exists() else 0
        if sqlite_item is None or sqlite_item.value != {"v": 2}:
            fail("段 ② SqliteStore 往返失败", sqlite_item)
        if db_size <= 0:
            fail("段 ② SqliteStore 真实 db 文件为空", db_size)
    record_section(
        "segment2_store_realdb",
        {
            "in_memory_value": getattr(memory_item, "value", None),
            "sqlite_value": getattr(sqlite_item, "value", None),
            "real_db_file_bytes": db_size,
            "db_file_is_real": db_size > 0,
        },
    )


def segment_otlp(model: Any, endpoint: str | None = None) -> None:
    """段 ③：OTLP × 真实轮（默认 exporter= 记录型 · 可选 endpoint= 本地 gRPC）。"""
    from freegraph.contracts import RunConfig
    from freegraph.observability import OtlpExporter
    from langchain.messages import HumanMessage

    recording = RecordingSpanExporter()
    exporter = (
        OtlpExporter(endpoint=endpoint)
        if endpoint
        else OtlpExporter(exporter=recording)
    )
    compiled = _agent_graph(model).compile(tracer=exporter)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = compiled.invoke(
            {"messages": [HumanMessage(content="Add 3 and 4.")], "llm_calls": 0},
            RunConfig(thread_id="b25f1-inc-otlp", run_id="b25f1-inc-otlp-run"),
        )
    spans = list(recording.spans)
    if not endpoint and not spans:
        fail("段 ③ OTLP×真实轮 未收到 span")
    gen_ai = [
        {
            key: value
            for key, value in dict(getattr(span, "attributes", {}) or {}).items()
            if key.startswith("gen_ai.")
        }
        for span in spans
    ]
    record_section(
        "segment3_otlp_real_round",
        {
            "mode": "endpoint" if endpoint else "exporter",
            "endpoint": endpoint,
            "received_spans": len(spans),
            "names": [getattr(span, "name", None) for span in spans],
            "gen_ai_attributes_count": sum(1 for item in gen_ai if item),
            "export_errors": getattr(exporter, "export_errors", None),
            "final_llm_calls": result.get("llm_calls"),
        },
    )


def segment_policies(model: Any) -> None:
    """段 ④：节点策略（retry / timeout）× 真实模型组合。"""
    import _gatekit
    from freegraph.contracts import RetryPolicy, TimeoutPolicy
    from freegraph.graph import END, START, StateGraph
    from langchain.messages import HumanMessage

    attempts = {"n": 0}

    def retry_node(state: dict) -> dict:
        attempts["n"] += 1
        if attempts["n"] == 1:
            raise ConnectionError("transient simulated before real model call")
        reply = model.invoke([HumanMessage(content="Reply with the single word: ok")])
        return {
            "reply": getattr(reply, "content", str(reply)),
            "llm_calls": state.get("llm_calls", 0) + 1,
            "attempts": attempts["n"],
        }

    builder = StateGraph(_PolicyState)
    builder.add_node(
        "llm",
        retry_node,
        retry_policy=RetryPolicy(max_attempts=2, initial_interval=0.0, jitter=False),
    )
    builder.add_edge(START, "llm")
    builder.add_edge("llm", END)
    records: list[_gatekit.EgressRecord] = []
    with _gatekit.record_egress(records):
        retry_out = builder.compile().invoke({"llm_calls": 0})
    framework = [item for item in records if item.attribution == "framework"]
    if framework:
        fail("段 ④ retry×真实模型 框架出站 != 0", [item.target for item in framework])
    if attempts["n"] != 2:
        fail("段 ④ retry×真实模型 尝试次数 != 2", attempts["n"])
    if retry_out.get("llm_calls") != 1:
        fail("段 ④ retry×真实模型 llm_calls != 1", retry_out.get("llm_calls"))

    async def timeout_node(state: dict) -> dict:
        reply = await asyncio.to_thread(
            model.invoke, [HumanMessage(content="Reply with the single word: ok")]
        )
        return {
            "reply": getattr(reply, "content", str(reply)),
            "llm_calls": state.get("llm_calls", 0) + 1,
        }

    builder2 = StateGraph(_PolicyState)
    builder2.add_node(
        "llm", timeout_node, timeout=TimeoutPolicy(run_timeout=30.0)
    )
    builder2.add_edge(START, "llm")
    builder2.add_edge("llm", END)
    timeout_out = asyncio.run(builder2.compile().ainvoke({"llm_calls": 0}))
    if timeout_out.get("llm_calls") != 1:
        fail("段 ④ timeout×真实模型 llm_calls != 1", timeout_out.get("llm_calls"))
    record_section(
        "segment4_policies_real_model",
        {
            "retry_attempts": attempts["n"],
            "retry_reply": retry_out.get("reply"),
            "retry_llm_calls": retry_out.get("llm_calls"),
            "retry_framework_egress": len(framework),
            "timeout_run_timeout": 30.0,
            "timeout_reply": timeout_out.get("reply"),
            "timeout_llm_calls": timeout_out.get("llm_calls"),
        },
    )


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_section(
    path: Path,
    access: dict[str, Any] | None,
    deviations: list[str],
    *,
    verdict: str,
) -> None:
    lines = [
        "## 增量轮（2026-12-18 · v1.0 终验扩展 · A10 增量真实模型轮）",
        "",
        "### 1. 验证环境",
        "",
        f"- OS：{platform.system()} {platform.release()} ({platform.machine()})",
        f"- Python：{sys.version.split()[0]}",
        f"- 工作目录：`{os.getcwd()}`",
        "- `LANGSMITH_*` 清空：脚本启动 / 子进程均剔除全部 `LANGSMITH_*`",
        f"- 接入路径：{access['path'] if access else '未识别（凭据未配置）'}",
        f"- 模型：{access['model'] if access else '—'}",
        f"- 端点：{(access.get('base_url') if access else None) or 'provider 官方端点或未配置'}",
        f"- 记录时间（UTC）：{_utcnow()}",
        "",
        "### 2. 验证步骤",
        "",
        "- A10 四段探针：① 子图（编译图作节点）× 真实模型 agent 循环；"
        "② Store 持久化（`SqliteStore` 真实 db 文件 + `InMemoryStore` 往返）；"
        "③ OTLP × 真实轮（默认 `exporter=` 记录型 · 可选 `endpoint=` 本地 gRPC）；"
        "④ 节点策略（retry / timeout）× 真实模型组合。",
        "- 模型无关能力（defer / async 内核 / 条件边形态等）引用上游「真实模型轮不适用」登记 + 消费既有确定性证据（spec §5.1 第 3 条）。",
        "",
        "### 3. 实际输出",
        "",
        "```json",
        json.dumps(EVIDENCE, ensure_ascii=False, indent=2, default=str),
        "```",
        "",
        "### 4. 结论",
        "",
    ]
    if verdict == "PASS":
        lines.append("**增量真实模型轮：PASS**（`B25F1 real round increment: PASS`）")
    elif verdict == "ENV":
        lines.append(
            "**增量真实模型轮：未通过（环境偏离 · 增量验收阻断 · Q3=B 硬判据：未跑不得通过）**"
            "（`B25F1 real round increment: ENV`）"
        )
    else:
        lines.append("**增量真实模型轮：FAIL**（`B25F1 real round increment: FAIL`）")
    lines.extend(["", "环境偏离：", ""])
    if deviations:
        lines.extend(f"- {item}" for item in deviations)
    else:
        lines.append("- 无")
    lines.extend(
        [
            "",
            "### 5. 遗留问题",
            "",
            "- **Y-01**：`Command.goto` 缺省 `()`（上游）vs `None`（freegraph）= DIFF；v1 行为提示；运行时对齐归 v2 独立契约修订。",
        ]
    )
    if verdict != "PASS":
        lines.append("- **A10 增量真实模型轮未通过**：配置真实模型凭据后重跑本脚本并更新本新节（增量验收未闭合）。")
    lines.extend(
        [
            "",
            "### 6. IncrementalRealRoundEvidence（data-model §18）",
            "",
            "| 字段 | 值 |",
            "|---|---|",
            "| segment | subgraph / store_realdb / otlp / policies |",
            f"| access_path | {access['path'] if access else '未识别'} |",
            "| actual_output | 见 §3 实际输出（非空；MUST NOT「符合预期」） |",
            "| egress | 框架出站 = 0；用户出站逐条记录（见 §3） |",
            f"| deviation | {'有（见 §4 环境偏离）' if deviations else '无'} |",
            "",
            "### 7. GAP-5 销账记录（B25F1 终验）",
            "",
            "- 上游 owner 已交付事实：B35F1 GAP-5 映射（`freegraph.fanout.*` 5 必需键 + 可选 `producer_node` · 专用 fan-out span 载体）+ B21F1 增量 SC-016 Phoenix / SC-017 LangFuse 真实例证据",
            "- 证据资产：`harness/verification/B35F1/manual-verification.md` · `harness/verification/B35F1/acceptance.py` · `harness/verification/B21F1/manual-verification.md` · `specs/b35f1-otlp-production-validation/contracts/fanout-otlp-mapping-contract.md`",
            "- B25F1 终验判定：**closed（运行期可调用面 / GAP-5 映射由 A8 判定）**；消费上游证据 · 不重复上游销账 · 不回改上游记录",
            "- 销账归属：**B25F1**（B35F1 :15 已裁定）",
            "",
            "### 8. 基线留痕",
            "",
            f"- 记录时间（UTC）：{_utcnow()}",
            "- 旧节（2026-11-26 已签署内容）字节级不变（A-10）；本新节仅追加。",
            "",
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="B25F1 增量真实模型轮（A10 · Q3=B）")
    parser.add_argument("--record", help="写出 manual 增量新节草稿（Markdown）")
    parser.add_argument("--endpoint", help="可选：本地 OTLP gRPC 接收端 host:port")
    args = parser.parse_args(argv)

    _clean_env()
    access = _detect_access()
    if access is None:
        deviation = (
            "增量真实模型轮未执行：凭据 / 网络未就绪（未检测到 ANTHROPIC_API_KEY / "
            "OPENAI_API_KEY / B25F1_BASE_URL）；已完成：确定性档 A6–A9（最终面矩阵 / "
            "聚合复验 / GAP 闭合 / 文档守卫）；未完成：A10 四段真实轮"
            "（subgraph / store_realdb / otlp / policies）⇒ 增量验收阻断（Q3=B）。"
        )
        record_section("environment_deviation", {"deviation": deviation})
        if args.record:
            _write_section(Path(args.record), None, [deviation], verdict="ENV")
        print("B25F1 real round increment: ENV")
        return 2

    record_section(
        "access",
        {
            "path": access["path"],
            "model": access["model"],
            "endpoint": access.get("base_url") or "provider 官方端点",
            "reason": access["reason"],
        },
    )
    try:
        model = _make_model(access)
    except Exception as exc:  # noqa: BLE001
        fail("构造真实模型失败", f"{type(exc).__name__}: {exc}")
        model = None

    if model is not None:
        for name, fn in (
            ("segment1_subgraph_real_model", lambda: segment_subgraph(model)),
            ("segment2_store_realdb", segment_store),
            ("segment3_otlp_real_round", lambda: segment_otlp(model, args.endpoint)),
            ("segment4_policies_real_model", lambda: segment_policies(model)),
        ):
            try:
                fn()
            except Exception as exc:  # noqa: BLE001 - 单段失败不中断其余
                fail(name, f"{type(exc).__name__}: {exc}")

    verdict = "FAIL" if FAILURES else "PASS"
    if args.record:
        _write_section(Path(args.record), access, [], verdict=verdict)

    if FAILURES:
        for item in FAILURES:
            print(f"[FAIL] {item}")
        print("B25F1 real round increment: FAIL")
        return 1
    print("B25F1 real round increment: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
