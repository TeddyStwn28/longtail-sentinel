"""Paper-trade ledger: the agent must live with its own signals.

Each SIGNAL opens a fixed-size paper position (default $250 of a $5,000
paper bankroll). Positions are marked to the latest CoinGecko price on
every run; -18% stop-loss and +35% take-profit close them automatically.
The ledger is plain JSON in data/paper_ledger.json so a judge can audit
every entry, exit and the reason behind it. No real funds, ever.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

LEDGER_PATH = os.path.join(os.path.dirname(__file__), "..", "data",
                           "paper_ledger.json")
POSITION_USD = 250.0
STOP_LOSS_PCT = -18.0
TAKE_PROFIT_PCT = 35.0


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load(path: str = LEDGER_PATH) -> dict:
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return {"bankroll_usd": 5000.0, "open": [], "closed": []}


def save(ledger: dict, path: str = LEDGER_PATH) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(ledger, fh, indent=2)


def update(ledger: dict, signals: list, prices: dict[str, float]) -> list[str]:
    """Mark open positions, apply exits, open new SIGNALs. Returns events."""
    events: list[str] = []
    still_open = []
    for pos in ledger["open"]:
        price = prices.get(pos["coin_id"], pos["entry_price"])
        pnl_pct = (price / pos["entry_price"] - 1) * 100
        pos["last_price"] = price
        pos["pnl_pct"] = round(pnl_pct, 2)
        if pnl_pct <= STOP_LOSS_PCT or pnl_pct >= TAKE_PROFIT_PCT:
            pos["exit_price"] = price
            pos["closed_at"] = _now()
            pos["exit_reason"] = ("stop-loss" if pnl_pct <= STOP_LOSS_PCT
                                  else "take-profit")
            pos["pnl_usd"] = round(POSITION_USD * pnl_pct / 100, 2)
            ledger["bankroll_usd"] = round(
                ledger["bankroll_usd"] + pos["pnl_usd"], 2)
            ledger["closed"].append(pos)
            events.append(f"CLOSE {pos['symbol']} {pos['exit_reason']} "
                          f"{pnl_pct:+.1f}% (${pos['pnl_usd']:+,.2f})")
        else:
            still_open.append(pos)
    ledger["open"] = still_open

    held = {p["coin_id"] for p in ledger["open"]}
    for cand in signals:
        coin_id = cand.row["id"]
        if coin_id in held:
            continue
        ledger["open"].append({
            "coin_id": coin_id, "symbol": cand.symbol,
            "entry_price": cand.row["current_price"],
            "size_usd": POSITION_USD, "score_at_entry": cand.score,
            "opened_at": _now(), "last_price": cand.row["current_price"],
            "pnl_pct": 0.0,
        })
        events.append(f"OPEN {cand.symbol} paper ${POSITION_USD:,.0f} @ "
                      f"${cand.row['current_price']:,.6g} "
                      f"(score {cand.score})")
    return events


def summary(ledger: dict) -> str:
    open_pnl = sum(POSITION_USD * p.get("pnl_pct", 0) / 100
                   for p in ledger["open"])
    lines = [f"Paper bankroll: ${ledger['bankroll_usd']:,.2f} "
             f"(open positions {len(ledger['open'])}, "
             f"unrealised ${open_pnl:+,.2f}, "
             f"closed {len(ledger['closed'])})"]
    for p in ledger["open"]:
        lines.append(f"  OPEN  {p['symbol']:<8} entry "
                     f"${p['entry_price']:,.6g}  now ${p['last_price']:,.6g}  "
                     f"{p['pnl_pct']:+.2f}%")
    for p in ledger["closed"][-5:]:
        lines.append(f"  DONE  {p['symbol']:<8} {p['exit_reason']}  "
                     f"{p['pnl_pct']:+.2f}%  (${p['pnl_usd']:+,.2f})")
    return "\n".join(lines)
