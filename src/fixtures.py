"""Deterministic mock fixtures shaped exactly like CoinGecko responses.

Numbers are illustrative demo data (labelled MOCK in every output), never
presented as live market data. Token names/mints mirror real Solana-ecosystem
projects so the demo story reads naturally; figures are invented for tests.
"""
from __future__ import annotations

import math


def _spark(base: float, drift: float, wobble: float, n: int = 168) -> list[float]:
    return [round(base * (1 + drift * i / n + wobble * math.sin(i / 9.0)), 6)
            for i in range(n)]


def _row(id_, symbol, name, rank, price, mcap, vol, ch1, ch24, ch7, spark):
    return {
        "id": id_, "symbol": symbol, "name": name, "market_cap_rank": rank,
        "current_price": price, "market_cap": mcap, "total_volume": vol,
        "price_change_percentage_1h_in_currency": ch1,
        "price_change_percentage_24h_in_currency": ch24,
        "price_change_percentage_7d_in_currency": ch7,
        "ath_change_percentage": -62.4, "atl_change_percentage": 840.0,
        "sparkline_in_7d": {"price": spark},
        "last_updated": "2026-12-11T06:00:00.000Z",
    }


MOCK_MARKETS = [
    _row("solana", "sol", "Solana", 5, 142.10, 77_000_000_000, 2_900_000_000,
         0.4, 2.1, 6.8, _spark(133, 0.07, 0.01)),
    _row("jupiter-exchange-solana", "jup", "Jupiter", 62, 0.412, 1_380_000_000,
         61_000_000, 0.2, 1.4, 4.2, _spark(0.395, 0.04, 0.012)),
    _row("pyth-network", "pyth", "Pyth Network", 88, 0.118, 640_000_000,
         38_000_000, -0.3, -1.2, 2.9, _spark(0.115, 0.03, 0.015)),
    # --- the long tail the agent actually screens (rank > 100) ---
    _row("drift-protocol", "drift", "Drift Protocol", 141, 0.284, 118_000_000,
         9_400_000, 0.8, 5.6, 18.4, _spark(0.240, 0.18, 0.02)),
    _row("kamino", "kmno", "Kamino", 163, 0.0512, 96_000_000, 6_100_000,
         0.5, 3.9, 12.7, _spark(0.0455, 0.125, 0.018)),
    _row("sanctum", "cloud", "Sanctum", 205, 0.093, 52_000_000, 2_800_000,
         0.1, 1.8, 7.5, _spark(0.0865, 0.075, 0.014)),
    _row("orca", "orca", "Orca", 231, 1.86, 47_000_000, 1_900_000,
         -0.2, 0.9, 3.1, _spark(1.80, 0.033, 0.01)),
    _row("parcl", "prcl", "Parcl", 268, 0.112, 31_000_000, 2_450_000,
         1.6, 9.8, 26.3, _spark(0.0887, 0.26, 0.045)),
    _row("tensor", "tnsr", "Tensor", 312, 0.098, 24_500_000, 980_000,
         -0.6, -3.4, -9.6, _spark(0.108, -0.09, 0.03)),
    _row("saros-finance", "saros", "Saros", 402, 0.0214, 11_800_000, 640_000,
         2.9, 21.5, 58.0, _spark(0.0135, 0.58, 0.09)),
    _row("step-finance", "step", "Step Finance", 455, 0.034, 8_900_000,
         210_000, -0.1, -0.8, -2.2, _spark(0.0348, -0.022, 0.008)),
    _row("hivemapper", "honey", "Hivemapper", 388, 0.0175, 13_600_000,
         1_350_000, 0.9, 6.2, 15.9, _spark(0.0151, 0.16, 0.028)),
    _row("render-token", "rndr", "Render", 44, 4.12, 2_100_000_000,
         88_000_000, 0.3, 2.8, 9.4, _spark(3.77, 0.09, 0.016)),
    _row("helium", "hnt", "Helium", 97, 2.94, 560_000_000, 14_000_000,
         0.0, 0.6, 1.9, _spark(2.885, 0.019, 0.009)),
    # traps the filters must reject:
    _row("mooncat-solana", "mcat", "MoonCat", 612, 0.00042, 3_100_000,
         2_900_000, 14.0, 188.0, 940.0, _spark(0.00004, 9.4, 0.35)),
    _row("ghost-liquidity", "ghost", "Ghost Liquidity", 720, 0.87, 6_400_000,
         4_200, 0.0, 0.1, 0.4, _spark(0.866, 0.004, 0.002)),
    _row("exit-liquidity", "exit", "Exit Liquidity", 540, 0.0061, 4_800_000,
         1_700_000, -6.5, -41.0, -73.0, _spark(0.0226, -0.73, 0.06)),
]

MOCK_DETAILS = {
    "drift-protocol": {
        "id": "drift-protocol", "symbol": "drift", "name": "Drift Protocol",
        "categories": ["Solana Ecosystem", "Decentralized Exchange (DEX)"],
        "platforms": {"solana": "DriFtupJYLTosbwoN8koMbEYSx54aFAVLddWsbksjwg7"},
        "links": {"homepage": ["https://www.drift.trade"]},
        "market_data": {"current_price": {"usd": 0.284},
                        "market_cap": {"usd": 118_000_000},
                        "total_volume": {"usd": 9_400_000},
                        "circulating_supply": 415_000_000,
                        "total_supply": 1_000_000_000},
        "description": {"en": "Perpetuals DEX on Solana (mock fixture)."},
    },
    "kamino": {
        "id": "kamino", "symbol": "kmno", "name": "Kamino",
        "categories": ["Solana Ecosystem", "Lending"],
        "platforms": {"solana": "KMNo3nJsBXfcpJTVhZcXLW7RmTwTt4GVFE7suUBo9sS"},
        "links": {"homepage": ["https://kamino.finance"]},
        "market_data": {"current_price": {"usd": 0.0512},
                        "market_cap": {"usd": 96_000_000},
                        "total_volume": {"usd": 6_100_000},
                        "circulating_supply": 1_875_000_000,
                        "total_supply": 10_000_000_000},
        "description": {"en": "Lending and liquidity on Solana (mock fixture)."},
    },
}

MOCK_POOLS = [
    {"id": "solana_pool1", "type": "pool", "attributes": {
        "name": "DRIFT / SOL", "reserve_in_usd": "18400000",
        "volume_usd": {"h24": "5200000"},
        "price_change_percentage": {"h24": "5.4"}}},
    {"id": "solana_pool2", "type": "pool", "attributes": {
        "name": "KMNO / SOL", "reserve_in_usd": "9600000",
        "volume_usd": {"h24": "3100000"},
        "price_change_percentage": {"h24": "3.7"}}},
]

MOCK_NEW_POOLS = [
    {"id": "solana_new1", "type": "pool", "attributes": {
        "name": "MCAT / SOL", "reserve_in_usd": "42000",
        "volume_usd": {"h24": "2900000"},
        "pool_created_at": "2026-12-11T05:12:00Z",
        "price_change_percentage": {"h24": "188.0"}}},
    {"id": "solana_new2", "type": "pool", "attributes": {
        "name": "HONEY / SOL", "reserve_in_usd": "1250000",
        "volume_usd": {"h24": "640000"},
        "pool_created_at": "2026-12-10T22:40:00Z",
        "price_change_percentage": {"h24": "6.0"}}},
]
