# B33F1 人工验证记录

**Feature**: B33F1 · 纯本地图渲染器（SVG / PNG）
**Status**: PASS（自动验收 + 人工验收通过）
**Date**: 2026-12-03

## 1. 验证环境

| 项 | 值 |
|---|---|
| OS | Linux |
| Python | `.venv/bin/python` · Python 3.11.16 |
| pytest | 9.2.0 |
| 运行时依赖 | `dependencies = []`（零第三方运行时依赖） |
| 字体源 | `DroidSans.ttf`（Apache-2.0）· `DroidSansFallbackFull.ttf`（Apache-2.0）· `Baekmuk-dotum.ttf`（BSD-3-Clause） |
| 字体 atlas | `src/freegraph/rendering/_assets/font_atlas.bin` · 41063 codepoints · SHA-256 `53b79121a6523000e462774b45403ade2ec1a1001749d846bcfa45710a313d6a` |
| 基线 | `2507 passed / 9 skipped / 0 failed`（2026-12-03 · `.venv`） |

## 2. 验证步骤

1. 运行渲染器单元测试：`tests/rendering`、`tests/contracts/test_b33f1_package.py`、`tests/contracts/test_b33f1_notices.py`。
2. 运行一键验收：`.venv/bin/python harness/verification/B33F1/acceptance.py`。
3. 用 `render_svg()` / `render_png()` 渲染含 `__start__` / `__end__`、条件边、metadata、中文 / 日文 / 韩文节点名的图。
4. 解析 SVG（XML）并解析 PNG（签名 / IHDR / IDAT / IEND / CRC）。
5. 检查 socket 监测：渲染全过程「框架出站 = 0」。
6. 运行 `PYTHONHASHSEED=0` / `12345` 子进程，比较 SVG / PNG 字节。

## 3. 实际输出

```text
$ .venv/bin/python -m pytest -q tests/rendering tests/contracts/test_b33f1_package.py tests/contracts/test_b33f1_notices.py tests/runtime/test_b33f1_acceptance.py
56 passed in 12.71s

$ .venv/bin/python harness/verification/B33F1/acceptance.py
B33F1 acceptance: PASS

$ .venv/bin/python -m pytest -q
2620 passed, 9 skipped in 201.92s (0:03:21)
```

- A1：SVG 通过 XML 解析；节点集合含 `__start__` / `a` / `中文节点` / `__end__`。
- A2：PNG 通过结构判据；尺寸不是 64×64 占位图。
- A3：3 条边全部出现；条件边 `needs_tool` 为虚线。
- A4：`defer = True` / `__interrupt = approval` 出现在 SVG。
- A5：同图两次 SVG / PNG 字节相等；不同 `PYTHONHASHSEED` 子进程一致。
- A6：socket 监测「框架出站 = 0」；依赖闭包无 `langchain` / `langsmith` / `langgraph`。
- A7：空图、自环、平行边、环、特殊字符、中文 / emoji、非法 options 测试通过。
- A8：`render_png(graph)` 可一行调用，B23F1 可直接复用。
- A9：`中` / `日` / `한` 的字形与 `?` 回退不同且像素非空。

## 4. 结论

PASS。B33F1 的 `render_svg()` / `render_png()` 在零出站、零第三方 Python 依赖、
零环境变量、零系统字体读取的前提下工作；SVG / PNG 共用同一布局；中文 / 日文 / 韩文
字形可读；`Graph.draw_mermaid()` 与 `Graph.draw_mermaid_png()` 未被改动。

## 5. 遗留问题

- `Graph.draw_mermaid_png()` 仍为 B23F1 的占位 PNG；真实接线在 B23F1 完成（按 spec 边界）。
- 字体 atlas 覆盖边界 = `font_atlas.bin` 的 codepoint 集合；emoji / 极罕见字按契约 fallback。
- 上游 PNG 像素 / 字节不作对照；只做语义 / 结构判据。

## 6. 发起者验收

- **2026-12-03**：发起者人工验收通过；`B33F1 acceptance: PASS`；同意合入。
- **承接方**：B23F1（真实 `Graph.draw_mermaid_png()` 接线）· B34F1（SVG 静态标识复用）。
