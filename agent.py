#!/usr/bin/env python3
"""Longtail Sentinel — a Solana long-tail screening agent on CoinGecko data.

Usage:
  python3 agent.py scan [--mock] [--top N]     daily brief + paper update
  python3 agent.py memo <coin-id> [--mock]     due-diligence memo for one token
  python3 agent.py paper                       show the paper ledger
  python3 agent.py html [--mock]               write docs/brief.html

Live mode reads COINGECKO_API_KEY from the environment (never commit it).
Mock mode runs fully offline on labelled fixture data.
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.coingecko import CoinGecko, CoinGeckoError      # noqa: E402
from src.paper import load, save, summary, update        # noqa: E402
from src.report import brief_html, brief_text            # noqa: E402
from src.scoring import screen                           # noqa: E402
from src.solana import verify_mint                       # noqa: E402


def _client(args) -> CoinGecko:
    return CoinGecko(mock=getattr(args, "mock", False))


def cmd_scan(args) -> int:
    cg = _client(args)
    try:
        rows = cg.solana_markets()
    except CoinGeckoError as exc:
        print(f"CoinGecko error: {exc}\nHint: claim the free Analyst key "
              "(see README) or run with --mock.", file=sys.stderr)
        return 1
    # Onchain pool endpoints need a key on some plans — degrade, don't die.
    try:
        pools = cg.trending_pools()
    except CoinGeckoError as exc:
        pools = []
        print(f"(trending pools unavailable: {exc})", file=sys.stderr)
    try:
        new_pools = cg.new_pools()
    except CoinGeckoError as exc:
        new_pools = []
        print(f"(new pools unavailable: {exc})", file=sys.stderr)
    cands = screen(rows)
    signals = [c for c in cands if c.verdict == "SIGNAL"][: args.top]
    prices = {r["id"]: r["current_price"] for r in rows}
    ledger = load()
    events = update(ledger, signals, prices)
    save(ledger)
    mode = "MOCK fixture data" if cg.mock else "live CoinGecko API"
    print(brief_text(cands, pools, new_pools, summary(ledger), mode, cg.calls))
    if events:
        print("\nPaper events this run:")
        print("\n".join(f"  {e}" for e in events))
    return 0


def cmd_memo(args) -> int:
    cg = _client(args)
    try:
        detail = cg.coin_detail(args.coin_id)
        rows = cg.solana_markets()
    except CoinGeckoError as exc:
        print(f"CoinGecko error: {exc}", file=sys.stderr)
        return 1
    row = next((r for r in rows if r["id"] == args.coin_id), None)
    md = detail.get("market_data", {})
    mint = (detail.get("platforms") or {}).get("solana")
    print(f"# Due-diligence memo — {detail['name']} "
          f"({detail['symbol'].upper()})")
    print(f"Mode: {'MOCK fixture data' if cg.mock else 'live CoinGecko API'}")
    print(f"Categories: {', '.join(detail.get('categories') or [])}")
    print(f"Price: ${md.get('current_price', {}).get('usd'):,} · "
          f"Market cap: ${md.get('market_cap', {}).get('usd'):,} · "
          f"24h volume: ${md.get('total_volume', {}).get('usd'):,}")
    circ, total = md.get("circulating_supply"), md.get("total_supply")
    if circ and total:
        print(f"Supply: {circ:,.0f} circulating of {total:,.0f} "
              f"({circ / total * 100:.1f}% float — dilution overhang "
              f"{100 - circ / total * 100:.1f}%)")
    if row:
        cand = screen([row])[0]
        print(f"Sentinel verdict: {cand.verdict} (score {cand.score}/100)")
        for reason in cand.reasons:
            print(f"  - {reason}")
        for reject in cand.rejects:
            print(f"  - REJECT: {reject}")
    if mint:
        print(f"\nSolana mint (CoinGecko platforms.solana): {mint}")
        check = verify_mint(mint, mock=cg.mock)
        print(f"On-chain check via {check['source']}: exists="
              f"{check['exists']}, decimals={check.get('decimals')}, "
              f"supply={check.get('supply_ui')}")
        for flag in check["flags"]:
            print(f"  ⚠ {flag}")
        if not check["flags"]:
            print("  ✓ mint & freeze authorities revoked")
    else:
        print("\nNo Solana mint in CoinGecko platforms — not a Solana token?")
    print("\nSources:")
    print("\n".join(f"  {c}" for c in cg.calls))
    print("Data by CoinGecko API. Not financial advice.")
    return 0


def cmd_paper(_args) -> int:
    print(summary(load()))
    return 0


def cmd_html(args) -> int:
    cg = _client(args)
    cands = screen(cg.solana_markets())
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "docs", "brief.html")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(brief_html(cands, "MOCK" if cg.mock else "live"))
    print(f"Wrote {path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name, fn in (("scan", cmd_scan), ("html", cmd_html)):
        p = sub.add_parser(name)
        p.add_argument("--mock", action="store_true",
                       help="offline fixture data (labelled MOCK)")
        if name == "scan":
            p.add_argument("--top", type=int, default=3,
                           help="max new paper positions per run")
        p.set_defaults(fn=fn)
    p = sub.add_parser("memo")
    p.add_argument("coin_id", help="CoinGecko coin id, e.g. drift-protocol")
    p.add_argument("--mock", action="store_true")
    p.set_defaults(fn=cmd_memo)
    sub.add_parser("paper").set_defaults(fn=cmd_paper)
    args = parser.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
