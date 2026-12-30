#!/usr/bin/env python3
"""Pruebas del optimizador diario (sin red, sin tocar state/)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import daily_review  # noqa: E402


class TestRevertSkipVariant(unittest.TestCase):
    def test_no_variant_when_no_skips(self):
        self.assertEqual(daily_review.revert_skip_variants({"ai": {"skip_regimes": []}}), [])
        self.assertEqual(daily_review.revert_skip_variants({"ai": {}}), [])

    def test_variant_clears_skips(self):
        out = daily_review.revert_skip_variants({"ai": {"skip_regimes": ["bull_normal"]}})
        self.assertEqual(len(out), 1)
        name, ov, _desc = out[0]
        self.assertEqual(name, "no_skip")
        self.assertEqual(ov, {"ai": {"skip_regimes": []}})


class TestAddSkipVariants(unittest.TestCase):
    def test_sin_vetos_previos_es_igual_que_antes(self):
        out = daily_review.add_skip_variants({"ai": {"skip_regimes": []}}, ["bull_normal"])
        self.assertEqual(out, [("skip_bull_normal",
                                {"ai": {"skip_regimes": ["bull_normal"]}}, out[0][2])])
        self.assertEqual(len(out), 1)

    def test_conserva_los_vetos_activos(self):
        out = daily_review.add_skip_variants(
            {"ai": {"skip_regimes": ["bull_calm"]}}, ["bull_normal", "transition"])
        names = [n for n, _ov, _d in out]
        self.assertEqual(names, ["skip_bull_normal", "skip_transition", "skip_bad_all"])
        self.assertEqual(out[0][1], {"ai": {"skip_regimes": ["bull_calm", "bull_normal"]}})
        self.assertEqual(out[-1][1], {"ai": {"skip_regimes": ["bull_calm", "bull_normal", "transition"]}})

    def test_no_duplica_un_regimen_ya_vetado(self):
        out = daily_review.add_skip_variants(
            {"ai": {"skip_regimes": ["bull_normal"]}}, ["bull_normal", "transition"])
        self.assertEqual([n for n, _ov, _d in out], ["skip_transition", "skip_bad_all"])
        for _n, ov, _d in out:
            sk = ov["ai"]["skip_regimes"]
            self.assertEqual(len(sk), len(set(sk)))


class TestBlockSidesVariants(unittest.TestCase):
    def test_variantes_de_lado_existen(self):
        names = {n: ov for n, ov, _d in daily_review.VARIANTS}
        self.assertEqual(names["long_only"], {"ai": {"block_sides": ["SHORT"]}})
        self.assertEqual(names["short_only"], {"ai": {"block_sides": ["LONG"]}})

    def test_override_de_lado_conserva_vetos_de_regimen(self):
        cfg = {"ai": {"skip_regimes": ["transition"], "block_sides": []}}
        merged = daily_review._apply_overrides(cfg, {"ai": {"block_sides": ["SHORT"]}})
        self.assertEqual(merged["ai"]["skip_regimes"], ["transition"])
        self.assertEqual(merged["ai"]["block_sides"], ["SHORT"])
        self.assertEqual(cfg["ai"]["block_sides"], [])


class TestReportPaused(unittest.TestCase):
    def _live(self, paused, reason):
        return {
            "overall": {"n": 30, "wins": 12, "win_rate": 40.0, "pf": 0.73, "pnl": -16.96,
                        "avg_pnl": -0.565, "max_dd_pct": 2.42},
            "status": {"equity": 971.78, "paused": paused, "pause_reason": reason,
                       "price": 45026.7, "regime": "transition", "state": 77,
                       "epsilon": 0.2151, "action": 0, "position": None},
            "exploratory": {"n": 8, "pnl": -8.12, "win_rate": 37.5},
            "learned": {"n": 22, "pnl": -8.84, "win_rate": 40.9},
            "countertrend": {"n": 3, "pnl": -4.84, "win_rate": 33.3},
            "by_side": {}, "by_regime": {}, "by_reason": {}, "by_state": {},
            "fees_veto": 0, "q": {"active_rows": 17, "nonzero": 26, "top_rows": [],
                                   "epsilon": 0.2151, "episodes": 53},
            "last_trades": [],
        }

    def test_paused_is_flagged(self):
        rep = daily_review.build_report(
            self._live(True, "auto-pausa"), None, {"equity": 1000},
            {"chosen": None, "overrides": {}}, {"ok": True, "tail": "OK"},
            {"commit": True, "pushed": True}, {"status": "reiniciado"}, False)
        self.assertIn("BOT EN AUTO-PAUSA", rep)
        self.assertIn("state/HALT", rep)

    def test_not_paused_no_flag(self):
        rep = daily_review.build_report(
            self._live(False, None), None, {"equity": 1000},
            {"chosen": None, "overrides": {}}, {"ok": True, "tail": "OK"},
            {"commit": True, "pushed": True}, {"status": "no requerido"}, False)
        self.assertNotIn("BOT EN AUTO-PAUSA", rep)

    def test_paused_muestra_desde_cuando_y_ultima_operacion(self):
        live = self._live(True, None)
        live["halt_since"] = "2026-12-29 00:01 UTC"
        live["last_trade_utc"] = "2026-12-27 22:09 UTC"
        rep = daily_review.build_report(
            live, None, {"equity": 1000},
            {"chosen": None, "overrides": {}}, {"ok": True, "tail": "OK"},
            {"commit": True, "pushed": True}, {"status": "no requerido"}, False)
        self.assertIn("`state/HALT` desde 2026-12-29 00:01 UTC", rep)
        self.assertIn("última operación 2026-12-27 22:09 UTC", rep)

    def test_sin_cambios_no_afirma_push_roto(self):
        rep = daily_review.build_report(
            self._live(False, None), None, {"equity": 1000},
            {"chosen": None, "overrides": {}}, {"ok": True, "tail": "OK"},
            {"commit": None, "pushed": False}, {"status": "no requerido"}, False)
        self.assertNotIn("push NO", rep)
        self.assertIn("sin cambios de config/código", rep)


if __name__ == "__main__":
    unittest.main()
