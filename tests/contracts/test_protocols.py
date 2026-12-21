# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**五个协议**的契约面断言 —— 方法集 / 纯抽象 / 结构化子类型判定。

覆盖 US1（``NodeFunc`` / ``Checkpointer`` / ``Store``）与
US5（``CompiledGraph`` + 三协议「同时满足」的一致性断言）。

> **方法集一律以「集合相等」判定**——MUST NOT 断言成员的**定义顺序**
> （``typing.Protocol`` 的成员集合是 ``set``，其迭代顺序随
> ``PYTHONHASHSEED`` 变化，按序断言必然 flaky）。
"""

from __future__ import annotations

import importlib.util
import inspect
import os
import subprocess
import sys
import tempfile
from collections.abc import Iterator, Mapping
from pathlib import Path
from typing import Any, get_args, get_origin, get_type_hints

import pytest

from freegraph.contracts import (
    Checkpointer,
    Command,
    CompiledGraph,
    NodeFunc,
    RunConfig,
    Send,
    StateDict,
    StateSnapshot,
    Store,
    TraceSink,
)

#: 五个协议的方法集（**集合**）——与 ``contracts/public-api.md`` §1.1 一致。
#: ⚠️ **2026-11-12 上游对齐 P3**：由**六**个增为**八**个 —— 新增
#: ``delete_for_runs`` 与 ``copy_thread``（**上游 required** · 上游
#: ``langgraph/checkpoint/base/__init__.py:331,350``）⇒ 上游形状的 saver
#: **结构化满足**本协议 ⇒ **兼容性闭环**。
#: ⚠️ **2026-12-04 v1.0 契约完整性增量（spec FR-202 · Q2 裁定 = A）**：由**八**增为
#: **十三** —— 新增 ``config_specs`` / ``get`` / ``prune`` /
#: ``get_delta_channel_history`` / ``with_allowlist``（方法名 + 关键参数名**逐字**
#: 对齐上游 ``langgraph 1.2.11`` · ``langgraph/checkpoint/base/__init__.py``
#: ``:219,227,374,582,713`` · research D-21…D-23）⇒ **恰为十三、不多不少**。
CHECKPOINTER_METHODS = {
    "get_tuple",
    "list",
    "put",
    "put_writes",
    "delete_thread",
    "delete_for_runs",
    "copy_thread",
    "get_next_version",
    # ── 2026-12-04 增量五法（FR-202）──
    "config_specs",
    "get",
    "prune",
    "get_delta_channel_history",
    "with_allowlist",
    # ── 2026-12-18 B30F1 async 十法（拆分而不删 · 上游 async 对应物）──
    "aget",
    "aget_tuple",
    "alist",
    "aput",
    "aput_writes",
    "adelete_thread",
    "adelete_for_runs",
    "acopy_thread",
    "aprune",
    "aget_delta_channel_history",
}

STORE_METHODS = {
    "get",
    "search",
    "put",
    "delete",
    "list_namespaces",
    "batch",
    # ── 2026-12-18 B30F1 async 六法 ──
    "aget",
    "asearch",
    "aput",
    "adelete",
    "alist_namespaces",
    "abatch",
}


def _protocol_methods(proto: type) -> set[str]:
    """取协议的方法集（**集合**，不判顺序）。

    ``typing.Protocol.__protocol_attrs__`` 是 ``set``（CPython 3.11 / 3.12 实测）——
    这正是「成员定义顺序 MUST NOT 纳入冻结面」的根因。
    旧版本 Python 无该属性时，退回按 ``vars()`` 过滤（兜底，非主路径）。
    """
    attrs = getattr(proto, "__protocol_attrs__", None)
    if attrs is not None:
        return set(attrs)
    excluded = {
        "__abstractmethods__",
        "__annotations__",
        "__dict__",
        "__doc__",
        "__init__",
        "__module__",
        "__new__",
        "__parameters__",
        "__slots__",
        "__subclasshook__",
        "__weakref__",
        "__class_getitem__",
        "_is_protocol",
        "_is_runtime_protocol",
    }
    return {
        name
        for name in vars(proto)
        if name not in excluded and not name.startswith("_abc_")
    }


def _partial_protocol(protocol: type, missing: str) -> type:
    """造一个**缺 ``missing`` 方法**的实现类（其余方法齐备）。

    「缺实现」必须被结构化子类型判定**判假**——这是 FR-007 的核心判据：
    默认实现会让只声明部分方法的假实现**静默通过**。
    """
    namespace: dict[str, Any] = {}
    for name in _protocol_methods(protocol):
        if name == missing:
            continue
        namespace[name] = lambda self, *args, **kwargs: None
    return type(f"Partial{protocol.__name__}", (), namespace)


# ── US1 · NodeFunc ─────────────────────────────────────────────────────


class TestNodeFunc:
    """US1 · 节点函数协议 —— 只有 ``__call__`` 一个成员。"""

    def test_only_call_is_a_member(self) -> None:
        """``NodeFunc`` 的成员集 MUST **恰为** ``{'__call__'}``。"""
        assert _protocol_methods(NodeFunc) == {"__call__"}

    def test_call_signature_is_frozen(self) -> None:
        """``__call__`` 的注解 MUST 逐字为
        ``(state: StateDict) -> StateDict | Command | list[Command | StateDict] | None``。

        ⚠️ **回溯修订（2026-11-11 · B9F1 · 发起者特批 · 破 L1 冻结面）**：原注解为
        ``(state: StateDict) -> StateDict | Command | None``（**三形态**）⇒ **增补
        「命令列表」**（``list[Command | StateDict]``）⇒ **四形态**。
        **理由**：① 上游 LangGraph 的 ``ToolNode`` **自身即返回命令列表**
        （``prebuilt/tool_node.py:890-920`` 实测）⇒ freegraph **须与上游同款**；
        ② 「命令列表」**不引入写者竞争**（一个节点的产出 · 按**列表顺序**串行生效）且
        **覆盖型通道的同轮重复写显式失败**（上游同款：``last_value.py:56-64`` 的
        ``INVALID_CONCURRENT_GRAPH_UPDATE``）⇒ 语义**安全且可复现**；
        ③ **协议 MUST 与运行时一致**（否则用 ``NodeFunc`` 标注的节点**类型层**无法表达
        列表返回）⇒ 见 B9F1 的 **裁定 21** / plan 登记项 **R-7**。
        ⇒ **L1 的符号集合与数量不变**（**18** 个 ⇒ **门禁 G7 恒绿**）。

        ⚠️ **再回溯修订（2026-12-04 · B11F1 · F-11 · 发起者特批 · 破 L1 冻结面）**：
        B11F1 增补 ``Send`` / ``list[Send]`` / ``tuple[Send, ...]`` ⇒ **七形态**。
        两个 list 形态 **MUST 分开**（``list[Command | StateDict]`` 命令列表 ·
        ``list[Send]`` fan-out 载荷）—— 运行期拒绝 ``Send`` 与 ``Command``/``dict``
        混装的列表（V-9 / V-10），故**不得**合并成 ``list[Command | StateDict | Send]``
        （那会让类型层允许运行时必拒绝的混合列表）。⇒ **符号集合与数量仍不变**。
        """
        hints = get_type_hints(NodeFunc.__call__)
        assert hints["state"] == StateDict
        assert hints["return"] == (
            StateDict
            | Command
            | Send
            | list[Command | StateDict]
            | list[Send]
            | tuple[Send, ...]
            | None
        )

    def test_isinstance_is_available(self) -> None:
        """``runtime_checkable`` 生效 ⇒ 协议可做 ``isinstance`` 判定。"""
        def node(state: StateDict) -> StateDict:
            return state

        assert isinstance(node, NodeFunc)

    def test_non_callable_is_not_an_instance(self) -> None:
        """非可调用对象 MUST 判**假**。

        （``isinstance`` 对**任意可调用对象**恒为真——那是 ``__call__`` 协议的
        固有性质；「合法节点函数」由**静态类型检查**判定。）
        """
        assert not isinstance(object(), NodeFunc)


# ── US1 · Checkpointer ─────────────────────────────────────────────────


class TestCheckpointer:
    """US1 · 检查点协议 —— 恰 13 个方法、纯抽象、缺方法判假。

    ⚠️ **2026-12-04 增量（spec FR-202）**：方法集由八扩为**十三**
    （+``config_specs`` / ``get`` / ``prune`` / ``get_delta_channel_history`` /
    ``with_allowlist`` · 上游 ``langgraph 1.2.11`` · research D-21…D-23）——
    **拆分而不删**：断言本体（集合相等）不变，**期望值与名称**随冻结面更新。
    """

    def test_method_set_is_exactly_thirteen(self) -> None:
        """方法集 MUST **集合恰为**那 13 个（不判顺序 · 上游同款 · P3 + 2026-12-04 增量）。"""
        assert _protocol_methods(Checkpointer) == CHECKPOINTER_METHODS

    @pytest.mark.parametrize("missing", sorted(CHECKPOINTER_METHODS))
    def test_missing_any_method_is_not_an_instance(self, missing: str) -> None:
        """缺**任一**方法的实现 MUST 判**假**。"""
        partial = _partial_protocol(Checkpointer, missing)()
        assert not isinstance(partial, Checkpointer)


# ── US1 · Store ────────────────────────────────────────────────────────


class TestStore:
    """US1 · 长期存储协议 —— 恰 6 个方法、纯抽象、缺方法判假。"""

    def test_method_set_is_exactly_six(self) -> None:
        """方法集 MUST **集合恰为**那 6 个（不判顺序）。"""
        assert _protocol_methods(Store) == STORE_METHODS

    @pytest.mark.parametrize("missing", sorted(STORE_METHODS))
    def test_missing_any_method_is_not_an_instance(self, missing: str) -> None:
        """缺**任一**方法的实现 MUST 判**假**。"""
        partial = _partial_protocol(Store, missing)()
        assert not isinstance(partial, Store)


# ── US1 · 外部实现夹具（零内部依赖）────────────────────────────────────


class TestExternalImplementationIsAccepted:
    """US1 · 夹具中的完整实现 MUST 被判定为协议实例。"""

    def test_in_memory_checkpointer_satisfies_the_protocol(self) -> None:
        """假 checkpointer（**不继承任何 freegraph 基类**）MUST 判**真**。"""
        from fixtures.external_impl import InMemoryCheckpointer

        assert isinstance(InMemoryCheckpointer(), Checkpointer)

    def test_in_memory_store_satisfies_the_protocol(self) -> None:
        """假 store（**不继承任何 freegraph 基类**）MUST 判**真**。"""
        from fixtures.external_impl import InMemoryStore

        assert isinstance(InMemoryStore(), Store)

    def test_partial_checkpointer_variants_are_rejected(self) -> None:
        """夹具的**缺方法变体** MUST 判**假**（逐个缺法都试）。"""
        from fixtures.external_impl import make_partial_checkpointer

        for missing in sorted(CHECKPOINTER_METHODS):
            assert not isinstance(make_partial_checkpointer(missing), Checkpointer)

    def test_partial_store_variants_are_rejected(self) -> None:
        """夹具的**缺方法变体** MUST 判**假**（逐个缺法都试）。"""
        from fixtures.external_impl import make_partial_store

        for missing in sorted(STORE_METHODS):
            assert not isinstance(make_partial_store(missing), Store)

    def test_fixture_implementations_expose_the_frozen_method_sets(self) -> None:
        """夹具实现 MUST 暴露与协议**逐字相同**的方法集。"""
        from fixtures.external_impl import InMemoryCheckpointer, InMemoryStore

        assert set(vars(InMemoryCheckpointer)) >= CHECKPOINTER_METHODS
        assert set(vars(InMemoryStore)) >= STORE_METHODS


# ── US5 · CompiledGraph ────────────────────────────────────────────────

#: ``CompiledGraph`` 的方法集（**7 个** → **8 个**）——``data-model.md`` §2.5。
COMPILED_GRAPH_METHODS = {
    "invoke",
    "stream",
    "stream_events",  # ⚠️ 2026-12-10 B8F2 增量（T-7 · 裁定 12）：方法集 6 → 7
    "get_graph",
    "get_state",
    "get_state_history",
    "update_state",
    # ⚠️ 2026-12-11 B16F1 增量（T-2 · Q2=A · spec FR-028 · 拆分而不删）：方法集 7 → 8
    "bulk_update_state",
    # ── 2026-12-18 B30F1 async 七法（拆分而不删）──
    "ainvoke",
    "astream",
    "astream_events",
    "aget_state",
    "aget_state_history",
    "aupdate_state",
    "abulk_update_state",
}


class TestCompiledGraph:
    """US5 · 编译产物能力面 —— 恰 8 个方法、返回类别逐条冻结。

    ⚠️ **2026-12-10 B8F2 增量（T-7 · 裁定 12 · 拆分而不删）**：方法集 **6 → 7**
    （+``stream_events`` · 只承载 v3 · X-7）；原「恰 6 个」为 B2F1 增量时点历史口径。

    ⚠️ **2026-12-11 B16F1 增量（T-2 · Q2=A · spec FR-028 · 拆分而不删）**：方法集
    **7 → 8**（+``bulk_update_state`` · 上游 ``main.py:1590`` 同款）；原「恰 7 个」
    为 B8F2 增量时点历史口径。
    """

    def test_method_set_is_exactly_six(self) -> None:
        """方法集 MUST **集合恰为** 8 个（不判顺序）。

        ⚠️ 测试名为历史标签（B2F1 增量时点「恰 6 个」）；2026-12-10 B8F2 增量
        （T-7）起为 **7 个**（+``stream_events``）；2026-12-11 B16F1 增量（T-2）起
        为 **8 个**（+``bulk_update_state``）· 计数以 ``COMPILED_GRAPH_METHODS``
        与本 docstring 为准（B8F3 历史标签同款纪律）。
        """
        assert _protocol_methods(CompiledGraph) == COMPILED_GRAPH_METHODS

    def test_get_graph_xray_is_keyword_only_with_false_default(self) -> None:
        """``get_graph`` 的 ``xray`` MUST 是**关键字参数**且缺省 ``False``。"""
        parameter = inspect.signature(CompiledGraph.get_graph).parameters["xray"]
        assert parameter.kind is inspect.Parameter.KEYWORD_ONLY
        assert parameter.default is False

    def test_get_state_returns_none_when_not_found(self) -> None:
        """``get_state`` 的返回注解 MUST 含 ``None``（查不到返回空值）。"""
        hints = get_type_hints(CompiledGraph.get_state)
        assert hints["return"] == (StateSnapshot | None)

    def test_update_state_config_and_return_are_widened(self) -> None:
        """B16F1：``update_state`` 接受双形态 config，返回 ``RunConfig``。"""
        hints = get_type_hints(CompiledGraph.update_state)
        assert hints["config"] == (RunConfig | Mapping[str, Any] | None)
        assert hints["return"] is RunConfig

    def test_stream_yields_pure_data_dicts(self) -> None:
        """``stream`` 的返回注解元素类型 MUST 是 ``dict[str, Any]``（**非** ``Any``）。"""
        hints = get_type_hints(CompiledGraph.stream)
        return_type = hints["return"]
        assert get_origin(return_type) is Iterator
        assert get_args(return_type) == (dict[str, Any],)

    @pytest.mark.parametrize("missing", sorted(COMPILED_GRAPH_METHODS))
    def test_missing_any_method_is_not_an_instance(self, missing: str) -> None:
        """缺**任一**方法的实现 MUST 判**假**。"""
        partial = _partial_protocol(CompiledGraph, missing)()
        assert not isinstance(partial, CompiledGraph)


class TestThreeProtocolsAreSimultaneouslySatisfiable:
    """US5 · 一个**零内部依赖**的夹具 MUST 能**同时**满足三个协议。"""

    def test_single_fixture_satisfies_all_three(self) -> None:
        """同一份夹具实现 MUST 同时判真于 ``Checkpointer`` / ``TraceSink`` / ``Store``。"""
        from fixtures.external_impl import (  # noqa: PLC0415
            InMemoryCheckpointer,
            InMemoryStore,
            RecordingTraceSink,
        )

        assert isinstance(InMemoryCheckpointer(), Checkpointer)
        assert isinstance(RecordingTraceSink(), TraceSink)
        assert isinstance(InMemoryStore(), Store)

    def test_conformance_helper_accepts_the_concrete_implementations(self) -> None:
        """夹具的一致性断言 MUST 接受三个**具体实现类**（静态检查的落点）。"""
        from fixtures.external_impl import (  # noqa: PLC0415
            prove_conformance_with_concrete_implementations,
        )

        assert prove_conformance_with_concrete_implementations() is None


class TestAnnotationStructureFallback:
    """US5 · **注解结构兜底断言**（不依赖 mypy，任何环境都跑）。

    比对夹具实现与协议本身的**方法名 / 参数名 / 参数顺序 / 注解**——
    挡「签名写错」这类最常见的失守。**不替代**静态类型检查（SC-004 以 mypy 为准）。
    """

    @pytest.mark.parametrize(
        ("protocol", "implementation", "methods"),
        [
            (
                Checkpointer,
                "InMemoryCheckpointer",
                (
                    "get_tuple",
                    "list",
                    "put",
                    "put_writes",
                    "delete_thread",
                    "get_next_version",
                ),
            ),
            (
                TraceSink,
                "RecordingTraceSink",
                ("on_span_start", "on_span_end", "current_span"),
            ),
            (
                Store,
                "InMemoryStore",
                ("get", "search", "put", "delete", "list_namespaces", "batch"),
            ),
        ],
    )
    def test_fixture_signatures_match_the_protocols(
        self, protocol: type, implementation: str, methods: tuple[str, ...]
    ) -> None:
        """夹具的方法签名 MUST 与协议**逐字相同**（名 / 参数名 / 参数顺序 / 注解）。"""
        import fixtures.external_impl as fixture  # noqa: PLC0415

        cls = getattr(fixture, implementation)
        for name in methods:
            protocol_params, protocol_hints = _signature_of(protocol, name)
            fixture_params, fixture_hints = _signature_of(cls, name)
            assert fixture_params == protocol_params, (
                f"{implementation}.{name} 的参数（名 / 顺序 / 形态）与协议不一致："
                f"{fixture_params} != {protocol_params}"
            )
            assert fixture_hints == protocol_hints, (
                f"{implementation}.{name} 的注解与协议不一致："
                f"{fixture_hints} != {protocol_hints}"
            )


def _signature_of(cls: type, name: str) -> tuple[list[tuple[str, Any]], dict[str, Any]]:
    """取一个方法的**参数（名 / 形态 / 顺序）**与**注解**。

    方法名与参数顺序用 ``inspect.signature`` 取（``typing.get_type_hints`` 取的是
    **类级注解**，拿不到方法签名）；注解用 ``typing.get_type_hints`` 取。
    """
    method = getattr(cls, name)
    signature = inspect.signature(method)
    params = [
        (parameter.name, parameter.kind) for parameter in signature.parameters.values()
    ]
    return params, get_type_hints(method)


class TestStaticTypeCheck:
    """US5 · SC-004 · 静态类型检查（mypy）——**可选**开发期工具。

    **2026-12-21 增量（B14F1 · 裁定 20 · spec FR-123 / R-16②③）**：
    ① dev 组加 ``mypy>=1.20``（pyproject · spec R-15）⇒ 装 dev 组的环境（含 CI ·
    ``ci.yml`` 既有 ``--group dev`` 安装）本类用例**真跑**；
    ② **CI 可用性断言**（``CI`` / ``GITHUB_ACTIONS`` 置位且 mypy 缺失 ⇒ **失败**
    而非 skip · SC-115 · research **D-36**）；
    ③ ``--follow-imports=silent``（隔离无关存量源码报错 · 判定域 = 夹具本体 ·
    spec **N-2**）+ **独立 ``--cache-dir``**（mypy 缓存串扰已实证「负对照假报
    Success」· research **D-34** / plan **K-17**）；
    ④ 新增**真实载体 / 真实 saver** 静态可赋值用例（SC-113 · 驱动
    ``tests/persistence/fixtures/type_conformance.py`` · spec R-18）。
    """

    @staticmethod
    def _require_mypy() -> None:
        """mypy 可用性门（2026-12-21 增量 · 裁定 20 第 4 条 · research D-36）。

        CI 环境（``CI`` / ``GITHUB_ACTIONS`` 置位）：mypy 缺失 ⇒ **失败**（非
        skip）—— 防 dev 组将来误删 mypy 时判据悄然退化为恒 skip（SC-115）。
        非 CI 且未装 mypy：维持「skip 而非失败」的既有纪律。
        """
        if importlib.util.find_spec("mypy") is not None:
            return
        if os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"):
            pytest.fail(
                "CI 环境缺失 mypy ⇒ 静态类型门禁判据不可执行"
                "（SC-115：判据 MUST NOT 退化为恒 skip；"
                "检查 `[dependency-groups] dev` 是否仍含 `mypy>=1.20`）"
            )
        pytest.skip(
            "mypy 是**开发期工具**且 `freegraph` 未安装 ⇒ 该判据不可执行"
            "（本机未装 mypy；SC-004 的静态类型检查用例据此 skip，"
            "兜底的注解结构断言仍会跑）"
        )

    @staticmethod
    def _run_strict_mypy(
        repo_root: Path, target: Path
    ) -> subprocess.CompletedProcess[str]:
        """对 ``target`` 跑 ``mypy --strict``（silent + 独立缓存 · research D-34）。

        判据命令口径（spec FR-123）= ``MYPYPATH=src mypy --strict
        --follow-imports=silent --cache-dir=<独立临时目录> <target>``。
        """
        env = {**os.environ, "MYPYPATH": str(repo_root / "src")}
        return subprocess.run(
            [
                sys.executable,
                "-m",
                "mypy",
                "--strict",
                "--follow-imports=silent",
                "--cache-dir",
                tempfile.mkdtemp(prefix="freegraph-mypy-"),
                str(target),
            ],
            env=env,
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=300,
        )

    def test_mypy_strict_accepts_the_fixture(self, repo_root: Path) -> None:
        """``mypy --strict`` MUST 对**外部实现夹具**无错。

        **前提**：夹具方法已按协议签名**写全类型注解**（``--strict`` 的
        ``disallow_untyped_defs`` 会把漏注解直接判错）。

        **mypy 缺失时该用例 ``skip``**（非 CI 环境 MUST NOT 失败 · CI 环境缺失
        ⇒ **失败** —— 见 ``_require_mypy`` · SC-115 · 2026-12-21 增量）。
        """
        self._require_mypy()
        proc = self._run_strict_mypy(
            repo_root,
            repo_root / "tests" / "contracts" / "fixtures" / "external_impl.py",
        )
        assert proc.returncode == 0, (
            f"mypy --strict 对夹具报错：\n{proc.stdout}\n{proc.stderr}"
        )

    def test_mypy_strict_accepts_real_carrier_conformance(
        self, repo_root: Path
    ) -> None:
        """SC-113 · **真实载体 / 真实 saver** 静态可赋值（2026-12-21 增量 · R-16③）。

        覆盖面（FR-123②）：``MemorySaver`` / ``SqliteSaver`` / ``AsyncSqliteSaver``
        → ``Checkpointer``（含 ``with_allowlist`` 链）· ``CheckpointTuple`` →
        ``CheckpointTupleShape``（含 ``get_tuple`` 返回的三只读成员消费点）。

        **mypy 缺失时 skip / CI 缺失失败**的纪律与上一用例同款（``_require_mypy``）。
        """
        self._require_mypy()
        proc = self._run_strict_mypy(
            repo_root,
            repo_root / "tests" / "persistence" / "fixtures" / "type_conformance.py",
        )
        assert proc.returncode == 0, (
            "mypy --strict 对真实载体夹具报错（SC-113 判据 · FR-121 / FR-122）：\n"
            f"{proc.stdout}\n{proc.stderr}"
        )


class TestIncrement20261204:
    """**2026-12-04 v1.0 契约完整性增量**的契约级断言（spec FR-201…FR-204 ·
    SC-022 / SC-023 / SC-024 · tasks T068）。

    判据（逐字见 ``data-model.md`` §2.2 / §2.5 与 ``contracts/public-api.md`` §1.1）：

    * ``Checkpointer`` 新增五法的**方法名 + 关键参数名**逐字对齐上游
      ``langgraph 1.2.11``（``checkpoint/base/__init__.py:219,227,374,582,713``）；
      ``config_specs`` 为 **property**（research D-21）；
    * ``CompiledGraph`` 的三组 **additive 关键字参数**（``stream(version=, subgraphs=)``
      / ``get_state(subgraphs=)`` / ``update_state(task_id=)``）的**参数名与缺省值**
      逐字对齐上游（``pregel/main.py:2655,1392,2515`` · ``version`` 以 ``str`` 承载 ·
      research D-22）；
    * 三协议的 **async 成员数 == 0**（FR-201 · async 归 B30F1 · research D-24）；
    * ``Store.batch`` 的首参名 == ``ops``（FR-203 · 上游 ``store/base/__init__.py:733``）。
    """

    def test_checkpointer_new_five_method_signatures(self) -> None:
        """SC-022：五新方法的参数名 / keyword-only / 缺省值逐字对齐上游 1.2.11。"""
        # get(self, config) —— 上游 :227 `get(self, config: RunnableConfig)`
        sig = inspect.signature(Checkpointer.get)
        assert [p.name for p in sig.parameters.values()] == ["self", "config"]
        # prune(self, thread_ids, *, strategy="keep_latest") —— 上游 :374
        sig = inspect.signature(Checkpointer.prune)
        params = list(sig.parameters.values())
        assert [p.name for p in params] == ["self", "thread_ids", "strategy"]
        assert params[2].kind is inspect.Parameter.KEYWORD_ONLY
        assert params[2].default == "keep_latest"
        # get_delta_channel_history(self, *, config, channels) —— 上游 :582
        sig = inspect.signature(Checkpointer.get_delta_channel_history)
        params = list(sig.parameters.values())
        assert [p.name for p in params] == ["self", "config", "channels"]
        assert all(
            p.kind is inspect.Parameter.KEYWORD_ONLY for p in params[1:]
        ), "config / channels MUST 均为 keyword-only（上游 `*, config, channels`）"
        # with_allowlist(self, extra_allowlist) —— 上游 :713
        sig = inspect.signature(Checkpointer.with_allowlist)
        assert [p.name for p in sig.parameters.values()] == [
            "self",
            "extra_allowlist",
        ]

    def test_config_specs_is_property(self) -> None:
        """SC-022：``config_specs`` 为 **property**（上游 :219 形态 · research D-21）。"""
        attr = inspect.getattr_static(Checkpointer, "config_specs")
        assert isinstance(attr, property), (
            "config_specs MUST 为 property（上游 BaseCheckpointSaver.config_specs "
            "是 @property · 照抄纪律①含形态）"
        )

    def test_compiled_graph_incremental_keyword_params(self) -> None:
        """SC-024：三组 additive 关键字参数的名字 / 形态 / 缺省值逐字对齐上游。"""
        # stream(*, ..., version="v1", subgraphs=False) —— 上游 :2655
        params = list(inspect.signature(CompiledGraph.stream).parameters.values())
        by_name = {p.name: p for p in params}
        assert "version" in by_name and "subgraphs" in by_name
        assert by_name["version"].kind is inspect.Parameter.KEYWORD_ONLY
        assert by_name["subgraphs"].kind is inspect.Parameter.KEYWORD_ONLY
        assert by_name["version"].default == "v1"
        assert by_name["subgraphs"].default is False
        # get_state(*, ..., subgraphs=False) —— 上游 :1392
        params = list(inspect.signature(CompiledGraph.get_state).parameters.values())
        by_name = {p.name: p for p in params}
        assert "subgraphs" in by_name
        assert by_name["subgraphs"].kind is inspect.Parameter.KEYWORD_ONLY
        assert by_name["subgraphs"].default is False
        # update_state(*, ..., task_id=None) —— 上游 :2515
        params = list(
            inspect.signature(CompiledGraph.update_state).parameters.values()
        )
        by_name = {p.name: p for p in params}
        assert "task_id" in by_name
        assert by_name["task_id"].kind is inspect.Parameter.KEYWORD_ONLY
        assert by_name["task_id"].default is None

    @pytest.mark.parametrize("proto", [Checkpointer, Store, CompiledGraph])
    def test_async_members_exact(self, proto: type) -> None:
        """B30F1（拆分而不删）：异步成员集合恰为十法/六法/七法（FR-201 交接兑现）。

        ⚠️ 原 ``test_no_async_members``（SC-022/SC-023 · FR-201 排期裁定「async 归
        B30F1」）为 B2F1 增量时点历史口径；B30F1 交付后翻为 async 成员恰集断言。
        """
        expected = {
            "Checkpointer": {
                "aget", "aget_tuple", "alist", "aput", "aput_writes",
                "adelete_thread", "adelete_for_runs", "acopy_thread", "aprune",
                "aget_delta_channel_history",
            },
            "Store": {
                "aget", "asearch", "aput", "adelete", "alist_namespaces", "abatch",
            },
            "CompiledGraph": {
                # astream / astream_events / aget_state_history 按契约是普通 def
                # 返回异步迭代器 / awaitable（非 coroutine function）
                "ainvoke", "aget_state", "aupdate_state", "abulk_update_state",
            },
        }[proto.__name__]
        async_members: set[str] = set()
        for name in _protocol_methods(proto):
            attr = inspect.getattr_static(proto, name)
            func = attr.fget if isinstance(attr, property) else attr
            if inspect.iscoroutinefunction(func):
                async_members.add(name)
        assert async_members == expected, (proto.__name__, async_members)

    def test_store_batch_first_param_is_ops(self) -> None:
        """SC-023：``Store.batch`` 首参名 == ``ops``（逐字对齐上游 :733）。"""
        params = list(inspect.signature(Store.batch).parameters.values())
        assert params[0].name == "self"
        assert params[1].name == "ops", (
            "batch 的首参名 MUST 为 ops（上游 BaseStore.batch(ops) · spec FR-203）"
        )


class TestIncrement20261207:
    """**2026-12-07 B14F1 增量**（十三法真实现 · 裁定 17 · FR-117 / SC-110 ·
    tasks T097）的契约级断言。

    ⚠️ **实现订正登记（T090b 沙箱实测 · 发起者已确认选项 A）**：``get_tuple`` /
    ``list`` 的收紧目标以 **L1 私有形状镜像**
    :class:`freegraph.contracts._checkpoint_tuple.CheckpointTupleShape` 承载
    （typing-only · 结构化镜像 L4 ``CheckpointTuple`` 的恰 3 字段）——原规划的
    「``TYPE_CHECKING`` 守卫引入 L4 具名载体」与 **G25 门禁**（扫描全部 import ·
    FR-018 禁豁免机制）及 **2 处冻结的运行期注解解析测试**不相容。
    """

    def test_return_annotations_have_no_any(self, repo_root: Path) -> None:
        """SC-110：十三法的**返回类型**注解中 ``Any`` 出现次数 == 0。

        AST 扫描 ``protocols.py`` 的 ``Checkpointer`` 类：逐个方法取
        **return** 注解的源码文本，断言不含 ``Any``（参数位的 ``*args: Any``
        不在本判据范围——只判返回类型）。
        """
        import ast

        source = (
            repo_root / "src" / "freegraph" / "contracts" / "protocols.py"
        ).read_text(encoding="utf-8")
        tree = ast.parse(source)
        checkpointer = next(
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.ClassDef) and node.name == "Checkpointer"
        )
        members = {
            node.name
            for node in checkpointer.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        assert members == set(CHECKPOINTER_METHODS), (
            "类内方法集漂移（恰十三 · 不多不少）"
        )
        offenders: list[str] = []
        for node in checkpointer.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            returns = node.returns
            assert returns is not None, f"{node.name} 缺返回注解"
            text = ast.get_source_segment(source, returns) or ""
            if "Any" in text:
                offenders.append(f"{node.name}: {text}")
        assert offenders == [], f"返回类型注解仍含 Any：{offenders}"

    def test_contracts_importable_without_l4(self, repo_root: Path) -> None:
        """SC-110：``freegraph.contracts`` 在**未安装 / 不可导入 L4** 的情形下
        可 import（L1 零运行期 L4 依赖 · 裁定 17 冻结面纪律）。

        用 ``-X importtime`` 之外的最直接手段：子进程里给 ``freegraph.persistence``
        装一个 **import blocker**（``sys.meta_path`` 抛 ``ImportError``），再
        import ``freegraph.contracts`` 并解析 ``Checkpointer`` 全部方法的注解。
        """
        code = """
import sys

class _BlockPersistence:
    def find_spec(self, name, path=None, target=None):
        if name == "freegraph.persistence" or name.startswith("freegraph.persistence."):
            raise ImportError(f"L4 blocked for test: {name}")
        return None

sys.meta_path.insert(0, _BlockPersistence())

import freegraph.contracts as contracts
from freegraph.contracts import Checkpointer
from typing import get_type_hints
import inspect

assert len(contracts.__all__) == 52, contracts.__all__  # ⚠️ 2026-12-18 B30F1 增量：50 → 52（+AsyncGraphRunStream / NodeCancelledError） · ⚠️ 2026-12-15 B27F1 增量：49 → 50（+ParentCommand 载体 1 · T035 追认） · ⚠️ 2026-12-13 B31F1 增量：38 → 49（+Store 载体 11） · ⚠️ 2026-12-12 B29F1 增量：31 → 38（+节点策略载体 7 · RetryPolicy/default_retry_on/CachePolicy/TracePolicy/omit_payload/NodeError/NodeTimeoutError）；此前 2026-12-11 B16F1 增量：30 → 31（+StateUpdate · Q2=A · T-1）
for name in contracts.__all__:
    getattr(contracts, name)
for attr_name, attr in vars(Checkpointer).items():
    if attr_name.startswith("_"):
        continue
    if callable(attr) and not isinstance(attr, property):
        hints = get_type_hints(attr)
        assert hints, attr_name
print("OK")
"""
        proc = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            cwd=str(repo_root),
            env={**os.environ, "PYTHONPATH": str(repo_root / "src")},
        )
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert "OK" in proc.stdout

    def test_shape_mirror_matches_l4_carrier_fields(self, repo_root: Path) -> None:
        """形状镜像与 L4 载体**恰同 3 字段**（B10F1 契约 §2 · 裁定 3 ·
        dataclass 字段序 ``snapshot`` / ``pending_writes`` / ``scheduler``）。

        ⚠️ L4 载体经 ``importlib`` **动态**导入（G2 内部 import 档扫
        ``tests/contracts/**`` 的 AST import ⇒ 直接 import 会被误判）。
        """
        import dataclasses
        import importlib

        from freegraph.contracts._checkpoint_tuple import CheckpointTupleShape

        CheckpointTuple = importlib.import_module(
            "freegraph.persistence"
        ).CheckpointTuple
        # 2026-12-21 增量（B14F1 · 裁定 19 · RED-19 修复）：镜像成员改**只读
        # ``@property``** 后 ``__annotations__`` 变空 ⇒ 字段获取改经 ``vars()``
        # 识别 property 成员（与 ``_protocol_methods`` 的 ``vars()`` 兜底路径
        # 同构 · research **D-35**）；下方断言**逐字保留**（强度不弱于原断言 ·
        # 宪法 v1.14.0 · K-19）。
        mirror_fields = {
            name
            for name, val in vars(CheckpointTupleShape).items()
            if isinstance(val, property)
        }
        carrier_fields = {
            f.name for f in dataclasses.fields(CheckpointTuple)
        }
        assert mirror_fields == carrier_fields == {
            "snapshot",
            "pending_writes",
            "scheduler",
        }
