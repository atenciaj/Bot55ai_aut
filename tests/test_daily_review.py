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


if __name__ == "__main__":
    unittest.main()
