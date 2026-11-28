"""Build a static mobile page (site/index.html) from tickers.txt. Run by GitHub Actions daily."""
from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path

import pandas as pd
import yfinance as yf

from signals import score

COLORS = {"매수 고려": "#16a34a", "관망": "#ca8a04", "주의": "#dc2626"}


def sparkline(close: pd.Series, w: int = 120, h: int = 32) -> str:
    c = close.tail(90)
    lo, hi = c.min(), c.max()
    span = (hi - lo) or 1
    pts = " ".join(f"{i * w / (len(c) - 1):.1f},{h - (v - lo) / span * h:.1f}" for i, v in enumerate(c))
    color = "#16a34a" if c.iloc[-1] >= c.iloc[0] else "#dc2626"
    return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" aria-hidden="true"><polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.5"/></svg>'


def card(t: str, name: str, close: pd.Series) -> tuple[int, str]:
    s = score(close)
    reasons = "".join(f"<li>{escape(r)}</li>" for r in s["reasons"])
    price = f"{close.iloc[-1]:,.0f}" if t.endswith((".KS", ".KQ")) else f"{close.iloc[-1]:,.2f}"  # KRW has no decimals
    return s["score"], f"""
<article>
  <header><span><b>{escape(name or t)}</b>{f' <small>{escape(t)}</small>' if name else ''}</span><span class="v" style="background:{COLORS[s['verdict']]}">{s['verdict']} · {s['score']:+d}</span></header>
  <div class="row"><div><div class="p">{price}</div><small>종가 {close.index[-1]:%Y-%m-%d} · RSI {s['rsi']}</small></div>{sparkline(close)}</div>
  <ul>{reasons}</ul>
</article>"""


def main():
    names = {}
    for line in Path("tickers.txt").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            t, _, name = line.strip().partition(" ")
            names[t.upper()] = name.strip()
    tickers = list(names)
    data = yf.download(tickers,period="1y", auto_adjust=True, progress=False, group_by="ticker")
    cards, missing = [], []
    for t in tickers:
        close = data[t]["Close"].dropna() if t in data.columns.get_level_values(0) else pd.Series(dtype=float)
        if len(close) < 60:
            missing.append(names[t] or t)
            continue
        cards.append(card(t, names[t], close))
    if not cards:
        raise SystemExit("no data for any ticker")  # fail the run so the last good page stays up
    cards.sort(key=lambda x: -x[0])
    kst = datetime.now(timezone(timedelta(hours=9)))
    miss = f'<p class="warn">데이터 없음: {escape(", ".join(missing))}</p>' if missing else ""
    Path("site").mkdir(exist_ok=True)
    Path("site/index.html").write_text(f"""<!doctype html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>주식 추천 대시보드</title>
<style>
:root{{color-scheme:light dark;--bg:#f6f7f9;--card:#fff;--fg:#111;--mut:#666}}
@media(prefers-color-scheme:dark){{:root{{--bg:#0f1115;--card:#1a1d23;--fg:#eee;--mut:#999}}}}
body{{margin:0;font:15px/1.45 -apple-system,system-ui,sans-serif;background:var(--bg);color:var(--fg)}}
main{{max-width:640px;margin:auto;padding:16px}}
h1{{font-size:20px;margin:4px 0}} small,.note{{color:var(--mut)}} .note{{font-size:12px}}
article{{background:var(--card);border-radius:12px;padding:12px 14px;margin:10px 0;box-shadow:0 1px 2px #0002}}
header{{display:flex;justify-content:space-between;align-items:center}}
.v{{color:#fff;border-radius:999px;padding:2px 10px;font-size:13px}}
.row{{display:flex;justify-content:space-between;align-items:center;margin:6px 0}}
.p{{font-size:20px;font-weight:600}} ul{{margin:4px 0 0;padding-left:18px;font-size:13px;color:var(--mut)}}
.warn{{color:#dc2626;font-size:13px}}
</style></head><body><main>
<h1>📈 주식 추천 대시보드</h1>
<p class="note">업데이트 {kst:%Y-%m-%d %H:%M} KST · 기술적 지표 규칙 기반 신호이며 투자 조언이 아닙니다.</p>
{miss}{''.join(c for _, c in cards)}
</main></body></html>""")
    print(f"wrote site/index.html ({len(cards)} cards, missing: {missing})")


if __name__ == "__main__":
    main()
