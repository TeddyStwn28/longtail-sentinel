"""CoinGecko REST client (stdlib only).

Modes:
  - live:  uses COINGECKO_API_KEY if set (Analyst/Pro -> pro-api host,
           Demo -> api host). Without a key it still tries the public
           Demo host, which is rate-limited.
  - mock:  deterministic fixture data, no network. Used for the demo,
           tests, and judges who want to run before claiming a key.

Every figure the agent prints carries its source endpoint so a judge can
trace each number back to CoinGecko data instead of trusting the agent.
"""
from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request

DEMO_HOST = "https://api.coingecko.com/api/v3"
PRO_HOST = "https://pro-api.coingecko.com/api/v3"


class CoinGeckoError(RuntimeError):
    pass


class CoinGecko:
    def __init__(self, api_key: str | None = None, mock: bool = False,
                 timeout: float = 20.0):
        self.api_key = api_key if api_key is not None else os.environ.get(
            "COINGECKO_API_KEY", "")
        self.mock = mock or os.environ.get("SENTINEL_MOCK") == "1"
        self.timeout = timeout
        plan = os.environ.get("COINGECKO_PLAN", "analyst").lower()
        self.pro = plan in ("analyst", "lite", "pro", "enterprise")
        self.host = PRO_HOST if (self.api_key and self.pro) else DEMO_HOST
        self.calls: list[str] = []  # provenance log

    # -- transport ------------------------------------------------------
    def _get(self, path: str, params: dict | None = None):
        params = params or {}
        url = f"{self.host}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        self.calls.append(url)
        headers = {"accept": "application/json",
                   "user-agent": "longtail-sentinel/1.0"}
        if self.api_key:
            header = "x-cg-pro-api-key" if self.pro else "x-cg-demo-api-key"
            headers[header] = self.api_key
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:  # HTTPError, URLError, JSON errors
            raise CoinGeckoError(f"GET {path} failed: {exc}") from exc

    # -- endpoints used by the agent ------------------------------------
    def solana_markets(self, per_page: int = 250, page: int = 1) -> list[dict]:
        """Market rows for the Solana ecosystem category.

        GET /coins/markets?vs_currency=usd&category=solana-ecosystem
        Includes price, market cap, 24h volume, 1h/24h/7d change and the
        7d sparkline we use for volatility / drawdown.
        """
        if self.mock:
            from .fixtures import MOCK_MARKETS
            self.calls.append("mock://coins/markets?category=solana-ecosystem")
            return [dict(row) for row in MOCK_MARKETS]
        return self._get("/coins/markets", {
            "vs_currency": "usd",
            "category": "solana-ecosystem",
            "order": "market_cap_desc",
            "per_page": per_page,
            "page": page,
            "sparkline": "true",
            "price_change_percentage": "1h,24h,7d",
        })

    def coin_detail(self, coin_id: str) -> dict:
        """GET /coins/{id} — platforms (Solana mint), links, categories."""
        if self.mock:
            from .fixtures import MOCK_DETAILS
            self.calls.append(f"mock://coins/{coin_id}")
            if coin_id not in MOCK_DETAILS:
                raise CoinGeckoError(f"unknown mock coin: {coin_id}")
            return json.loads(json.dumps(MOCK_DETAILS[coin_id]))
        return self._get(f"/coins/{coin_id}", {
            "localization": "false", "tickers": "false",
            "market_data": "true", "community_data": "false",
            "developer_data": "false", "sparkline": "true",
        })

    def trending_pools(self) -> list[dict]:
        """GET /onchain/networks/solana/trending_pools (GeckoTerminal data)."""
        if self.mock:
            from .fixtures import MOCK_POOLS
            self.calls.append("mock://onchain/networks/solana/trending_pools")
            return [dict(p) for p in MOCK_POOLS]
        data = self._get("/onchain/networks/solana/trending_pools")
        return data.get("data", [])

    def new_pools(self) -> list[dict]:
        """GET /onchain/networks/solana/new_pools — freshest Solana pools."""
        if self.mock:
            from .fixtures import MOCK_NEW_POOLS
            self.calls.append("mock://onchain/networks/solana/new_pools")
            return [dict(p) for p in MOCK_NEW_POOLS]
        data = self._get("/onchain/networks/solana/new_pools")
        return data.get("data", [])
