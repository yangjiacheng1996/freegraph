# Copyright (c) 2026 杨家成 · MIT License · https://github.com/yangjiacheng1996/freegraph
"""GitHub star 折线图刷新脚本（零第三方依赖 · 仅标准库）。

拉取 ``https://api.github.com/repos/<owner>/<repo>`` 的 stars / forks / open issues，
用 stargazers 的 ``starred_at`` 时间戳回填按日历史，重写 ``docs/assets/star-history.svg``
（README **文末**引用的本地折线图，保持 README 零外链），并把观测写入
``harness/stats/history.json``（star 增长史，按日去重）。

用法::

    python harness/scripts/update_repo_stats.py            # 拉取并刷新
    python harness/scripts/update_repo_stats.py --offline  # 不联网：仅按现有 history 重绘折线图

设计约束（与本项目红线一致）：

* **README 零外链**：折线图是仓库内 SVG，由本脚本生成；渲染期不请求任何外部资源；
* **失败不脏写**：网络 / API 失败时退出码 1，**不改动**已有折线图与历史（CI cron 失败可见）；
* **零第三方依赖**：只用 ``urllib`` / ``json`` / ``pathlib`` / ``datetime``。
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
REPO_API = "https://api.github.com/repos/yangjiacheng1996/freegraph"
CHART_PATH = REPO_ROOT / "docs" / "assets" / "star-history.svg"
HISTORY_PATH = REPO_ROOT / "harness" / "stats" / "history.json"

def _headers(token: str | None, accept: str) -> dict[str, str]:
    headers = {"User-Agent": "freegraph-repo-stats-script", "Accept": accept}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _fetch(token: str | None = None) -> dict[str, int]:
    req = urllib.request.Request(
        REPO_API,
        headers=_headers(token, "application/vnd.github+json"),
    )
    with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310 - fixed https URL
        data = json.load(resp)
    return {
        "stars": int(data["stargazers_count"]),
        "forks": int(data["forks_count"]),
        "issues": int(data["open_issues_count"]),
    }


def _stargazer_days(token: str | None = None) -> list[str] | None:
    """从 stargazers 时间戳回填历史：返回按日聚合的 star 日期列表（升序）。

    使用 ``application/vnd.github.star+json`` 的 ``starred_at`` 字段；失败或无 star
    时返回 ``None``（调用方退回「仅当日观测」）。
    """
    days: list[str] = []
    page = 1
    while page <= 40:
        req = urllib.request.Request(
            f"{REPO_API}/stargazers?per_page=100&page={page}",
            headers=_headers(token, "application/vnd.github.star+json"),
        )
        with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310 - fixed https URL
            data = json.load(resp)
        if not isinstance(data, list) or not data:
            break
        for item in data:
            ts = str(item.get("starred_at") or "")[:10]
            if ts:
                days.append(ts)
        if len(data) < 100:
            break
        page += 1
    return days or None


def _build_history(stats: dict[str, int], token: str | None = None) -> list[dict[str, int]]:
    """重建规范历史：stargazer 回填序列 + 当日观测（按日去重、升序、上限 500）。"""
    today = dt.date.today().isoformat()
    series: dict[str, int] = {}
    days = None
    try:
        days = _stargazer_days(token)
    except Exception:  # noqa: BLE001 - 回填失败不阻断当日观测
        days = None
    if days:
        per_day: dict[str, int] = {}
        for d in days:
            per_day[d] = per_day.get(d, 0) + 1
        cursor = 0
        cur = dt.date.fromisoformat(min(per_day))
        end = dt.date.fromisoformat(today)
        while cur <= end:
            cursor += per_day.get(cur.isoformat(), 0)
            series[cur.isoformat()] = cursor
            cur += dt.timedelta(days=1)
    series[today] = stats["stars"]
    items = sorted(series.items())
    if len(items) > 500:
        items = items[-500:]
    return [{"date": d, "stars": s, "forks": stats["forks"], "issues": stats["issues"]} for d, s in items]


CHART_W, CHART_H = 640, 240
LINE = "#2563EB"
AREA = "#2563EB"
LAST = "#b45309"
GRID = "#E2E8F0"
AXIS = "#CBD5E1"
MUTED = "#94A3B8"
INK = "#0F2A4A"
STEPS = (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000, 2500, 5000, 10000)


def _chart_svg(history: list[dict[str, int]]) -> str:
    pts = [(str(r["date"]), int(r.get("stars", 0))) for r in history]
    x0, x1, y0, y1 = 46, 620, 62, 196
    out: list[str] = []
    out.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{CHART_W}" height="{CHART_H}" '
        f'viewBox="0 0 {CHART_W} {CHART_H}" role="img" aria-label="freegraph star history chart">'
    )
    out.append(f'<rect x="1" y="1" width="{CHART_W - 2}" height="{CHART_H - 2}" rx="16" fill="#FFFFFF" stroke="#E2E8F0" stroke-width="1.5"/>')
    out.append(
        f'<text x="20" y="30" font-size="13" font-weight="700" fill="{INK}" '
        f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">freegraph · star history</text>'
    )
    out.append(
        f'<text x="20" y="46" font-size="9.5" fill="{MUTED}" '
        f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">daily observations · auto-refreshed by GitHub Actions</text>'
    )
    if not pts:
        out.append(
            f'<text x="{CHART_W / 2}" y="{(y0 + y1) / 2}" font-size="12" fill="{MUTED}" text-anchor="middle" '
            f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">no observations yet</text></svg>'
        )
        return "\n".join(out)
    max_v = max(v for _, v in pts) or 0
    step = next((s for s in STEPS if max_v / s <= 4), STEPS[-1])
    top = max(step, (max_v // step + 1) * step)
    n = len(pts)

    def px(i: int) -> float:
        if n == 1:
            return (x0 + x1) / 2
        return x0 + (x1 - x0) * i / (n - 1)

    def py(v: int) -> float:
        return y1 - (y1 - y0) * (v / top if top else 0)

    # gridlines + y labels
    v = 0
    while v <= top:
        gy = py(v)
        out.append(f'<line x1="{x0}" y1="{gy:.1f}" x2="{x1}" y2="{gy:.1f}" stroke="{GRID}" stroke-width="1"/>')
        out.append(
            f'<text x="{x0 - 8}" y="{gy + 3:.1f}" font-size="9" fill="{MUTED}" text-anchor="end" '
            f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">{v}</text>'
        )
        v += step
    # baseline
    out.append(f'<line x1="{x0}" y1="{y1}" x2="{x1}" y2="{y1}" stroke="{AXIS}" stroke-width="1.5"/>')
    # x labels (up to 4)
    idxs = sorted({0, (n - 1) // 3, 2 * (n - 1) // 3, n - 1}) if n > 1 else [0]
    for i in idxs:
        d = pts[i][0]
        label = d[5:] if len(d) >= 10 else d  # MM-DD
        out.append(
            f'<text x="{px(i):.1f}" y="{y1 + 16}" font-size="9" fill="{MUTED}" text-anchor="middle" '
            f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">{label}</text>'
        )
    # area + line + dots
    line_pts = " ".join(f"{px(i):.1f},{py(v):.1f}" for i, (_, v) in enumerate(pts))
    area = f"{px(0):.1f},{y1} " + line_pts + f" {px(n - 1):.1f},{y1}"
    out.append(f'<polygon points="{area}" fill="{AREA}" opacity="0.10"/>')
    out.append(f'<polyline points="{line_pts}" fill="none" stroke="{LINE}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
    for i, (_, v) in enumerate(pts):
        out.append(f'<circle cx="{px(i):.1f}" cy="{py(v):.1f}" r="2.4" fill="{LINE}"/>')
    li, lv = n - 1, pts[-1][1]
    out.append(f'<circle cx="{px(li):.1f}" cy="{py(lv):.1f}" r="3.6" fill="{LAST}"/>')
    anchor = "end" if px(li) > x1 - 60 else "middle"
    lx = px(li) + (6 if anchor == "middle" else -8)
    out.append(
        f'<text x="{lx:.1f}" y="{py(lv) - 8:.1f}" font-size="11" font-weight="700" fill="{LAST}" text-anchor="{anchor}" '
        f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif">★ {lv}</text>'
    )
    out.append("</svg>")
    return "\n".join(out)


def _load_history() -> list[dict[str, int]]:
    if HISTORY_PATH.is_file():
        try:
            raw = json.loads(HISTORY_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                return [r for r in raw if isinstance(r, dict) and "date" in r]
        except (json.JSONDecodeError, OSError):
            pass
    return []


def _save_history(history: list[dict[str, int]]) -> None:
    HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
    HISTORY_PATH.write_text(
        json.dumps(history, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="刷新 freegraph GitHub star 历史折线图")
    parser.add_argument("--offline", action="store_true", help="不联网，按现有 history 重绘")
    parser.add_argument("--token", default=None, help="可选 GitHub token（提高 API 限额）")
    args = parser.parse_args(argv)

    if args.offline:
        history = _load_history()
        if not history:
            print("[stats] 离线且无历史记录 ——  nothing to render")
            return 1
        latest = history[-1]
        stars, forks, issues = latest["stars"], latest["forks"], latest["issues"]
        print(f"[stats] offline: stars={stars} forks={forks} issues={issues}")
    else:
        try:
            stats = _fetch(args.token)
        except Exception as exc:  # noqa: BLE001 - 网络失败 ⇒ 显式失败、不脏写
            print(f"[stats] 拉取失败（保留现有折线图与历史）：{type(exc).__name__}: {exc}")
            return 1
        stars, forks, issues = stats["stars"], stats["forks"], stats["issues"]
        history = _build_history(stats, args.token)
        _save_history(history)
        print(f"[stats] fetched: stars={stars} forks={forks} issues={issues} (history {len(history)} 天)")

    CHART_PATH.parent.mkdir(parents=True, exist_ok=True)
    CHART_PATH.write_text(_chart_svg(history), encoding="utf-8")
    print(f"[stats] wrote {CHART_PATH.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
