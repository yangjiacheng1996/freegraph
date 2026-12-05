# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**通道纯净性**（属性集 · 规模口径 · 浅引用 · 零副作用）—— B5F1 的 US4。

本文件承载的判据：

* **公开属性集合恰为 4 项** + **实例槽位集合 ⊆ 4 项** + **实例无 ``__dict__``**
  —— SC-009 · FR-013 ① · 澄清轮 Q15 · 裁定 17 ①；
* **规模口径**（引用类型**白名单** + ``gc.get_referents`` **计数探针**）
  —— SC-022 · FR-013 ②③；
* **浅引用**（``channel.value is 传入对象``）—— SC-025 · FR-024；
* **不校验写入值类型** · **无同步原语** · **写入入口只有 ``update()``**
  —— SC-026 · SC-024 · FR-023；
* **导入无副作用**（``sys.modules`` 增量 / 环境变量读取 / 出站连接）——
  SC-005 · FR-015 —— ⚠️ **必须在子进程**断言（复用既有 ``run_in_subprocess``
  夹具 · 既有 conftest **零改动**）。

**增量注记（2026-12-06 · 通道面扩容 · T051）**：文末新增「按类注册表」段 ——
7 个新通道类的公开属性/槽位**加性**白名单（data-model §7.10 · SC-108）+ 钩子
缺省 no-op（SC-106）+ 新模块零依赖 AST/子进程门禁（SC-107 · FR-107）+ 导出面
9 新符号核对（SC-110）—— **既有断言一字未动**（拆分而不删 · 承接义务 ①）。

**契约权威**：``specs/b5f1-channels/contracts/channel-contract.md`` §6。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

from __future__ import annotations

import ast
import gc
import operator
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any, TypedDict

import pytest

from freegraph.runtime import (
    AnyValue,
    BinaryOperatorAggregate,
    Channel,
    DeltaChannel,
    EmptyChannelError,
    EphemeralValue,
    LastValue,
    LastValueAfterFinish,
    NamedBarrierValue,
    NamedBarrierValueAfterFinish,
    SchemaSpec,
    Topic,
    UntrackedValue,
    build_channels,
    parse_state_schema,
)

#: 通道实例**允许**持有的**私有槽**集合（**名字逐字冻结** · FR-013 ①）。
ALLOWED_SLOTS = frozenset({"_key", "_value_type", "_value", "_reducer"})

#: 通道**公开属性**集合（**恰为**四项 · FR-013 ① · 澄清轮 Q15）。
PUBLIC_PROPERTIES = frozenset({"key", "value_type", "value", "reducer"})


def _channels() -> tuple[Channel, ...]:
    """三类通道各一（覆盖型 / 归约型 / 路由型）。"""
    return (
        LastValue("k", int),
        BinaryOperatorAggregate("k", list, operator.add),
        EphemeralValue("k", str),
    )


def _public_properties(channel: Channel) -> set[str]:
    """收集通道的**公开属性**（沿 **MRO** · 裁定 17 ① · research D-17 实测）。

    ⚠️ ``type(ch).__dict__`` **只**含该类自身定义的属性 ⇒ 属性定义在基类
    ``Channel`` 上时取到的是**空集** ⇒ MUST 沿 MRO 收集。
    """
    return {
        name
        for klass in type(channel).__mro__
        for name, value in klass.__dict__.items()
        if isinstance(value, property)
    }


def _instance_slots(channel: Channel) -> set[str]:
    """收集通道实例的**槽位**（沿 MRO 收集各类的 ``__slots__``）。"""
    slots: set[str] = set()
    for klass in type(channel).__mro__:
        declared = klass.__dict__.get("__slots__", ())
        if isinstance(declared, str):
            slots.add(declared)
        else:
            slots.update(declared)
    return slots


# ── 公开属性集合与槽位（SC-009 · FR-013 ①）───────────────────────────────


@pytest.mark.parametrize("channel", _channels(), ids=lambda c: type(c).__name__)
def test_public_property_set_is_exactly_four(channel: Channel) -> None:
    """SC-009 ①：公开属性集合**恰为**四项。

    ⚠️ **2026-11-12 · 上游对齐 P2-a**：基类新增上游 ``BaseChannel`` 的三个同名属性
    （``typ`` / ``ValueType`` / ``UpdateType`` · ``langgraph/channels/base.py:22,28-38``）
    ⇒ 冻结面由**四项**扩为**七项**（**只增**）⇒ 本断言按新集合逐类核对
    （``EphemeralValue`` 另有上游同款的 ``guard`` · ``ephemeral_value.py:26``）。
    """
    expected = set(PUBLIC_PROPERTIES) | {"typ", "ValueType", "UpdateType"}
    if isinstance(channel, EphemeralValue):
        expected = expected | {"guard"}
    assert _public_properties(channel) == expected


@pytest.mark.parametrize("channel", _channels(), ids=lambda c: type(c).__name__)
def test_instance_slots_are_a_subset_of_the_four_slots(channel: Channel) -> None:
    """SC-009 ②：实例槽位集合 ⊆ {``_key``, ``_value_type``, ``_value``, ``_reducer``}。

    ⚠️ **2026-11-12 · 上游对齐 P2-a**：``EphemeralValue`` 增一个 ``_guard`` 槽
    （上游同款 · ``langgraph/channels/ephemeral_value.py:22-26``）⇒ 槽位集合**只增**一项。
    """
    allowed = set(ALLOWED_SLOTS) | {"_guard"}
    assert _instance_slots(channel) <= allowed


@pytest.mark.parametrize("channel", _channels(), ids=lambda c: type(c).__name__)
def test_channel_instances_have_no_dict(channel: Channel) -> None:
    """裁定 17 ①：子类**未**声明 ``__slots__ = ()`` ⇒ 实例**自带** ``__dict__``
    ⇒ MUST NOT 存在。"""
    assert not hasattr(channel, "__dict__")


@pytest.mark.parametrize("channel", _channels(), ids=lambda c: type(c).__name__)
def test_channel_rejects_arbitrary_attributes(channel: Channel) -> None:
    """FR-013 ①：通道**结构上**不可能持有 4 项之外的数据。"""
    with pytest.raises(AttributeError):
        channel.arbitrary = 42  # type: ignore[attr-defined]


# ── 规模口径（SC-022 · FR-013 ②③）────────────────────────────────────────


def _schema_with_keys(count: int) -> Any:
    """构造一份含 ``count`` 个 key 的 schema（每个 key 的类型为 ``int``）。"""
    return TypedDict(f"_S{count}", {f"k{index}": int for index in range(count)})


@pytest.mark.parametrize("count", [1, 1000], ids=["N=1", "N=1000"])
def test_channel_reference_count_does_not_grow_with_key_count(count: int) -> None:
    """SC-022 ②：``len(gc.get_referents(channel))`` 与 key 数**无关**。

    ⚠️ **辅助**判据（裁定 17 ③）—— 计数相等**不能**替代白名单。
    """
    spec = parse_state_schema(_schema_with_keys(count))
    channel = build_channels(spec)["k0"]
    reference_count = len(gc.get_referents(channel))
    other = build_channels(parse_state_schema(_schema_with_keys(1)))["k0"]
    assert reference_count == len(gc.get_referents(other))


@pytest.mark.parametrize("count", [1, 1000], ids=["N=1", "N=1000"])
def test_channel_holds_no_state_table_reference(count: int) -> None:
    """SC-022 ①（**主判据**）：引用类型**白名单** —— 通道的直接引用集合中
    MUST **不出现** ``dict`` / ``SchemaSpec`` / 其它 ``Channel`` 实例。"""
    spec = parse_state_schema(_schema_with_keys(count))
    channel = build_channels(spec)["k0"]
    violations = [
        type(referent).__name__
        for referent in gc.get_referents(channel)
        if isinstance(referent, (dict, Channel))
        or type(referent).__name__ == "SchemaSpec"
    ]
    assert violations == []


def test_schema_spec_is_not_reachable_from_the_channel() -> None:
    """SC-022 ①：通道**不持有**状态表（``SchemaSpec``）的引用。"""
    spec = parse_state_schema(_schema_with_keys(3))
    channel = build_channels(spec)["k0"]
    assert not any(
        isinstance(referent, SchemaSpec) for referent in gc.get_referents(channel)
    )


def test_channel_holds_no_other_channel_reference() -> None:
    """SC-022 ①：通道**不持有**其它 ``Channel`` 实例。"""
    channels = build_channels(parse_state_schema(_schema_with_keys(3)))
    for channel in channels.values():
        assert not any(
            isinstance(referent, Channel) for referent in gc.get_referents(channel)
        )


# ── 值的引用语义（SC-025 · FR-024）────────────────────────────────────────


class _Uncopyable:
    """持有**不可拷贝**成员的自定义类（SC-025 ③）。"""

    def __init__(self) -> None:
        self.payload = object()

    def __deepcopy__(self, memo: dict[int, Any]) -> "_Uncopyable":
        raise TypeError("this object refuses to be copied")


@pytest.mark.parametrize(
    ("channel", "payload"),
    [
        (LastValue("k", int), {"user": "data"}),
        (BinaryOperatorAggregate("k", object, lambda current, new: new), {"u": 1}),
        (EphemeralValue("k", str), {"user": "data"}),
    ],
    ids=["LastValue", "BinaryOperatorAggregate", "EphemeralValue"],
)
def test_channel_shallow_references_the_user_object(
    channel: Channel, payload: Any
) -> None:
    """SC-025 ①：写入后 ``channel.value is 传入对象``（**身份**判定）。"""
    channel.update([payload])
    assert channel.value is payload


def test_channel_does_not_deep_copy_the_user_object() -> None:
    """SC-025 ③：写入**不可拷贝**的对象 MUST **不抛错**（无深拷贝失败模式）。"""
    payload = _Uncopyable()
    channel = LastValue("k", object)
    channel.update([payload])
    assert channel.value is payload


def test_channel_does_not_validate_the_written_value_type() -> None:
    """SC-025 ④ / FR-024 ③：通道**不校验**写入值的类型。"""
    channel = LastValue("k", int)
    channel.update(["not-an-int"])
    assert channel.get() == "not-an-int"


def test_reduce_channel_holds_the_reducer_return_value_identity() -> None:
    """SC-025 ②：归约型通道持有的值 MUST 与**归约器的返回值**是同一对象。"""
    returned: list[Any] = []

    def reducer(current: Any, new: Any) -> Any:
        result = (current, new)
        returned.append(result)
        return result

    channel = BinaryOperatorAggregate("k", tuple, reducer)
    channel.update([("a",)])
    assert channel.value is returned[0]


# ── 写入入口与同步原语（SC-024 · FR-023）──────────────────────────────────


@pytest.mark.parametrize("channel", _channels(), ids=lambda c: type(c).__name__)
def test_write_entry_point_is_update_only(channel: Channel) -> None:
    """SC-024 ②：写入入口的条数 == **1**（且只能经由 ``update()``）。

    ⚠️ MUST NOT **求值**属性（``value`` 在无值时会抛错）⇒ 只看类字典里的
    **可调用项**（property 对象不算可调用项 —— 它是描述符）。
    """
    public: set[str] = set()
    for klass in type(channel).__mro__:
        for name, value in klass.__dict__.items():
            if name.startswith("_") or isinstance(value, property):
                continue
            if callable(value):
                public.add(name)
    assert "update" in public
    # ⚠️ **2026-11-12 · 上游对齐 P2-a**：新增上游 ``BaseChannel`` 的同名成员
    # （``langgraph/channels/base.py:40-120``）⇒ 公开可调用项集合相应扩展（**只增**）。
    assert not (
        public
        - {
            "update",
            "get",
            "is_available",
            "clear",
            "copy",
            "checkpoint",
            "from_checkpoint",
            "consume",
            "finish",
        }
    )


@pytest.mark.parametrize("channel", _channels(), ids=lambda c: type(c).__name__)
def test_channel_holds_no_synchronization_primitive(channel: Channel) -> None:
    """SC-024 ①：通道实例持有**锁 / 同步原语**的数量 == 0。"""
    forbidden = ("Lock", "RLock", "Condition", "Event", "Semaphore", "threading")
    for referent in gc.get_referents(channel):
        name = type(referent).__name__
        assert name not in forbidden
        assert "lock" not in name.lower()


# ── 导入副作用（SC-005 · FR-015 · I-19）───────────────────────────────────


def test_importing_freegraph_runtime_has_no_side_effects(
    run_in_subprocess: Callable[[str], dict[str, Any]]
) -> None:
    """SC-005：导入 ``freegraph.runtime`` ⇒ ``sys.modules`` 增量中**非标准库**
    条目数 == 0 · 环境变量读取次数 == 0 · 出站连接次数 == 0。

    ⚠️ MUST 在**子进程**执行（同进程已被 pytest 污染）。
    """
    result = run_in_subprocess(
        """
import json
import sys
before = set(sys.modules)
import freegraph.runtime
delta = sorted(
    name
    for name in set(sys.modules) - before
    if name.split(".")[0] not in set(sys.stdlib_module_names)
    and not name.startswith("freegraph")
)
print(json.dumps({"non_stdlib_delta": delta}))
"""
    )
    assert result["non_stdlib_delta"] == []
    assert result["env_reads"] == 0
    assert result["egress"] == 0

def test_channel_modules_reference_no_third_party_packages(
    run_in_subprocess: Callable[[str], dict[str, Any]]
) -> None:
    """SC-005：三类通道的实现对 ``langchain*`` / ``langsmith`` / ``langgraph*`` /
    ``pydantic`` / ``typing_extensions`` 的**引用数 == 0**。"""
    result = run_in_subprocess(
        """
import json
import sys
import freegraph.runtime
prefixes = ("langchain", "langgraph", "langsmith", "pydantic", "typing_extensions")
hits = sorted(
    name
    for name in sys.modules
    if any(name == prefix or name.startswith(prefix) for prefix in prefixes)
)
print(json.dumps({"third_party": hits}))
"""
    )
    assert result["third_party"] == []


# ── 增量 2026-12-06 · 新通道类按类注册表（SC-106 / SC-107 / SC-108 / SC-110 ·
#    data-model §7.10 · 承接义务 ① 加性扩展 —— 既有断言**一字未动**）────────

#: 7 个新通道类的实例 + **按类加性**公开属性 / 槽位注册表（data-model §7.10 ·
#: 基线 7 公开属性 = ``key`` / ``value_type`` / ``value`` / ``reducer`` / ``typ`` /
#: ``ValueType`` / ``UpdateType`` · 基线 4 槽 = ``ALLOWED_SLOTS``）。
_NEW_CLASS_REGISTRY: tuple[tuple[Channel, set[str], set[str]], ...] = (
    (LastValueAfterFinish("rk", int), {"finished"}, {"_finished"}),
    (NamedBarrierValue("bk", str, {"a"}), {"names", "seen"}, {"_names", "_seen"}),
    (
        NamedBarrierValueAfterFinish("bk2", str, {"a"}),
        {"names", "seen", "finished"},
        {"_names", "_seen", "_finished"},
    ),
    (AnyValue("ak", int), set(), set()),
    (UntrackedValue("uk", int), {"guard"}, {"_guard"}),
    (Topic("tk", int), {"values", "accumulate"}, {"_values", "_accumulate"}),
    (DeltaChannel("dk", list, lambda state, writes: state), {"snapshot_frequency"}, {"_snapshot_frequency"}),
)

_NEW_MODULE_PATHS = (
    "src/freegraph/runtime/overwrite.py",
    "src/freegraph/runtime/defer_channels.py",
    "src/freegraph/runtime/optional_channels.py",
)


def _new_channels() -> list[Channel]:
    return [instance for instance, _, _ in _NEW_CLASS_REGISTRY]


@pytest.mark.parametrize(
    ("channel", "extra_properties", "_"),
    _NEW_CLASS_REGISTRY,
    ids=lambda value: getattr(value, "__name__", type(value).__name__),
)
def test_new_class_public_property_registry(
    channel: Channel, extra_properties: set[str], _: set[str]
) -> None:
    """SC-108：新类公开属性集合 = 基线 7 项 + **按类加性项**（§7.10 ·
    ``EphemeralValue.guard`` 先例形态 :96-99）—— **既有三类的断言不变**。"""
    expected = set(PUBLIC_PROPERTIES) | {"typ", "ValueType", "UpdateType"} | extra_properties
    assert _public_properties(channel) == expected


@pytest.mark.parametrize(
    ("channel", "_", "extra_slots"),
    _NEW_CLASS_REGISTRY,
    ids=lambda value: getattr(value, "__name__", type(value).__name__),
)
def test_new_class_instance_slot_registry(
    channel: Channel, _: set[str], extra_slots: set[str]
) -> None:
    """SC-108：新类实例槽位 = 基线 4 槽 + **按类加性槽**（§7.10）。"""
    assert _instance_slots(channel) == set(ALLOWED_SLOTS) | extra_slots


@pytest.mark.parametrize(
    "channel", _new_channels(), ids=lambda c: type(c).__name__
)
def test_new_class_instances_have_no_dict(channel: Channel) -> None:
    """SC-108 / 裁定 17 ①：新类实例 MUST 无 ``__dict__``（``__slots__`` 声明齐）。"""
    assert not hasattr(channel, "__dict__")


@pytest.mark.parametrize(
    "channel", _new_channels(), ids=lambda c: type(c).__name__
)
def test_new_class_rejects_arbitrary_attributes(channel: Channel) -> None:
    """SC-108：新类**结构上**不可能持有注册表之外的数据。"""
    with pytest.raises(AttributeError):
        channel.arbitrary = 42  # type: ignore[attr-defined]


@pytest.mark.parametrize(
    "channel", _new_channels(), ids=lambda c: type(c).__name__
)
def test_new_class_write_entry_point_is_update_only(channel: Channel) -> None:
    """SC-106 / SC-024：新类的公开可调用项 ⊆ 既有 9 项集合（**零新增方法名** ·
    钩子 ``consume`` / ``finish`` 已在该集合 · I-20）。"""
    public: set[str] = set()
    for klass in type(channel).__mro__:
        for name, value in klass.__dict__.items():
            if name.startswith("_") or isinstance(value, property):
                continue
            if callable(value):
                public.add(name)
    assert "update" in public
    assert not public - {
        "update",
        "get",
        "is_available",
        "clear",
        "copy",
        "checkpoint",
        "from_checkpoint",
        "consume",
        "finish",
    }


def test_hook_defaults_are_noop_for_existing_and_custom_channels() -> None:
    """SC-106（FR-106 · I-29）：钩子 **additive** —— 既有三类的 ``consume()`` /
    ``finish()`` 仍是 ABC 缺省（no-op 返假 · 既有可观察行为**零改动**）·
    第三方自定义通道（未覆写钩子）继承缺省。"""
    for channel in _channels():
        assert channel.consume() is False
        assert channel.finish() is False

    class _CustomChannel(Channel):
        """只依赖抽象面的第三方自定义通道（SC-017 可替换性同族）。"""

        def update(self, values: Any) -> bool:
            return False

        def get(self) -> Any:
            raise EmptyChannelError("k")

        def is_available(self) -> bool:
            return False

        def from_checkpoint(self, checkpoint: Any) -> "Channel":
            return type(self)("k", int)

    custom = _CustomChannel("k", int)
    assert custom.consume() is False
    assert custom.finish() is False


def test_new_modules_have_no_third_party_imports() -> None:
    """SC-107（FR-107 · B4F1 FR-106 同口径）：3 个新模块的 **AST 第三方 import
    数 == 0**（只标准库 + freegraph 包内相对导入）。"""
    repo_root = Path(__file__).resolve().parents[2]
    forbidden = ("langchain", "langgraph", "langsmith", "pydantic", "typing_extensions")
    stdlib = set(sys.stdlib_module_names)
    offenders: list[str] = []
    for relative_path in _NEW_MODULE_PATHS:
        path = repo_root / relative_path
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:  # 相对导入 = 包内（freegraph.runtime.*）
                    continue
                names = [node.module or ""]
            for name in names:
                root = name.split(".")[0]
                if root in forbidden or (root not in stdlib and not root == "freegraph"):
                    offenders.append(f"{relative_path}: {name}")
    assert offenders == []


def test_new_modules_import_without_side_effects(
    run_in_subprocess: Callable[[str], dict[str, Any]],
) -> None:
    """SC-107：子进程直接导入 3 个新模块 ⇒ ``sys.modules`` 增量非标准库 == 0 ·
    环境变量读取 == 0 · 出站 == 0（复用既有夹具）。"""
    result = run_in_subprocess(
        """
import json
import sys
before = set(sys.modules)
import freegraph.runtime.overwrite
import freegraph.runtime.defer_channels
import freegraph.runtime.optional_channels
delta = sorted(
    name
    for name in set(sys.modules) - before
    if name.split(".")[0] not in set(sys.stdlib_module_names)
    and not name.startswith("freegraph")
)
print(json.dumps({"non_stdlib_delta": delta}))
"""
    )
    assert result["non_stdlib_delta"] == []
    assert result["env_reads"] == 0
    assert result["egress"] == 0


def test_export_surface_contains_the_nine_new_symbols() -> None:
    """SC-110 核对：9 个新符号在 ``freegraph.runtime.__all__``（**计数**断言由
    ``_runtime_export_manifest.py`` 集合清单与 ``test_invoke_full_state`` 单一
    事实源钉住 —— 本条**不**重复钉计数 · 防三处漂移）。"""
    import freegraph.runtime as runtime_module

    expected = {
        "LastValueAfterFinish",
        "NamedBarrierValue",
        "NamedBarrierValueAfterFinish",
        "AnyValue",
        "UntrackedValue",
        "Topic",
        "DeltaChannel",
        "Overwrite",
        "InvalidUpdateValueError",
    }
    assert expected <= set(runtime_module.__all__)
