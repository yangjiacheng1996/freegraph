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
}

STORE_METHODS = {
    "get",
    "search",
    "put",
    "delete",
    "list_namespaces",
    "batch",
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

#: ``CompiledGraph`` 的方法集（**6 个**）——``data-model.md`` §2.5。
COMPILED_GRAPH_METHODS = {
    "invoke",
    "stream",
    "get_graph",
    "get_state",
    "get_state_history",
    "update_state",
}


class TestCompiledGraph:
    """US5 · 编译产物能力面 —— 恰 6 个方法、返回类别逐条冻结。"""

    def test_method_set_is_exactly_six(self) -> None:
        """方法集 MUST **集合恰为**那 6 个（不判顺序）。"""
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
    """US5 · SC-004 · 静态类型检查（mypy）——**可选**开发期工具。"""

    def test_mypy_strict_accepts_the_fixture(self, repo_root: Path) -> None:
        """``mypy --strict`` MUST 对夹具**无错**。

        **前提**：夹具方法已按协议签名**写全类型注解**（``--strict`` 的
        ``disallow_untyped_defs`` 会把漏注解直接判错）。

        **mypy 缺失时该用例 ``skip``**（MUST NOT 失败）——mypy 是**开发期工具**
        且 ``freegraph`` 未安装 ⇒ 该判据不可执行。
        """
        if importlib.util.find_spec("mypy") is None:
            pytest.skip(
                "mypy 是**开发期工具**且 `freegraph` 未安装 ⇒ 该判据不可执行"
                "（本机未装 mypy；SC-004 的静态类型检查用例据此 skip，"
                "兜底的注解结构断言仍会跑）"
            )
        env = {**os.environ, "MYPYPATH": str(repo_root / "src")}
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "mypy",
                "--strict",
                str(repo_root / "tests" / "contracts" / "fixtures" / "external_impl.py"),
            ],
            env=env,
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert proc.returncode == 0, (
            f"mypy --strict 对夹具报错：\n{proc.stdout}\n{proc.stderr}"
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
    def test_no_async_members(self, proto: type) -> None:
        """SC-022 / SC-023：三协议的 **async 成员数 == 0**（FR-201 · async 归 B30F1）。"""
        async_members: list[str] = []
        for name in _protocol_methods(proto):
            attr = inspect.getattr_static(proto, name)
            func = attr.fget if isinstance(attr, property) else attr
            if inspect.iscoroutinefunction(func):
                async_members.append(name)
        assert async_members == [], (
            f"{proto.__name__} MUST NOT 含 async 成员（FR-201 · async 签名归 B30F1）："
            f"{async_members}"
        )

    def test_store_batch_first_param_is_ops(self) -> None:
        """SC-023：``Store.batch`` 首参名 == ``ops``（逐字对齐上游 :733）。"""
        params = list(inspect.signature(Store.batch).parameters.values())
        assert params[0].name == "self"
        assert params[1].name == "ops", (
            "batch 的首参名 MUST 为 ops（上游 BaseStore.batch(ops) · spec FR-203）"
        )
