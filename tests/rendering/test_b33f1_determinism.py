# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B33F1 · 字节级确定性（同进程 / 不同 PYTHONHASHSEED）。"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys

from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import render_png, render_svg

_CODE = r"""
import hashlib
from freegraph.contracts.graph import Edge, Graph, Node
from freegraph.rendering import render_png, render_svg
g = Graph(
    nodes=(Node(id="a", metadata={"defer": True}), Node(id="中"), Node(id="b")),
    edges=(Edge(source="a", target="中", conditional=True, data="x"), Edge(source="中", target="b")),
)
print(hashlib.sha256(render_svg(g).encode()).hexdigest())
print(hashlib.sha256(render_png(g)).hexdigest())
"""


def test_same_process_determinism() -> None:
    graph = Graph(
        nodes=(Node(id="a", metadata={"z": 1, "a": 2}), Node(id="b")),
        edges=(Edge(source="a", target="b"),),
    )
    assert render_svg(graph) == render_svg(graph)
    assert render_png(graph) == render_png(graph)


def test_pythonhashseed_determinism() -> None:
    outputs = []
    for seed in ("0", "12345"):
        env = {**os.environ, "PYTHONHASHSEED": seed}
        proc = subprocess.run(
            [sys.executable, "-c", _CODE],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
            check=False,
        )
        assert proc.returncode == 0, proc.stderr
        outputs.append(proc.stdout)
    assert outputs[0] == outputs[1]
    assert len(outputs[0].strip().splitlines()) == 2


def test_expected_digest_shape() -> None:
    graph = Graph(nodes=(Node(id="a"),))
    assert len(hashlib.sha256(render_svg(graph).encode()).hexdigest()) == 64
    assert len(hashlib.sha256(render_png(graph)).hexdigest()) == 64
