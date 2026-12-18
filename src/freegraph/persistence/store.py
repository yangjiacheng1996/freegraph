# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""L2 持久化层 · **`InMemoryStore`** —— 上游 ``BaseStore`` 的零依赖内存实现（B31F1）。

上游母版（版本 1.2.11 · 2026-12-13 核实 · **行为面逐字照抄**；锚点一律写
「上游 + 仓内相对路径」—— B14F1 X-09 同口径门禁：``persistence/**`` 全文禁
上游包名字面量）：

* ``store/memory/__init__.py``：``InMemoryStore``（``:136`` · ``__slots__`` 四元
  ``:176-181`` · ``__init__ :183`` · ``batch :206`` · ``_filter_items :238`` ·
  ``_batch_search :302`` · ``_prepare_ops :375`` · ``_apply_put_ops :404`` ·
  ``_extract_texts :418`` · ``_insertinmem_store :446`` ·
  ``_handle_list_namespaces :460``）+ 模块级 ``_cosine_similarity :493`` /
  ``_does_match :525`` / ``_compare_values :551`` / ``_apply_operator :577``；
* ``store/base/__init__.py``：五方法包装器（``get :756`` / ``search :779`` /
  ``put :856`` / ``delete :937`` / ``list_namespaces :946``）+ ``_validate_namespace
  :1263`` + TTL 守卫 ``:920-924`` + ``_ensure_refresh :1286`` / ``_ensure_ttl :1297``；
* ``store/base/embed.py``：``get_text_at_path :233`` / ``tokenize_path :333``
  （**纯标准库整段照抄** · 唯一排除 = ``:17`` 的第三方 embeddings import · X-01）。

⚠️ **与上游的登记差异（全部已登记 · 拆分而不删母版语义）**：

* **X-01（自研区 ①）**：``index["embed"]`` = **鸭子 embedding callable**
  （``fn(list[str]) -> list[list[float]]`` · 上游 ``ensure_embeddings`` 走第三方
  embeddings 硬依赖（``store/base/embed.py:17``）⇒ 宪法 I / II 红线）；
  query 向量 = ``fn([text])[0]``
  （上游 ``EmbeddingsLambda.embed_query`` ``embed.py:182-195`` 同构）；
* **订正 ①（Q-13）**：``batch`` **不经** ``_dedupe_ops``（其属 ``AsyncBatchedBaseStore`` ·
  B30F1）—— 重复 op 语义 = ``_prepare_ops``（PutOp ``(ns,key)`` 折叠 / 其余逐位 /
  未知 op ``ValueError``）；
* **订正 ②（FR-010）**：查询 embedding **同步直调**（上游 ``_embed_search_queries``
  用 ``ThreadPoolExecutor`` ``memory:277`` ⇒ 零后台线程红线）—— 可观察结果同款；
* **X-04（STRICTER · 自研区 ②）**：``query`` 非 ``None`` 而 store 无 index/embeddings
  ⇒ **显式失败**（上游静默忽略 query —— 缺陷类 · 更确定口径）；
* **numpy 零引入**：上游 ``_check_numpy`` 加速分支 + 「NumPy not found」提示
  **不照抄**（零依赖红线 · 纯 Python 余弦 = 兼容面 · P-22）；
* **TTL 怪癖照抄（P-11 · MUST NOT 修正）**：``supports_ttl = False`` ⇒
  ``put(ttl=<非 None 非哨兵>)`` 抛 ``NotImplementedError``（文案 ``base:921-923``
  逐字 · 类名插值 ``InMemoryStore`` 两侧同名 ⇒ 文案全同）。

**对应契约**：C20（六方法实现）· spec ``specs/b31f1-store/``（FR-001…FR-004 /
FR-009 / FR-010 · C-1 / C-5 / C-6 / C-7）。
"""

from __future__ import annotations

import asyncio
import json
from collections import defaultdict
from collections.abc import Callable, Iterable
from datetime import datetime, timezone
from typing import Any

from freegraph.contracts.errors import InvalidNamespaceError
from freegraph.contracts.store import (
    _NOT_PROVIDED,
    _RESERVED_ROOT_LABEL,
    _NotProvided,
    GetOp,
    IndexConfig,
    Item,
    ListNamespacesOp,
    MatchCondition,
    Op,
    PutOp,
    Result,
    SearchItem,
    SearchOp,
)

__all__ = ["InMemoryStore"]

#: X-04（STRICTER）失败文案（tasks 轮定稿 · 无商标字样 · KR-12 守卫兼容）
_QUERY_WITHOUT_INDEX = (
    "search(query=...) requires a store configured with `index` "
    "(an embedding callable); freegraph fails explicitly instead of "
    "silently ignoring the query (B31F1 X-04 · STRICTER vs upstream)."
)


def _validate_namespace(namespace: tuple[str, ...]) -> None:
    """命名空间校验（5 规则 · 文案逐字上游 ``base:1263-1284`` · **仅 put 调用**）。

    校验矩阵（Q-4 · D-08 钉死）：仅 ``put`` 路径校验 —— get / search / delete /
    list_namespaces / batch 直落不校验（上游同款）。
    """
    if not namespace:
        raise InvalidNamespaceError("Namespace cannot be empty.")
    for label in namespace:
        if not isinstance(label, str):
            raise InvalidNamespaceError(
                f"Invalid namespace label '{label}' found in {namespace}. Namespace labels"
                f" must be strings, but got {type(label).__name__}."
            )
        if "." in label:
            raise InvalidNamespaceError(
                f"Invalid namespace label '{label}' found in {namespace}. Namespace labels"
                f" cannot contain periods ('.')."
            )
        elif not label:
            raise InvalidNamespaceError(
                f"Namespace labels cannot be empty strings. Got {label} in {namespace}"
            )
    if namespace[0] == _RESERVED_ROOT_LABEL:
        raise InvalidNamespaceError(
            f'Root label for namespace cannot be "{_RESERVED_ROOT_LABEL}". '
            f"Got: {namespace}"
        )


def _ensure_refresh(ttl_config: dict | None, refresh_ttl: bool | None = None) -> bool:
    """TTL 刷新缺省归一（上游 ``base:1286-1294`` 逐字）。"""
    if refresh_ttl is not None:
        return refresh_ttl
    if ttl_config is not None:
        return ttl_config.get("refresh_on_read", True)
    return True


def _ensure_ttl(
    ttl_config: dict | None,
    ttl: float | None | _NotProvided = _NOT_PROVIDED,
) -> float | None:
    """TTL 缺省归一（上游 ``base:1297-1305`` 逐字）。"""
    if ttl is _NOT_PROVIDED:
        if ttl_config:
            return ttl_config.get("default_ttl")
        return None
    return ttl


def tokenize_path(path: str) -> list[str]:
    """路径分词（上游 ``embed.py:333-402`` **纯标准库整段照抄**）。

    语法：``a.b`` / ``arr[0]`` / ``arr[-1]`` / ``arr[*]`` / ``{f1,f2}`` / ``*``。
    """
    if not path:
        return []

    tokens = []
    current: list[str] = []
    i = 0
    while i < len(path):
        char = path[i]

        if char == "[":  # Handle array index
            if current:
                tokens.append("".join(current))
                current = []
            bracket_count = 1
            index_chars = ["["]
            i += 1
            while i < len(path) and bracket_count > 0:
                if path[i] == "[":
                    bracket_count += 1
                elif path[i] == "]":
                    bracket_count -= 1
                index_chars.append(path[i])
                i += 1
            tokens.append("".join(index_chars))
            continue

        elif char == "{":  # Handle multi-field selection
            if current:
                tokens.append("".join(current))
                current = []
            brace_count = 1
            field_chars = ["{"]
            i += 1
            while i < len(path) and brace_count > 0:
                if path[i] == "{":
                    brace_count += 1
                elif path[i] == "}":
                    brace_count -= 1
                field_chars.append(path[i])
                i += 1
            tokens.append("".join(field_chars))
            continue

        elif char == ".":  # Handle regular field
            if current:
                tokens.append("".join(current))
                current = []
        else:
            current.append(char)
        i += 1

    if current:
        tokens.append("".join(current))

    return tokens


def get_text_at_path(obj: Any, path: str | list[str]) -> list[str]:
    """按路径表达式取文本（上游 ``embed.py:233-331`` **纯标准库整段照抄**）。"""
    if not path or path == "$":
        return [json.dumps(obj, sort_keys=True, ensure_ascii=False)]

    tokens = tokenize_path(path) if isinstance(path, str) else path

    def _extract_from_obj(obj: Any, tokens: list[str], pos: int) -> list[str]:
        if pos >= len(tokens):
            if isinstance(obj, (str, int, float, bool)):
                return [str(obj)]
            elif obj is None:
                return []
            elif isinstance(obj, (list, dict)):
                return [json.dumps(obj, sort_keys=True, ensure_ascii=False)]
            return []

        token = tokens[pos]
        results = []

        if token.startswith("[") and token.endswith("]"):
            if not isinstance(obj, list):
                return []

            index = token[1:-1]
            if index == "*":
                for item in obj:
                    results.extend(_extract_from_obj(item, tokens, pos + 1))
            else:
                try:
                    idx = int(index)
                    if idx < 0:
                        idx = len(obj) + idx
                    if 0 <= idx < len(obj):
                        results.extend(_extract_from_obj(obj[idx], tokens, pos + 1))
                except (ValueError, IndexError):
                    return []

        elif token.startswith("{") and token.endswith("}"):
            if not isinstance(obj, dict):
                return []

            fields = [f.strip() for f in token[1:-1].split(",")]
            for field in fields:
                nested_tokens = tokenize_path(field)
                if nested_tokens:
                    current_obj: dict | None = obj
                    for nested_token in nested_tokens:
                        if (
                            isinstance(current_obj, dict)
                            and nested_token in current_obj
                        ):
                            current_obj = current_obj[nested_token]
                        else:
                            current_obj = None
                            break
                    if current_obj is not None:
                        if isinstance(current_obj, (str, int, float, bool)):
                            results.append(str(current_obj))
                        elif isinstance(current_obj, (list, dict)):
                            results.append(
                                json.dumps(
                                    current_obj, sort_keys=True, ensure_ascii=False
                                )
                            )

        # Handle wildcard
        elif token == "*":
            if isinstance(obj, dict):
                for value in obj.values():
                    results.extend(_extract_from_obj(value, tokens, pos + 1))
            elif isinstance(obj, list):
                for item in obj:
                    results.extend(_extract_from_obj(item, tokens, pos + 1))

        # Handle regular field
        else:
            if isinstance(obj, dict) and token in obj:
                results.extend(_extract_from_obj(obj[token], tokens, pos + 1))

        return results

    return _extract_from_obj(obj, tokens, 0)


def _cosine_similarity(X: list[float], Y: list[list[float]]) -> list[float]:
    """余弦相似度（上游 ``memory:493-523`` **纯 Python 分支照抄** · numpy 分支
    与「NumPy not found」提示不照抄 —— 零依赖红线 · P-22）。"""
    if not Y:
        return []
    similarities = []
    for y in Y:
        dot_product = sum(a * b for a, b in zip(X, y, strict=False))
        norm1 = sum(a * a for a in X) ** 0.5
        norm2 = sum(a * a for a in y) ** 0.5
        similarity = dot_product / (norm1 * norm2) if norm1 > 0 and norm2 > 0 else 0.0
        similarities.append(similarity)

    return similarities


def _does_match(match_condition: MatchCondition, key: tuple[str, ...]) -> bool:
    """命名空间匹配（上游 ``memory:525-548`` 逐字 · 含 ``"*"`` 通配）。"""
    match_type = match_condition.match_type
    path = match_condition.path

    if len(key) < len(path):
        return False

    if match_type == "prefix":
        for k_elem, p_elem in zip(key, path, strict=False):
            if p_elem == "*":
                continue  # Wildcard matches any element
            if k_elem != p_elem:
                return False
        return True
    elif match_type == "suffix":
        for k_elem, p_elem in zip(reversed(key), reversed(path), strict=False):
            if p_elem == "*":
                continue
            if k_elem != p_elem:
                return False
        return True
    else:
        raise ValueError(f"Unsupported match type: {match_type}")


def _compare_values(item_value: Any, filter_value: Any) -> bool:
    """JSONB 式值比较（上游 ``memory:551-575`` 逐字）。"""
    if isinstance(filter_value, dict):
        if any(k.startswith("$") for k in filter_value):
            return all(
                _apply_operator(item_value, op_key, op_value)
                for op_key, op_value in filter_value.items()
            )
        if not isinstance(item_value, dict):
            return False
        return all(
            _compare_values(item_value.get(k), v) for k, v in filter_value.items()
        )
    elif isinstance(filter_value, (list, tuple)):
        return (
            isinstance(item_value, (list, tuple))
            and len(item_value) == len(filter_value)
            and all(
                _compare_values(iv, fv)
                for iv, fv in zip(item_value, filter_value, strict=False)
            )
        )
    else:
        return item_value == filter_value


def _apply_operator(value: Any, operator: str, op_value: Any) -> bool:
    """filter 操作符（上游 ``memory:577-591`` 逐字含文案）。"""
    if operator == "$eq":
        return value == op_value
    elif operator == "$gt":
        return float(value) > float(op_value)
    elif operator == "$gte":
        return float(value) >= float(op_value)
    elif operator == "$lt":
        return float(value) < float(op_value)
    elif operator == "$lte":
        return float(value) <= float(op_value)
    elif operator == "$ne":
        return value != op_value
    else:
        raise ValueError(f"Unsupported operator: {operator}")


class InMemoryStore:
    """**零依赖内存 store** —— 上游 ``InMemoryStore`` 同构实现（C20 六方法）。

    语义母版 = 上游 ``store/memory/__init__.py`` + ``base`` 包装器族（本文件头
    锚点清单）· 怪癖照抄：TTL 不支持（``supports_ttl = False``）/ put value 不校验 /
    delete 未命中静默 / batch 重复 op 经 ``_prepare_ops`` 折叠（非 ``_dedupe_ops``）。
    """

    #: TTL 支持缺省（上游 ``base:727`` ``supports_ttl: bool = False`` ·
    #: ``InMemoryStore`` 无覆写 —— **MUST NOT 修正**（P-11 怪癖））
    supports_ttl: bool = False
    #: TTL 配置（上游 ``base:728`` 类属性 · 本实现恒 ``None`` —— 无 ttl 构造参数）
    ttl_config: dict | None = None

    __slots__ = (
        "_data",
        "_vectors",
        "index_config",
        "embeddings",
    )

    def __init__(self, *, index: IndexConfig | None = None) -> None:
        # Both _data and _vectors are wrapped in the In-memory API
        # Do not change their names（上游注释逐字保留 —— 名称即契约）
        self._data: dict[tuple[str, ...], dict[str, Item]] = defaultdict(dict)
        # [ns][key][path]
        self._vectors: dict[
            tuple[str, ...], dict[str, dict[str, list[float]]]
        ] = defaultdict(lambda: defaultdict(dict))
        self.index_config = index
        if self.index_config:
            self.index_config = self.index_config.copy()
            # X-01：鸭子归一 —— 上游 ensure_embeddings（第三方 embeddings 边界）
            # 替换为鸭子 callable 直存（判定面 = 可调用 + 返回向量序列）
            self.embeddings: Callable[[list[str]], list[list[float]]] | None = (
                self.index_config.get("embed")
            )
            self.index_config["__tokenized_fields"] = [
                (p, tokenize_path(p)) if p != "$" else (p, p)
                for p in (self.index_config.get("fields") or ["$"])
            ]
        else:
            self.index_config = None
            self.embeddings = None

    # ── C20 六方法（包装器 = 上游 base 同款「组 op → batch」形态）──

    def get(
        self,
        namespace: tuple[str, ...],
        key: str,
        *,
        refresh_ttl: bool | None = None,
    ) -> Item | None:
        """取一项（未命中 ⇒ ``None`` · 不校验 namespace · 上游 ``base:756-776``）。"""
        return self.batch(
            [GetOp(namespace, str(key), _ensure_refresh(self.ttl_config, refresh_ttl))]
        )[0]

    def search(
        self,
        namespace_prefix: tuple[str, ...],
        /,
        *,
        query: str | None = None,
        filter: dict[str, Any] | None = None,
        limit: int = 10,
        offset: int = 0,
        refresh_ttl: bool | None = None,
    ) -> list[SearchItem]:
        """前缀检索（上游 ``base:779-853`` 逐字签名）。

        ⚠️ X-04（STRICTER）：``query`` 非 ``None`` 而 store 无 index/embeddings ⇒
        显式失败（上游静默忽略 —— 缺陷类 · 更确定口径）。
        """
        if query is not None and not (self.index_config and self.embeddings):
            raise ValueError(_QUERY_WITHOUT_INDEX)
        return self.batch(
            [
                SearchOp(
                    namespace_prefix,
                    filter,
                    limit,
                    offset,
                    query,
                    _ensure_refresh(self.ttl_config, refresh_ttl),
                )
            ]
        )[0]

    def put(
        self,
        namespace: tuple[str, ...],
        key: str,
        value: dict[str, Any],
        index: "bool | list[str] | None" = None,
        *,
        ttl: float | None | _NotProvided = _NOT_PROVIDED,
    ) -> None:
        """写入 / 更新一项（上游 ``base:856-935`` 逐字）。

        校验矩阵：**仅此处**调 ``_validate_namespace``（Q-4）；TTL 守卫先行
        （``supports_ttl=False`` ⇒ 非 ``None`` 非哨兵 ⇒ ``NotImplementedError`` ·
        文案 ``base:921-923`` 逐字）。**value 不校验**（上游实测接受任意对象 /
        非 dict · 2026-12-13 · MUST NOT 因 C20 措辞新增校验）。
        """
        _validate_namespace(namespace)
        if ttl not in (_NOT_PROVIDED, None) and not self.supports_ttl:
            raise NotImplementedError(
                f"TTL is not supported by {self.__class__.__name__}. "
                f"Use a store implementation that supports TTL or set ttl=None."
            )
        self.batch(
            [
                PutOp(
                    namespace,
                    str(key),
                    value,
                    index=index,
                    ttl=_ensure_ttl(self.ttl_config, ttl),
                )
            ]
        )

    def delete(self, namespace: tuple[str, ...], key: str) -> None:
        """删除一项（上游 ``base:937-944`` 经 ``PutOp(value=None)`` · 未命中静默）。"""
        self.batch([PutOp(namespace, str(key), None, ttl=None)])

    def list_namespaces(
        self,
        *,
        prefix: tuple[str, ...] | None = None,
        suffix: tuple[str, ...] | None = None,
        max_depth: int | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[tuple[str, ...]]:
        """列出命名空间（上游 ``base:946-999`` · prefix/suffix 组装 MatchCondition）。"""
        match_conditions = []
        if prefix:
            match_conditions.append(MatchCondition(match_type="prefix", path=prefix))
        if suffix:
            match_conditions.append(MatchCondition(match_type="suffix", path=suffix))

        op = ListNamespacesOp(
            match_conditions=tuple(match_conditions),
            max_depth=max_depth,
            limit=limit,
            offset=offset,
        )
        return self.batch([op])[0]

    def batch(self, ops: Iterable[Op]) -> list[Result]:
        """批量执行（上游 ``memory:206-218`` · 订正 ①：不经 ``_dedupe_ops``）。"""
        # The batch/abatch methods are treated as internal.
        # Users should access via put/search/get/list_namespaces/etc.
        results, put_ops, search_ops = self._prepare_ops(ops)
        if search_ops:
            queryinmem_store = self._embed_search_queries(search_ops)
            self._batch_search(search_ops, queryinmem_store, results)

        to_embed = self._extract_texts(put_ops)
        if to_embed and self.index_config and self.embeddings:
            # X-01：鸭子直调（上游 embeddings.embed_documents(list(to_embed))）
            embeddings = self.embeddings(list(to_embed))
            self._insertinmem_store(to_embed, embeddings)
        self._apply_put_ops(put_ops)
        return results

    # ── Helpers（上游 memory 同款私有族）──

    def _filter_items(self, op: SearchOp) -> list[tuple[Item, list[list[float]]]]:
        """按 namespace 前缀 + filter 收集候选（上游 ``memory:238-265`` ·
        遍历序 = ``_data`` namespace 插入序 × key 插入序 —— D-04 判词来源）。"""
        namespace_prefix = op.namespace_prefix

        def filter_func(item: Item) -> bool:
            if not op.filter:
                return True

            return all(
                _compare_values(item.value.get(key), filter_value)
                for key, filter_value in op.filter.items()
            )

        filtered = []
        for namespace in self._data:
            if not (
                namespace[: len(namespace_prefix)] == namespace_prefix
                if len(namespace) >= len(namespace_prefix)
                else False
            ):
                continue

            for key, item in self._data[namespace].items():
                if filter_func(item):
                    if op.query and (embeddings := self._vectors[namespace].get(key)):
                        filtered.append((item, list(embeddings.values())))
                    else:
                        filtered.append((item, []))
        return filtered

    def _embed_search_queries(
        self,
        search_ops: dict[int, tuple[SearchOp, list[tuple[Item, list[list[float]]]]]],
    ) -> dict[str, list[float]]:
        """查询向量化（上游 ``memory:268-285`` · **订正 ②：同步直调** ——
        上游 ``ThreadPoolExecutor`` 不照抄（零后台线程 · FR-010）· 可观察结果同款）。"""
        queryinmem_store: dict[str, list[float]] = {}
        if self.index_config and self.embeddings and search_ops:
            queries = {op.query for (op, _) in search_ops.values() if op.query}

            if queries:
                for q in queries:
                    # X-01：鸭子 embed_query 语义 = fn([text])[0]
                    #（上游 EmbeddingsLambda.embed_query embed.py:182-195 同构）
                    queryinmem_store[q] = self.embeddings([q])[0]

        return queryinmem_store

    def _batch_search(
        self,
        ops: dict[int, tuple[SearchOp, list[tuple[Item, list[list[float]]]]]],
        queryinmem_store: dict[str, list[float]],
        results: list[Result],
    ) -> None:
        """相似度检索（上游 ``memory:302-372`` 逐字 · 余弦降序 + max-pooling +
        offset/limit 池上切片 + scoreless 补位）。"""
        for i, (op, candidates) in ops.items():
            if not candidates:
                results[i] = []
                continue
            if op.query and queryinmem_store:
                query_embedding = queryinmem_store[op.query]
                flat_items, flat_vectors = [], []
                scoreless = []
                for item, vectors in candidates:
                    for vector in vectors:
                        flat_items.append(item)
                        flat_vectors.append(vector)
                    if not vectors:
                        scoreless.append(item)

                scores = _cosine_similarity(query_embedding, flat_vectors)
                sorted_results = sorted(
                    zip(scores, flat_items, strict=False),
                    key=lambda x: x[0],
                    reverse=True,
                )
                # max pooling
                seen: set[tuple[tuple[str, ...], str]] = set()
                kept: list[tuple[float | None, Item]] = []
                for score, item in sorted_results:
                    key = (item.namespace, item.key)
                    if key in seen:
                        continue
                    ix = len(seen)
                    seen.add(key)
                    if ix >= op.offset + op.limit:
                        break
                    if ix < op.offset:
                        continue

                    kept.append((score, item))
                if scoreless and len(kept) < op.limit:
                    # Corner case: if we request more items than what we have embedded,
                    # fill the rest with non-scored items
                    kept.extend(
                        (None, item) for item in scoreless[: op.limit - len(kept)]
                    )

                results[i] = [
                    SearchItem(
                        namespace=item.namespace,
                        key=item.key,
                        value=item.value,
                        created_at=item.created_at,
                        updated_at=item.updated_at,
                        score=float(score) if score is not None else None,
                    )
                    for score, item in kept
                ]
            else:
                results[i] = [
                    SearchItem(
                        namespace=item.namespace,
                        key=item.key,
                        value=item.value,
                        created_at=item.created_at,
                        updated_at=item.updated_at,
                    )
                    for (item, _) in candidates[op.offset : op.offset + op.limit]
                ]

    def _prepare_ops(
        self,
        ops: Iterable[Op],
    ) -> tuple[
        list[Result],
        dict[tuple[tuple[str, ...], str], PutOp],
        dict[int, tuple[SearchOp, list[tuple[Item, list[list[float]]]]]],
    ]:
        """op 分发（上游 ``memory:375-402`` 逐字 · **订正 ① 语义载体**：
        Get/Search/ListNamespaces 逐位 results · PutOp ``(ns,key)`` dict 折叠 ·
        未知 op ``ValueError``）。⚠️ X-04：SearchOp 带 query 而无 index ⇒ 显式失败。"""
        results: list[Result] = []
        put_ops: dict[tuple[tuple[str, ...], str], PutOp] = {}
        search_ops: dict[
            int, tuple[SearchOp, list[tuple[Item, list[list[float]]]]]
        ] = {}
        for i, op in enumerate(ops):
            if isinstance(op, GetOp):
                item = self._data[op.namespace].get(op.key)
                results.append(item)
            elif isinstance(op, SearchOp):
                if op.query is not None and not (self.index_config and self.embeddings):
                    raise ValueError(_QUERY_WITHOUT_INDEX)
                search_ops[i] = (op, self._filter_items(op))
                results.append(None)
            elif isinstance(op, ListNamespacesOp):
                results.append(self._handle_list_namespaces(op))
            elif isinstance(op, PutOp):
                put_ops[(op.namespace, op.key)] = op
                results.append(None)
            else:
                raise ValueError(f"Unknown operation type: {type(op)}")

        return results, put_ops, search_ops

    def _apply_put_ops(self, put_ops: dict[tuple[tuple[str, ...], str], PutOp]) -> None:
        """落盘 put（上游 ``memory:404-416`` 逐字 · ⚠️ Q-10：**每次新建 Item** ——
        覆盖 put 亦刷新 ``created_at``（D-02 双跑终判 · 不臆断）· value None ⇒ 双删）。"""
        for (namespace, key), op in put_ops.items():
            if op.value is None:
                self._data[namespace].pop(key, None)
                self._vectors[namespace].pop(key, None)
            else:
                self._data[namespace][key] = Item(
                    value=op.value,
                    key=key,
                    namespace=namespace,
                    created_at=datetime.now(timezone.utc),
                    updated_at=datetime.now(timezone.utc),
                )

    def _extract_texts(
        self, put_ops: dict[tuple[tuple[str, ...], str], PutOp]
    ) -> dict[str, list[tuple[tuple[str, ...], str, str]]]:
        """待嵌入文本收集（上游 ``memory:418-444`` 逐字）。"""
        if put_ops and self.index_config and self.embeddings:
            to_embed = defaultdict(list)

            for op in put_ops.values():
                if op.value is not None and op.index is not False:
                    if op.index is None:
                        paths = self.index_config["__tokenized_fields"]
                    else:
                        paths = [(ix, tokenize_path(ix)) for ix in op.index]
                    for path, field in paths:
                        texts = get_text_at_path(op.value, field)
                        if texts:
                            if len(texts) > 1:
                                for i, text in enumerate(texts):
                                    to_embed[text].append(
                                        (op.namespace, op.key, f"{path}.{i}")
                                    )

                            else:
                                to_embed[texts[0]].append((op.namespace, op.key, path))

            return to_embed

        return {}

    def _insertinmem_store(
        self,
        to_embed: dict[str, list[tuple[tuple[str, ...], str, str]]],
        embeddings: list[list[float]],
    ) -> None:
        """向量落盘（上游 ``memory:446-458`` 逐字含数量不匹配 ValueError）。"""
        indices = [index for indices in to_embed.values() for index in indices]
        if len(indices) != len(embeddings):
            raise ValueError(
                f"Number of embeddings ({len(embeddings)}) does not"
                f" match number of indices ({len(indices)})"
            )
        for embedding, (ns, key, path) in zip(embeddings, indices, strict=False):
            self._vectors[ns][key][path] = embedding

    def _handle_list_namespaces(self, op: ListNamespacesOp) -> list[tuple[str, ...]]:
        """列命名空间（上游 ``memory:460-477`` 逐字 · sorted 字典序 ·
        max_depth ⇒ set 去重 · offset:offset+limit 切片）。"""
        all_namespaces = list(
            self._data.keys()
        )  # Avoid collection size changing while iterating
        namespaces = all_namespaces
        if op.match_conditions:
            namespaces = [
                ns
                for ns in namespaces
                if all(_does_match(condition, ns) for condition in op.match_conditions)
            ]

        if op.max_depth is not None:
            namespaces = sorted({ns[: op.max_depth] for ns in namespaces})
        else:
            namespaces = sorted(namespaces)
        return namespaces[op.offset : op.offset + op.limit]

    # ── B30F1 增量（2026-12-18 · async 六法 · 直接实现）──

    async def abatch(self, ops: Iterable[Op]) -> list[Result]:
        results, put_ops, search_ops = self._prepare_ops(ops)
        if search_ops:
            queryinmem_store = await self._aembed_search_queries(search_ops)
            self._batch_search(search_ops, queryinmem_store, results)
        to_embed = self._extract_texts(put_ops)
        if to_embed and self.index_config and self.embeddings:
            embeddings = await asyncio.to_thread(self.embeddings, list(to_embed))
            self._insertinmem_store(to_embed, embeddings)
        self._apply_put_ops(put_ops)
        return results

    async def _aembed_search_queries(
        self,
        search_ops: dict[int, tuple[SearchOp, list[tuple[Item, list[list[float]]]]]],
    ) -> dict[str, list[float]]:
        queryinmem_store: dict[str, list[float]] = {}
        if self.index_config and self.embeddings and search_ops:
            queries = {op.query for (op, _) in search_ops.values() if op.query}
            for q in queries:
                queryinmem_store[q] = (await asyncio.to_thread(self.embeddings, [q]))[0]
        return queryinmem_store

    async def aget(
        self,
        namespace: tuple[str, ...],
        key: str,
        *,
        refresh_ttl: bool | None = None,
    ) -> Item | None:
        return (
            await self.abatch(
                [GetOp(namespace, str(key), _ensure_refresh(self.ttl_config, refresh_ttl))]
            )
        )[0]

    async def asearch(
        self,
        namespace_prefix: tuple[str, ...],
        /,
        *,
        query: str | None = None,
        filter: dict[str, Any] | None = None,
        limit: int = 10,
        offset: int = 0,
        refresh_ttl: bool | None = None,
    ) -> list[SearchItem]:
        if query is not None and not (self.index_config and self.embeddings):
            raise ValueError(_QUERY_WITHOUT_INDEX)
        return (
            await self.abatch(
                [
                    SearchOp(
                        namespace_prefix,
                        filter,
                        limit,
                        offset,
                        query,
                        _ensure_refresh(self.ttl_config, refresh_ttl),
                    )
                ]
            )
        )[0]

    async def aput(
        self,
        namespace: tuple[str, ...],
        key: str,
        value: dict[str, Any],
        index: "bool | list[str] | None" = None,
        *,
        ttl: float | None | _NotProvided = _NOT_PROVIDED,
    ) -> None:
        _validate_namespace(namespace)
        if ttl not in (_NOT_PROVIDED, None) and not self.supports_ttl:
            raise NotImplementedError(
                f"TTL is not supported by {self.__class__.__name__}. "
                f"Use a store implementation that supports TTL or set ttl=None."
            )
        await self.abatch(
            [
                PutOp(
                    namespace,
                    str(key),
                    value,
                    index=index,
                    ttl=_ensure_ttl(self.ttl_config, ttl),
                )
            ]
        )

    async def adelete(self, namespace: tuple[str, ...], key: str) -> None:
        await self.abatch([PutOp(namespace, str(key), None, ttl=None)])

    async def alist_namespaces(
        self,
        *,
        prefix: tuple[str, ...] | None = None,
        suffix: tuple[str, ...] | None = None,
        max_depth: int | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[tuple[str, ...]]:
        match_conditions = []
        if prefix:
            match_conditions.append(MatchCondition(match_type="prefix", path=prefix))
        if suffix:
            match_conditions.append(MatchCondition(match_type="suffix", path=suffix))
        op = ListNamespacesOp(
            match_conditions=tuple(match_conditions),
            max_depth=max_depth,
            limit=limit,
            offset=offset,
        )
        return (await self.abatch([op]))[0]
