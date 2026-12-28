#!/usr/bin/env python3
"""Pruebas de Bot55AI (sin red): config, cuenta paper, ejecución y API web."""
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import bot55ai  # noqa: E402
from qlearn55 import BUY, CLOSE, HOLD, SELL  # noqa: E402
from exchange55 import load_dotenv  # noqa: E402


def fake_klines(n=400, seed=5, start=100.0):
    """Velas sintéticas con tendencia y volatilidad (sin red)."""
    import random
    rng = random.Random(seed)
    p = start
    out = []
    t0 = 1_700_000_000_000
    for i in range(n):
        drift = 0.25 if (i // 80) % 2 == 0 else -0.25
        p = max(5.0, p + drift + rng.uniform(-1.2, 1.2))
        hi = p + rng.uniform(0.5, 2.0)
        lo = p - rng.uniform(0.5, 2.0)
        out.append({"open_time": t0 + i * 300_000, "open": p,
                    "high": hi, "low": lo, "close": p, "volume": 1.0,
                    "close_time": t0 + (i + 1) * 300_000 - 1})
    return out


class TestConfig(unittest.TestCase):
    def test_defaults_valid(self):
        cfg = bot55ai.validate_config({})
        self.assertEqual(cfg["symbol"], "BTCUSDT")
        self.assertEqual(cfg["mode"], "paper")
        self.assertEqual(cfg["ai"]["loss_weight"], 1.5)

    def test_normalizes_symbol(self):
        cfg = bot55ai.validate_config({"symbol": "ethusdt"})
        self.assertEqual(cfg["symbol"], "ETHUSDT")

    def test_block_sides_normalized(self):
        cfg = bot55ai.validate_config({})
        self.assertEqual(cfg["ai"]["block_sides"], [])
        cfg = bot55ai.validate_config({"ai": {"block_sides": ["short", "SHORT", "basura", 3]}})
        self.assertEqual(cfg["ai"]["block_sides"], ["SHORT"])

    def test_rejects_bad_values(self):
        for bad in ({"symbol": "B T"}, {"interval": "99m"}, {"mode": "real"},
                    {"magic": 0}, {"risk_per_trade_pct": 9},
                    {"ai": {"alpha": 0}}, {"risk": {"min_trades": 0}},
                    {"poll_seconds": 1}, {"state_dir": "/etc"}):
            with self.assertRaises(ValueError, msg=str(bad)):
                bot55ai.validate_config(bad)

    def test_state_dir_traversal_rejected_by_web(self):
        spec = importlib.util.spec_from_file_location("appmod", ROOT / "web" / "app.py")
        appmod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(appmod)
        tmp = Path(tempfile.mkdtemp(dir=ROOT / "state"))
        try:
            appmod.CONFIG_PATH = tmp / "config.json"
            with self.assertRaises(ValueError):
                appmod._write_config({"state_dir": "../fuera"})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestPaperFlow(unittest.TestCase):
    def setUp(self):
        self.sd = f"state/test_{os.getpid()}_{id(self)}"
        self.cfg_path = ROOT / f"{self.sd}.json"
        self.cfg_path.write_text(json.dumps({
            "symbol": "BTCUSDT", "interval": "5m", "mode": "paper",
            "magic": 5598, "equity": 1000.0, "risk_per_trade_pct": 0.5,
            "state_dir": self.sd,
            "risk": {"min_trades": 999, "drawdown_pct": 0.5},
        }))
        self.bot = bot55ai.Bot55AI(self.cfg_path)
        self.obs = None

    def tearDown(self):
        shutil.rmtree(ROOT / self.sd, ignore_errors=True)
        self.cfg_path.unlink(missing_ok=True)

    def _obs(self, state=10):
        class O:
            pass
        o = O()
        o.state = state
        o.regime = "bull_normal"
        o.detail = {"atr": 300.0}
        return o

    def test_open_long_sets_position_and_sl_tp(self):
        self.bot._open(BUY, 50000.0, self._obs(), 123)
        pos = self.bot.acct.position
        self.assertEqual(pos["side"], "LONG")
        self.assertLess(pos["sl"], 50000.0)
        self.assertGreater(pos["tp"], 50000.0)
        self.assertGreater(pos["qty"], 0)
        self.assertAlmostEqual(pos["sl"], 50000.0 - 300.0 * 1.0, places=4)
        self.assertAlmostEqual(pos["tp"], 50000.0 + 300.0 * 2.0, places=4)

    def test_open_short(self):
        self.bot._open(SELL, 50000.0, self._obs(), 123)
        pos = self.bot.acct.position
        self.assertEqual(pos["side"], "SHORT")
        self.assertGreater(pos["sl"], 50000.0)
        self.assertLess(pos["tp"], 50000.0)

    def test_close_records_trade_and_equity(self):
        self.bot._open(BUY, 50000.0, self._obs(), 123)
        self.bot._close(50200.0, "take_profit", self._obs(11))
        self.assertIsNone(self.bot.acct.position)
        self.assertGreater(self.bot.acct.equity, 1000.0)
        self.assertEqual(self.bot.agent.guard.trades, 1)
        self.assertEqual(self.bot.agent.episodes, 1)
        lines = (ROOT / self.sd / "trades.jsonl").read_text().strip().splitlines()
        self.assertEqual(len(lines), 1)
        t = json.loads(lines[0])
        self.assertEqual(t["reason"], "take_profit")
        self.assertGreater(t["pnl"], 0)

    def test_check_exit_stop_loss_hits(self):
        self.bot._open(BUY, 50000.0, self._obs(), 1000)
        sl = self.bot.acct.position["sl"]
        closed = [{"open_time": 2000, "high": sl + 10, "low": sl - 5, "close": sl}]
        self.bot._check_exit(closed, self._obs())
        self.assertIsNone(self.bot.acct.position)
        self.assertLess(self.bot.acct.equity, 1000.0)

    def test_check_exit_take_profit_hits(self):
        self.bot._open(BUY, 50000.0, self._obs(), 1000)
        tp = self.bot.acct.position["tp"]
        closed = [{"open_time": 2000, "high": tp + 10, "low": 49990, "close": tp}]
        self.bot._check_exit(closed, self._obs())
        self.assertIsNone(self.bot.acct.position)
        self.assertGreater(self.bot.acct.equity, 1000.0)

    def test_check_exit_ignores_entry_candle(self):
        self.bot._open(BUY, 50000.0, self._obs(), 1000)
        closed = [{"open_time": 1000, "high": 1e9, "low": 1.0, "close": 50000}]
        self.bot._check_exit(closed, self._obs())
        self.assertIsNotNone(self.bot.acct.position)

    def test_open_writes_entry_signal(self):
        self.bot._open(BUY, 50000.0, self._obs(20), 1000, signal_ts=1299999)
        lines = (ROOT / self.sd / "signals.jsonl").read_text().strip().splitlines()
        self.assertEqual(len(lines), 1)
        sig = json.loads(lines[0])
        self.assertEqual(sig["ts"], 1299999)
        self.assertEqual(sig["side"], 1)
        self.assertEqual(sig["reason"], "entry")
        self.assertEqual(sig["entry"], 50000.0)
        self.assertLess(sig["sl"], sig["entry"])
        self.assertGreater(sig["tp"], sig["entry"])

    def test_external_halt_blocks_new_entries(self):
        import bot55ai as mod
        kl = fake_klines(120)
        self.bot.agent.decide = lambda state, **kw: BUY  # forzar compra
        (ROOT / self.sd / "HALT").write_text("halt")
        self.bot._process(kl[:80], write_status=False, log_tick=False)
        self.assertIsNone(self.bot.acct.position)
        (ROOT / self.sd / "HALT").unlink()
        self.bot._process(kl[:81], write_status=False, log_tick=False)
        self.assertIsNotNone(self.bot.acct.position)
        self.assertEqual(self.bot.acct.position["side"], "LONG")

    def test_flatten_file_closes_position(self):
        kl = fake_klines(120)
        self.bot._open(BUY, kl[79]["close"], self._obs(20), kl[79]["open_time"],
                       signal_ts=kl[79]["close_time"])
        (ROOT / self.sd / "FLATTEN").write_text("flatten")
        self.bot._process(kl[:81], write_status=False, log_tick=False)
        self.assertIsNone(self.bot.acct.position)
        self.assertFalse((ROOT / self.sd / "FLATTEN").exists())
        trades = (ROOT / self.sd / "trades.jsonl").read_text().strip().splitlines()
        self.assertEqual(json.loads(trades[-1])["reason"], "desk_flatten")

    def test_warmup_trains_without_pausing_and_archives(self):
        kl = fake_klines(400, seed=11)
        orig = bot55ai.fetch_klines
        bot55ai.fetch_klines = lambda *a, **k: kl
        try:
            self.bot.warmup(150)
        finally:
            bot55ai.fetch_klines = orig
        sd = ROOT / self.sd
        self.assertFalse(self.bot.agent.is_paused())
        self.assertFalse((sd / "HALT").exists())
        self.assertEqual(self.bot.agent.guard.trades, 0)
        self.assertGreater(self.bot.agent.episodes, 0)
        self.assertLessEqual(self.bot.agent.epsilon, 0.25 + 1e-9)
        # el warmup se archiva: las señales/trades vivos empiezan vacíos
        self.assertFalse((sd / "signals.jsonl").exists())
        self.assertFalse((sd / "trades.jsonl").exists())
        self.assertTrue((sd / "warmup_signals.jsonl").exists())
        self.assertTrue((sd / "warmup_trades.jsonl").exists())
        self.assertIsNone(self.bot.acct.position)

    def test_warmup_never_sends_testnet_orders(self):
        class DummyClient:
            calls = 0
            def market_order(self, *a, **k):
                DummyClient.calls += 1
                raise AssertionError("warmup no debe mandar órdenes")
        cfg_path = ROOT / f"{self.sd}_tn.json"
        cfg_path.write_text(json.dumps({
            "symbol": "BTCUSDT", "interval": "5m", "mode": "testnet",
            "magic": 5597, "state_dir": self.sd + "_tn",
        }))
        try:
            bot = bot55ai.Bot55AI(cfg_path)
            bot.client = DummyClient()
            kl = fake_klines(300, seed=3)
            orig = bot55ai.fetch_klines
            bot55ai.fetch_klines = lambda *a, **k: kl
            try:
                bot.warmup(120)
            finally:
                bot55ai.fetch_klines = orig
            self.assertEqual(DummyClient.calls, 0)
        finally:
            import shutil
            shutil.rmtree(ROOT / (self.sd + "_tn"), ignore_errors=True)
            cfg_path.unlink(missing_ok=True)

    def test_fee_filter_skips_expensive_entry(self):
        class O:
            state = 10; regime = "bull_normal"; detail = {"atr": 500.0}
        self.bot.cfg["max_fee_r"] = 0.05
        self.bot._open(BUY, 50000.0, O(), 1000)
        self.assertIsNone(self.bot.acct.position)
        self.bot.cfg["max_fee_r"] = 0.25
        self.bot._open(BUY, 50000.0, O(), 2000)
        self.assertIsNotNone(self.bot.acct.position)

    def test_load_dotenv_does_not_override(self):
        import os
        p = ROOT / f"{self.sd}.envtest"
        p.write_text("BOT55AI_TEST_VAR=desde_archivo\n")
        os.environ.pop("BOT55AI_TEST_VAR", None)
        load_dotenv(p)
        self.assertEqual(os.environ.get("BOT55AI_TEST_VAR"), "desde_archivo")
        os.environ["BOT55AI_TEST_VAR"] = "ya_existia"
        load_dotenv(p)
        self.assertEqual(os.environ.get("BOT55AI_TEST_VAR"), "ya_existia")
        os.environ.pop("BOT55AI_TEST_VAR", None)
        p.unlink(missing_ok=True)

    def test_qtable_persisted_after_trade(self):
        self.bot._open(BUY, 50000.0, self._obs(), 123)
        self.bot._close(50200.0, "take_profit", self._obs(11))
        b2 = bot55ai.Bot55AI(self.cfg_path)
        self.assertTrue(b2.loaded)
        self.assertEqual(b2.agent.guard.trades, 1)
        self.assertEqual(b2.agent.episodes, 1)


class TestWebAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("appmod", ROOT / "web" / "app.py")
        cls.app = importlib.util.module_from_spec(spec)
        sys.modules["appmod"] = cls.app
        spec.loader.exec_module(cls.app)
        cls.tmp = Path(tempfile.mkdtemp(dir=ROOT / "state"))
        cls.cfg_path = cls.tmp / "config.json"
        cls.cfg_path.write_text(json.dumps({"state_dir": f"state/{cls.tmp.name}"}))
        cls.app.CONFIG_PATH = cls.cfg_path
        cls.app.TOKEN = "tok123"
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), cls.app.Handler)
        cls.port = cls.srv.server_address[1]
        cls.th = threading.Thread(target=cls.srv.serve_forever, daemon=True)
        cls.th.start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def _req(self, path, method="GET", body=None, token=None):
        url = f"http://127.0.0.1:{self.port}{path}"
        if token:
            url += ("&" if "?" in url else "?") + "token=" + token
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(url, data=data, method=method,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_health_and_index(self):
        st, body = self._req("/")
        self.assertEqual(st, 200)
        self.assertIn("Bot55AI", body)
        st, body = self._req("/api/health")
        self.assertEqual(st, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_auth_required(self):
        st, body = self._req("/api/status")
        self.assertEqual(st, 401)
        st, body = self._req("/api/status", token="tok123")
        self.assertEqual(st, 200)
        d = json.loads(body)
        self.assertIn("running", d)
        self.assertIn("status", d)

    def test_config_get_and_post(self):
        st, body = self._req("/api/config", token="tok123")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(body)["config"]["symbol"], "BTCUSDT")
        st, body = self._req("/api/config", "POST", {"config": {"symbol": "ETHUSDT"}}, token="tok123")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(body)["config"]["symbol"], "ETHUSDT")
        st, body = self._req("/api/config", "POST", {"config": {"interval": "99m"}}, token="tok123")
        self.assertEqual(st, 400)
        # restaurar
        self._req("/api/config", "POST", {"config": {"symbol": "BTCUSDT"}}, token="tok123")

    def test_qtables_empty_and_trades(self):
        st, body = self._req("/api/qtables", token="tok123")
        self.assertEqual(st, 200)
        d = json.loads(body)
        self.assertEqual(len(d["q"]), 100)
        self.assertEqual(len(d["q"][0]), 4)
        self.assertFalse(d["exists"])
        st, body = self._req("/api/trades?limit=10", token="tok123")
        self.assertEqual(st, 200)
        self.assertEqual(json.loads(body)["count"], 0)

    def test_reset_qtable_requires_confirm(self):
        st, body = self._req("/api/reset-qtable", "POST", {}, token="tok123")
        self.assertEqual(st, 400)
        st, body = self._req("/api/reset-qtable", "POST", {"confirm": True}, token="tok123")
        self.assertEqual(st, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_stop_when_not_running(self):
        st, body = self._req("/api/stop", "POST", {}, token="tok123")
        self.assertEqual(st, 200)
        self.assertFalse(json.loads(body)["stopped"])

    def test_404(self):
        st, body = self._req("/api/nope", token="tok123")
        self.assertEqual(st, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)