#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""Feature 14 · Store 长期记忆（InMemoryStore / SqliteStore / Runtime.store）证明脚本。

证明：命名空间键值存储（put/get/delete/search/list_namespaces/batch）；
``compile(store=...)`` 注入 + 节点内 ``get_store()`` / ``runtime.store``；
``SqliteStore`` 落盘跨连接持久 + TTL 支持。

用法：``python harness/demo/features/14_store.py``
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _featurekit import FeatureReport, require_freegraph  # noqa: E402

require_freegraph()

from freegraph.contracts import (  # noqa: E402
    GetOp,
    ListNamespacesOp,
    MatchCondition,
    PutOp,
    SearchOp,
)
from freegraph.graph import END, START, StateGraph, get_store  # noqa: E402
from freegraph.persistence import InMemoryStore, SqliteStore  # noqa: E402


class S(TypedDict):
    memory: str


def main() -> int:
    rep = FeatureReport(
        "14-store",
        "Store 长期记忆（InMemoryStore / SqliteStore / Runtime.store）",
        "跨线程的长期键值存储：按命名空间 + key 存取，支持过滤搜索、命名空间列举、"
        "批量操作与 TTL（SqliteStore）；通过 compile(store=...) 注入图，节点内经 "
        "get_store() / runtime.store 使用。",
        script="harness/demo/features/14_store.py",
        docs="14_store.md",
    )

    # ── 1. InMemoryStore 基本操作 ─────────────────────────────────────────
    rep.section("1. InMemoryStore：put / get / search / list_namespaces")
    store = InMemoryStore()
    store.put(("memories", "alice"), "pref", {"lang": "zh", "tone": "concise"})
    store.put(("memories", "alice"), "timezone", {"value": "Asia/Shanghai"})
    store.put(("memories", "bob"), "pref", {"lang": "en"})

    item = store.get(("memories", "alice"), "pref")
    rep.check("put → get 读回同一值", item is not None and item.value == {"lang": "zh", "tone": "concise"},
              repr(item.value if item else None))
    rep.check("Item 携带 namespace / key / 时间戳",
              item.namespace == ("memories", "alice") and item.key == "pref"
              and item.created_at is not None and item.updated_at is not None)
    found = store.search(("memories",), filter={"lang": "zh"})
    rep.check("search 按命名空间前缀 + 过滤条件（lang=zh ⇒ 仅 alice/pref）",
              [i.key for i in found] == ["pref"] and [i.namespace for i in found] == [("memories", "alice")],
              str([(i.namespace, i.key) for i in found]))
    namespaces = sorted(store.list_namespaces(prefix=("memories",)))
    rep.check("list_namespaces 列举子命名空间",
              namespaces == [("memories", "alice"), ("memories", "bob")], str(namespaces))
    rep.table(["namespace", "key", "value"],
              [[str(i.namespace), i.key, str(i.value)]
               for ns in namespaces for i in store.search(ns)], "InMemoryStore 内容")

    # ── 2. batch 批量操作 ─────────────────────────────────────────────────
    rep.section("2. batch：混合 ops 一次提交（PutOp / GetOp / SearchOp / ListNamespacesOp）")
    put_results = store.batch([
        PutOp(("memories", "carol"), "pref", {"lang": "ja"}),
        PutOp(("memories", "dave"), "pref", {"lang": "fr"}),
    ])
    rep.check("PutOp 批量写入返回 [None, None]（与上游同款）",
              put_results == [None, None], str(put_results))
    results = store.batch([
        GetOp(("memories", "carol"), "pref"),
        SearchOp(("memories",), filter={"lang": "ja"}),
        ListNamespacesOp(match_conditions=(MatchCondition("prefix", ("memories",)),)),
    ])
    rep.check("batch 返回与 ops 一一对应的结果（3 条）", len(results) == 3, str(results))
    rep.check("GetOp 读回 carol/pref · SearchOp 命中 carol · ListNamespacesOp 列出 4 个命名空间",
              results[0].value == {"lang": "ja"} and len(results[1]) == 1 and len(results[2]) == 4,
              str(results))
    rep.table(["op", "结果摘要"], [
        ["GetOp", str(results[0].value)],
        ["SearchOp", str([(i.namespace, i.key) for i in results[1]])],
        ["ListNamespacesOp", str(sorted(results[2]))],
    ], "batch 结果")
    rep.note("上游同款排序怪癖：同一 batch 内先收集 Get/Search 结果、之后才统一应用 Put ——"
             "同批的 Put 不能被同批的 Get/Search 看到（与上游 InMemoryStore.batch 逐字一致）。")

    # ── 3. compile(store=...) + 节点内 get_store() ────────────────────────
    rep.section("3. compile(store=...) 注入图 + 节点内经 get_store() 读写记忆")

    def learn(state: S) -> dict:
        mem = get_store()
        mem.put(("agent", "profile"), "notes", {"text": "user likes graph runtimes"})
        return {"memory": mem.get(("agent", "profile"), "notes").value["text"]}

    def recall(state: S) -> dict:
        mem = get_store()
        hit = mem.search(("agent",))
        return {"memory": hit[0].value["text"] if hit else "nothing"}

    b = StateGraph(S)
    b.add_node("learn", learn)
    b.add_node("recall", recall)
    b.add_edge(START, "learn")
    b.add_edge("learn", "recall")
    b.add_edge("recall", END)
    app = b.compile(store=store)
    out = app.invoke({"memory": ""})
    rep.check("节点 A 写入的长期记忆被节点 B 读到（跨节点 / 跨运行共享）",
              out["memory"] == "user likes graph runtimes", str(out))
    rep.check("invoke 结束后 store 仍保留记忆（跨线程长期存活）",
              store.get(("agent", "profile"), "notes") is not None)

    # ── 4. SqliteStore：落盘 + 重开 + TTL ─────────────────────────────────
    rep.section("4. SqliteStore：磁盘持久化（重开连接可见）+ TTL 支持")
    with tempfile.TemporaryDirectory(prefix="freegraph-demo-store-") as tmp:
        db = Path(tmp) / "store.sqlite"
        import sqlite3  # noqa: PLC0415

        conn = sqlite3.connect(db, check_same_thread=False, isolation_level=None)
        s_store = SqliteStore(conn)
        s_store.setup()
        s_store.put(("users", "u1"), "profile", {"name": "Dana"})
        rep.check("SqliteStore.supports_ttl 为 True（TTL 可用）", bool(s_store.supports_ttl))
        conn.close()

        conn2 = sqlite3.connect(db, check_same_thread=False, isolation_level=None)
        s_store2 = SqliteStore(conn2)
        s_store2.setup()
        got = s_store2.get(("users", "u1"), "profile")
        rep.check("重开 sqlite 连接后数据仍在", got is not None and got.value == {"name": "Dana"},
                  repr(got.value if got else None))
        conn2.close()
        rep.table(["store", "落盘大小 (bytes)", "重开可读"],
                  [["SqliteStore", str(db.stat().st_size), "True"]], "磁盘存储")

    return rep.finish()


if __name__ == "__main__":
    raise SystemExit(main())
