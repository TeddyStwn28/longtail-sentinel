"""Render the daily brief as terminal text, Markdown and a standalone HTML
page (the HTML doubles as the demo screenshot surface)."""
from __future__ import annotations

import html
from datetime import datetime, timezone


def _fmt_usd(v: float) -> str:
    if v >= 1_000_000_000:
        return f"${v / 1e9:,.2f}B"
    if v >= 1_000_000:
        return f"${v / 1e6:,.1f}M"
    if v >= 1_000:
        return f"${v / 1e3:,.1f}K"
    return f"${v:,.2f}"


def brief_text(cands, pools, new_pools, paper_summary: str,
               mode: str, calls: list[str]) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    out = [f"🛰  LONGTAIL SENTINEL — Solana long-tail brief ({now}, {mode})",
           "Data: CoinGecko API. Not financial advice; paper trades only.",
           ""]
    signals = [c for c in cands if c.verdict == "SIGNAL"]
    watch = [c for c in cands if c.verdict == "WATCH"]
    rejects = [c for c in cands if c.verdict == "REJECT"]
    out.append(f"== SIGNALS ({len(signals)}) ==")
    for c in signals:
        r = c.row
        out.append(f"▲ {c.symbol} ({r['name']}) score {c.score}/100 · "
                   f"rank {r['market_cap_rank']} · "
                   f"{_fmt_usd(r['current_price'])} · "
                   f"mcap {_fmt_usd(r['market_cap'])} · "
                   f"vol24 {_fmt_usd(r['total_volume'])}")
        out += [f"    {reason}" for reason in c.reasons]
    out.append(f"\n== WATCH ({len(watch)}) ==")
    for c in watch:
        out.append(f"· {c.symbol} score {c.score}/100 · "
                   f"7d {c.row['price_change_percentage_7d_in_currency']:+.1f}%")
    out.append(f"\n== REJECTED TRAPS ({len(rejects)}) ==")
    for c in rejects:
        if c.row["market_cap_rank"] and c.row["market_cap_rank"] > 100:
            out.append(f"✕ {c.symbol}: {'; '.join(c.rejects)}")
    out.append("\n== TRENDING SOLANA POOLS (CoinGecko onchain) ==")
    for p in pools[:5]:
        a = p.get("attributes", {})
        out.append(f"· {a.get('name')} — reserve "
                   f"{_fmt_usd(float(a.get('reserve_in_usd') or 0))}, "
                   f"24h vol {_fmt_usd(float((a.get('volume_usd') or {}).get('h24') or 0))}")
    out.append("\n== NEW POOLS — handle with care ==")
    for p in new_pools[:5]:
        a = p.get("attributes", {})
        out.append(f"· {a.get('name')} — reserve "
                   f"{_fmt_usd(float(a.get('reserve_in_usd') or 0))} "
                   f"(created {a.get('pool_created_at', 'n/a')})")
    out.append("\n== PAPER LEDGER ==")
    out.append(paper_summary)
    out.append("\nSources (CoinGecko API calls this run):")
    out += [f"  {c}" for c in calls]
    return "\n".join(out)


def brief_html(cands, mode: str) -> str:
    rows = []
    for c in cands:
        if c.verdict == "REJECT" and (c.row["market_cap_rank"] or 0) <= 100:
            continue
        r = c.row
        why = "; ".join(c.rejects) if c.rejects else " · ".join(c.reasons)
        rows.append(
            f"<tr class='{c.verdict.lower()}'><td><b>{html.escape(c.symbol)}"
            f"</b><br><small>{html.escape(r['name'])}</small></td>"
            f"<td>{c.verdict}</td><td>{c.score}</td>"
            f"<td>{r['market_cap_rank']}</td>"
            f"<td>{_fmt_usd(r['market_cap'])}</td>"
            f"<td>{_fmt_usd(r['total_volume'])}</td>"
            f"<td>{r['price_change_percentage_7d_in_currency']:+.1f}%</td>"
            f"<td><small>{html.escape(why)}</small></td></tr>")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"""<!doctype html><html><head><meta charset="utf-8">
<title>Longtail Sentinel brief</title><style>
body{{font-family:system-ui,sans-serif;background:#0b1020;color:#e8ecf8;
margin:2rem}}table{{border-collapse:collapse;width:100%}}
td,th{{padding:.5rem .6rem;border-bottom:1px solid #26304d;text-align:left}}
.signal td:nth-child(2){{color:#3ddc84;font-weight:700}}
.watch td:nth-child(2){{color:#ffd166}} .reject{{opacity:.55}}
small{{color:#9aa7c7}}</style></head><body>
<h1>🛰 Longtail Sentinel</h1>
<p>Solana long-tail brief · {now} · mode: {html.escape(mode)} ·
Data by <b>CoinGecko API</b> · paper trades only, not financial advice.</p>
<table><tr><th>Token</th><th>Verdict</th><th>Score</th><th>Rank</th>
<th>Market cap</th><th>Vol 24h</th><th>7d</th><th>Why (traceable figures)</th>
</tr>{''.join(rows)}</table></body></html>"""
