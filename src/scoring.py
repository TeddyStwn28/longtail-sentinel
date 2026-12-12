"""Screening + scoring for Solana long-tail tokens.

The agent's job is not to predict pumps. It is to separate *tradeable*
long-tail tokens (real volume, survivable volatility, momentum that is not
a vertical blow-off) from traps (ghost liquidity, exit pumps, vertical
candles). Every score decomposes into named components with the raw
CoinGecko figure beside it, so the reasoning is auditable.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field

# Policy (documented in README, tunable via CLI flags)
MIN_RANK = 100            # "long tail" = outside the top 100
MIN_MARKET_CAP = 5_000_000
MIN_VOLUME_24H = 250_000
MIN_TURNOVER = 0.02       # 24h volume / market cap
MAX_TURNOVER = 1.5        # above this smells like wash / blow-off churn
MAX_CH24 = 60.0           # % — vertical day = exit liquidity risk
MIN_CH7 = -25.0           # % — falling knife guard


@dataclass
class Candidate:
    row: dict
    verdict: str                       # SIGNAL | WATCH | REJECT
    score: float
    reasons: list[str] = field(default_factory=list)
    rejects: list[str] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)

    @property
    def symbol(self) -> str:
        return self.row["symbol"].upper()


def sparkline_stats(prices: list[float]) -> dict:
    """Volatility (stdev of hourly log returns, %) and max drawdown (%)."""
    clean = [p for p in prices if p and p > 0]
    if len(clean) < 8:
        return {"volatility_pct": None, "max_drawdown_pct": None}
    rets = [math.log(clean[i] / clean[i - 1]) for i in range(1, len(clean))]
    vol = statistics.pstdev(rets) * 100 if len(rets) > 1 else 0.0
    peak, max_dd = clean[0], 0.0
    for p in clean:
        peak = max(peak, p)
        max_dd = max(max_dd, (peak - p) / peak * 100)
    return {"volatility_pct": round(vol, 3),
            "max_drawdown_pct": round(max_dd, 2)}


def evaluate(row: dict, min_rank: int = MIN_RANK) -> Candidate:
    mcap = row.get("market_cap") or 0
    vol24 = row.get("total_volume") or 0
    rank = row.get("market_cap_rank") or 10_000
    ch1 = row.get("price_change_percentage_1h_in_currency") or 0.0
    ch24 = row.get("price_change_percentage_24h_in_currency") or 0.0
    ch7 = row.get("price_change_percentage_7d_in_currency") or 0.0
    turnover = vol24 / mcap if mcap else 0.0
    stats = sparkline_stats((row.get("sparkline_in_7d") or {}).get("price", []))

    rejects: list[str] = []
    if rank <= min_rank:
        rejects.append(f"rank {rank} is not long-tail (>{min_rank} required)")
    if mcap < MIN_MARKET_CAP:
        rejects.append(f"market cap ${mcap:,.0f} < ${MIN_MARKET_CAP:,}")
    if vol24 < MIN_VOLUME_24H:
        rejects.append(f"24h volume ${vol24:,.0f} < ${MIN_VOLUME_24H:,} "
                       "(ghost liquidity)")
    if turnover < MIN_TURNOVER:
        rejects.append(f"turnover {turnover:.3f} < {MIN_TURNOVER} "
                       "(nobody actually trades it)")
    if turnover > MAX_TURNOVER:
        rejects.append(f"turnover {turnover:.2f} > {MAX_TURNOVER} "
                       "(churn / wash-trading smell)")
    if ch24 > MAX_CH24:
        rejects.append(f"+{ch24:.0f}% in 24h is vertical — exit-liquidity risk")
    if ch7 < MIN_CH7:
        rejects.append(f"{ch7:.0f}% in 7d — falling knife")
    # Stablecoins / pegged & tokenized-stock rows pollute the Solana
    # category and would otherwise top the table on "stability".
    price = row.get("current_price") or 0
    vol_pct_raw = stats["volatility_pct"] or 0.0
    name_l = (row.get("name") or "").lower()
    if 0.95 <= price <= 1.05 and abs(ch7) < 1.0 and vol_pct_raw < 0.10:
        rejects.append("pegged/stablecoin-like price action — not a "
                       "long-tail opportunity")
    if any(k in name_l for k in ("xstock", "ondo", "tokenized", "etf",
                                  "securities", "pre-ipo", "republic",
                                  "gold", "pax dollar", "tether",
                                  "coinvertible", "re protocol",
                                  "wrapped", "bridged", "xsgd")):
        rejects.append("tokenized stock/ETF/commodity — out of scope")
    if vol_pct_raw > 1.5:
        rejects.append(f"hourly volatility {vol_pct_raw:.2f}% — too wild "
                       "to size a position against")

    # Score 0-100, only meaningful when not rejected.
    liquidity = min(30.0, 30.0 * math.log10(max(vol24, 1) / MIN_VOLUME_24H + 1)
                    / math.log10(41))
    momentum = max(0.0, min(30.0, 15.0 + ch7 * 0.55 + ch24 * 0.35))
    vol_pct = stats["volatility_pct"] or 1.0
    stability = max(0.0, 20.0 - max(0.0, vol_pct - 0.25) * 16.0)
    dd = stats["max_drawdown_pct"] or 0.0
    drawdown = max(0.0, 20.0 - dd * 0.55)
    score = round(liquidity + momentum + stability + drawdown, 1)

    reasons = [
        f"liquidity {liquidity:.1f}/30 — 24h volume ${vol24:,.0f}, "
        f"turnover {turnover:.3f}",
        f"momentum {momentum:.1f}/30 — 1h {ch1:+.1f}%, 24h {ch24:+.1f}%, "
        f"7d {ch7:+.1f}%",
        f"stability {stability:.1f}/20 — hourly volatility "
        f"{vol_pct:.2f}% (7d sparkline)",
        f"drawdown {drawdown:.1f}/20 — max 7d drawdown {dd:.1f}%",
    ]
    verdict = "REJECT" if rejects else ("SIGNAL" if score >= 62 else "WATCH")
    return Candidate(row=row, verdict=verdict, score=score, reasons=reasons,
                     rejects=rejects,
                     metrics={"turnover": round(turnover, 4), **stats})


def screen(rows: list[dict], min_rank: int = MIN_RANK) -> list[Candidate]:
    cands = [evaluate(r, min_rank) for r in rows]
    order = {"SIGNAL": 0, "WATCH": 1, "REJECT": 2}
    return sorted(cands, key=lambda c: (order[c.verdict], -c.score))
