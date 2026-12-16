# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""**图结构自有类型**的契约面断言 —— ``Graph`` / ``Node`` / ``Edge``。

覆盖 US3：字段清单逐字 / 缺省归一 / 冻结 / 不可哈希 / 字段级相等 /
JSON 可序列化 / 无对象引用字段。
"""

from __future__ import annotations

import ast
import inspect
import json
import types
from collections.abc import Mapping
from dataclasses import FrozenInstanceError, asdict, fields
from pathlib import Path
from typing import Any, Union, get_args, get_origin, get_type_hints

import pytest

import freegraph.contracts.graph as _graph_module
from freegraph.contracts import Edge, Graph, Node
from freegraph.contracts.graph import _escape_label, _metadata_entries, _safe_id

#: ``Node`` 的字段清单（**3 个**，逐字）——``data-model.md`` §3.1。
NODE_FIELDS = ["id", "name", "metadata"]

#: ``Edge`` 的字段清单（**4 个**，逐字）——``data-model.md`` §3.2。
#: ⚠️ 2026-11-26 · 上游对齐：第四个字段**改名**为上游的 ``data``（原 ``condition``）。
EDGE_FIELDS = ["source", "target", "data", "conditional"]

#: ``Graph`` 的字段清单（**2 个**，逐字）——``data-model.md`` §3.3。
GRAPH_FIELDS = ["nodes", "edges"]


# ── US3 · Node ─────────────────────────────────────────────────────────


class TestNode:
    """US3 · 图节点元素 —— 3 字段、别名归一、浅拷贝、不可变、不可哈希。"""

    def test_field_list_is_exactly_three(self) -> None:
        """字段清单 MUST **恰为**那 3 个（逐字）。"""
        assert [f.name for f in fields(Node)] == NODE_FIELDS

    def test_name_defaults_to_id(self) -> None:
        """``name`` 缺省时 MUST **归一为 ``id``**（构造后恒为 ``str``）。"""
        node = Node(id="a")
        assert node.name == "a"
        assert isinstance(node.name, str)

    def test_explicit_name_is_kept(self) -> None:
        """显式给出的别名 MUST 原样保留。"""
        assert Node(id="a", name="别名 A").name == "别名 A"

    def test_metadata_is_shallow_copied(self) -> None:
        """构造后改原 dict MUST NOT 影响实例。"""
        metadata: dict[str, Any] = {"kind": "llm"}
        node = Node(id="a", metadata=metadata)
        metadata["kind"] = "tampered"
        assert node.metadata == {"kind": "llm"}

    def test_is_frozen(self) -> None:
        """构造后改字段 MUST 抛 ``FrozenInstanceError``。"""
        node = Node(id="a")
        with pytest.raises(FrozenInstanceError):
            node.id = "b"  # type: ignore[misc]

    def test_is_unhashable(self) -> None:
        """``hash()`` MUST 抛 ``TypeError``（含映射字段 ⇒ 不可哈希）。"""
        with pytest.raises(TypeError):
            hash(Node(id="a"))

    def test_equality_is_field_level(self) -> None:
        """同字段值 ⇒ 相等；异值 ⇒ 不等。"""
        assert Node(id="a") == Node(id="a")
        assert Node(id="a") != Node(id="b")

    def test_is_json_serializable(self) -> None:
        """字段值 MUST 可 JSON 序列化。"""
        payload = json.dumps(asdict(Node(id="a", metadata={"k": "v"})))
        assert json.loads(payload)["id"] == "a"


# ── US3 · Edge ─────────────────────────────────────────────────────────


class TestEdge:
    """US3 · 边元素 —— 4 字段、缺省、不可变、**不可哈希**。"""

    def test_field_list_is_exactly_four(self) -> None:
        """字段清单 MUST **恰为**那 4 个（逐字）。"""
        assert [f.name for f in fields(Edge)] == EDGE_FIELDS

    def test_defaults(self) -> None:
        """``conditional`` 缺省 ``False``；``data`` 缺省 ``None``。"""
        edge = Edge(source="a", target="b")
        assert edge.conditional is False
        assert edge.data is None

    def test_conditional_edge_keeps_data(self) -> None:
        """条件边 MUST 能表达标签（上游同款槽位名 ``data``）。"""
        edge = Edge(source="a", target="b", conditional=True, data="route")
        assert edge.conditional is True
        assert edge.data == "route"

    def test_is_frozen(self) -> None:
        """构造后改字段 MUST 抛 ``FrozenInstanceError``。"""
        edge = Edge(source="a", target="b")
        with pytest.raises(FrozenInstanceError):
            edge.target = "c"  # type: ignore[misc]

    def test_is_unhashable(self) -> None:
        """``hash()`` MUST 抛 ``TypeError``。

        （``Edge`` 四字段**全是标量** ⇒ dataclass 会**自动生成** ``__hash__``
        ⇒ 必须**显式**写 ``__hash__ = None`` 才兑现「四类统一不可哈希」。）
        """
        with pytest.raises(TypeError):
            hash(Edge(source="a", target="b"))

    def test_equality_is_field_level(self) -> None:
        """同字段值 ⇒ 相等；异值 ⇒ 不等。"""
        assert Edge(source="a", target="b") == Edge(source="a", target="b")
        assert Edge(source="a", target="b") != Edge(source="a", target="c")

    def test_is_json_serializable(self) -> None:
        """字段值 MUST 可 JSON 序列化。"""
        payload = json.dumps(asdict(Edge(source="a", target="b")))
        assert json.loads(payload)["source"] == "a"

    def test_field_names_and_order_match_upstream(self) -> None:
        """字段名与顺序 MUST 与上游 ``langchain_core.runnables.graph.Edge`` **同名同序**。

        宪法原则 XI「照抄的三条纪律 ① **逐字**照抄（含上游的**命名**）」——
        本版 ``Edge`` 的第四字段原名 ``condition``，2026-11-26 改名为上游同槽位同名的
        ``data``（上游 ``langchain_core/runnables/graph.py:75``）⇒ 本断言把
        「同名同序」变成**可判定**，上游缺席时 skip（不判失败）。
        """
        langchain_core = pytest.importorskip("langchain_core.runnables.graph")
        assert EDGE_FIELDS == list(langchain_core.Edge._fields)

    def test_data_slot_is_narrowed_to_str(self) -> None:
        """``data`` 槽位 MUST **收窄**为 ``str | None``（上游 ``Stringifiable | None``）。

        ⇒ 类型收窄是本版与上游**唯一**的残留差异（**DIFF · 非更严**）⇒ 显式断言，
        免得日后有人「顺手放宽」把纯数据纪律破掉。
        """
        hints = get_type_hints(Edge)
        assert hints["data"] == (str | None)
        assert hints["conditional"] is bool


# ── US3 · Graph ────────────────────────────────────────────────────────


class TestGraph:
    """US3 · 图结构 —— 2 字段、元组容器、不可变、不可哈希。"""

    def test_field_list_is_exactly_two(self) -> None:
        """字段清单 MUST **恰为**那 2 个（逐字）。"""
        assert [f.name for f in fields(Graph)] == GRAPH_FIELDS

    def test_defaults_are_empty_tuples(self) -> None:
        """两个集合缺省 MUST 为**空元组**（不是 list）。"""
        graph = Graph()
        assert graph.nodes == ()
        assert graph.edges == ()

    def test_containers_are_tuples_of_pure_data_classes(self) -> None:
        """两个集合 MUST 是**元组**，元素 MUST 是本层纯数据类。"""
        graph = Graph(nodes=(Node(id="a"),), edges=(Edge(source="a", target="b"),))
        assert isinstance(graph.nodes, tuple)
        assert isinstance(graph.edges, tuple)
        assert all(isinstance(node, Node) for node in graph.nodes)
        assert all(isinstance(edge, Edge) for edge in graph.edges)

    def test_is_frozen(self) -> None:
        """构造后改字段 MUST 抛 ``FrozenInstanceError``。"""
        graph = Graph()
        with pytest.raises(FrozenInstanceError):
            graph.nodes = ()  # type: ignore[misc]

    def test_is_unhashable(self) -> None:
        """``hash()`` MUST 抛 ``TypeError``（元素不可哈希 ⇒ 自身不可哈希）。"""
        with pytest.raises(TypeError):
            hash(Graph())

    def test_equality_is_field_level(self) -> None:
        """同字段值 ⇒ 相等；异值 ⇒ 不等。"""
        assert Graph() == Graph()
        assert Graph(nodes=(Node(id="a"),)) != Graph(nodes=(Node(id="b"),))

    def test_is_json_serializable(self) -> None:
        """字段值 MUST 可 JSON 序列化。"""
        graph = Graph(nodes=(Node(id="a"),), edges=(Edge(source="a", target="b"),))
        payload = json.dumps(asdict(graph))
        decoded = json.loads(payload)
        assert decoded["nodes"][0]["id"] == "a"
        assert decoded["edges"][0]["target"] == "b"


# ── US3 · 纯数据纪律（无对象引用字段）──────────────────────────────────


class TestNoObjectReferenceFields:
    """US3 · 三个数据类的字段类型 MUST NOT 承载**对象引用**。"""

    @pytest.mark.parametrize(
        ("cls", "expected"),
        [(Node, NODE_FIELDS), (Edge, EDGE_FIELDS), (Graph, GRAPH_FIELDS)],
    )
    def test_field_types_are_pure_data(self, cls: type, expected: list[str]) -> None:
        """字段类型 MUST 落在「标量 / 映射 / 元组 / 本层纯数据类」之内。"""
        hints = get_type_hints(cls)
        assert list(hints) == expected
        for name, annotation in hints.items():
            assert _is_pure_data_type(annotation), (
                f"{cls.__name__}.{name} 的类型 {annotation!r} 不是纯数据类型"
            )


def _is_pure_data_type(annotation: Any) -> bool:
    """判定一个字段注解是否落在**纯数据白名单**之内。

    白名单：标量（``str`` / ``int`` / ``float`` / ``bool`` / ``None``）、
    ``Mapping[str, Any]``、``tuple[...]``（元素为标量或本层纯数据类）、
    以及本层纯数据类（``Node`` / ``Edge`` / ``Graph``）。
    """
    pure_data_classes = (Node, Edge, Graph)
    scalars = (str, int, float, bool, type(None))

    origin = get_origin(annotation)
    if origin is Union or origin is types.UnionType:
        return all(_is_pure_data_type(arg) for arg in get_args(annotation))
    if origin is tuple:
        args = [arg for arg in get_args(annotation) if arg is not Ellipsis]
        return bool(args) and all(_is_pure_data_type(arg) for arg in args)
    if origin is not None:
        if origin is Mapping:
            return get_args(annotation) == (str, Any)
        return False
    if annotation is Any:
        return False
    if isinstance(annotation, type) and issubclass(annotation, pure_data_classes):
        return True
    return annotation in scalars


# ── B22F1 · mermaid 文本导出（C14）────────────────────────────────────


class TestGraphMermaid:
    def test_empty_graph_is_legal_and_non_empty(self) -> None:
        # ⚠️ R-09 翻转（2026-12-16 · T-7 · 拆分而不删）——原断言（历史）：
        # assert Graph().draw_mermaid() == "graph TD;\n"
        # 新判词（FR-032/033）：空图 = frontmatter 常量块 + graph TD; + classDef 块。
        assert Graph().draw_mermaid() == (
            "---\nconfig:\n  flowchart:\n    curve: linear\n---\ngraph TD;\n"
            "\tclassDef default fill:#f2f0ff,line-height:1.2\n"
            "\tclassDef first fill-opacity:0\n"
            "\tclassDef last fill:#bfb6fc\n"
        )

    def test_header_nodes_and_edges(self) -> None:
        graph = Graph(
            nodes=(Node(id="a"), Node(id="b")),
            edges=(Edge(source="a", target="b"),),
        )
        text = graph.draw_mermaid()
        # ⚠️ R-10 翻转（T-7）——原：assert text.splitlines()[0] == "graph TD;"
        # 新判词（FR-032）：frontmatter 块起始 + graph TD; 存在且唯一。
        assert text.startswith("---\nconfig:\n  flowchart:\n    curve: linear\n---\n")
        assert text.count("graph TD;") == 1
        # ⚠️ R-11/R-12 翻转（T-7 · FR-034）——原：assert 'a["a"];' / 'b["b"];' in text
        # 新判词：a = 唯一无入边 ⇒ 体育场形 :::first；b = 唯一无出边 ⇒ :::last。
        assert 'a(["a"]):::first;' in text
        assert 'b(["b"]):::last;' in text
        assert "a --> b;" in text  # 边行格式不变（FR-035）
        # ⚠️ R-13 翻转（T-7 · 契约 §9.1.4 豁免行清单）——原：全行 endswith(";")
        # 新判词：frontmatter 块 / classDef / subgraph / end 行豁免；节点/边行判据保持。
        def _exempt(line: str) -> bool:
            return (
                line in ("---", "config:", "  flowchart:", "    curve: linear")
                or line.startswith(("\tclassDef", "\tsubgraph "))
                or line == "\tend"
            )

        assert all(
            line.endswith(";")
            for line in text.splitlines()
            if line.strip() and not _exempt(line)
        )

    def test_conditional_edges_are_dashed_with_or_without_label(self) -> None:
        graph = Graph(
            nodes=(Node(id="a"), Node(id="b")),
            edges=(
                Edge(source="a", target="b", conditional=True, data="route"),
                Edge(source="a", target="b", conditional=True, data=None),
            ),
        )
        text = graph.draw_mermaid()
        assert "a -. &nbsp;route&nbsp; .-> b;" in text
        assert "a -.-> b;" in text

    def test_special_characters_are_escaped(self) -> None:
        graph = Graph(nodes=(Node(id='a"b'), Node(id="x\ny")))
        text = graph.draw_mermaid()
        assert _safe_id('a"b') == 'a\\22b'
        assert _safe_id("x\ny") == "x\\ay"
        assert "#quot;" in text
        assert "<br/>" in text
        assert "\n" not in text.split('["', 1)[1].split('"]', 1)[0]
        assert "mermaid.ink" not in text
        assert "http://" not in text and "https://" not in text

    def test_label_escape_is_deterministic_and_covers_all_entities(self) -> None:
        raw = 'a"b\n<c>&d|e\\f#g'
        escaped = _escape_label(raw)
        assert escaped == "a#quot;b<br/>#lt;c#gt;#amp;d#124;e#92;f#35;g"
        assert _escape_label(raw) == escaped

    def test_draw_mermaid_is_deterministic(self) -> None:
        graph = Graph(
            nodes=(Node(id="a"), Node(id="b")),
            edges=(Edge(source="a", target="b"),),
        )
        assert graph.draw_mermaid() == graph.draw_mermaid()

    def test_non_ascii_names_use_safe_ids(self) -> None:
        graph = Graph(nodes=(Node(id="中文"), Node(id="🙂")))
        text = graph.draw_mermaid()
        # ⚠️ R-14 翻转（2026-12-16 · T-7 · 拆分而不删）——原：assert text.startswith("graph TD;")
        # 新判词（FR-032）：frontmatter 块起始；安全 id 判据不变。
        assert text.startswith("---\nconfig:\n  flowchart:\n    curve: linear\n---\ngraph TD;\n")
        assert "\\4e2d\\6587" in text
        assert "\\1f642" in text


# ── B22F1 · 节点 metadata 渲染（C14 · 2026-11-26 上游对齐 P4）─────────────


class TestGraphMermaidMetadata:
    """``draw_mermaid`` MUST 渲染 ``Node.metadata``（**上游同款** · `graph_mermaid.py:183-188`）。

    格式：``name<hr/><small><em>k = v</em></small>``，多行以换行分隔；
    只有**标量 / 标量序列**可渲染，其余**静默跳过**。
    """

    def test_scalar_metadata_is_rendered(self) -> None:
        text = Graph(
            nodes=(Node(id="a", metadata={"owner": "ops", "defer": True, "n": 3}),)
        ).draw_mermaid()
        assert "a<hr/><small><em>owner = ops" in text
        assert "defer = True" in text
        assert "n = 3" in text
        assert "</em></small>" in text

    def test_sequence_metadata_is_rendered_and_set_is_sorted(self) -> None:
        text = Graph(
            nodes=(
                Node(id="a", metadata={"tags": ["x", "y"], "s": {2, 1}}),
            )
        ).draw_mermaid()
        assert "tags = x, y" in text
        assert "s = 1, 2" in text  # set 先排序（上游同款）

    def test_unrenderable_metadata_is_skipped_silently(self) -> None:
        text = Graph(
            nodes=(
                Node(id="a", metadata={"nested": {"no": 1}, "obj": object(), "keep": "v"}),
            )
        ).draw_mermaid()
        assert "nested" not in text
        assert "obj" not in text
        assert "keep = v" in text

    def test_empty_metadata_leaves_label_unchanged(self) -> None:
        # ⚠️ R-15 翻转（2026-12-16 · T-7 · 拆分而不删）——原断言（历史）：
        # assert Graph(nodes=(Node(id="a"),)).draw_mermaid() == 'graph TD;\n\ta["a"];\n'
        # 新判词：frontmatter + 单节点（first==last ⇒ :::last · D-18）+ classDef。
        assert Graph(nodes=(Node(id="a"),)).draw_mermaid() == (
            "---\nconfig:\n  flowchart:\n    curve: linear\n---\ngraph TD;\n"
            '\ta(["a"]):::last;\n'
            "\tclassDef default fill:#f2f0ff,line-height:1.2\n"
            "\tclassDef first fill-opacity:0\n"
            "\tclassDef last fill:#bfb6fc\n"
        )

    def test_metadata_values_are_escaped_before_html_wrapping(self) -> None:
        text = Graph(
            nodes=(Node(id="a", metadata={"k": "x<b>&y"}),)
        ).draw_mermaid()
        # 值被转义；而包裹用的 ``<hr/>`` / ``<small>`` / ``<em>`` 标签本身不会被转义。
        assert "k = x#lt;b#gt;#amp;y" in text
        assert "<b>" not in text
        assert "<small><em>" in text

    def test_metadata_rendering_is_deterministic(self) -> None:
        graph = Graph(nodes=(Node(id="a", metadata={"k": "v", "s": {3, 1, 2}}),))
        assert graph.draw_mermaid() == graph.draw_mermaid()


def test_metadata_entries_are_the_raw_single_source() -> None:
    """B33F1：``_metadata_entries`` 返回原始 key/value；``draw_mermaid`` 仍负责转义。"""
    entries = _metadata_entries(
        {"defer": True, "n": 3, "tags": ["b", "a"], "s": {2, 1}, "skip": {"x": 1}}
    )
    assert entries == [
        ("defer", "True"),
        ("n", "3"),
        ("tags", "b, a"),
        ("s", "1, 2"),
    ]


# ── B22F1 增量（2026-12-16 · T-7 · 裁定 9）· xray 渲染消费核对 ──────────
#
# 判据权威 = spec 增量节 FR-030…FR-039 / SC-019…SC-027；契约 =
# contracts/graph-export-contract.md §9。上游母版 = langchain-core 1.9.1
# graph_mermaid.py:131-292（行号 2026-12-16 重核 · spec §1.1）。


#: frontmatter 常量块（FR-032 · 上游 :144-152 默认形态 · 硬编码）
_FRONTMATTER = "---\nconfig:\n  flowchart:\n    curve: linear\n---\n"

#: classDef 常量块（FR-033 · NodeStyles 缺省三行 · :289-291）
_CLASSDEF = (
    "\tclassDef default fill:#f2f0ff,line-height:1.2\n"
    "\tclassDef first fill-opacity:0\n"
    "\tclassDef last fill:#bfb6fc"
)


class TestGraphMermaidXrayRender:
    """增量渲染判词（T064）：①–⑤ 红先判词 + ⑥ 守卫件（预期即绿）。"""

    # ① 簇框主体（FR-030 · SC-019/020）

    def test_cluster_single_level_grouping(self) -> None:
        """单层簇：成员入簇 · 簇间边留平铺区 · first/last 形状入簇照样生效。"""
        graph = Graph(
            nodes=(Node(id="a"), Node(id="b:c1", name="c1"), Node(id="b:c2", name="c2")),
            edges=(Edge(source="a", target="b:c1"), Edge(source="b:c1", target="b:c2")),
        )
        text = graph.draw_mermaid()
        assert '\ta(["a"]):::first;' in text  # a = 唯一无入边
        assert "\tsubgraph b\n" in text  # 簇头 = 前缀末段
        assert '\tb\\3ac1["c1"];' in text  # 簇内成员行（裸名）
        assert '\tb\\3ac2(["c2"]):::last;' in text  # 簇内 last 形状
        assert "\tend\n" in text
        assert "\ta --> b\\3ac1;" in text  # 跨簇边留平铺区（公共前缀 = 空）
        # 簇内边行在簇头与 end 之间
        assert text.index("\tsubgraph b\n") < text.index("\tb\\3ac1 --> b\\3ac2;") < text.index(
            "\tend\n"
        )

    def test_cluster_nested_levels(self) -> None:
        """多级前缀 ⇒ 嵌套簇（只展开一级递归 · E-18 同形）。"""
        graph = Graph(
            nodes=(
                Node(id="m:x1", name="x1"),
                Node(id="m:n:y1", name="y1"),
                Node(id="m:n:y2", name="y2"),
            ),
            edges=(
                Edge(source="m:x1", target="m:n:y1"),
                Edge(source="m:n:y1", target="m:n:y2"),
            ),
        )
        text = graph.draw_mermaid()
        i_m = text.index("\tsubgraph m\n")
        i_x1 = text.index('\tm\\3ax1(["x1"]):::first;')
        i_edge_m = text.index("\tm\\3ax1 --> m\\3an\\3ay1;")
        i_n = text.index("\tsubgraph n\n")
        i_y1 = text.index('\tm\\3an\\3ay1["y1"];')
        i_y2 = text.index('\tm\\3an\\3ay2(["y2"]):::last;')
        i_edge_n = text.index("\tm\\3an\\3ay1 --> m\\3an\\3ay2;")
        # 布局：subgraph m → 成员 → 簇 m 边 → subgraph n → 成员 → 簇 n 边 → end → end
        assert i_m < i_x1 < i_edge_m < i_n < i_y1 < i_y2 < i_edge_n
        assert text.count("\tend\n") == 2
        # 嵌套闭合：两个 end 都在 subgraph n 之后
        assert text.index("\tend\n") > i_n and text.rindex("\tend\n") > i_n

    def test_empty_cluster_renders(self) -> None:
        """空簇（簇内零边）也成簇（E-19 · :276-287 同款语义）。"""
        graph = Graph(nodes=(Node(id="s:only", name="only"),))
        text = graph.draw_mermaid()
        assert "\tsubgraph s\n" in text
        # first == last ⇒ :::last 胜出（D-18 怪癖）
        assert '\ts\\3aonly(["only"]):::last;' in text
        assert " --> " not in text  # 无内部边

    def test_isolated_cluster_and_fallback(self) -> None:
        """孤立簇（与父图无边相连）成簇；多无入边/无出边 ⇒ first/last 回落（E-20/21/22）。"""
        graph = Graph(
            nodes=(Node(id="a"), Node(id="d:x", name="x"), Node(id="d:y", name="y")),
            edges=(Edge(source="d:x", target="d:y"),),
        )
        text = graph.draw_mermaid()
        assert ":::first" not in text and ":::last" not in text  # 回落：无类标记
        assert '\ta["a"];' in text  # 平铺区散节点（不入簇）
        assert "\tsubgraph d\n" in text
        assert "\td\\3ax --> d\\3ay;" in text  # 簇内边
        assert text.index("\tsubgraph d\n") > text.index('\ta["a"];')

    # ② 外观三件（FR-032 / FR-033 / FR-034 · SC-023）

    def test_frontmatter_head_and_classdef_tail(self) -> None:
        graph = Graph(
            nodes=(Node(id="a"), Node(id="b")),
            edges=(Edge(source="a", target="b"),),
        )
        text = graph.draw_mermaid()
        assert text.startswith(_FRONTMATTER + "graph TD;\n")
        assert text.endswith(_CLASSDEF + "\n")
        assert text.count("graph TD;") == 1  # 存在且唯一

    def test_empty_graph_frontmatter_and_classdef_only(self) -> None:
        """空图 = frontmatter + graph TD; + classDef（FR-033 无条件输出）。"""
        assert Graph().draw_mermaid() == _FRONTMATTER + "graph TD;\n" + _CLASSDEF + "\n"

    def test_first_last_stadium_shapes(self) -> None:
        graph = Graph(
            nodes=(Node(id="a"), Node(id="b")),
            edges=(Edge(source="a", target="b"),),
        )
        text = graph.draw_mermaid()
        assert '\ta(["a"]):::first;' in text
        assert '\tb(["b"]):::last;' in text

    def test_first_eq_last_single_node_last_wins(self) -> None:
        """单节点图 first == last ⇒ :::last 胜出（上游 format_dict 按序覆盖怪癖 · D-18）。"""
        text = Graph(nodes=(Node(id="a"),)).draw_mermaid()
        assert '\ta(["a"]):::last;' in text
        assert ":::first" not in text

    def test_fallback_plain_format_without_class_marks(self) -> None:
        """检测失败（多无入边）⇒ 回落 M2 普通格式 · 无类标记（FR-034② · 不变量锁）。"""
        text = Graph(nodes=(Node(id="a"), Node(id="b"))).draw_mermaid()
        assert ":::first" not in text and ":::last" not in text
        assert '\ta["a"];' in text and '\tb["b"];' in text

    def test_p_wrap_markdown_special_names(self) -> None:
        """裸名首尾 ∈ {*, _, `} ⇒ <p> 包裹（转义后裸包 · D-22）。"""
        graph = Graph(
            nodes=(Node(id="_x_"), Node(id="*a*"), Node(id="`z`"), Node(id="a_b"))
        )
        text = graph.draw_mermaid()
        assert '["<p>_x_</p>"]' in text
        assert '["<p>*a*</p>"]' in text
        assert '["<p>`z`</p>"]' in text
        assert '["a_b"]' in text  # 首尾不均属特殊字符 ⇒ 不包裹

    def test_edge_label_fold_over_9_words(self) -> None:
        """>9 词折行（D-20 · 先分词 → 逐词转义 → token 裸插）；≤9 词不折。"""
        ten = "w1 w2 w3 w4 w5 w6 w7 w8 w9 w10"
        graph = Graph(
            nodes=(Node(id="a"), Node(id="b")),
            edges=(
                Edge(source="a", target="b", data=ten, conditional=True),
            ),
        )
        text = graph.draw_mermaid()
        assert (
            "\ta -. &nbsp;w1 w2 w3 w4 w5 w6 w7 w8 w9&nbsp<br>&nbspw10&nbsp; .-> b;"
            in text
        )
        nine = "w1 w2 w3 w4 w5 w6 w7 w8 w9"
        graph9 = Graph(
            nodes=(Node(id="a"), Node(id="b")),
            edges=(Edge(source="a", target="b", data=nine, conditional=True),),
        )
        assert "&nbsp<br>&nbsp" not in graph9.draw_mermaid()

    # ③ 重名失败（FR-031 · SC-022）

    def test_duplicate_cluster_tail_raises_value_error(self) -> None:
        """簇末段冲突 ⇒ 内置 ValueError 点名（输出前预扫描 · D-19）。"""
        graph = Graph(
            nodes=(Node(id="a:x", name="x"), Node(id="b:a:y", name="y")),
        )
        with pytest.raises(ValueError) as excinfo:
            graph.draw_mermaid()
        assert "'a'" in str(excinfo.value)  # 消息点名重复簇名

    # ④ 确定性（FR-038⑤ · SC-027）

    def test_determinism_including_clusters(self) -> None:
        graph = Graph(
            nodes=(
                Node(id="a"),
                Node(id="b:c1", name="c1"),
                Node(id="b:n:d1", name="d1"),
            ),
            edges=(
                Edge(source="a", target="b:c1"),
                Edge(source="b:c1", target="b:n:d1"),
            ),
        )
        assert graph.draw_mermaid() == graph.draw_mermaid()

    # ⑤ 普通行逐字不变（FR-035 · 不变量锁 · 实现前后皆绿）

    def test_plain_node_and_edge_lines_unchanged(self) -> None:
        graph = Graph(
            nodes=(Node(id="a"), Node(id="b"), Node(id="c")),
            edges=(Edge(source="a", target="b"), Edge(source="b", target="c")),
        )
        text = graph.draw_mermaid()
        assert '\tb["b"];' in text  # 非 first/last ⇒ M2 普通格式逐字不变
        assert "\ta --> b;" in text
        assert "\tb --> c;" in text
        assert '\ta(["a"]):::first;' in text  # first 形状叠加
        assert '\tc(["c"]):::last;' in text

    # ⑥ 守卫件（FR-036 结构断言 · 预期即绿 · 先例 B10F1 I-19）

    def test_guard_fr036_single_source_of_truth_and_signature(self) -> None:
        """AST 单一事实源：代码字符串字面量含 ``graph TD;`` 者恰 1 处（排除
        docstring）⇒ 无平行生成器；``draw_mermaid`` 签名无参（X-11）。"""
        source = Path(_graph_module.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        docstrings: set[int] = set()
        for node in ast.walk(tree):
            if isinstance(
                node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            ):
                body = getattr(node, "body", [])
                if (
                    body
                    and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                    and isinstance(body[0].value.value, str)
                ):
                    docstrings.add(id(body[0].value))
        literals = [
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in docstrings
            and "graph TD;" in node.value
        ]
        assert len(literals) == 1, f"预期恰 1 处代码字面量含 graph TD; 实际 {len(literals)}"
        params = list(inspect.signature(Graph.draw_mermaid).parameters)
        assert params == ["self"], f"draw_mermaid 必须无参（X-11） 实际 {params}"


class TestGraphMermaidXrayCompanion:
    """US-B 配套面判词（T068 · FR-035 / FR-038 · SC-024 / SC-025）。

    契约层用手工 ``Graph`` 验证渲染共存（**构建器路径**的 metadata/defer 簇内
    共存由差分 XR-07 对拍覆盖 · T070）。"""

    def test_metadata_and_defer_coexist_inside_cluster(self) -> None:
        """SC-024：簇内节点行照常渲染 metadata（X-04 / P4 口径 · FR-038②）。"""
        graph = Graph(
            nodes=(
                Node(id="s:a", name="a", metadata={"defer": True, "owner": "ops"}),
                Node(id="s:b", name="b"),
            ),
            edges=(Edge(source="s:a", target="s:b"),),
        )
        text = graph.draw_mermaid()
        assert "\tsubgraph s\n" in text
        # 簇内 metadata 段（多行 <br/> 纪律不变）
        assert 'a<hr/><small><em>defer = True' in text or "defer = True" in text
        assert "owner = ops" in text
        # 簇内边行
        assert "\ts\\3aa --> s\\3ab;" in text

    def test_special_characters_inside_cluster_stay_escaped(self) -> None:
        """SC-025：特殊字符名在簇内照样转义 + ``["..."]`` 容器（FR-035 · D-04 零回归）。"""
        graph = Graph(nodes=(Node(id='s:a"b', name='a"b'),))
        text = graph.draw_mermaid()
        assert "\tsubgraph s\n" in text
        assert '#quot;' in text
        assert '\ts\\3a\\22b["a#quot;b"];' in text or 'a#quot;b' in text
        # 无裸换行 / 无未转义引号进入容器
        label_region = text.split('["', 1)[1].split('"]', 1)[0]
        assert "\n" not in label_region

    def test_unreachable_flat_node_stays_outside_clusters(self) -> None:
        """FR-038③：不可达业务节点（无 ``:`` 前缀）留平铺区 · 不入簇（E-20）。"""
        graph = Graph(
            nodes=(Node(id="ghost"), Node(id="s:x", name="x")),
            edges=(),
        )
        text = graph.draw_mermaid()
        i_ghost = text.index('\tghost["ghost"];')
        i_cluster = text.index("\tsubgraph s\n")
        assert i_ghost < i_cluster  # 平铺区在簇区之前（D-21 布局）
        # ghost 无任何边行
        assert "ghost -->" not in text and "--> ghost" not in text
