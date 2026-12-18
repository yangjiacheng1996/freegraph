# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B14F1 增量（2026-12-07）· DeltaChannel 回放原语 + ``_DeltaSnapshot`` 载体
（T108 · FR-113 / FR-114 · SC-109 · 裁定 16 ②③）。

判据：

* ① 回放原语的重建值 == 逐条归约的结果（**批式不变性**）；
* ② ``Overwrite`` 后的写入才参与归约（**三形态**识别 · 上游
   ``channels/binop.py:31-51`` 逐字）；
* ③ 空 ``writes`` ⇒ 返回基值不改；
* ④ ``_DeltaSnapshot`` 字段数 == 1 · 不进任何 ``__all__`` · 可 JSON 序列化。
"""

from __future__ import annotations

import dataclasses
import importlib
import json
import operator

from freegraph.contracts._delta import _DeltaSnapshot
from freegraph.persistence._delta_replay import _replay_writes, _get_overwrite
from freegraph.runtime.overwrite import Overwrite

_EMPTY = list


def _w(*values):
    return [(f"n{i}", "c", v) for i, v in enumerate(values)]


def _fold(base, values):
    """逐条归约（每步 ``reducer(acc, [v])``）——批式不变性的对照物。"""
    acc = base
    for v in values:
        acc = operator.add(acc, [v])
    return acc


# ── ① 批式不变性 ──────────────────────────────────────────────────────


def test_replay_batch_invariance() -> None:
    """重建值 == 逐条归约的结果（reducer 契约 = ``reducer(base, list(values))``
    批式一次调用 · freegraph ``DeltaChannel.update`` 同款 · ``operator.add`` 基线）。"""
    values = (2, 3, 4)
    writes = _w(*values)
    base = [1]
    replayed = _replay_writes(writes, operator.add, base=base, empty=_EMPTY)
    assert replayed == _fold(base, values) == [1, 2, 3, 4]


def test_replay_empty_writes_returns_base_unchanged() -> None:
    """③ 空 ``writes`` ⇒ 返回基值不改（不触 reducer）。"""
    base = [1]

    def boom(*args):
        raise AssertionError("reducer MUST NOT be called for empty writes")

    assert _replay_writes([], boom, base=base, empty=_EMPTY) is base


# ── ② Overwrite 重置点（三形态） ─────────────────────────────────────


def test_replay_overwrite_dataclass_form() -> None:
    """形态 ①：dataclass 实例（L2 ``Overwrite``）作重置点——只回放到其后的写入。"""
    writes = _w(2, Overwrite([9]), 4)
    replayed = _replay_writes(writes, operator.add, base=[1], empty=_EMPTY)
    assert replayed == [9, 4], "重置点之前的写入（2）与旧基值（[1]）MUST 被丢弃"


def test_replay_overwrite_dict_forms() -> None:
    """形态 ②（单键 dict）与形态 ③（JSON 剥型 dict）同款语义。"""
    writes_sentinel = _w(2, {"__overwrite__": [9]}, 4)
    assert (
        _replay_writes(writes_sentinel, operator.add, base=[1], empty=_EMPTY)
        == [9, 4]
    )
    writes_erased = _w(2, {"value": [9], "type": "__overwrite__"}, 4)
    assert (
        _replay_writes(writes_erased, operator.add, base=[1], empty=_EMPTY)
        == [9, 4]
    )


def test_replay_overwrite_none_value_uses_empty_factory() -> None:
    """``Overwrite(None)`` ⇒ 以 ``empty()`` 作新基值（上游 ``self.typ()`` 对位）。"""
    writes = _w(2, Overwrite(None), 4)
    replayed = _replay_writes(writes, operator.add, base=[1], empty=_EMPTY)
    assert replayed == [4], "None 重置 ⇒ 全新空基值（每次 ``empty()`` · 无共享）"


def test_replay_last_overwrite_wins() -> None:
    """多个 ``Overwrite`` ⇒ **最后一个**作重置点（上游 ``for i, v`` 顺序同款）。"""
    writes = _w(Overwrite([7]), 8, Overwrite([9]), 10)
    replayed = _replay_writes(writes, operator.add, base=[1], empty=_EMPTY)
    assert replayed == [9, 10]


def test_get_overwrite_three_forms_recognition() -> None:
    """识别函数三形态 + 非 Overwrite 判假（上游 ``binop.py:31-51`` 逐字）。"""
    assert _get_overwrite(Overwrite([1])) == (True, [1])
    assert _get_overwrite({"__overwrite__": [1]}) == (True, [1])
    assert _get_overwrite({"value": [1], "type": "__overwrite__"}) == (True, [1])
    assert _get_overwrite([1]) == (False, None)
    assert _get_overwrite({"other": 1}) == (False, None)


# ── ④ _DeltaSnapshot 载体 ────────────────────────────────────────────


def test_delta_snapshot_single_frozen_field() -> None:
    """``_DeltaSnapshot``：单字段冻结数据类（恰 1 个字段 ``value``）。"""
    fields = dataclasses.fields(_DeltaSnapshot)
    assert [f.name for f in fields] == ["value"]
    snap = _DeltaSnapshot(value={"a": 1})
    assert snap.value == {"a": 1}
    try:
        snap.value = {"b": 2}  # type: ignore[misc]
    except dataclasses.FrozenInstanceError:
        pass
    else:
        raise AssertionError("_DeltaSnapshot MUST 是 frozen")


def test_delta_snapshot_not_in_any_all() -> None:
    """不进任何 ``__all__``（``contracts`` 29 · ``persistence`` · 顶层门面）。

    ⚠️ 2026-12-09 B7F3 增量基线更新：contracts 27 → 29（+``Runtime`` /
    ``ExecutionInfo`` · 裁定 20 ① · DD-13 · 只增不改）。
    """
    import freegraph
    import freegraph.contracts as contracts
    import freegraph.persistence as persistence

    assert "_DeltaSnapshot" not in getattr(contracts, "__all__", ())
    assert "_DeltaSnapshot" not in getattr(persistence, "__all__", ())
    assert "_DeltaSnapshot" not in getattr(freegraph, "__all__", ())
    # ⚠️ 2026-12-10 B8F2 增量基线更新：29 → 30（+GraphRunStream · 裁定 14 · T-8）
    # ⚠️ 2026-12-11 B16F1 增量基线更新：30 → 31（+StateUpdate · Q2=A / T-1）
    assert len(contracts.__all__) == 52  # ⚠️ 2026-12-18 B30F1 增量：50 → 52 · ⚠️ 2026-12-15 B27F1 增量：49 → 50（+ParentCommand 载体 1 · T035 追认） · ⚠️ 2026-12-13 B31F1 增量：38 → 49（+Store 载体 11） · ⚠️ 2026-12-12 B29F1 增量：31 → 38（节点策略载体 7）


def test_delta_snapshot_json_serializable() -> None:
    """纯数据：可 JSON 序列化（C19 ③ · I-24）。"""
    snap = _DeltaSnapshot(value={"messages": [{"role": "user"}], "n": 1})
    payload = json.loads(json.dumps(dataclasses.asdict(snap)))
    assert payload == {"value": {"messages": [{"role": "user"}], "n": 1}}


def test_delta_replay_module_has_no_l2_runtime_import() -> None:
    """回放原语模块的**运行期** import 零 L2 / 零第三方（G25 · FR-114）。

    AST 扫描 ``_delta_replay.py``：import 根只允许标准库 + ``freegraph`` 内
    L1 合规目标（本模块实际零 freegraph import）。
    """
    import ast
    from pathlib import Path

    source = (
        Path(__file__).resolve().parents[2]
        / "src"
        / "freegraph"
        / "persistence"
        / "_delta_replay.py"
    ).read_text(encoding="utf-8")
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots = {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                continue
            roots = {(node.module or "").split(".")[0]}
        else:
            continue
        assert roots <= set(__import__("sys").stdlib_module_names), roots
