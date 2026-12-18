#!/usr/bin/env python3
# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""逐个运行全部特性证明脚本并生成汇总页（B34F1）。

用法：
    python harness/demo/features/run_all.py          # 顺序跑全部 19 个证明脚本
    python harness/demo/features/run_all.py --list   # 只看清单

每个脚本独立子进程运行（与 ``harness/demo/acceptance.py`` 同款隔离）；退出码
约定：``0`` = PASS · ``1`` = 断言失败 · ``2`` = 环境未就绪。汇总页写至
``harness/demo/features/out/INDEX.html``，每行链接到对应特性脚本的报告页。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_OUT = _HERE / "out"

_FEATURE_SCRIPTS = sorted(
    p for p in _HERE.glob("[0-9][0-9]_*.py") if p.is_file()
)


def main() -> int:
    parser = argparse.ArgumentParser(description="freegraph 特性证明脚本总运行器")
    parser.add_argument("--list", action="store_true", help="只打印清单")
    args = parser.parse_args()

    if not _FEATURE_SCRIPTS:
        print("未找到特性证明脚本（harness/demo/features/[0-9][0-9]_*.py）")
        return 1
    if args.list:
        for script in _FEATURE_SCRIPTS:
            print(script.name)
        return 0

    _OUT.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    print(f"共 {len(_FEATURE_SCRIPTS)} 个特性证明脚本\n" + "=" * 72)
    for script in _FEATURE_SCRIPTS:
        started = time.time()
        proc = subprocess.run(
            [sys.executable, str(script)],
            capture_output=True,
            text=True,
            timeout=180,
        )
        elapsed = time.time() - started
        output = (proc.stdout + proc.stderr).strip()
        status = "PASS" if proc.returncode == 0 else (
            "ENV" if proc.returncode == 2 else "FAIL"
        )
        rows.append({
            "script": script.name,
            "status": status,
            "rc": proc.returncode,
            "elapsed": elapsed,
        })
        print(f"  [{status:4}] {script.name}  ({elapsed:.2f}s)  rc={proc.returncode}")

    passed = sum(1 for r in rows if r["status"] == "PASS")
    print("=" * 72)
    print(f"结果：{passed}/{len(rows)} PASS · 汇总页：{_OUT / 'INDEX.html'}")
    _write_index(rows)
    return 0 if passed == len(rows) else 1


def _write_index(rows: list[dict[str, object]]) -> None:
    html_rows = []
    for i, row in enumerate(sorted(rows, key=lambda r: str(r["script"]))):
        status = str(row["status"])
        cls = "pass" if status == "PASS" else "fail"
        script_name = str(row["script"])
        stem = Path(script_name).stem
        fid = stem.replace("_", "-")
        html_rows.append(
            "<tr>"
            f"<td><code>{script_name}</code></td>"
            f'<td><span class="badge {cls}">{status}</span></td>'
            f"<td>{row['elapsed']:.2f}s</td>"
            f'<td><a href="{fid}.html">打开报告 →</a></td>'
            "</tr>"
        )
    passed = sum(1 for r in rows if r["status"] == "PASS")
    verdict = "PASS" if passed == len(rows) else "FAIL"
    vcls = "pass" if verdict == "PASS" else "fail"
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>freegraph 特性证明汇总 · B34F1</title>
<style>
body {{ margin: 0; padding: 32px 16px; background: #f5f7fa; color: #1f2933;
  font: 15px/1.65 -apple-system, "Segoe UI", "Noto Sans CJK SC", sans-serif; }}
main {{ max-width: 980px; margin: 0 auto; }}
.card {{ background: #fff; border: 1px solid #dfe5ec; border-radius: 10px;
  padding: 20px 24px; box-shadow: 0 1px 3px rgba(16,24,40,.05); }}
h1 {{ font-size: 22px; margin: 0 0 8px; }}
.badge {{ display: inline-block; padding: 2px 12px; border-radius: 999px;
  font-weight: 700; font-size: 13px; }}
.badge.pass {{ background: #e3f9e5; color: #077d32; border: 1px solid #077d32; }}
.badge.fail {{ background: #ffe3e3; color: #b42318; border: 1px solid #b42318; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 14px; font-size: 14px; }}
th, td {{ border: 1px solid #dfe5ec; padding: 6px 10px; text-align: left; }}
th {{ background: #eef2f7; }}
a {{ color: #1a56db; }}
</style>
</head>
<body><main><div class="card">
<h1>freegraph 特性证明脚本汇总 <span class="badge {vcls}">{verdict}</span></h1>
<p>{passed}/{len(rows)} 个特性证明脚本通过。逐一打开报告页即可人工验收；每个脚本也可单独运行。</p>
<table>
<thead><tr><th>脚本</th><th>结果</th><th>耗时</th><th>HTML 报告</th></tr></thead>
<tbody>
{''.join(html_rows)}
</tbody>
</table>
<p style="color:#7b8794;font-size:12.5px">重跑：<code>python harness/demo/features/run_all.py</code> ·
freegraph · 独立实现、非 LangChain Inc. 产品 · MIT License</p>
</div></main></body>
</html>
"""
    (_OUT / "INDEX.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
