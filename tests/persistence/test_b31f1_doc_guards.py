# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B31F1 · 文档守卫断言（T038 · 宪法 v1.13.0）。

**安排在 T037（manual-verification.md 写就）之后** —— 断言：

1. `harness/verification/B31F1/manual-verification.md` 存在；
2. 含**必需且非空**的实测输出（fake 轮转录 / 验收闸口输出 ——「符合预期」
   之类**不算**实测输出）；
3. **追认段存在**（X-02 + X-03 + COMPAT baseline 授权差异 合并一段 · v1.18.1
   计数口径）。

⚠️ 本守卫是「人工门禁类 SC 的判定覆盖」承载（SC-008）—— 「写记录」类任务
与「审计/代码审查」类任务均**不**构成判定覆盖（宪法 v1.13.0）。
"""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MV = REPO / "harness" / "verification" / "B31F1" / "manual-verification.md"


def _read() -> str:
    assert MV.exists(), f"manual-verification.md 缺失：{MV}"
    return MV.read_text(encoding="utf-8")


class TestManualVerificationGuards:
    """SC-008 文档守卫（宪法 v1.13.0）。"""

    def test_record_exists(self) -> None:
        assert MV.exists()
        text = _read()
        assert len(text) > 500, "记录过短（五段式不完整？）"

    def test_record_has_real_measurement_output(self) -> None:
        """含必需且非空的实测输出 —— 「符合预期」不算。"""
        text = _read()
        # 实测输出判据：含 pytest 计数行（passed/skipped 数字）或验收闸口 [PASS] 行
        has_pytest_counts = re.search(r"\d+ passed", text) is not None
        has_gate_lines = "[PASS]" in text or "[FAIL]" in text or "[SKIP]" in text
        assert has_pytest_counts or has_gate_lines, (
            "记录缺少实测输出（pytest 计数行 / 验收闸口行）——"
            "「符合预期」之类不算（宪法 v1.13.0）"
        )
        # 五段式骨架在位
        for section in ("验证环境", "验证步骤", "实际输出", "结论", "遗留问题"):
            assert section in text, f"五段式缺段：{section}"

    def test_ratification_section_exists(self) -> None:
        """追认段存在（X-02 + X-03 + baseline 授权差异 合并一段 · v1.18.1 口径）。"""
        text = _read()
        assert "追认" in text, "缺追认段"
        # 三项追认事项逐条列明（v1.18.1：处数 > 1 必须逐条列明一次签署）
        for item in ("X-02", "X-03", "授权差异"):
            assert item in text, f"追认段缺事项：{item}"
