# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph

"""B28F1 · 人工验证记录守卫（宪法 v1.13.0 · SC-007 判定覆盖）。

纪律（仿 B16F1 模式）：守卫断言**记录存在** + **五段齐全** + 含**必需且非空**
的实测输出（「符合预期」之类不算）；守卫安排在**记录写就之后**（MUST NOT
造成永久红的 CI）。
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
RECORD = REPO_ROOT / "harness" / "verification" / "B28F1" / "manual-verification.md"


def test_manual_record_exists_with_five_sections() -> None:
    assert RECORD.exists(), f"missing manual verification record: {RECORD}"
    text = RECORD.read_text(encoding="utf-8")
    for heading in (
        "## 1. 验证环境",
        "## 2. 验证步骤",
        "## 3. 实际输出",
        "## 4. 结论",
        "## 5. 遗留问题",
    ):
        assert heading in text, heading


def test_manual_record_has_non_empty_actual_output() -> None:
    """§3 含**实测输出**（一键验收结果 + 冒烟序列 + 回归计数 · 非空泛判词）。"""
    text = RECORD.read_text(encoding="utf-8")
    # 一键验收（机械层）实测结果
    assert "总闸口 6 · 失败 0 · 跳过 0" in text
    assert "⇒ **PASS**" in text
    # quickstart §1 冒烟的实测序列（非空泛）
    assert "['fan', 'a', 'd']" in text
    # 全量回归实测计数（非空泛）
    assert "passed" in text


def test_manual_record_has_fake_round_transcript() -> None:
    """fake 轮转录在位且含**必需且非空**的实测输出。"""
    text = RECORD.read_text(encoding="utf-8")
    assert "fake 轮" in text
    # fake 轮 = 脚本化确定性场景（本 feature 无模型依赖）的实测转录
    assert "场景 1" in text
    assert "['fan', 'a', 'd']" in text


def test_manual_record_registers_real_model_round_na() -> None:
    """真实模型轮：本 feature **无模型依赖** ⇒ 显式登记不适用 + 替代口径。"""
    text = RECORD.read_text(encoding="utf-8")
    assert "真实模型轮" in text
    assert "无模型依赖" in text
    assert "人工验收通过" in text
    assert "2026-12-12" in text


def test_manual_record_registers_known_boundaries() -> None:
    """遗留问题节：三项显式登记（serde 边界 / R-3 分叉 / 载体并存）。"""
    text = RECORD.read_text(encoding="utf-8")
    assert "set" in text  # Sqlite set 载荷 serde 边界
    assert "X-05" in text
    assert "R-3" in text  # recursion_limit 既有分叉
    assert "并存" in text  # 载体并存登记


def test_acceptance_script_exists() -> None:
    acceptance = RECORD.parent / "acceptance.py"
    assert acceptance.exists(), f"missing acceptance script: {acceptance}"
    text = acceptance.read_text(encoding="utf-8")
    assert "B28F1" in text
    assert "A1" in text and "A6" in text
