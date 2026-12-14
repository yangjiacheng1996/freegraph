# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B27F1 · 人工验证记录守卫（SC-009 · 宪法 v1.13.0 · T048）。

仿 ``tests/runtime/test_b16f1_manual_record_guard.py`` 模式 · 断言：

* ``manual-verification.md`` 存在 + **五段齐全**（验证环境 / 步骤与实际输出 /
  结论 / 遗留问题 / 追认）；
* 含**必需且非空的实测输出**（具体数字转录 —— 「符合预期」类空话不算）；
* **§2.5 真实模型轮处置节存在**（C2 · 「不适用」显式登记即算通过 ·
  MUST NOT 静默缺位）；
* **追认签署节存在** + 「未签署前 MUST NOT 合入」+ 实现者不代签声明；
* ``acceptance.py`` 存在。
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
RECORD = REPO_ROOT / "harness" / "verification" / "B27F1" / "manual-verification.md"


def _text() -> str:
    assert RECORD.exists(), f"missing manual verification record: {RECORD}"
    return RECORD.read_text(encoding="utf-8")


def test_manual_record_exists_with_five_sections() -> None:
    """五段式齐全（验证环境 / 步骤与实际输出 / 结论 / 遗留问题 / 追认）。"""
    text = _text()
    for heading in (
        "## 1. 验证环境",
        "## 2. 验证步骤与实测输出",
        "## 3. 结论",
        "## 4. 遗留问题",
        "## 6. 追认",
    ):
        assert heading in text, heading


def test_manual_record_has_non_empty_measured_output() -> None:
    """实测输出必须是**具体数字转录**（全量回归 / 差分 / 验收 / demo /
    quickstart 五个证据面各一 · 「符合预期」不算）。"""
    text = _text()
    # ① 全量回归转录（数字随本 feature 用例增长 ⇒ 只钉形态 · 不钉死值）
    assert re.search(r"\d{4} passed, \d+ skipped", text), "缺全量回归转录"
    # ② 差分全集转录（D-05 skip = 上游缺席纪律 · 值稳定）
    assert "20 passed, 1 skipped" in text, "缺差分转录"
    # ③ 一键验收转录（A1…A8 全 PASS · 值稳定）
    assert "总闸口 8 · 失败 0 · 跳过 0" in text, "缺一键验收转录"
    # ④ demo B 组转录（48 断言 · 值稳定）
    assert "断言 48 条 · 通过 48 · 失败 0" in text, "缺 demo 转录"
    # ⑤ quickstart §1 转录（8/8 · 值稳定）
    assert "quickstart §1.1–§1.8 全部通过（8/8）" in text, "缺 quickstart 转录"


def test_real_model_round_disposition_registered() -> None:
    """§2.5 真实模型轮处置节存在（C2 · 「不适用」显式登记即算通过 ·
    MUST NOT 静默缺位 · B29F1/B28F1 同款口径）。"""
    text = _text()
    assert "### 2.5 真实模型轮" in text
    assert "不适用" in text, "§2.5 必须显式登记「不适用」而非静默择一"
    assert "B25F1" in text, "替代口径必须指向 B25F1 终验双跑"


def test_ratification_section_and_signature_present() -> None:
    """追认签署节存在 + 计数口径（结构 DIFF 4 / 冻结面 5）+ 不代签声明。"""
    text = _text()
    assert "## 6. 追认" in text
    assert "### 6.8 签署栏" in text
    assert "结构 DIFF 4 处" in text
    assert "冻结面变更 5 处" in text
    assert "MUST NOT 代签" in text or "MUST NOT 由实现者代签" in text
    assert "未签署前 MUST NOT 合入" in text


def test_acceptance_script_exists() -> None:
    """一键验收脚本存在（T047 · A1…A8 · 退出码可判定）。"""
    acceptance = RECORD.parent / "acceptance.py"
    assert acceptance.exists(), f"missing acceptance script: {acceptance}"
    text = acceptance.read_text(encoding="utf-8")
    assert "B27F1 人工验收" in text


def test_verdict_table_discloses_parity_differences() -> None:
    """判词汇总表披露 DIFF 判词（D-13 / D-13b · 19/19 全集口径）。"""
    text = _text()
    assert "19/19" in text, "判词汇总表必须落 D-01…D-19 全集"
    assert "D-13" in text
    assert "DIFF（登记" in text, "DIFF 判词必须显式披露（MUST NOT 全 SAME 假象）"
