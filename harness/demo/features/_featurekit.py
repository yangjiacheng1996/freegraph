# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""特性证明脚本的共享报告工具包（B34F1 · 文档 / 示例 Feature）。

**定位**：`harness/demo/features/` 下每个特性证明脚本共用本工具包，产出两份
等价输出——① 控制台（人工直接看）；② 自包含 HTML 报告（浏览器打开，便于
人眼验收与归档）。**只依赖 Python 标准库**（零第三方运行时依赖承诺不变）。

与 `harness/demo/` 根部五件验收脚本的关系：根部脚本走「刻意内联断言框架 ·
单文件独立运行」惯例；特性证明脚本以**可读性 / 一致性**优先，共用本工具包
（仍是本地模块 import，不引入任何第三方包）。

**退出码约定**（与根部脚本一致）：``0`` = PASS · ``1`` = 断言失败 ·
``2`` = 环境未就绪（freegraph 未安装）。
"""

from __future__ import annotations

import html as _html
import platform
import sys
import time
from pathlib import Path
from typing import Any, Iterable

__all__ = ["FeatureReport"]

_OUT_DIRNAME = "out"

_CSS = """
:root { color-scheme: light; }
* { box-sizing: border-box; }
body {
  margin: 0; padding: 32px 16px; background: #f5f7fa; color: #1f2933;
  font: 15px/1.65 -apple-system, "Segoe UI", "Noto Sans CJK SC", "PingFang SC",
        "Microsoft YaHei", sans-serif;
}
main { max-width: 980px; margin: 0 auto; }
header.card { border-left: 6px solid #336699; }
.card {
  background: #fff; border: 1px solid #dfe5ec; border-radius: 10px;
  padding: 20px 24px; margin-bottom: 18px; box-shadow: 0 1px 3px rgba(16,24,40,.05);
}
h1 { font-size: 22px; margin: 0 0 6px; }
h2 { font-size: 17px; margin: 0 0 10px; color: #10375c; }
.goal { color: #52606d; margin: 4px 0 12px; }
.badge {
  display: inline-block; padding: 2px 12px; border-radius: 999px;
  font-weight: 700; font-size: 13px; vertical-align: middle;
}
.badge.pass { background: #e3f9e5; color: #077d32; border: 1px solid #077d32; }
.badge.fail { background: #ffe3e3; color: #b42318; border: 1px solid #b42318; }
.badge.fid {
  background: #e8f0fe; color: #1a56db; border: 1px solid #1a56db;
  font-family: ui-monospace, monospace; margin-right: 8px;
}
ul.checks { list-style: none; margin: 8px 0 0; padding: 0; }
ul.checks li { padding: 4px 0; border-bottom: 1px dashed #e4e9f0; }
ul.checks li:last-child { border-bottom: none; }
.ok::before { content: "✔ "; color: #077d32; font-weight: 700; }
.ng::before { content: "✘ "; color: #b42318; font-weight: 700; }
.detail { color: #52606d; font-size: 13px; }
pre {
  background: #0f172a; color: #e2e8f0; padding: 14px 16px; border-radius: 8px;
  overflow-x: auto; font-size: 13px; line-height: 1.5;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
}
pre.light { background: #f0f4f8; color: #1f2933; border: 1px solid #dfe5ec; }
table { border-collapse: collapse; width: 100%; font-size: 13.5px; }
th, td { border: 1px solid #dfe5ec; padding: 6px 10px; text-align: left; vertical-align: top; }
th { background: #eef2f7; }
tr:nth-child(even) td { background: #fafbfd; }
.note { color: #52606d; margin: 6px 0; }
.label { font-weight: 700; color: #10375c; margin: 10px 0 4px; }
img.report { max-width: 100%; border: 1px solid #dfe5ec; border-radius: 8px; background: #fff; }
footer { color: #7b8794; font-size: 12.5px; margin-top: 24px; }
footer code { background: #eef2f7; padding: 1px 5px; border-radius: 4px; }
a { color: #1a56db; }
"""


def _esc(text: Any) -> str:
    return _html.escape(str(text), quote=False)


class FeatureReport:
    """一次特性证明的「控制台 + HTML」双报告收集器。"""

    def __init__(
        self,
        feature_id: str,
        title: str,
        goal: str,
        *,
        script: str = "",
        docs: str = "",
    ) -> None:
        self.feature_id = feature_id
        self.title = title
        self.goal = goal
        self.script = script
        self.docs = docs
        self._blocks: list[dict[str, Any]] = []
        self._checks: list[tuple[bool, str, str]] = []
        self._t0 = time.time()

    # ── 收集 API ────────────────────────────────────────────────────────

    def section(self, name: str) -> None:
        print(f"\n[{name}]")
        self._blocks.append({"kind": "section", "name": name})

    def check(self, desc: str, ok: bool, detail: str = "") -> bool:
        mark = "✔" if ok else "✘"
        line = f"  {mark} {desc}"
        if detail and not ok:
            line += f" —— {detail}"
        print(line)
        self._checks.append((bool(ok), desc, detail))
        self._blocks.append({"kind": "check", "ok": bool(ok), "desc": desc, "detail": detail})
        return bool(ok)

    def note(self, text: str) -> None:
        print(f"  · {text}")
        self._blocks.append({"kind": "note", "text": text})

    def code(self, text: str, label: str = "", *, light: bool = False) -> None:
        printed = str(text).rstrip("\n")
        print("\n".join("    " + ln for ln in printed.splitlines()[:400]))
        self._blocks.append({"kind": "code", "text": printed, "label": label, "light": light})

    def table(self, headers: Iterable[str], rows: Iterable[Iterable[Any]], label: str = "") -> None:
        headers = [str(h) for h in headers]
        rows = [[str(c) for c in row] for row in rows]
        widths = [min(60, max(6, len(h))) for h in headers]
        for row in rows:
            for i, cell in enumerate(row[: len(widths)]):
                widths[i] = min(60, max(widths[i], min(40, len(cell))))
        print("    " + " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers)))
        print("    " "-+-".join("-" * w for w in widths))
        for row in rows:
            print("    " + " | ".join(c.ljust(widths[i]) if i < len(widths) else c
                                      for i, c in enumerate(row)))
        self._blocks.append({"kind": "table", "headers": headers, "rows": rows, "label": label})

    def raw_html(self, markup: str, label: str = "") -> None:
        self._blocks.append({"kind": "raw", "markup": markup, "label": label})

    # ── 产出 ────────────────────────────────────────────────────────────

    @property
    def passed(self) -> bool:
        return all(ok for ok, _, _ in self._checks) and bool(self._checks)

    def finish(self, out_dir: Path | None = None) -> int:
        base = Path(__file__).resolve().parent
        out = Path(out_dir) if out_dir else base / _OUT_DIRNAME
        out.mkdir(parents=True, exist_ok=True)
        html_path = out / f"{self.feature_id}.html"
        html_path.write_text(self._render_html(), encoding="utf-8")
        elapsed = time.time() - self._t0
        verdict = "PASS" if self.passed else "FAIL"
        n_ok = sum(1 for ok, _, _ in self._checks if ok)
        print(f"\n[{self.feature_id}] {self.title} —— {verdict}"
              f"（断言 {n_ok}/{len(self._checks)} · {elapsed:.2f}s）")
        print(f"  HTML 报告：{html_path}")
        return 0 if self.passed else 1

    def _render_html(self) -> str:
        import freegraph

        parts: list[str] = []
        badge = "pass" if self.passed else "fail"
        verdict = "PASS" if self.passed else "FAIL"
        parts.append(
            f'<header class="card"><h1><span class="badge fid">{_esc(self.feature_id)}</span>'
            f'{_esc(self.title)} <span class="badge {badge}">{verdict}</span></h1>'
            f'<p class="goal">{_esc(self.goal)}</p></header>'
        )
        # 正文块：每节一个 card（节内按调用顺序渲染 check（成组为 ul.checks）/ note / code / table / raw）
        n_ok = sum(1 for ok, _, _ in self._checks if ok)
        cards: list[str] = []
        open_card = False
        in_list = False

        def _close_list() -> None:
            nonlocal in_list
            if in_list:
                cards.append("</ul>")
                in_list = False

        def _close_card() -> None:
            nonlocal open_card
            _close_list()
            if open_card:
                cards.append("</section>")
                open_card = False

        for block in self._blocks:
            kind = block["kind"]
            if kind == "check":
                if not open_card:
                    open_card = True
                    cards.append(
                        f'<section class="card"><h2>证明点（{n_ok}/{len(self._checks)}）</h2>'
                    )
                if not in_list:
                    cards.append('<ul class="checks">')
                    in_list = True
                cls = "ok" if block["ok"] else "ng"
                tail = (
                    f'<div class="detail">{_esc(block["detail"])}</div>'
                    if (block["detail"] and not block["ok"])
                    else ""
                )
                cards.append(f'<li class="{cls}">{_esc(block["desc"])}{tail}</li>')
                continue
            _close_list()
            if kind == "section":
                _close_card()
                open_card = True
                cards.append(f'<section class="card"><h2>{_esc(block["name"])}</h2>')
            elif not open_card:
                open_card = True
                cards.append('<section class="card">')
                cards.append(f'<p class="note">{_esc(block.get("text", ""))}</p>' if kind == "note" else "")
            if kind == "note":
                cards.append(f'<p class="note">{_esc(block["text"])}</p>')
            elif kind == "code":
                label = (
                    f'<div class="label">{_esc(block["label"])}</div>' if block["label"] else ""
                )
                cls = "light" if block["light"] else ""
                cards.append(f"{label}<pre class=\"{cls}\">{_esc(block['text'])}</pre>")
            elif kind == "table":
                label = (
                    f'<div class="label">{_esc(block["label"])}</div>' if block["label"] else ""
                )
                head = "".join(f"<th>{_esc(h)}</th>" for h in block["headers"])
                rows = "".join(
                    "<tr>" + "".join(f"<td>{_esc(c)}</td>" for c in row) + "</tr>"
                    for row in block["rows"]
                )
                cards.append(
                    f"{label}<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"
                )
            elif kind == "raw":
                label = (
                    f'<div class="label">{_esc(block["label"])}</div>' if block["label"] else ""
                )
                cards.append(f"{label}{block['markup']}")
        _close_card()
        parts.extend(cards)
        # 页脚
        docs_link = (
            f' · <a href="../../docs/features/{_esc(self.docs)}">开发者文档</a>' if self.docs else ""
        )
        parts.append(
            "<footer>生成时间 " + time.strftime("%Y-%m-%d %H:%M:%S")
            + f" · Python {platform.python_version()} · freegraph {_esc(getattr(freegraph, '__version__', '?'))}"
            + (f" · 脚本 <code>{_esc(self.script)}</code>" if self.script else "")
            + f"<br>重跑：<code>python {_esc(self.script) or 'harness/demo/features/' + self.feature_id + '.py'}</code>"
            + docs_link
            + "<br>freegraph · 独立实现、非 LangChain Inc. 产品 · MIT License</footer>"
        )
        return (
            "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n<meta charset=\"utf-8\">\n"
            f"<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
            f"<title>{_esc(self.feature_id)} · {_esc(self.title)} · freegraph</title>\n"
            f"<style>{_CSS}</style>\n</head>\n<body>\n<main>\n"
            + "\n".join(parts)
            + "\n</main>\n</body>\n</html>\n"
        )


def require_freegraph() -> None:
    """环境未就绪 ⇒ 退出码 2（与根部验收脚本约定一致）。"""
    try:
        import freegraph  # noqa: F401
    except ImportError as exc:
        print(f"[环境未就绪] 无法导入 freegraph：{exc}")
        print("→ 请先安装本仓库（pip install -e .）或激活 .venv。")
        raise SystemExit(2) from exc
