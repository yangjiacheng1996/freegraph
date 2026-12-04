# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**非 TypedDict schema 增量测试** —— B4F1 增量（2026-12-05 · T062–T066）。

覆盖 spec 增量节（FR-101…FR-108 · SC-101…SC-108 · 裁定 Q1–Q7）与
``contracts/binary-criterion.md`` **§7 判定表 C**（C-1…C-7）。

**独立文件的理由**（与 ``test_typed_dict_variants.py`` 同构）：

* pydantic 在**测试函数内** ``importorskip`` ⇒ 不影响收集期；
* 与 ``test_parse_contract.py`` 的 ``sys.modules`` 零增量断言（T048 纪律）
  **物理隔离** ⇒ 新形态测试不混入既有文件。

**依赖纪律**（research D-18 · 宪法 v1.7.0 / v1.17.0）：``pydantic`` **不写进**
``pyproject.toml`` 的任何一处声明；未安装 ⇒ ``skip``（**skip ≠ pass** ⇒
记入 ``harness/verification/B4F1/manual-verification.md`` 的「遗留问题」节）。

**签名头**（宪法原则 X）：本文件带署名头且模块 docstring 是首个语句。
"""

import ast
import json
import operator
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, NotRequired, Required, TypedDict

import pytest

from freegraph.contracts import FreegraphError
from freegraph.runtime import InvalidSchemaError, parse_state_schema
from freegraph.runtime.channel import _strip_type_wrappers

REPO_ROOT = Path(__file__).resolve().parents[2]


# ── schema 夹具（判定表 §7 的 C-1 / C-2 / C-3 / C-4 输入形态）──────────────


class TDState(TypedDict):
    """TypedDict 同构类（C-1 · 回归锚 · 与 ``target.py:59-61`` 同形）。"""

    messages: Annotated[list, operator.add]
    n: NotRequired[int]


@dataclass
class DCState:
    """dataclass schema（C-2 · FR-101 ② · 上游 ``state.py:1737`` 同款）。"""

    messages: Annotated[list, operator.add]  # 无默认值 ⇒ required（FR-108）
    n: int = 0  # 有默认值 ⇒ 可选（FR-108）


class PlainAnnotated:
    """普通注解类（P3 通用判据「是类 + 有 ``__annotations__``」· 上游同款）。"""

    messages: Annotated[list, operator.add]
    n: int


class NoAnnotation:
    """无注解的类（3.10+ 上 ``__annotations__ == {}`` · C-4 · Q6 = A）。"""


def _pydantic_model() -> type:
    """pydantic 模型（C-3 · FR-101 ③）—— ``importorskip`` 在**函数内**（D-18）。"""
    pydantic = pytest.importorskip("pydantic")

    class PMState(pydantic.BaseModel):
        messages: Annotated[list, operator.add]
        n: int = 0

    return PMState


# ── T062 · 三形态接受（FR-101 / SC-101 · 判定表 C-1/C-2/C-3）──────────────


def test_typeddict_form_accepted() -> None:
    """C-1 回归锚：TypedDict 形态照常接受、归约器身份判定成立。"""
    spec = parse_state_schema(TDState)
    assert set(spec.keys) == {"messages", "n"}
    assert spec.channels["messages"].reducer is operator.add
    assert spec.channels["messages"].has_reducer is True


def test_dataclass_form_accepted() -> None:
    """C-2：dataclass 被接受 ⇒ 2 条通道 · 归约器**身份**判定 · 语义标记正确。"""
    spec = parse_state_schema(DCState)
    assert spec.keys == ("messages", "n")
    messages = spec.channels["messages"]
    assert messages.reducer is operator.add  # 身份判定（SC-001 同口径）
    assert messages.has_reducer is True
    assert messages.semantics == "reduce"
    assert spec.channels["n"].reducer is None
    assert spec.channels["n"].semantics == "overwrite"


def test_pydantic_form_accepted() -> None:
    """C-3：pydantic 模型（鸭子 · 零 import）被接受 ⇒ 与 dataclass 同款断言。"""
    spec = parse_state_schema(_pydantic_model())
    assert spec.keys == ("messages", "n")
    messages = spec.channels["messages"]
    assert messages.reducer is operator.add
    assert messages.has_reducer is True
    assert messages.semantics == "reduce"
    assert spec.channels["n"].semantics == "overwrite"


def test_plain_annotated_class_accepted_and_not_wrongly_rejected() -> None:
    """SC-101：普通注解类被接受；dataclass / pydantic **不被误拒**
    （误拒即抛 ``not_a_state_schema`` ⇒ 上面两例不抛 == 误拒次数 0）。"""
    spec = parse_state_schema(PlainAnnotated)
    assert spec.keys == ("messages", "n")
    assert spec.channels["messages"].reducer is operator.add


# ── T063 · required 推导（FR-108 / SC-108 · 判定表 C-7 · D-17）────────────
#
# ⚠️ T067 修复前：dataclass / pydantic 的「无默认值 ⇒ True」两例 **MUST 红**
#（现状恒 False · research D-17 实测缺陷）。


def test_dataclass_required_no_default_is_true() -> None:
    """FR-108 ①：dataclass **无默认值**字段 ⇒ ``required is True``。"""
    spec = parse_state_schema(DCState)
    assert spec.channels["messages"].required is True


def test_dataclass_required_with_default_is_false() -> None:
    """FR-108 ①：dataclass **有默认值**字段 ⇒ ``required is False``。"""
    spec = parse_state_schema(DCState)
    assert spec.channels["n"].required is False


def test_pydantic_required_matches_own_semantics() -> None:
    """FR-108 ①：pydantic 字段的 required 与其自身语义同构（鸭子探测）。"""
    spec = parse_state_schema(_pydantic_model())
    assert spec.channels["messages"].required is True
    assert spec.channels["n"].required is False


def test_plain_class_all_fields_required() -> None:
    """FR-108 ①：普通注解类 ⇒ 全必选（现状口径 · D-17 ③）。"""
    spec = parse_state_schema(PlainAnnotated)
    assert all(channel.required is True for channel in spec.channels.values())


def test_typeddict_required_branch_unchanged() -> None:
    """FR-108 ①：TypedDict 分支口径**不变**（照抄 ``__required_keys__`` · FR-021 ③）。"""
    spec = parse_state_schema(TDState)
    assert spec.channels["messages"].required is True
    assert spec.channels["n"].required is False


# ── T064 · 无注解类 0 通道 + 非类拒绝（Q6 = A / SC-102 · C-4/C-5）─────────


def test_no_annotation_class_yields_zero_channels() -> None:
    """C-4（SAME）：无注解的类 ⇒ **0 条**通道（与上游 ``_get_channels`` 实测同款）。"""
    spec = parse_state_schema(NoAnnotation)
    assert spec.keys == ()
    assert len(spec.channels) == 0


@pytest.mark.parametrize(
    "bad",
    [object(), {}, {"a": 1}, DCState(messages=[]), PlainAnnotated()],
    ids=["object", "empty-dict", "dict-alias", "dataclass-instance", "class-instance"],
)
def test_non_class_objects_rejected_with_state_schema_reason(bad: object) -> None:
    """C-5（STRICTER · 登记）：非类对象 ⇒ 显式拒绝（上游对同类输入给单
    ``__root__`` 通道 · 本版沿用 P3 的刻意收紧 · Q6 = A）。"""
    with pytest.raises(InvalidSchemaError) as excinfo:
        parse_state_schema(bad)
    assert excinfo.value.reason == "not_a_state_schema"
    assert excinfo.value.key is None


def test_rejection_catchable_via_base_classes() -> None:
    """FR-007 ⑤（裁定 2 / 14）：基类捕获路径对新增拒绝形态同样有效。"""
    with pytest.raises(FreegraphError):
        parse_state_schema(object())
    with pytest.raises(ValueError):
        parse_state_schema(object())


# ── T065 · 两层剥离（Q7 = A / SC-103 · C-6）───────────────────────────────


def test_parse_layer_strips_top_requiredness_keeps_annotated() -> None:
    """解析层（上游 ``state.py:1853-1858,1871`` 同款）：只剥**顶层**
    ``Required`` / ``NotRequired`` · ``value_type`` = **原始注解**（保留
    ``Annotated`` · P3 现状）· 归约器照常被检出。"""

    class S(TypedDict):
        a: Required[Annotated[list, operator.add]]

    spec = parse_state_schema(S)
    value_type = spec.channels["a"].value_type
    assert getattr(value_type, "__metadata__", None) is not None  # Annotated 保留
    assert value_type.__origin__ is list
    assert spec.channels["a"].reducer is operator.add


def test_parse_layer_keeps_inner_required_in_value_type() -> None:
    """解析层：顶层是 ``Annotated``（非 ``Required``）⇒ **不剥** ⇒ 内层
    ``Required`` 保留在原始注解里（DR-9 关闭口径 · 空值推导在通道层剥净）。"""

    class S(TypedDict):
        a: Annotated[Required[list], operator.add]

    spec = parse_state_schema(S)
    assert spec.channels["a"].reducer is operator.add
    assert spec.channels["a"].value_type.__origin__ == Required[list]


@pytest.mark.parametrize(
    ("wrapped", "expected"),
    [
        (Required[Annotated[list, operator.add]], list),
        (Annotated[Required[list], operator.add], list),
        (NotRequired[list[int]], list),
    ],
    ids=["required-annotated", "annotated-required", "notrequired-generic"],
)
def test_channel_layer_strips_to_fixed_point(wrapped: object, expected: object) -> None:
    """通道层（上游 ``binop.py:22-30`` ``_strip_extras`` 同款 · Q7 = A）：
    空值推导的剥净**递归至不动点**（泛型别名亦剥 · 仅通道层内部）。"""
    assert _strip_type_wrappers(wrapped) is expected


# ── T066 · 零 pydantic import 门禁（FR-106 / SC-106 · 契约 §7.6）──────────


def test_runtime_src_has_no_pydantic_import() -> None:
    """FR-106 ①（AST 断言 · 与 G2 同口径 · 不新增门禁编号）：
    ``src/freegraph/runtime/**`` 中 import ``pydantic`` 的节点数 == 0。"""
    runtime_dir = REPO_ROOT / "src" / "freegraph" / "runtime"
    offenders: list[str] = []
    for path in sorted(runtime_dir.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""]
            else:
                continue
            for name in names:
                if name == "pydantic" or name.startswith("pydantic."):
                    offenders.append(f"{path.name}: {name}")
    assert offenders == []


def test_parsing_pydantic_schema_adds_no_pydantic_modules() -> None:
    """FR-106 ②（**子进程**断言）：解析 pydantic 模型 schema 前后，
    ``sys.modules`` 增量中 ``pydantic*`` 条目数 == 0。

    ⚠️ **未用 T003 的 ``run_in_subprocess`` 夹具**（2026-12-05 实施轮实测）：
    该夹具前置脚本把 ``os.environ.get`` 遮蔽为 ``(self, key, default)`` 签名，
    与 pydantic 的惰性导入链（``zoneinfo → sysconfig → environ.get(k, d)``）
    **不兼容**（实测 ``TypeError: string indices must be integers``）⇒ 本用例
    改用**独立最小 subprocess**（只断言 ``sys.modules`` 增量 · 口径不变 ·
    SC-106 的字面判据）。conftest **零改动**（其余 feature 依赖该夹具）。

    ⚠️ 未安装 pydantic ⇒ ``skip``（**skip ≠ pass** · D-18 ⇒ 记入人工验证记录）。
    """
    pytest.importorskip("pydantic")
    source = """
import json
import operator
from typing import Annotated

import pydantic

from freegraph.runtime import parse_state_schema


class PM(pydantic.BaseModel):
    messages: Annotated[list, operator.add]


before = set(sys.modules)
parse_state_schema(PM)
delta = set(sys.modules) - before
pydantic_added = sorted(
    name for name in delta
    if name == "pydantic" or name.startswith("pydantic.")
)
print(json.dumps({"pydantic_added": pydantic_added}))
"""
    import os
    import subprocess
    import sys

    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [str(REPO_ROOT / "src")]
        + [entry for entry in sys.path if entry and os.path.isdir(entry)]
    )
    completed = subprocess.run(
        [sys.executable, "-c", "import sys, json\n" + source],
        capture_output=True,
        text=True,
        env=env,
        timeout=120,
    )
    assert completed.returncode == 0, completed.stderr
    payload = json.loads(completed.stdout.strip().splitlines()[-1])
    assert payload["pydantic_added"] == []


def test_pyproject_declares_no_pydantic_anywhere() -> None:
    """FR-106 ③（TOML 取样 · 同 SC-004 口径 · MUST NOT 全文扫描）：
    ``dependencies`` / ``[project.optional-dependencies]`` /
    ``[dependency-groups]`` **三处** ``pydantic`` 出现次数 == 0。"""
    data = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = data.get("project", {})
    declarations: list[str] = list(project.get("dependencies", []))
    for items in project.get("optional-dependencies", {}).values():
        declarations.extend(str(item) for item in items)
    for items in data.get("dependency-groups", {}).values():
        declarations.extend(str(item) for item in items)
    offenders = [
        dep
        for dep in declarations
        if dep.split("[")[0].split(";")[0].strip().lower().startswith("pydantic")
    ]
    assert offenders == []
