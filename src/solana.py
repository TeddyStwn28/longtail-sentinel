"""Solana integration: verify a token mint on-chain via public RPC.

CoinGecko tells us the mint address (platforms.solana). Before the agent
recommends anything it asks Solana itself: does this mint exist, what is
its supply/decimals, and — the classic rug flag — are mint/freeze
authorities still live? Read-only JSON-RPC, no wallet, no signing.
"""
from __future__ import annotations

import json
import os
import urllib.request

DEFAULT_RPC = "https://api.mainnet-beta.solana.com"


def _rpc(method: str, params: list, rpc_url: str, timeout: float = 15.0):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method,
                       "params": params}).encode()
    req = urllib.request.Request(
        rpc_url, data=body, headers={"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode())
    if "error" in payload:
        raise RuntimeError(f"Solana RPC {method}: {payload['error']}")
    return payload["result"]


def verify_mint(mint: str, mock: bool = False,
                rpc_url: str | None = None) -> dict:
    """Return on-chain facts about a mint, or an honest error dict."""
    if mock:
        return {"mint": mint, "source": "mock (no RPC call)",
                "exists": True, "decimals": 6,
                "supply_ui": 1_000_000_000.0,
                "mint_authority": None, "freeze_authority": None,
                "flags": []}
    rpc_url = rpc_url or os.environ.get("SOLANA_RPC_URL", DEFAULT_RPC)
    try:
        info = _rpc("getAccountInfo",
                    [mint, {"encoding": "jsonParsed"}], rpc_url)
        value = (info or {}).get("value")
        if not value:
            return {"mint": mint, "source": rpc_url, "exists": False,
                    "flags": ["mint account not found on Solana mainnet"]}
        parsed = value["data"]["parsed"]["info"]
        decimals = parsed["decimals"]
        supply = int(parsed["supply"]) / (10 ** decimals)
        flags = []
        if parsed.get("mintAuthority"):
            flags.append("mint authority still live — supply can inflate")
        if parsed.get("freezeAuthority"):
            flags.append("freeze authority still live — holders can be frozen")
        return {"mint": mint, "source": rpc_url, "exists": True,
                "decimals": decimals, "supply_ui": supply,
                "mint_authority": parsed.get("mintAuthority"),
                "freeze_authority": parsed.get("freezeAuthority"),
                "flags": flags}
    except Exception as exc:
        return {"mint": mint, "source": rpc_url, "exists": None,
                "flags": [f"RPC check unavailable: {exc}"]}
