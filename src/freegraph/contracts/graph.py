# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""契约层的**图结构自有类型**——:class:`Graph` / :class:`Node` / :class:`Edge`。

与上游 ``langchain_core.runnables.graph`` **同名但自有实现**——**不复用、不复制**
上游代码（宪法原则 IX：避免「声明兼容」被读成「暗示 affiliation」；
复用上游类型即把 ``langchain-core`` → ``langsmith`` 拖回依赖树，直接破原则 I）。

> **路径说明**：本模块是 ``freegraph.contracts.graph``（**契约层**的图结构数据类）；
> B2F2 将交付 ``freegraph.graph``（**公开门面**：``StateGraph`` / ``START`` / ``END``）。
> 二者路径不同、语义不同，**互不冲突**。

本模块**零** freegraph 内部 import、**零**第三方 import（仅标准库）。
> ⚠️ **2026-12-17 例外注记（B23F1 增量 · 裁定 13 · T-3）**：唯一例外 =
> :meth:`Graph.draw_mermaid_png` 内的**函数级惰性**接线
> ``from freegraph.rendering import render_png``（具名例外 ``png-wiring-L1-L3`` ·
> 调用时加载 ⇒ 本模块导入期仍零内部 import · G1 惰性不变量保持）。
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
import string
import struct
from typing import Any
import zlib

__all__ = [
    "Graph",
    "Node",
    "Edge",
]


_SAFE_ID_CHARS = frozenset(string.ascii_letters + string.digits + "_-")


def _safe_id(label: str) -> str:
    """把节点名映射为**确定性、Mermaid 合法**的节点 id。

    与上游 ``_to_safe_id``（``graph_mermaid.py:255-266``）逐字同款：
    保留 ASCII 字母 / 数字 / ``_`` / ``-``，其余字符写成 ``\\`` + 小写十六进制码点。
    """
    return "".join(
        char if char in _SAFE_ID_CHARS else "\\" + format(ord(char), "x")
        for char in label
    )


def _escape_label(text: str) -> str:
    """转义 mermaid 标签（节点标签与边标签同款）。

    处理顺序敏感：先处理 ``#``，避免后续生成的实体被二次转义。
    """
    text = str(text)
    text = text.replace("#", "#35;")
    text = text.replace('"', "#quot;")
    text = text.replace("<", "#lt;").replace(">", "#gt;")
    text = text.replace("&", "#amp;").replace("|", "#124;").replace("\\", "#92;")
    # 换行转义必须最后做，避免刚插入的 ``<br/>`` 被 ``<`` / ``>`` 二次转义。
    text = text.replace("\r\n", "<br/>").replace("\n", "<br/>").replace("\r", "<br/>")
    return text


#: metadata 值可渲染的**标量**类型（**上游同款** · ``graph_mermaid.py:65-74``）。
_METADATA_SCALARS = (str, int, float, bool)


def _format_metadata_value(value: Any) -> str | None:
    """把一个 metadata 值格式化为**单行文本**（**上游同款** · ``graph_mermaid.py:65-74``）。

    * 标量（``str`` / ``int`` / ``float`` / ``bool``）⇒ ``str(value)``；
    * 由标量组成的 ``list`` / ``tuple`` / ``set`` ⇒ 逗号连接（``set`` **先排序**）；
    * 其余（映射 / 对象 / 嵌套容器）⇒ ``None``（**不渲染**，不报错）。
    """
    if isinstance(value, _METADATA_SCALARS):
        return str(value)
    if isinstance(value, (list, tuple, set)) and all(
        isinstance(item, _METADATA_SCALARS) for item in value
    ):
        items = [str(item) for item in value]
        return ", ".join(sorted(items) if isinstance(value, set) else items)
    return None


def _metadata_entries(metadata: Mapping[str, Any]) -> list[tuple[str, str]]:
    """返回 ``metadata`` 中**可渲染**的 ``(key, formatted_value)`` 对（保持插入序）。

    这是 ``draw_mermaid()`` 与 B33F1 渲染器共用的**唯一**标量口径来源：
    key 一律 ``str(key)``；value 按 :func:`_format_metadata_value` 判定；
    不可渲染的值**静默跳过**。调用方负责按自己的输出格式做转义。
    """
    entries: list[tuple[str, str]] = []
    for key, value in metadata.items():
        formatted = _format_metadata_value(value)
        if formatted is not None:
            entries.append((str(key), formatted))
    return entries


def _metadata_lines(metadata: Mapping[str, Any]) -> list[str]:
    """把 ``Node.metadata`` 渲染为若干**已转义**的 ``key = value`` 行（保持插入序）。

    **上游同款**（``graph_mermaid.py:77-83``）：只有可渲染的值才出行；不可渲染的值
    **静默跳过**（不报错）。转义在**拼装 HTML 标签之前**做 ⇒ ``<hr/>`` / ``<small>`` /
    ``<em>`` 这几个标签本身**不会被转义**。
    """
    return [
        f"{_escape_label(key)} = {_escape_label(value)}"
        for key, value in _metadata_entries(metadata)
    ]


# ── B22F1 增量（2026-12-16 · T-7 · 裁定 9）· 对齐上游默认渲染 ──────────────
#
# 上游母版 = langchain-core 1.9.1 ``graph_mermaid.py:131-292``（行号 2026-12-16
# 重核 · spec §1.1）。常量 + **L1 私有** helper（契约 §9 · plan D-16…D-22）；
# 渲染装配本体在 :meth:`Graph.draw_mermaid` **单流程**内（FR-036 零重造）。

#: frontmatter 常量块行（FR-032 · 上游 ``:144-152`` 默认形态 · 硬编码 · 零依赖 E-25）
_MERMAID_FRONTMATTER_LINES = (
    "---",
    "config:",
    "  flowchart:",
    "    curve: linear",
    "---",
)

#: **全模块唯一**含 mermaid 头部字样的代码字面量（FR-036 单一事实源 · 守卫 T064⑥）
_MERMAID_HEADER = "graph TD;"

#: classDef 常量块行（FR-033 · ``NodeStyles`` 缺省三行 · 上游 ``:289-291``）
_MERMAID_CLASSDEF_LINES = (
    "\tclassDef default fill:#f2f0ff,line-height:1.2",
    "\tclassDef first fill-opacity:0",
    "\tclassDef last fill:#bfb6fc",
)

#: ``<p>`` 包裹判定字符集（FR-034③ · 上游 ``MARKDOWN_SPECIAL_CHARS`` = 星号/下划线/反引号）
_MARKDOWN_WRAP_CHARS = frozenset("*_`")


def _is_markdown_wrapped(name: str) -> bool:
    """裸名**首尾均属** ``{*, _, `}`` ⇒ ``<p>`` 包裹（上游 ``:176-181`` 同款）。"""
    return bool(name) and name[0] in _MARKDOWN_WRAP_CHARS and name[-1] in _MARKDOWN_WRAP_CHARS


def _fold_edge_label(data: str) -> str:
    """边标签：≤9 词整串转义（**M2 逐字**）；>9 词**先分词 → 逐词转义 → token 裸插**
    （plan D-20 · 上游 ``:233-246`` 同款语义 · 折行 token 含 ``<``/``&`` **不**转义 ·
    先例 = metadata ``<hr/>`` 裸拼）。"""
    words = data.split()
    if len(words) <= 9:
        return _escape_label(data)
    chunks = (words[index : index + 9] for index in range(0, len(words), 9))
    return "&nbsp<br>&nbsp".join(
        " ".join(_escape_label(word) for word in chunk) for chunk in chunks
    )


def _common_id_prefix(left: str, right: str) -> str:
    """两节点 id 的**最长公共 ``:`` 前缀链**（上游 ``:197-205`` 的
    ``zip(..., strict=False)`` 逐段同款语义）。"""
    parts: list[str] = []
    for a, b in zip(left.split(":"), right.split(":"), strict=False):
        if a != b:
            break
        parts.append(a)
    return ":".join(parts)


def _cluster_ancestors(node_id: str) -> tuple[str, ...]:
    """节点 id 的**全部祖先簇前缀**（``"m:n:y"`` ⇒ ``("m", "m:n")``；无 ``:`` ⇒ 空）。"""
    parts = node_id.split(":")
    return tuple(":".join(parts[:size]) for size in range(1, len(parts)))


def _first_node_id(nodes: "tuple[Node, ...]", edges: "tuple[Edge, ...]") -> "str | None":
    """唯一**无入边**节点（与 L3 ``_single_sourceless`` **同算法同语义** ·
    plan D-18 · ARCH-1 禁跨层 import ⇒ L1 同构私有谓词 · 上游
    ``graph.py:462-472`` ``first_node()`` 对位；多或缺 ⇒ ``None``）。"""
    targets = {edge.target for edge in edges}
    candidates = [node.id for node in nodes if node.id not in targets]
    return candidates[0] if len(candidates) == 1 else None


def _last_node_id(nodes: "tuple[Node, ...]", edges: "tuple[Edge, ...]") -> "str | None":
    """唯一**无出边**节点（同上 · 上游 ``graph.py:471-481`` ``last_node()`` 对位）。"""
    sources = {edge.source for edge in edges}
    candidates = [node.id for node in nodes if node.id not in sources]
    return candidates[0] if len(candidates) == 1 else None


_PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
_PNG_WIDTH = 64
_PNG_HEIGHT = 64
_PNG_BIT_DEPTH = 8
_PNG_COLOR_TYPE = 2
_PNG_COMPRESSION = 0
_PNG_FILTER_METHOD = 0
_PNG_INTERLACE = 0
_PNG_BACKGROUND = (245, 245, 245)
_PNG_BOX_FILL = (217, 232, 255)
_PNG_INK = (51, 102, 153)
_PNG_BOXES = ((8, 24, 19, 39), (26, 24, 37, 39), (44, 24, 55, 39))
_PNG_CONNECTORS = ((20, 25, 32), (38, 43, 32))


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    """编码一个 PNG 块（长度 + 类型 + 数据 + CRC-32）。

    ⚠️ **历史（M2 占位版）· 2026-12-17 起退役**（FR-030）：仅被占位编码器引用；
    按宪法 v1.14.0「拆分而不删」**保留不删**。
    """
    body = chunk_type + data
    return (
        struct.pack(">I", len(data))
        + body
        + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)
    )


def _placeholder_rgb_rows() -> bytes:
    """生成 64×64 固定示意图标的原始扫描行（每行 filter 0 + RGB）。

    ⚠️ **历史（M2 占位版）· 2026-12-17 起退役**（FR-030 · B23F1 真实渲染增量）：
    现行实现 = :meth:`Graph.draw_mermaid_png` 接线 ``freegraph.rendering.render_png``。
    按宪法 v1.14.0「拆分而不删」**保留不删**（可追溯性）。
    """
    background = bytes(_PNG_BACKGROUND)
    box_fill = bytes(_PNG_BOX_FILL)
    ink = bytes(_PNG_INK)
    rows = [bytearray(background * _PNG_WIDTH) for _ in range(_PNG_HEIGHT)]
    for x0, y0, x1, y1 in _PNG_BOXES:
        for y in range(y0, y1 + 1):
            row = rows[y]
            for x in range(x0, x1 + 1):
                color = ink if x in (x0, x1) or y in (y0, y1) else box_fill
                offset = x * 3
                row[offset : offset + 3] = color
    for x0, x1, y in _PNG_CONNECTORS:
        row = rows[y]
        for x in range(x0, x1 + 1):
            offset = x * 3
            row[offset : offset + 3] = ink
    raw = bytearray()
    for row in rows:
        raw.append(0)
        raw.extend(row)
    return bytes(raw)


def _encode_placeholder_png(rows: bytes) -> bytes:
    """把原始扫描行编码为最小合法 PNG（IHDR / IDAT / IEND）。

    ⚠️ **历史（M2 占位版）· 2026-12-17 起退役**（FR-030 · B23F1 真实渲染增量）：
    现行实现 = :meth:`Graph.draw_mermaid_png` 接线 ``freegraph.rendering.render_png``。
    按宪法 v1.14.0「拆分而不删」**保留不删**（可追溯性）。
    """
    ihdr = struct.pack(
        ">IIBBBBB",
        _PNG_WIDTH,
        _PNG_HEIGHT,
        _PNG_BIT_DEPTH,
        _PNG_COLOR_TYPE,
        _PNG_COMPRESSION,
        _PNG_FILTER_METHOD,
        _PNG_INTERLACE,
    )
    return (
        _PNG_SIGNATURE
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"IDAT", zlib.compress(rows, 9))
        + _png_chunk(b"IEND", b"")
    )


@dataclass(frozen=True, slots=True, kw_only=True)
class Node:
    """**图节点元素** —— 图中的一个节点（**3 字段**）。

    =========== ========================= ============= =================================
    字段         类型                       缺省           语义
    =========== ========================= ============= =================================
    ``id``       ``str``                    —（必填）       **节点名**，唯一
    ``name``     ``str | None``             ``None`` → **归一为 ``id``**  **别名**
    ``metadata`` ``Mapping[str, Any]``     空映射          附加信息
    =========== ========================= ============= =================================

    **``name`` 的输入类型是 ``str | None``，但构造后恒为 ``str``**（缺省归一为
    ``id``）——读侧 MUST 视其为 ``str``，**无需** ``or`` 回落。

    **浅不可变**：对象本身不可改（``frozen=True``），``metadata`` 装的是
    ``__post_init__`` 里拷出的新映射，其**内容**仍可变。

    **不可哈希**：``metadata`` 是映射 ⇒ ``hash()`` 抛 ``TypeError``。

    **构造期零值校验**：不校验 ``id`` 非空 / 唯一（由**生产者**保证）。

    **对应契约**：C13（图结构）。``Node.name`` 是**图展示名**，不是已作废的
    C25 节点注册别名；缺省归一为 ``id``。
    """

    id: str
    name: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """构造期把 ``name`` **归一为 ``id``**、把 ``metadata`` **浅拷贝**。

        ``frozen=True`` 下普通赋值会抛 ``FrozenInstanceError``，
        故 MUST 用 ``object.__setattr__``。拷贝为**浅拷贝**（``dict(...)``）。

        本方法**不校验值**——``id`` 是否非空 / 唯一由**生产者**保证。
        """
        if self.name is None:
            object.__setattr__(self, "name", self.id)
        object.__setattr__(self, "metadata", dict(self.metadata))


@dataclass(frozen=True, slots=True, kw_only=True)
class Edge:
    """**边元素** —— 图中的一条边（**4 字段**）。

    =============== ================== ========== ==================================
    字段             类型                缺省         语义
    =============== ================== ========== ==================================
    ``source``       ``str``             —（必填）    起点**节点名**
    ``target``       ``str``             —（必填）    终点**节点名**
    ``data``         ``str | None``      ``None``    边上的**标签**（条件名；无标签时为空）
    ``conditional``  ``bool``            ``False``   是否**条件边**
    =============== ================== ========== ==================================

    ⚠️ **2026-11-26 · 上游对齐（宪法原则 XI「逐字照抄上游的命名」）**：
    四字段的**名字与顺序**与上游 ``langchain_core.runnables.graph.Edge``
    **逐字同构**（上游 ``:71`` / ``:73`` / ``:75`` / ``:77``）——
    本字段原名 ``condition``，**已改名**为上游的 ``data``（**同一槽位**）：
    上游的 ``data`` 装「边上的任意载荷」（``Stringifiable | None``），
    本版**收窄**为 ``str | None``（只装**标签**）⇒ **DIFF（类型收窄 · 非更严）**。

    **不变式**（本层**不校验**）：``add_conditional_edges`` 分支边
    ``conditional=True`` 时 ``data`` MUST 非空；**节点声明的无标签边**
    （``Command[Literal]`` / ``destinations`` 序列）``data is None`` **合法**
    （与上游 ``Edge.data=None`` 同款 · T-6）。值级守卫由**生产者**（图定义层）保证。

    **不可哈希**：四字段**全是标量**，dataclass **会自动生成** ``__hash__``
    ⇒ 类体 MUST **显式**写 ``__hash__ = None``，才兑现「四类统一不可哈希」。

    **对应契约**：C13 / C14（C14 的 mermaid 渲染消费本类型）。
    """

    source: str
    target: str
    data: str | None = None
    conditional: bool = False

    #: 显式置 ``None`` ⇒ 本类**不可哈希**（dataclass 的 ``_hash_action`` 对
    #: 「类体中显式定义 ``__hash__``」的组合**不做覆盖**）。
    __hash__ = None  # type: ignore[assignment]


@dataclass(frozen=True, slots=True, kw_only=True)
class Graph:
    """**图结构** —— 节点集合与边集合的不可变定格（**2 字段**）。

    ========= ================== ======= ==============================
    字段      类型                缺省   语义
    ========= ================== ======= ==============================
    ``nodes`` ``tuple[Node, ...]`` ``()`` 节点集合（**不可变元组**）
    ``edges`` ``tuple[Edge, ...]`` ``()`` 边集合（**不可变元组**）
    ========= ================== ======= ==============================

    **容器用元组**而非上游的 ``dict[str, Node]`` / ``list[Edge]``——与不可变记录
    自洽，且避免「顺序不保证」的额外语义。

    **不变式**（本层**不校验**）：``nodes`` 的元素 ``id`` **唯一**——去重属
    图定义层。

    **不可哈希**：元素不可哈希 ⇒ 自身不可哈希。

    **对应契约**：C13。
    """

    nodes: tuple[Node, ...] = ()
    edges: tuple[Edge, ...] = ()

    #: 显式置 ``None`` ⇒ 本类**不可哈希**（冻结面：「``Node`` / ``Edge`` /
    #: ``Graph`` / ``Span`` **统一不可哈希**」——dataclass 默认会为本类生成
    #: ``__hash__``，那会让「空图可哈希、非空图不可哈希」的不一致漏出去）。
    __hash__ = None  # type: ignore[assignment]

    def draw_mermaid(self) -> str:
        """导出**纯本地**的 mermaid 文本（C14 · B22F1 · **T-7 增量对齐上游默认渲染**）。

        ⚠️ **2026-12-16 增量（T-7 · 裁定 9 · 拆分而不删）**：输出对齐上游
        **默认渲染**（母版 = langchain-core 1.9.1 ``graph_mermaid.py:131-292`` ·
        行号 2026-12-16 重核）：① **frontmatter 常量块**前置 + ``graph TD;``
        （FR-032 · 硬编码零依赖）；② **结构簇框**——含 ``:`` 前缀 id 的节点按
        前缀链分组为 ``subgraph <前缀末段> … end``（嵌套 / 空簇 / 孤立簇全成簇 ·
        FR-030 · 簇输出顺序 = 前缀在 ``nodes`` 元组中的首现顺序）；③ **classDef
        常量块**结尾（FR-033 · 无条件含空图）；④ **first/last 体育场形**
        （``([...]):::first/:::last``）+ ``<p>`` 规则 + 检测失败回落 M2 普通格式
        （FR-034）；⑤ 边标签 >9 词折行（D-20）。**保持项**：``["..."]`` 容器 +
        :func:`_escape_label` 转义（X-04 STRICTER · FR-035 · 上游裸括号不转义 =
        缺陷不照抄）；签名**无参**（X-11）；**单一渲染流程**（FR-036 零重造）。
        簇末段名冲突 ⇒ 内置 ``ValueError`` 点名（FR-031 · 病态形态 · 输出前预扫描）。
        空图 = frontmatter + ``graph TD;`` + classDef 块（非空合法）；同图同文本
        （确定性 · FR-020/SC-027）。

        ⚠️ **2026-11-26 · 上游对齐批次 P4**：节点标签**追加渲染** ``Node.metadata``
        （**上游同款** · ``graph_mermaid.py:183-188``）——格式
        ``name<hr/><small><em>k = v</em></small>``；**多行以 ``<br/>`` 连接**（上游用
        裸换行 ⇒ 本版**更严** · 保持「无裸换行」不变量 · B22F1 **X-04**）；不可渲染的值
        （映射 / 对象 / 嵌套容器）**静默跳过**。⇒ 本版 ``get_graph()`` 写入的
        ``defer`` / ``__interrupt`` 标记与用户自定义 metadata **都会出现在图上**。
        """
        # ── 簇派生（D-16 · FR-030）：Node.id 的 ":" 前缀链分组 ──
        cluster_order: list[str] = []  # 全部簇前缀 · nodes 元组首现顺序（确定性）
        cluster_seen: set[str] = set()
        for node in self.nodes:
            for prefix in _cluster_ancestors(node.id):
                if prefix not in cluster_seen:
                    cluster_seen.add(prefix)
                    cluster_order.append(prefix)
        # ── 重名预扫描（D-19 · FR-031）：末段冲突 ⇒ ValueError（不产出半截文本）──
        seen_tails: dict[str, str] = {}
        for prefix in cluster_order:
            tail = prefix.rsplit(":", 1)[-1]
            if tail in seen_tails and seen_tails[tail] != prefix:
                raise ValueError(
                    f"Duplicate subgraph cluster name '{tail}': cluster tail segment "
                    f"collision (FR-031 · upstream graph_mermaid.py:214-220 "
                    f"same-type failure signal)"
                )
            seen_tails[tail] = prefix
        # ── first / last 检测（FR-034 · D-18 同构谓词 · first==last ⇒ last 胜出）──
        first = _first_node_id(self.nodes, self.edges)
        last = _last_node_id(self.nodes, self.edges)
        if first is not None and first == last:
            first = None  # 上游 format_dict 按序覆盖怪癖（D-18）

        def node_mark(node_id: str) -> str:
            if node_id == last:
                return ":::last"
            if node_id == first:
                return ":::first"
            return ""

        def render_node_line(node: Node) -> str:
            """节点行（**单流程内**产出 · FR-036）：M2 容器/转义保持 + T-7 形状/``<p>``。"""
            name = node.name if node.name is not None else node.id
            label = _escape_label(name)
            if _is_markdown_wrapped(name):
                # <p> 包裹 = 转义后裸包（D-22 · 包裹标签不转义）
                label = f"<p>{label}</p>"
            metadata = _metadata_lines(node.metadata)
            if metadata:
                # ⚠️ 多行用 `<br/>` 连接（**非**裸换行）——保持契约 §5.5.4 的
                # 「引号成对 / 无裸换行」不变量；与上游的裸换行相比属**更严的输出**
                # （沿用 B22F1 **X-04** 的「更严输出约束」登记；mermaid 两者等价）。
                label = (
                    f"{label}<hr/><small><em>"
                    + "<br/>".join(metadata)
                    + "</em></small>"
                )
            mark = node_mark(node.id)
            if mark:
                return f'\t{_safe_id(node.id)}(["{label}"]){mark};'
            return f'\t{_safe_id(node.id)}["{label}"];'

        def render_edge_line(edge: Edge) -> str:
            """边行（**单流程内**产出 · FR-036）：M2 格式逐字保持 + 折行（D-20）。"""
            source = _safe_id(edge.source)
            target = _safe_id(edge.target)
            if edge.conditional:
                if edge.data is None:
                    return f"\t{source} -.-> {target};"
                return (
                    f"\t{source} -. &nbsp;{_fold_edge_label(edge.data)}&nbsp; "
                    f".-> {target};"
                )
            return f"\t{source} --> {target};"

        lines: list[str] = list(_MERMAID_FRONTMATTER_LINES)
        lines.append(_MERMAID_HEADER)
        # 平铺区节点行（无 ":" 前缀 · M2 相对序保持 · FR-030/035）
        for node in self.nodes:
            if ":" not in node.id:
                lines.append(render_node_line(node))
        # 平铺区边（公共前缀为空或不在簇树 ⇒ M2 相对序保持）
        for edge in self.edges:
            common = _common_id_prefix(edge.source, edge.target)
            if common not in cluster_seen:
                lines.append(render_edge_line(edge))

        def render_cluster(prefix: str) -> list[str]:
            """簇块（上游 ``add_subgraph`` 布局同款）：簇头 → 成员节点行 → 成员边行
            → 嵌套簇（递归 · 只展开一级）→ ``end``。"""
            out = [f"\tsubgraph {prefix.rsplit(':', 1)[-1]}"]
            for node in self.nodes:
                if ":" in node.id and node.id.rsplit(":", 1)[0] == prefix:
                    out.append(render_node_line(node))
            for edge in self.edges:
                if _common_id_prefix(edge.source, edge.target) == prefix:
                    out.append(render_edge_line(edge))
            for child in cluster_order:
                if child.startswith(prefix + ":") and ":" not in child[len(prefix) + 1 :]:
                    out.extend(render_cluster(child))
            out.append("\tend")
            return out

        # 簇区（顶层簇 · 首现顺序 · 嵌套递归 · D-21）
        for prefix in cluster_order:
            if ":" not in prefix:
                lines.extend(render_cluster(prefix))
        lines.extend(_MERMAID_CLASSDEF_LINES)
        return "\n".join(lines) + "\n"

    def draw_mermaid_png(self) -> bytes:
        """导出**纯本地**的真实渲染 PNG 字节（C15 · B23F1 · 2026-12-17 增量）。

        接线 = renderer-contract §10 唯一路径：方法体内调用
        ``freegraph.rendering.render_png(self)``（默认 ``RenderOptions()``）——
        返回**反映真实图拓扑**的字节（全节点 / 全边含条件边 / 名称 / metadata /
        xray 簇盒 · FR-021/FR-023）；布局 / PNG 编码 / 字体**零重造**。

        图源同构（FR-022）：``Graph`` 结构与 mermaid 文本互为同构投影，内核
        **直读结构**（不解析文本 · 不再调用 :meth:`draw_mermaid` · MUST NOT
        另写生成器）。对任何合法 ``Graph`` 成功；零网络 / 零环境变量 /
        零文件副作用；同 ``Graph`` 同字节、**不同 ``Graph`` 不同字节**
        （内容相关 · FR-025）。

        惰性 import（调用时加载）= 具名例外 ``png-wiring-L1-L3``（裁定 13 ·
        T-3）：``import freegraph.contracts`` MUST NOT 连带加载
        ``freegraph.rendering``（G1 惰性不变量保持 · SC-022）。
        """
        from freegraph.rendering import render_png  # png-wiring-L1-L3（T-3）

        return render_png(self)
