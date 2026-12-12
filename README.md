# 🛰 Longtail Sentinel

A Solana long-tail screening agent built on the **CoinGecko API** for the
Superteam × CoinGecko *Long Tail* hackathon (AI Agents track).

Everyone can list trending tokens. The hard part of the long tail is
knowing which ones are **tradeable** and which ones are traps: ghost
liquidity, vertical exit pumps, falling knives, stablecoins and tokenized
stocks polluting the Solana category. Longtail Sentinel screens the whole
Solana-ecosystem category, scores every token on liquidity, momentum,
stability and drawdown — with every figure traceable to the CoinGecko
call behind it — verifies the mint on Solana itself, and then has to
*live with its own signals* in a public paper-trade ledger.

## Run it (60 seconds, no key needed)

```bash
python3 agent.py scan --mock          # offline demo, labelled MOCK data
python3 agent.py memo drift-protocol --mock
python3 -m unittest discover -s tests # 11 tests
```

## Run it live

Claim the free hackathon Analyst key (form linked on the Superteam Earn
listing, closes 12 Dec 23:59 UTC), then:

```bash
export COINGECKO_API_KEY=<your key>   # never commit this
export COINGECKO_PLAN=analyst
python3 agent.py scan                 # daily brief + paper-ledger update
python3 agent.py memo <coin-id>       # due-diligence memo for one token
python3 agent.py paper                # paper ledger only
python3 agent.py html                 # writes docs/brief.html
```

Python 3.10+, standard library only — nothing to install. Without a key
the public CoinGecko host still answers (rate-limited); onchain pool
endpoints may need the key and degrade gracefully if unavailable.
See `.env.example`.

## How CoinGecko API is used

CoinGecko data is the product, not decoration:

| Endpoint | What the agent does with it |
|---|---|
| `GET /coins/markets?category=solana-ecosystem&sparkline=true&price_change_percentage=1h,24h,7d` | Screens 250 Solana-ecosystem tokens: rank, market cap, 24h volume, turnover, 1h/24h/7d momentum, and the 7d sparkline → hourly volatility + max drawdown |
| `GET /coins/{id}` | Due-diligence memo: categories, supply float / dilution overhang, and `platforms.solana` mint |
| `GET /onchain/networks/solana/trending_pools` | Cross-checks where DEX liquidity actually is |
| `GET /onchain/networks/solana/new_pools` | Fresh-pool watchlist, flagged with reserve size so thin pools read as risk, not opportunity |

Every brief ends with the exact API calls made that run (provenance), and
every score decomposes into named components with the raw figure beside
it. Data is attributed to CoinGecko wherever shown.

### Screening policy (documented, tunable in `src/scoring.py`)

Long tail = market-cap rank > 100. Hard rejects: market cap < $5M, 24h
volume < $250K (ghost liquidity), turnover < 0.02 or > 1.5 (dead or
wash-churn), +60% in 24h (vertical exit pump), −25% in 7d (falling
knife), hourly volatility > 1.5%, pegged/stablecoin-like action, and
tokenized stocks/ETFs/commodities/wrapped assets. Survivors score
0–100: liquidity 30 + momentum 30 + stability 20 + drawdown 20.
Score ≥ 62 = SIGNAL, otherwise WATCH.

## How Solana is used

- The screened universe is CoinGecko's **Solana ecosystem** category, and
  pool data comes from **Solana DEX pools** (`networks/solana/...`).
- Before recommending a token, the agent takes the mint from CoinGecko's
  `platforms.solana` and verifies it **on Solana mainnet** via JSON-RPC
  `getAccountInfo` (public RPC by default, `SOLANA_RPC_URL` to override):
  mint exists, decimals, supply, and the classic rug flags — mint
  authority or freeze authority still live. Read-only; no wallet, no
  signing, no funds ever move.

## Paper ledger — the agent lives with its signals

Each SIGNAL opens a $250 paper position from a $5,000 paper bankroll
(max 3 new per run). Positions mark to the latest CoinGecko price on
every run; −18% stop-loss / +35% take-profit close them automatically.
The ledger (`data/paper_ledger.json`, gitignored) records entry score,
prices and exit reason so anyone can audit whether the agent's calls
were any good. Paper only — this is not financial advice and never
trades real funds.

## Architecture

```
agent.py            CLI: scan | memo | paper | html
src/coingecko.py    CoinGecko REST client (live + mock), provenance log
src/scoring.py      screening policy + 0-100 scoring, sparkline stats
src/solana.py       Solana RPC mint verification
src/paper.py        paper-trade ledger with stop-loss / take-profit
src/report.py       terminal brief + standalone HTML brief
src/fixtures.py     deterministic MOCK data (labelled, for demo/tests)
tests/              11 unit tests (screening traps, stats, paper exits)
docs/               sample live scan/memo output + generated brief.html
```

## Screenshots

![Live HTML brief](docs/screenshot-brief.png)
![Live terminal scan](docs/screenshot-scan-terminal.png)
![Live BONK memo](docs/screenshot-memo-terminal.png)

- `docs/brief.html` — generated HTML brief (open in a browser).
- `docs/sample-live-scan-analyst.txt` — live Analyst-key scan,
  13 Dec 2026 00:23 WIB via `pro-api.coingecko.com`: 42 SIGNAL,
  12 WATCH, 196 rejected traps, and the onchain trending/new-pool
  endpoints returning data (they 401 without a key).
- `docs/sample-live-memo-analyst.txt` — live Analyst-key BONK memo
  (SIGNAL 79.3, mint/freeze authorities revoked on-chain).
- `docs/sample-live-scan.txt` — earlier keyless live scan, 11 Dec 2026:
  1 SIGNAL, 34 WATCH on a red day; the agent said so instead of
  forcing signals.
- `docs/sample-mock-scan.txt` — offline mock-mode brief.

## Built during the hackathon

Built from scratch during the Long Tail build window (from 1 Dec 2026)
for the AI Agents track. No existing project, no template: the screening
policy, scoring, Solana mint verification and paper ledger are all new
code in this repo.

## Honest limitations

- Category membership comes from CoinGecko; a few non-native rows
  (wrapped/bridged/tokenized) slip in and are filtered heuristically.
- Sparkline volatility is hourly-close based, not tick data.
- Paper fills assume the CoinGecko price; real DEX slippage on thin
  pools would be worse — which is exactly why thin pools are rejected.
