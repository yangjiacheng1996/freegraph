# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L1 契约层 · **Store 载体类型族** —— 属 **B31F1**（C20 `Store` 协议的数据面）。

上游对位：`langgraph/store/base/__init__.py`（langgraph 1.2.11 · 2026-12-13 核实）——
`Item :51-116` / `SearchItem :118-160` / `GetOp :157` / `SearchOp :203` /
`ListNamespacesOp :368` / `PutOp :431` / `MatchCondition :333` /
`Op :537` / `Result :538` / `IndexConfig :578`。**字段名 / 字段序 / 缺省值逐字对位**
（SC-006 签名快照判据 · `inspect.signature` 可判定）。

⚠️ **与上游的两处刻意差异（均已登记 · 拆分而不删母版语义）**：

* `IndexConfig.embed` 的类型 = **鸭子 callable**（`fn(list[str]) -> list[list[float]]`）
  —— 上游为 `Embeddings | EmbeddingsFunc | AEmbeddingsFunc | str`（硬 import
  `langchain_core.embeddings` · `embed.py:17`）⇒ 宪法 I / II 零依赖红线 ⇒ X-01
  （自研区 ① · B29F1 X-01 同款模式）；
* **不引入** 上游的 `NamespacePath` 别名（含 `Literal["*"]`）与 `TTLConfig` /
  `NotProvided` 公开面 —— 命名空间载体已由 C20 P3 收紧为 `tuple[str, ...]`（既有冻结
  不回改）；TTL 哨兵以模块私有 `_NotProvided` 承载（`_cache_key.py` 私有先例）。

**对应契约**：C20（`Store` 协议数据面）· B2F1 FR-203（`batch` ops 表示细化预授权）。
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any, Literal, NamedTuple, TypedDict

__all__ = [
    "Item",
    "SearchItem",
    "GetOp",
    "SearchOp",
    "PutOp",
    "ListNamespacesOp",
    "MatchCondition",
    "Op",
    "Result",
    "IndexConfig",
]


class _NotProvided:
    """**TTL 缺省哨兵**（私有 · 不进 ``__all__``）。

    上游对位：``store/base/__init__.py:36-48`` ``class NotProvided``（``__bool__``
    恒 ``False`` · ``__repr__`` = ``"NOT_GIVEN"``）—— freegraph 以私有形态承载
    （上游 ``NOT_PROVIDED`` 非用户面语义 · SC-006 判据 = 参数名逐字而非哨兵类型）。
    """

    def __bool__(self) -> Literal[False]:
        return False

    def __repr__(self) -> str:
        return "NOT_GIVEN"


_NOT_PROVIDED = _NotProvided()

#: **上游保留根标签**（功能对位常量 · D-08 判词承载）—— 上游 ``_validate_namespace``
#: 保留该根段（消息文案母版 ``store/base/__init__.py:1278-1280`` 逐字）。
#: ⚠️ 住 L1 的原因：``persistence/**`` 全文门禁（B14F1 X-09 同口径）禁上游包名
#: 字面量 ⇒ 本常量是**功能对位要求**（D-08 双侧同款失败信号），非上游引用。
_RESERVED_ROOT_LABEL = "langgraph"


class Item:
    """**存储条目** —— 命名空间 + 键定位的一条长期记忆。

    上游对位：``store/base/__init__.py:51-116``（``__slots__`` 五元 :65 ·
    kw-only 构造 · ``namespace`` 强转 tuple · 时间戳 ISO 字符串反序列化分支 ·
    ``__eq__`` 五字段 · ``__hash__ = hash((namespace, key))`` · ``dict()`` /
    ``__repr__``）—— **全形态逐字照抄**（B31F1 P-03）。
    """

    __slots__ = ("value", "key", "namespace", "created_at", "updated_at")

    def __init__(
        self,
        *,
        value: dict[str, Any],
        key: str,
        namespace: tuple[str, ...],
        created_at: datetime,
        updated_at: datetime,
    ):
        self.value = value
        self.key = key
        # 上游同款：json 形态反序列化时的 tuple 强转（base:78）
        self.namespace = tuple(namespace)
        self.created_at = (
            datetime.fromisoformat(created_at)
            if isinstance(created_at, str)
            else created_at
        )
        self.updated_at = (
            datetime.fromisoformat(updated_at)
            if isinstance(updated_at, str)
            else updated_at
        )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Item):
            return False
        return (
            self.value == other.value
            and self.key == other.key
            and self.namespace == other.namespace
            and self.created_at == other.created_at
            and self.updated_at == other.updated_at
        )

    def __hash__(self) -> int:
        return hash((self.namespace, self.key))

    def dict(self) -> dict:
        return {
            "namespace": list(self.namespace),
            "key": self.key,
            "value": self.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    def __repr__(self) -> str:
        return f"Item({', '.join(f'{k}={v!r}' for k, v in self.dict().items())})"


class SearchItem(Item):
    """**检索条目** —— ``Item`` + ``score``（语义检索相关度）。

    上游对位：``store/base/__init__.py:118-160``（``__slots__ = ("score",)`` ·
    **位置签名**构造 ``(namespace, key, value, created_at, updated_at, score=None)``
    · ``dict()`` 追加 ``score`` 键）—— 注意与 ``Item`` 的 kw-only **不同**（逐字照抄）。
    """

    __slots__ = ("score",)

    def __init__(
        self,
        namespace: tuple[str, ...],
        key: str,
        value: dict[str, Any],
        created_at: datetime,
        updated_at: datetime,
        score: float | None = None,
    ) -> None:
        super().__init__(
            value=value,
            key=key,
            namespace=namespace,
            created_at=created_at,
            updated_at=updated_at,
        )
        self.score = score

    def dict(self) -> dict:
        result = super().dict()
        result["score"] = self.score
        return result


class GetOp(NamedTuple):
    """**取一项** —— 上游 ``store/base/__init__.py:157-199`` 逐字（含缺省）。"""

    namespace: tuple[str, ...]
    key: str
    refresh_ttl: bool = True


class SearchOp(NamedTuple):
    """**前缀检索** —— 上游 ``store/base/__init__.py:203-306`` 逐字（含字段序与缺省）。

    ``filter`` 支持精确匹配 + ``$eq/$ne/$gt/$gte/$lt/$lte`` 操作符
    （实现语义对位 ``store/memory/__init__.py:551-591``）。
    """

    namespace_prefix: tuple[str, ...]
    filter: dict[str, Any] | None = None
    limit: int = 10
    offset: int = 0
    query: str | None = None
    refresh_ttl: bool = True


class ListNamespacesOp(NamedTuple):
    """**列出命名空间** —— 上游 ``store/base/__init__.py:368-428`` 逐字。"""

    match_conditions: tuple[MatchCondition, ...] | None = None
    max_depth: int | None = None
    limit: int = 100
    offset: int = 0


class PutOp(NamedTuple):
    """**写入 / 更新 / 删除一项** —— 上游 ``store/base/__init__.py:431-535`` 逐字。

    ⚠️ ``value`` **无缺省**（必填 · ``inspect.signature`` 对上游复核 ·
    research 遗留项 2 已闭环）；``value is None`` = 删除标记（上游同款 ·
    ``memory:404-416``）；``index``：``None`` = 用 store 缺省 / ``False`` = 本条
    不索引 / ``list[str]`` = json path 路径索引；``ttl`` 单位 = **分钟**。
    """

    namespace: tuple[str, ...]
    key: str
    value: dict[str, Any] | None
    index: Literal[False] | list[str] | None = None
    ttl: float | None = None


class MatchCondition(NamedTuple):
    """**命名空间匹配条件** —— 上游 ``store/base/__init__.py:324-364`` 对位。

    ``match_type`` ∈ {``"prefix"``, ``"suffix"``}；``path`` 可含 ``"*"`` 通配
    （``str`` 天然承载 · C20 冻结 ``tuple[str, ...]`` 不回改）。
    """

    match_type: Literal["prefix", "suffix"]
    path: tuple[str, ...]


Op = GetOp | SearchOp | PutOp | ListNamespacesOp
"""batch 操作联合 —— 上游 ``store/base/__init__.py:537`` 逐字。"""

Result = Item | list[Item] | list[SearchItem] | list[tuple[str, ...]] | None
"""batch 结果联合 —— 上游 ``store/base/__init__.py:538`` 逐字。"""


class IndexConfig(TypedDict, total=False):
    """**向量索引配置** —— 上游 ``store/base/__init__.py:578-671`` 对位（X-01 鸭子化）。

    ⚠️ 与上游的唯一类型差异：``embed`` = **鸭子 callable**
    （``fn(texts: list[str]) -> list[list[float]]`` · 上游为
    ``Embeddings | EmbeddingsFunc | AEmbeddingsFunc | str`` 联合 —— 硬 import
    ``langchain_core.embeddings`` · 宪法 I / II 红线 ⇒ X-01 自研区 ①）。
    query 向量语义 = ``fn([text])[0]``（上游 ``EmbeddingsLambda.embed_query``
    ``embed.py:182-195`` 同构）。
    """

    dims: int
    """嵌入向量维度。"""

    embed: Callable[[list[str]], list[list[float]]]
    """鸭子 embedding callable（零 langchain · 判定面 = 可调用 + 返回向量序列）。"""

    fields: list[str] | None
    """参与索引的 json path 字段（``None`` = 整条 ``"$"`` · 语法见
    ``get_text_at_path``：``a.b`` / ``arr[0]`` / ``arr[-1]`` / ``arr[*]``）。"""
