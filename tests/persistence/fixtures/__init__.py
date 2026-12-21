# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B14F1 2026-12-21 增量 · **静态类型一致性夹具包**（仅 mypy 判定对象）。

本包内模块**不被 pytest 收集**（无 ``test_`` 前缀）· 运行期**不执行** —— 只作为
``mypy --strict`` 的判定对象存在（spec FR-123② / R-18 · 裁定 20）。

**落点理由**（research **D-33**）：G2「内部 import 档」的扫描范围是
``src/freegraph/contracts/**`` + ``tests/contracts/**``
（``tests/contracts/test_architecture.py:330``），而本夹具需要**静态可见**的
``freegraph.persistence``（L4）import（mypy 无法静态校验 ``importlib`` 动态导入
⇒ ``test_shape_mirror_matches_l4_carrier_fields`` 的 importlib 先例**不适用**）
⇒ MUST NOT 落 ``tests/contracts/**``；``tests/persistence/**`` 已有 import L4
的成熟先例且不在 G2 扫描面内。
"""

__all__ = []