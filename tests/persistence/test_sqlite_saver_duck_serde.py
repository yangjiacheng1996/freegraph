# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B15F1 增量（2026-12-20）· 通用 duck-typed 持久化序列化行为套件。

规范性来源：``specs/b15f1-sqlite-saver-state-history/spec.md`` 增量节
（裁定 20…25 · FR-118…FR-128 · SC-113…SC-121）+ ``research.md`` §6（D-28…D-32）。

* 一、``TypeCodec`` 校验 + ``with_registered_types`` 语义（T113 · SC-118）；
* 二、零依赖替身往返（values / metadata / pending writes · SC-114）；
* 三、解析顺序（显式函数优先 · 鸭子回退 · SC-115）；
* 四、未登记零写入 + 受控反序列化（SC-116 / SC-117）；
* 五、``type_id`` 显式覆盖（L-6）+ async 继承（SC-119）；
* 六、真实 pydantic v2（``importorskip`` · 函数体内 · SC-114 / SC-120）。

**依赖纪律**：主判据全部用**零依赖替身**（不 import pydantic）；真实 pydantic 用例
在**测试函数体内** ``pytest.importorskip("pydantic")``（沿 ``test_schema_parse.py:453``
先例 · MUST NOT 写进 ``pyproject``）。
"""

from __future__ import annotations

import sqlite3
from typing import Any

import pytest

from freegraph.contracts import RunConfig
from freegraph.contracts.types import Interrupt
from freegraph.persistence import AsyncSqliteSaver, SqliteSaver, TypeCodec
from freegraph.persistence import _json


# ── 零依赖替身（主判据 · 不 import pydantic）──────────────────────────────


class Money:
    """``to_jsonable`` / ``from_jsonable`` 鸭子替身。"""

    def __init__(self, cents: int = 0) -> None:
        self.cents = cents

    def to_jsonable(self) -> dict[str, Any]:
        return {"cents": self.cents}

    @classmethod
    def from_jsonable(cls, data: dict[str, Any]) -> "Money":
        return cls(data["cents"])

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Money) and other.cents == self.cents


class PydanticLike:
    """pydantic v2 形态替身（仅 ``model_dump(mode=...)`` / ``model_validate``）。"""

    def __init__(self, **fields: Any) -> None:
        self.__dict__.update(fields)

    def model_dump(self, mode: str = "python") -> dict[str, Any]:
        return dict(self.__dict__)

    @classmethod
    def model_validate(cls, data: dict[str, Any]) -> "PydanticLike":
        return cls(**data)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, PydanticLike) and other.__dict__ == self.__dict__


class Explicit:
    """显式 encoder / decoder 替身（无鸭子方法）。"""

    def __init__(self, value: int = 0) -> None:
        self.value = value

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Explicit) and other.value == self.value


EXPLICIT_CODEC = TypeCodec(
    Explicit,
    encoder=lambda e: {"value": e.value},
    decoder=lambda d: Explicit(d["value"]),
)


# ── 夹具 helper（沿 test_sqlite_saver_thirteen.py 风格）──────────────────


def _saver() -> SqliteSaver:
    return SqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))


def _row_counts(saver: SqliteSaver) -> tuple[int, int]:
    saver._ensure_setup()
    cursor = saver.conn.cursor()
    try:
        checkpoints = cursor.execute("SELECT COUNT(*) FROM checkpoints").fetchone()[0]
        writes = cursor.execute("SELECT COUNT(*) FROM writes").fetchone()[0]
    finally:
        cursor.close()
    return int(checkpoints), int(writes)


def _cfg(thread: str, checkpoint_id: str | None = None) -> RunConfig:
    configurable: dict[str, Any] = {}
    if checkpoint_id is not None:
        configurable["checkpoint_id"] = checkpoint_id
    return RunConfig(thread_id=thread, configurable=configurable)


# ══ 一、TypeCodec 校验 + with_registered_types 语义（SC-118）══════════════


def test_type_codec_validation() -> None:
    """① 字段校验（research D-29）：种类错误 ⇒ TypeError · 值错误 ⇒ ValueError。"""
    with pytest.raises(TypeError):
        TypeCodec("not-a-type")  # cls 非 type
    with pytest.raises(TypeError):
        TypeCodec(Money, encoder="not-callable")
    with pytest.raises(TypeError):
        TypeCodec(Money, decoder=42)
    with pytest.raises(ValueError):
        TypeCodec(Money, type_id="")  # 空串
    with pytest.raises(ValueError):
        TypeCodec(Money, type_id=123)  # 非 str
    # 合法构造 + resolved_type_id 缺省 / 显式
    codec = TypeCodec(Money)
    assert codec.resolved_type_id == f"{Money.__module__}.{Money.__qualname__}"
    assert TypeCodec(Money, type_id="stable.money").resolved_type_id == "stable.money"
    # 不可变
    with pytest.raises(Exception):
        codec.cls = int  # frozen dataclass


def test_with_registered_types_semantics() -> None:
    """② 空 ⇒ self · 非空 ⇒ 浅克隆（conn 共享）· 原实例零变化。"""
    saver = _saver()
    assert saver.with_registered_types(()) is saver
    assert saver.with_registered_types([]) is saver
    clone = saver.with_registered_types([TypeCodec(Money)])
    assert clone is not saver
    assert clone.conn is saver.conn  # 浅克隆共享 conn
    assert saver._registered_types == ()  # 原实例不变
    assert len(clone._registered_types) == 1


def test_with_registered_types_validation_surface() -> None:
    """③ 登记面 = 校验面：种类错误 ⇒ TypeError · 值错误 ⇒ ValueError。"""
    saver = _saver()
    # 种类错误 ⇒ TypeError
    with pytest.raises(TypeError):
        saver.with_registered_types(None)
    with pytest.raises(TypeError):
        saver.with_registered_types("not-a-collection")
    with pytest.raises(TypeError):
        saver.with_registered_types([Money])  # 非 TypeCodec 元素
    # 保留类型 ⇒ ValueError
    with pytest.raises(ValueError):
        saver.with_registered_types([TypeCodec(Interrupt)])
    # 重复 cls ⇒ ValueError
    dup = saver.with_registered_types([TypeCodec(Money)])
    with pytest.raises(ValueError):
        dup.with_registered_types([TypeCodec(Money)])
    # 重复 type_id（不同 cls）⇒ ValueError
    id_saver = saver.with_registered_types([TypeCodec(Money, type_id="dup")])
    with pytest.raises(ValueError):
        id_saver.with_registered_types([TypeCodec(PydanticLike, type_id="dup")])
    # 鸭子协议缺侧 ⇒ TypeError（PydanticLike 无 to_jsonable/model_dump 之外的解码侧…
    # 此处用「只有 to_jsonable 无 from_jsonable」的类触发解码侧缺失）
    class EncodeOnly:
        def to_jsonable(self) -> dict[str, Any]:
            return {}

    with pytest.raises(TypeError):
        saver.with_registered_types([TypeCodec(EncodeOnly)])


def test_chained_with_allowlist_orthogonal() -> None:
    """④ 与 with_allowlist 并行正交 · 任意顺序链式互不覆盖（裁定 23）。"""
    saver = _saver()
    a = saver.with_registered_types([TypeCodec(Money)]).with_allowlist(
        [("freegraph.contracts._delta._DeltaSnapshot",)]
    )
    b = saver.with_allowlist([("freegraph.contracts._delta._DeltaSnapshot",)]).with_registered_types(
        [TypeCodec(Money)]
    )
    assert len(a._registered_types) == 1 and len(b._registered_types) == 1
    assert len(a._extra_allowlist) == 1 and len(b._extra_allowlist) == 1
    # 原实例不受任何链式调用影响
    assert saver._registered_types == () and saver._extra_allowlist == ()


# ══ 二、零依赖替身往返（SC-114）══════════════════════════════════════════


def test_roundtrip_values_metadata_writes() -> None:
    """⑤ 三通道往返：values / metadata / pending writes · isinstance + 相等。"""
    saver = _saver().with_registered_types(
        [TypeCodec(Money), TypeCodec(PydanticLike), EXPLICIT_CODEC]
    )
    money = Money(199)
    like = PydanticLike(role="assistant", content="hi")
    explicit = Explicit(7)
    cfg = saver.put(
        _cfg("rt"),
        values={"price": money, "profile": like, "tag": explicit, "n": 1, "t": (1, 2)},
        metadata={"label": money, "next": ()},
    )
    got = saver.get_tuple(_cfg("rt"))
    assert got is not None
    values = got.snapshot.values
    # 已登记类型重建为实例且相等
    assert isinstance(values["price"], Money) and values["price"] == money
    assert isinstance(values["profile"], PydanticLike) and values["profile"] == like
    assert isinstance(values["tag"], Explicit) and values["tag"] == explicit
    # 纯 JSON 不受影响（tuple → list 归一 · X-05）
    assert values["n"] == 1 and values["t"] == [1, 2]
    # metadata 嵌套载荷
    assert isinstance(got.snapshot.metadata["label"], Money)
    assert got.snapshot.metadata["label"] == money
    # 落盘文本含判别键
    raw = saver.conn.execute(
        "SELECT state_values FROM checkpoints WHERE thread_id='rt'"
    ).fetchone()[0]
    assert "__type_codec__" in raw
    # pending writes 往返
    checkpoint_id = got.snapshot.config.configurable["checkpoint_id"]
    saver.put_writes(_cfg("rt", checkpoint_id), writes=[("ch", money)], task_id="t1")
    pending = saver.get_tuple(_cfg("rt")).pending_writes
    assert any(v == money and isinstance(v, Money) for _, _, v in pending)


def test_roundtrip_nested_registered() -> None:
    """⑥ 嵌套容器与嵌套注册对象（encoder 输出再递归投影 · 裁定 21）。"""
    class Nested:
        def __init__(self, inner: Any) -> None:
            self.inner = inner

        def to_jsonable(self) -> dict[str, Any]:
            # 编码器输出仍含已登记对象 ⇒ 必须被再递归投影
            return {"inner": self.inner}

        @classmethod
        def from_jsonable(cls, data: dict[str, Any]) -> "Nested":
            return cls(data["inner"])

        def __eq__(self, other: object) -> bool:
            return isinstance(other, Nested) and other.inner == self.inner

    saver = _saver().with_registered_types([TypeCodec(Nested), TypeCodec(Money)])
    original = Nested(Money(5))
    cfg = saver.put(_cfg("nest"), values={"n": original}, metadata={})
    back = saver.get_tuple(_cfg("nest")).snapshot.values["n"]
    assert isinstance(back, Nested) and back == original
    assert isinstance(back.inner, Money) and back.inner == Money(5)


# ══ 三、解析顺序（SC-115）══════════════════════════════════════════════════


def test_resolution_order_explicit_wins() -> None:
    """⑦ 显式 encoder / decoder 优先 · 鸭子方法不被调用。"""
    calls: list[str] = []

    class Both:
        def to_jsonable(self) -> dict[str, Any]:
            calls.append("to_jsonable")
            return {"via": "duck"}

        @classmethod
        def from_jsonable(cls, data: dict[str, Any]) -> "Both":
            calls.append("from_jsonable")
            return cls()

        def __eq__(self, other: object) -> bool:
            return isinstance(other, Both)

    codec = TypeCodec(
        Both,
        encoder=lambda b: {"via": "explicit"},
        decoder=lambda d: Both(),
    )
    saver = _saver().with_registered_types([codec])
    cfg = saver.put(_cfg("order"), values={"b": Both()}, metadata={})
    saver.get_tuple(_cfg("order"))
    assert calls == [], "显式函数提供时鸭子方法 MUST NOT 被调用"
    raw = saver.conn.execute(
        "SELECT state_values FROM checkpoints WHERE thread_id='order'"
    ).fetchone()[0]
    assert '"via": "explicit"' in raw or '"via":"explicit"' in raw


def test_duck_fallback_order() -> None:
    """⑧ 缺省回退：to_jsonable 优先于 model_dump（解码侧对称）。"""
    # Money（to_jsonable/from_jsonable）与 PydanticLike（model_dump/model_validate）
    # 各自独立回退到各自的鸭子协议
    saver = _saver().with_registered_types([TypeCodec(Money), TypeCodec(PydanticLike)])
    cfg = saver.put(
        _cfg("duck"),
        values={"m": Money(1), "p": PydanticLike(x=2)},
        metadata={},
    )
    got = saver.get_tuple(_cfg("duck")).snapshot.values
    assert got["m"] == Money(1) and isinstance(got["m"], Money)
    assert got["p"] == PydanticLike(x=2) and isinstance(got["p"], PydanticLike)


# ══ 四、未登记零写入 + 受控反序列化（SC-116 / SC-117）══════════════════════


def test_unregistered_object_typeerror_zero_write() -> None:
    """⑨ 未登记非 JSON 对象 ⇒ TypeError + 零写入（含未登记子类 / 实现鸭子但未登记者）。"""

    class Unregistered:
        pass

    class DuckButUnregistered:
        def to_jsonable(self) -> dict[str, Any]:
            return {}

        @classmethod
        def from_jsonable(cls, data: dict[str, Any]) -> "DuckButUnregistered":
            return cls()

    class MoneyChild(Money):
        pass

    saver = _saver().with_registered_types([TypeCodec(Money)])
    before = _row_counts(saver)
    for payload in (Unregistered(), DuckButUnregistered(), MoneyChild(1)):
        with pytest.raises(TypeError):
            saver.put(_cfg("unreg"), values={"x": payload}, metadata={})
    assert _row_counts(saver) == before, "编码失败 MUST 零写入"


def test_subclass_not_registered_typeerror() -> None:
    """⑩ 精确类型匹配（K-18）：已登记类型的未登记子类 ⇒ TypeError。"""

    class MoneyChild(Money):
        pass

    saver = _saver().with_registered_types([TypeCodec(Money)])
    with pytest.raises(TypeError):
        saver.put(_cfg("sub"), values={"x": MoneyChild(1)}, metadata={})


def test_controlled_deserialization() -> None:
    """⑪ 受控解码：未知 type_id / 畸形包装 ⇒ ValueError · 解码器返回非 cls ⇒ TypeError。"""
    # 未知 type_id（读侧未登记 · L-5）
    writer = _saver().with_registered_types([TypeCodec(Money)])
    cfg = writer.put(_cfg("ctl"), values={"m": Money(3)}, metadata={})
    raw_values = writer.conn.execute(
        "SELECT state_values FROM checkpoints WHERE thread_id='ctl'"
    ).fetchone()[0]
    reader = _saver()  # 未登记
    with pytest.raises(ValueError):
        _json.decode_values(raw_values)
    # 畸形包装（内层非映射 / 键不全 / type 非 str）
    for bad in (
        '{"__type_codec__": "not-a-mapping"}',
        '{"__type_codec__": {"type": "x"}}',
        '{"__type_codec__": {"type": 1, "value": {}}}',
        '{"__type_codec__": {"type": "x", "value": {}, "extra": 1}}',
    ):
        with pytest.raises(ValueError):
            _json.decode_values('{"k": ' + bad + "}")
    # 解码器返回非 cls ⇒ TypeError
    bad_decoder = TypeCodec(
        Explicit, encoder=lambda e: {"value": e.value}, decoder=lambda d: "not-Explicit"
    )
    bad_saver = _saver().with_registered_types([bad_decoder])
    bad_cfg = bad_saver.put(_cfg("baddec"), values={"e": Explicit(1)}, metadata={})
    bad_raw = bad_saver.conn.execute(
        "SELECT state_values FROM checkpoints WHERE thread_id='baddec'"
    ).fetchone()[0]
    with pytest.raises(TypeError):
        _json.decode_values(bad_raw, registry=[bad_decoder])


def test_decoder_exception_propagates() -> None:
    """⑫ 解码器自身异常原样传播（MUST NOT 吞掉或降级为 dict）。"""

    class Boom(Exception):
        pass

    boom_codec = TypeCodec(
        Explicit,
        encoder=lambda e: {"value": e.value},
        decoder=lambda d: (_ for _ in ()).throw(Boom("injected")),
    )
    saver = _saver().with_registered_types([boom_codec])
    cfg = saver.put(_cfg("boom"), values={"e": Explicit(1)}, metadata={})
    raw = saver.conn.execute(
        "SELECT state_values FROM checkpoints WHERE thread_id='boom'"
    ).fetchone()[0]
    with pytest.raises(Boom):
        _json.decode_values(raw, registry=[boom_codec])


def test_no_arbitrary_import_in_decode() -> None:
    """⑬ 受控红线：解码路径零 importlib / __import__ / eval / exec（AST 静态断言）。"""
    import ast
    import pathlib

    src = pathlib.Path(_json.__file__)
    tree = ast.parse(src.read_text(encoding="utf-8"))
    forbidden = {"importlib", "__import__", "eval", "exec"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in forbidden, alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                assert node.module.split(".")[0] not in forbidden, node.module
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {"__import__", "eval", "exec"}, node.func.id


# ══ 五、type_id 显式覆盖（L-6）+ async 继承（SC-119）══════════════════════


def test_type_id_explicit_override() -> None:
    """⑭ type_id 显式覆盖：落盘标识为覆盖值 · 读回成功（L-6 改名稳定）。"""
    saver = _saver().with_registered_types(
        [TypeCodec(Money, type_id="acme.money.v1")]
    )
    cfg = saver.put(_cfg("tid"), values={"m": Money(9)}, metadata={})
    raw = saver.conn.execute(
        "SELECT state_values FROM checkpoints WHERE thread_id='tid'"
    ).fetchone()[0]
    assert "acme.money.v1" in raw
    assert f"{Money.__module__}.{Money.__qualname__}" not in raw
    back = saver.get_tuple(_cfg("tid")).snapshot.values["m"]
    assert back == Money(9) and isinstance(back, Money)


def test_async_saver_inherits() -> None:
    """⑮ AsyncSqliteSaver 继承 with_registered_types · 返回同类型克隆 · 往返一致。"""
    import asyncio

    a = AsyncSqliteSaver(sqlite3.connect(":memory:", check_same_thread=False))
    cloned = a.with_registered_types([TypeCodec(Money)])
    assert isinstance(cloned, AsyncSqliteSaver)
    assert len(cloned._registered_types) == 1

    async def run() -> Any:
        cfg = await cloned.aput(
            _cfg("async"), values={"m": Money(3)}, metadata={}
        )
        return await cloned.aget_tuple(_cfg("async"))

    got = asyncio.run(run())
    assert got is not None
    assert got.snapshot.values["m"] == Money(3)
    assert isinstance(got.snapshot.values["m"], Money)


# ══ 六、真实 pydantic v2（importorskip · 函数体内 · SC-114 / SC-120）══════


def test_real_pydantic_roundtrip() -> None:
    """⑯ 真实 pydantic v2 BaseModel：零显式函数登记（鸭子回退）⇒ 往返相等。

    ``importorskip`` 在**函数体内**（沿 ``test_schema_parse.py:453`` 先例）⇒
    环境未装 pydantic 时 skip（非失败）· MUST NOT 写进 ``pyproject``。
    """
    pydantic = pytest.importorskip("pydantic")

    class Message(pydantic.BaseModel):
        role: str
        content: str
        meta: dict[str, Any] = {}

    saver = _saver().with_registered_types([TypeCodec(Message)])
    msg = Message(role="assistant", content="hello", meta={"k": [1, 2]})
    cfg = saver.put(_cfg("pyd"), values={"msg": msg}, metadata={"who": msg})
    got = saver.get_tuple(_cfg("pyd"))
    assert got is not None
    back = got.snapshot.values["msg"]
    assert isinstance(back, Message) and back == msg
    assert back.role == "assistant" and back.content == "hello" and back.meta == {"k": [1, 2]}
    # metadata 嵌套载荷
    assert isinstance(got.snapshot.metadata["who"], Message)
    assert got.snapshot.metadata["who"] == msg
    # 落盘为纯 JSON（含判别键）
    raw = saver.conn.execute(
        "SELECT state_values FROM checkpoints WHERE thread_id='pyd'"
    ).fetchone()[0]
    assert "__type_codec__" in raw and "Message" in raw


def test_real_pydantic_nested_content_blocks() -> None:
    """⑰ 真实 pydantic 嵌套载荷（content_blocks / tool_calls 风格）往返。"""
    pydantic = pytest.importorskip("pydantic")
    from typing import Optional

    class ToolCall(pydantic.BaseModel):
        name: str
        args: dict[str, Any] = {}

    class Block(pydantic.BaseModel):
        kind: str
        text: Optional[str] = None
        tool_call: Optional[ToolCall] = None

    class ChatMsg(pydantic.BaseModel):
        content_blocks: list[Block] = []

    saver = _saver().with_registered_types([TypeCodec(ChatMsg)])
    msg = ChatMsg(
        content_blocks=[
            Block(kind="text", text="hi"),
            Block(kind="tool", tool_call=ToolCall(name="f", args={"x": 1})),
        ]
    )
    cfg = saver.put(_cfg("blocks"), values={"m": msg}, metadata={})
    back = saver.get_tuple(_cfg("blocks")).snapshot.values["m"]
    assert isinstance(back, ChatMsg) and back == msg
    assert len(back.content_blocks) == 2
    assert back.content_blocks[1].tool_call == ToolCall(name="f", args={"x": 1})