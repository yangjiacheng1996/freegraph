# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""**差分探针**的 pytest 包装 —— 让「与上游同款」成为**CI 里真跑**的判据。

为什么需要它
------------
仓库此前只有 **B5F2 一家**的差分用例（``tests/differential/test_differential.py``
· 线性单链 + 三个投影）⇒ 后续 feature（B4F1 / B5F2 / B9F1）若与上游分叉，
**没有任何自动化装置会发现** ⇒ 三处分叉都是在人工回改（P3）**之前**长期保持绿色的。

⇒ 本文件把「**同场景 · 上游 ↔ freegraph 对跑**」的**场景集**（``parity_probe.py``）
接进 pytest ⇒ ⇒ **CI 的 Linux 全量档装了上游差分组 ⇒ 这里真跑**（其它档 skip ·
**非失败** · 沿用 B5F2 的「缺席即 skip」纪律）。

**与 B5F2 既有差分装置的关系**：
* **不改动** B5F2 的 ``spec_builder`` / ``runner``（**冻结面零改动**）⇒
  本文件是**并列**的**第二个**差分场景集；
* **判据只有一处** ⇒ 场景与判定逻辑都在 ``parity_probe.py`` ⇒
  ``harness/scripts/diff_parity.py``（人工跑）与本文件（CI 跑）**同源**。

**未注册 marker** ⇒ 沿用 B5F2 的纪律：**靠 fixture 的「缺席即 skip」**判定
（``pytestmark`` 不设 marker ⇒ 无 ``PytestUnknownMarkWarning``）⇒ CI 的非 Linux
全量档自动 skip（**非失败**）。

**判词三态**（见 ``parity_probe.Scenario.verdict``）：
* ``SAME`` —— 必须逐字一致（不一致 ⇒ 判据失败 ⇒ 测试红）；
* ``STRICTER`` —— freegraph **刻意更严**（允许「上游成功、freegraph 失败」），
  但**绝不允许**「上游失败、freegraph 成功」（那是**漏网**）；
* ``DIFF`` —— **已知且已登记**的结构差异（必须带理由 ⇒ 理由缺失即判据失败）。
"""
from __future__ import annotations

import os

import pytest

from . import parity_probe


@pytest.fixture(scope="module")
def upstream_version() -> str:
    """上游 ``langgraph`` 的**已安装版本**（**缺席 ⇒ skip**）。

    ⚠️ 沿用 B5F2 的「缺席即 skip」纪律（``conftest.py``）：上游缺席 ⇒ **skip**
    （**不是失败**）⇒ CI 的非 Linux 全量档不受影响。
    """
    pytest.importorskip("langgraph")
    import importlib.metadata

    return importlib.metadata.version("langgraph")


def test_every_parity_scenario_meets_its_verdict(upstream_version: str) -> None:
    """**全部差分场景 MUST 符合各自判词** —— 一条红即判据失败。

    ⇒ 这条用例就是「**地基与上游同款**」的**常驻门禁**：
    任何 feature 让地基与上游分叉 ⇒ 这里**立刻红**（不再依赖人工回改轮次发现）。
    """
    results = parity_probe.run_all()

    assert results, "差分场景集为空 ⇒ 判据失效（场景被误删？）"
    failures = [r for r in results if not r.ok]
    detail = "\n".join(f"  ✘ {r.name}：{r.detail}" for r in failures)
    assert not failures, f"差分场景未达判词（{len(failures)}/{len(results)}）：\n{detail}"


def test_builder_parity_scenarios_meet_their_verdicts(upstream_version: str) -> None:
    """B6F1 builder-only 差分（D-50…D-74）MUST 符合各自判词。"""
    results = parity_probe._run_builder_scenarios()
    assert results, "builder 差分场景集为空"
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_compile_parity_scenarios_meet_their_verdicts(upstream_version: str) -> None:
    """B7F2 compile-only 差分（D-75…D-91）MUST 符合各自判词。"""
    results = parity_probe._run_compile_scenarios()
    assert results, "compile 差分场景集为空"
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_invoke_parity_scenarios_meet_their_verdicts(upstream_version: str) -> None:
    """B7F3 执行期差分（D-92…D-102）MUST 符合各自判词（上游缺席 ⇒ skip）。"""
    results = parity_probe._run_invoke_scenarios()
    if not results:
        pytest.skip("上游 langgraph 缺席 —— 差分场景不可执行（沿用 B5F2 的「缺席即 skip」纪律）")
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_stream_parity_scenarios_meet_their_verdicts(upstream_version: str) -> None:
    """B8F2 流式差分（D-121…D-136）MUST 符合各自判词（上游缺席 ⇒ skip）。"""
    results = parity_probe._run_stream_scenarios()
    if not results:
        pytest.skip("上游 langgraph 缺席 —— 差分场景不可执行（沿用 B5F2 的「缺席即 skip」纪律）")
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_context_parity_scenarios_meet_their_verdicts(upstream_version: str) -> None:
    """B8F3 context 差分（D-137…D-144）MUST 符合各自判词（上游缺席 ⇒ skip）。"""
    results = parity_probe._run_context_scenarios()
    if not results:
        pytest.skip("上游 langgraph 缺席 —— 差分场景不可执行（沿用 B5F2 的「缺席即 skip」纪律）")
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_context_parity_verdict_distribution(upstream_version: str) -> None:
    """D-137…D-144 的判词分布 MUST 为 SAME 6 / DIFF 1 / STRICTER 1。

    2026-12-10 增量（RD-21 · 裁定 10）：D-138 判词 DIFF ⇒ SAME（值等价 ·
    访问形态超集归 X-1 收窄注记）⇒ 分布由基线 SAME 5 / DIFF 2 / STRICTER 1
    修订为 **SAME 6 / DIFF 1 / STRICTER 1**（len 8 不变 · 拆分而不删：
    基线分布保留于此注记）。
    """
    scenarios = parity_probe._context_scenarios()
    if not scenarios:
        pytest.skip("上游 langgraph 缺席 —— 差分场景不可执行")
    counts = {verdict: 0 for verdict in ("SAME", "DIFF", "STRICTER")}
    for scenario in scenarios:
        counts[scenario.verdict] += 1
    assert counts == {"SAME": 6, "DIFF": 1, "STRICTER": 1}, counts
    assert len(scenarios) == 8


def test_context_increment_parity_scenarios_meet_their_verdicts(
    upstream_version: str,
) -> None:
    """B8F3 增量差分（D-153…D-157 · 关键字 / coerce）MUST 符合各自判词。

    2026-12-10 增量（T057）：独立场景组（不混入既有 ``_context_scenarios()``）；
    判词全 SAME（spec §3 · contracts/upstream-parity.md §3 双侧一致）。
    """
    results = parity_probe._run_context_increment_scenarios()
    if not results:
        pytest.skip("上游 langgraph 缺席 —— 差分场景不可执行")
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_context_increment_verdict_distribution(upstream_version: str) -> None:
    """D-153…D-157 的判词分布 MUST 为 SAME 5（len 5 · 缺席即 skip）。"""
    scenarios = parity_probe._context_increment_scenarios()
    if not scenarios:
        pytest.skip("上游 langgraph 缺席 —— 差分场景不可执行")
    assert len(scenarios) == 5
    assert all(scenario.verdict == "SAME" for scenario in scenarios)


def test_stream_parity_verdict_distribution(upstream_version: str) -> None:
    """D-121…D-136 的判词分布 MUST 为 SAME 10 / DIFF 4 / STRICTER 2。"""
    scenarios = parity_probe._stream_scenarios()
    if not scenarios:
        pytest.skip("上游 langgraph 缺席 —— 差分场景不可执行")
    counts = {verdict: 0 for verdict in ("SAME", "DIFF", "STRICTER")}
    for scenario in scenarios:
        counts[scenario.verdict] += 1
    assert counts == {"SAME": 10, "DIFF": 4, "STRICTER": 2}, counts
    assert len(scenarios) == 16


def test_stream_v2_parity_scenarios_meet_their_verdicts(upstream_version: str) -> None:
    """B8F2 增量 stream v2 / subgraphs / stream_events 差分（D-158…D-163）MUST
    符合各自判词（上游缺席 ⇒ skip）。

    2026-12-10 增量（T091 · **独立场景组** · 不混入既有 ``_stream_scenarios()`` ·
    避免扰动 ``test_stream_parity_verdict_distribution``）；判词：D-158 / D-159 /
    D-160 / D-163 **SAME** · D-161 / D-162 **DIFF**（X-1 / X-7）。
    """
    results = parity_probe._run_stream_v2_scenarios()
    if not results:
        pytest.skip("上游 langgraph 缺席 —— 差分场景不可执行")
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_stream_v2_verdict_distribution(upstream_version: str) -> None:
    """D-158…D-163 的判词分布 MUST 为 SAME 4 / DIFF 2（len 6 · 缺席即 skip）。

    ⇒ B8F2 **全量 22 条**（D-121…D-136 16 条 + D-158…D-163 6 条）=
    SAME **14** / DIFF **6** / STRICTER **2**（与 spec §3 ·
    contracts/upstream-parity.md §4 双侧一致）。
    """
    scenarios = parity_probe._stream_v2_scenarios()
    if not scenarios:
        pytest.skip("上游 langgraph 缺席 —— 差分场景不可执行")
    counts = {verdict: 0 for verdict in ("SAME", "DIFF", "STRICTER")}
    for scenario in scenarios:
        counts[scenario.verdict] += 1
    assert counts == {"SAME": 4, "DIFF": 2, "STRICTER": 0}, counts
    assert len(scenarios) == 6


def test_the_verdict_vocabulary_is_closed(upstream_version: str) -> None:
    """**判词取值域 MUST 封闭** —— 只允许 ``SAME`` / ``STRICTER`` / ``DIFF``。

    ⇒ 新增判词 MUST 显式改本断言（⇒ 防止「随手加一个宽容判词」把门禁稀释掉）。
    """
    allowed = {"SAME", "STRICTER", "DIFF"}

    for scenario in parity_probe._scenarios():
        assert scenario.verdict in allowed, (
            f"场景 {scenario.name!r} 的判词 {scenario.verdict!r} 不在封闭取值域 {sorted(allowed)}"
        )
        if scenario.verdict in {"STRICTER", "DIFF"}:
            assert scenario.note, (
                f"场景 {scenario.name!r} 的判词 {scenario.verdict!r} MUST 带理由（note）"
            )
    for builder_scenario in parity_probe._builder_scenarios():
        assert builder_scenario.verdict in allowed
        if builder_scenario.verdict in {"STRICTER", "DIFF"}:
            assert builder_scenario.note
    for compile_scenario in parity_probe._compile_scenarios():
        assert compile_scenario.verdict in allowed
        if compile_scenario.verdict in {"STRICTER", "DIFF"}:
            assert compile_scenario.note
    for invoke_scenario in parity_probe._invoke_scenarios():
        assert invoke_scenario.verdict in allowed, (
            f"场景 {invoke_scenario.name!r} 的判词 {invoke_scenario.verdict!r} "
            f"不在封闭取值域 {sorted(allowed)}"
        )
        if invoke_scenario.verdict in {"STRICTER", "DIFF"}:
            assert invoke_scenario.note, (
                f"场景 {invoke_scenario.name!r} 的判词 {invoke_scenario.verdict!r} MUST 带理由（note）"
            )
    for stream_scenario in parity_probe._stream_scenarios():
        assert stream_scenario.verdict in allowed
        if stream_scenario.verdict in {"STRICTER", "DIFF"}:
            assert stream_scenario.note
    for context_scenario in parity_probe._context_scenarios():
        assert context_scenario.verdict in allowed
        if context_scenario.verdict in {"STRICTER", "DIFF"}:
            assert context_scenario.note


@pytest.mark.parametrize(
    ("barrier_shape", "channel_kind", "reachability"),
    parity_probe.d24_parameter_space(),
    ids=lambda value: value,
)
def test_d24_parameterized_barrier_scenarios_match_the_upstream(
    barrier_shape: str,
    channel_kind: str,
    reachability: str,
    upstream_version: str,
) -> None:
    """**D-24**（判词 **SAME**）—— **参数化**（**屏障形态 × 通道类型 × 源可达性**）。

    ⇒ 断言两侧的**节点序列 + 最终状态**逐字一致 ⇒ ⇒ 兑现**承接条款 H-6** /
    立项书 §4.2 **S5 ③** 的「**B7F4 起逐个补**」的**最小增量**
    ⇒ ⇒ **MUST NOT** 一次性铺开 **S5 ③** 的**全量**枚举（归后续 feature）。

    ⚠️ 上游缺席即 **skip**（沿用 B5F2 的「缺席即 skip」纪律）⇒ ⇒ **不是失败**。
    """
    scenario = parity_probe.d24_scenario(barrier_shape, channel_kind, reachability)

    fg_kind, fg_state, _, _ = parity_probe.run_freegraph(scenario)
    scenario.clear()
    up_kind, up_state, _, _ = parity_probe.run_upstream(scenario)

    label = f"{barrier_shape} × {channel_kind} × {reachability}"
    assert fg_kind == up_kind, (
        f"D-24 参数化场景 {label} 的「成功 / 失败」不一致："
        f"freegraph={fg_kind} · upstream={up_kind}"
    )
    if fg_kind == "OK":
        assert fg_state == up_state, (
            f"D-24 参数化场景 {label} 的最终状态不一致："
            f"freegraph={fg_state} · upstream={up_state}"
        )


# ── B8F1 · T022 · 差分侧载荷 == L3 载荷 ──────────────────────────────────


def test_the_differential_payload_matches_the_l3_product() -> None:
    """差分侧的**条件边载荷** MUST 与 **L3 的产物**逐字一致（FR-032 · C2）。

    ⚠️ 差分探针**自己**派生 ``targets`` / ``route_channels`` ⇒ ⇒ ⇒ 若与 L3
    漂移 ⇒ 差分测到的**不是**生产路径 ⇒ ⇒ ⇒ 本断言把它**锁住**。

    ⇒ ⇒ ⇒ **派生口径 = L3 的 ``_build_spec()``**（``branch`` / ``path_map`` /
    ``targets`` / ``route_channels``）⇒ ⇒ ⇒ 载荷**逐字相等**。
    """
    from typing import TypedDict

    from freegraph.graph import END, START, StateGraph

    class _Schema(TypedDict):
        messages: list

    def _router(state: dict) -> str:
        return "a"

    builder = StateGraph(_Schema)
    builder.add_node("r", lambda state: {"messages": ["r"]})
    builder.add_node("a", lambda state: {"messages": ["a"]})
    builder.add_edge(START, "r")
    builder.add_conditional_edges("r", _router, ["a", END])

    compiled = builder.compile()
    expected = parity_probe._conditional_payload("r", _router, ["a", END])

    assert expected == compiled._spec.conditional_edges
    assert expected == compiled._conditional_edges


def test_graph_export_parity_scenarios_meet_their_verdicts(upstream_version: str) -> None:
    """B22F1 图导出差分（D-01…D-15）MUST 符合各自判词。"""
    results = parity_probe._run_graph_scenarios()
    assert results, "graph export 差分场景集为空"
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_xray_render_parity_scenarios_meet_their_verdicts(upstream_version: str) -> None:
    """B22F1 增量 xray 渲染消费核对差分（XR-01…XR-07 · 对应 spec D-16…D-22）。

    **对拍纪律** = 结构投影（簇集合 / 簇成员 / 嵌套关系 / 外观块存在性）·
    MUST NOT 全文逐字对拍（容器 / 转义 / 文案 = 已裁区 X-04 / X-11）·
    上游缺席即 skip（``upstream_version`` fixture）· 假 SAME == 0。"""
    results = parity_probe._run_xray_render_scenarios()
    assert results, "XR 差分场景集为空"
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_png_parity_scenarios_meet_their_verdicts(upstream_version: str) -> None:
    """B23F1 PNG 导出差分（D-01…D-10）MUST 符合各自判词。"""
    results = parity_probe._run_png_scenarios()
    assert results, "PNG 差分场景集为空"
    failures = [result for result in results if not result.ok]
    assert not failures, "\n".join(
        f"  ✘ {result.name}: {result.detail}" for result in failures
    )


def test_upstream_png_returns_bytes_when_network_available(upstream_version: str) -> None:
    """可选：上游真实渲染返回 bytes；默认不触网，网络缺席即 skip。"""
    if os.environ.get("FREEGRAPH_ALLOW_UPSTREAM_PNG") != "1":
        pytest.skip("未设置 FREEGRAPH_ALLOW_UPSTREAM_PNG；上游 PNG 默认不外呼 mermaid.ink")
    _, up_ns = parity_probe._graph_namespaces()
    up_graph = parity_probe._make_graph(up_ns, "linear").get_graph()
    try:
        data = up_graph.draw_mermaid_png(max_retries=0, retry_delay=0.0)
    except Exception as exc:  # noqa: BLE001 - 网络 / 可选依赖缺席
        pytest.skip(f"上游 PNG 渲染不可用：{type(exc).__name__}: {exc}")
    assert isinstance(data, bytes)
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
