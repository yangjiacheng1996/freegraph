# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""B8F2 · 人工验证记录的机械守卫（SC-020 / T060）。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "harness" / "verification" / "B8F2" / "manual-verification.md"


def test_manual_verification_record_is_complete() -> None:
    assert RECORD.is_file(), f"缺人工验证记录：{RECORD}"
    text = RECORD.read_text(encoding="utf-8")
    for section in ("## §1", "## §2", "## §3", "## §4", "## §5"):
        assert section in text, f"缺五段式章节：{section}"
    for needle in (
        "values",
        "updates",
        "tasks",
        "debug",
        "checkpoints",
        "messages",
        "custom",
        "writer",
        "D-121",
        "D-136",
        "P-23 / X-6",
        "T-1",
        "T-2",
        "T-3",
        "T-4",
        "T-5",
        "R-5",
        "R-6",
        "发起者确认",
        "2026-11-20",
    ):
        assert needle in text, f"人工验证记录缺：{needle}"


# ── 2026-12-10 增量节守卫（T100 · SC-029 人工门禁类判据级覆盖 · 宪法 v1.13.0）──
# 上方核心轮守卫断言（五段式 + T-1…T-5 + R-5 / R-6）**逐字不变**（拆分而不删）；
# 本守卫只断言增量节**记录在位 + 实测输出非空泛 + 追认待签区在位**；签署完整性
# （签字 + 日期实填）断言留验收轮人工门禁（MUST NOT 在本守卫内断言已签署）。


def test_incremental_section_is_complete() -> None:
    """§6 增量节（2026-12-10 增量轮）记录在位且含**实测输出**（非「符合预期」空话）。"""
    assert RECORD.is_file(), f"缺人工验证记录：{RECORD}"
    text = RECORD.read_text(encoding="utf-8")
    assert "## §6" in text and "增量节" in text, "人工验证记录缺 2026-12-10 增量节（§6）"
    section = text.split("## §6", 1)[1]
    # ① v2 信封实测：具体键集 + 键数（E-19）——非空泛表述
    for needle in (
        "['data', 'interrupts', 'ns', 'run_id', 'thread_id', 'type']",  # values 档实测键集
        "四键",
        "三键",
        "json.dumps",  # V22 JSON 可序列化实测
    ):
        assert needle in section, f"增量节缺 v2 信封实测输出：{needle}"
    # ② subgraphs 实测：二元元组形态（ns=() 根命名空间）
    for needle in ("(ns=(), 四键信封)", "ns=()", "B27F1"):
        assert needle in section, f"增量节缺 subgraphs 实测输出：{needle}"
    # ③ stream_events 实测：类型 / 投影 / beta 警告 / version 校验失败信号
    for needle in (
        "GraphRunStream",
        "GraphRunStreamBetaWarning",
        "ValueError",
        "TypeError",
        "只承载 v3",
    ):
        assert needle in section, f"增量节缺 stream_events 实测输出：{needle}"
    # ④ 导出链实测：V22 / V23 / V24 三项判据的实跑 PASS 行
    for needle in ("V22", "V23", "V24", "B8F2 acceptance: PASS"):
        assert needle in section, f"增量节缺导出链实测输出：{needle}"
    # ⑤ v1 零回归实测：全量数字（正则口径：MUST 含实测 passed 数 + 12 skipped + 0 failed ·
    #    总数随后续增量增长 ⇒ 不钉死具体数字 · v1.13.0「非空泛」要求以「有数 + 零失败」为准）
    #    + 差分场景编号（FR-042 · SC-028）
    import re

    assert re.search(
        r"\d+ passed / 12 skipped / 0 failed", section
    ), "增量节缺 v1 零回归实测输出（全量数字行）"
    for needle in ("D-121", "D-136", "D-158", "D-163"):
        assert needle in section, f"增量节缺 v1 零回归实测输出：{needle}"
    # ⑥ 零出站证据：socket 监测实测记录数 + G26 / G27 归因（宪法原则 V 现行口径）
    for needle in ("出站记录数", "G26", "G27", "egress_recorder"):
        assert needle in section, f"增量节缺零出站证据：{needle}"


def test_incremental_ratification_zone_is_present_and_unsigned() -> None:
    """§6.10 T-6…T-8 追认文字区在位（发起者确认 + 日期占位 · 签署状态 = 待验收轮）。

    ⚠️ 本守卫**只断言区在位**；「已签署」断言 MUST 留验收轮人工门禁
    （未签署前本增量 MUST NOT 合入 · R-7 / 裁定 14）。
    """
    assert RECORD.is_file(), f"缺人工验证记录：{RECORD}"
    text = RECORD.read_text(encoding="utf-8")
    assert "## §6" in text, "人工验证记录缺增量节（§6）"
    section = text.split("## §6", 1)[1]
    for needle in (
        "T-6",  # 守卫兑现
        "T-7",  # 方法集 6 → 7
        "T-8",  # 新符号 GraphRunStream
        "追认额度解释",
        "增量轮 = 独立闭环 = 独立额度",  # 额度解释登记行（待宪法修订收编）
        "发起者确认",
        "待验收轮",  # 签署状态
        "MUST NOT 合入",  # 未签署前禁合入约束
    ):
        assert needle in section, f"增量节缺 T-6…T-8 追认文字区要素：{needle}"
