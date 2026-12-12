import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.coingecko import CoinGecko          # noqa: E402
from src.fixtures import MOCK_MARKETS        # noqa: E402
from src.paper import update                 # noqa: E402
from src.scoring import evaluate, screen, sparkline_stats  # noqa: E402
from src.solana import verify_mint           # noqa: E402


class TestScreening(unittest.TestCase):
    def setUp(self):
        self.cands = {c.row["id"]: c for c in screen(MOCK_MARKETS)}

    def test_top100_is_not_long_tail(self):
        self.assertEqual(self.cands["solana"].verdict, "REJECT")

    def test_vertical_pump_rejected(self):
        c = self.cands["mooncat-solana"]
        self.assertEqual(c.verdict, "REJECT")
        self.assertTrue(any("vertical" in r for r in c.rejects))

    def test_ghost_liquidity_rejected(self):
        c = self.cands["ghost-liquidity"]
        self.assertEqual(c.verdict, "REJECT")
        self.assertTrue(any("ghost" in r or "turnover" in r
                            for r in c.rejects))

    def test_falling_knife_rejected(self):
        self.assertEqual(self.cands["exit-liquidity"].verdict, "REJECT")

    def test_healthy_long_tail_scores(self):
        c = self.cands["drift-protocol"]
        self.assertIn(c.verdict, ("SIGNAL", "WATCH"))
        self.assertGreater(c.score, 50)
        self.assertEqual(len(c.reasons), 4)

    def test_signals_sorted_first(self):
        verdicts = [c.verdict for c in screen(MOCK_MARKETS)]
        self.assertEqual(verdicts, sorted(
            verdicts, key={"SIGNAL": 0, "WATCH": 1, "REJECT": 2}.get))


class TestStats(unittest.TestCase):
    def test_flat_series(self):
        s = sparkline_stats([1.0] * 50)
        self.assertEqual(s["volatility_pct"], 0.0)
        self.assertEqual(s["max_drawdown_pct"], 0.0)

    def test_drawdown(self):
        s = sparkline_stats([10.0, 12.0, 6.0, 9.0] * 4)
        self.assertAlmostEqual(s["max_drawdown_pct"], 50.0, places=1)


class TestMockClientAndSolana(unittest.TestCase):
    def test_mock_markets_no_network(self):
        cg = CoinGecko(mock=True)
        self.assertGreater(len(cg.solana_markets()), 10)
        self.assertTrue(all(c.startswith("mock://") for c in cg.calls))

    def test_mock_mint_check(self):
        check = verify_mint("DriFtupJYLTosbwoN8koMbEYSx54aFAVLddWsbksjwg7",
                            mock=True)
        self.assertTrue(check["exists"])
        self.assertEqual(check["flags"], [])


class TestPaper(unittest.TestCase):
    def test_open_and_stop_loss(self):
        cand = evaluate(next(r for r in MOCK_MARKETS
                             if r["id"] == "drift-protocol"))
        ledger = {"bankroll_usd": 5000.0, "open": [], "closed": []}
        events = update(ledger, [cand], {"drift-protocol": 0.284})
        self.assertEqual(len(ledger["open"]), 1)
        self.assertTrue(events[0].startswith("OPEN"))
        events = update(ledger, [], {"drift-protocol": 0.284 * 0.80})
        self.assertEqual(len(ledger["closed"]), 1)
        self.assertEqual(ledger["closed"][0]["exit_reason"], "stop-loss")
        self.assertLess(ledger["bankroll_usd"], 5000.0)


if __name__ == "__main__":
    unittest.main()
