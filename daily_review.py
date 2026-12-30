#!/usr/bin/env python3
"""BOT55AI · revisión diaria y optimización automática.

Qué hace cada día (pensado para lanzarse a las 00:00 UTC):
  1. Revisa TODAS las operaciones cerradas de state/trades.jsonl: métricas
     globales, por régimen, lado, motivo, estado Q, entradas por exploración
     (q_action == 0) vs aprendidas, y veto de comisiones en bot.log.
  2. Lee la Q-Table viva (filas activas, epsilon, episodios).
  3. Descarga velas 5m de Binance (45 días, caché incremental) y simula el
     bot REAL sobre ellas (misma lógica: observe(), régimen, ATR, comisiones,
     filtro max_fee_r, Q-learning, TP/SL por vela) para varias variantes de
     configuración.
  4. Evalúa cada variante en train (65%) y test (35%). Solo aplica a
     config.json una variante que mejore al baseline en AMBOS tramos (PF y
     PnL) y con muestra suficiente en test. Si ninguna cumple, no toca nada.
  5. Ejecuta los tests, escribe el informe en reports/daily/AAAA-MM-DD.md (+
     latest.md), hace commit y intenta push a GitHub (GITHUB_TOKEN si está).
  6. Si cambió config y el bot está plano, lo reinicia para aplicar el cambio;
     si hay posición abierta, deja state/PENDING_RESTART para el siguiente
     día plano.

Uso:
    python3 daily_review.py                # ciclo completo (cron diario)
    python3 daily_review.py --dry-run      # analiza y backtestea, no aplica
    python3 daily_review.py --days 45      # días de velas para el backtest
"""
from __future__ import annotations

import argparse
import fcntl
import json
import math
import os
import random
import signal
import subprocess
import sys
import time
import urllib.request
from collections import defaultdict
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import qlearn55 as Q  # noqa: E402
from bot55ai import load_config  # noqa: E402

STATE = ROOT / "state"
REPORTS = ROOT / "reports"
DAILY = REPORTS / "daily"
CACHE = STATE / "btcache_btc5m.json"
BINANCE = "https://fapi.binance.com/fapi/v1/klines"
INTERVAL_MS = 5 * 60 * 1000
LOOKBACK_WIN = 149          # el bot llama observe() con 149 velas cerradas
START_INDEX = LOOKBACK_WIN  # primera vela con ventana completa


# --------------------------------------------------------------------------- #
# utilidades
# --------------------------------------------------------------------------- #
def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def read_jsonl(path: Path) -> list[dict]:
    out: list[dict] = []
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def metrics(trades: list[dict], start_equity: float = 1000.0) -> dict:
    n = len(trades)
    if n == 0:
        return {"n": 0, "wins": 0, "win_rate": 0.0, "pf": None, "pnl": 0.0,
                "avg_pnl": 0.0, "max_dd_pct": 0.0, "final_equity": start_equity}
    pnls = [float(t.get("pnl") or 0.0) for t in trades]
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p <= 0]
    gw = sum(wins)
    gl = -sum(losses)
    pf = round(gw / gl, 3) if gl > 1e-9 else None
    eq = start_equity
    peak = start_equity
    dd_max = 0.0
    for p in pnls:
        eq += p
        peak = max(peak, eq)
        if peak > 0:
            dd_max = max(dd_max, (peak - eq) / peak)
    return {
        "n": n,
        "wins": len(wins),
        "win_rate": round(100.0 * len(wins) / n, 1),
        "pf": pf,
        "pnl": round(sum(pnls), 2),
        "avg_pnl": round(sum(pnls) / n, 3),
        "max_dd_pct": round(100.0 * dd_max, 2),
        "final_equity": round(start_equity + sum(pnls), 2),
    }


def pair_signals(trades: list[dict], signals: list[dict]) -> list[dict | None]:
    """Empareja cada trade con su señal de entrada (para recuperar q_action)."""
    used: set[int] = set()
    out: list[dict | None] = []
    for tr in trades:
        side = str(tr.get("side") or "").upper()
        entry = float(tr.get("entry") or 0.0)
        exit_ts = int(tr.get("ts") or 0)
        best = None
        for i, s in enumerate(signals):
            if i in used or str(s.get("side_name") or "").upper() != side:
                continue
            try:
                if abs(float(s.get("entry") or 0.0) - entry) > max(0.01, entry * 1e-6):
                    continue
                sts = int(s.get("ts") or 0)
            except (TypeError, ValueError):
                continue
            if sts <= exit_ts:
                if best is None or sts > best[0]:
                    best = (sts, i)
        if best:
            used.add(best[1])
            out.append(signals[best[1]])
        else:
            out.append(None)
    return out


# --------------------------------------------------------------------------- #
# 1. revisión en vivo
# --------------------------------------------------------------------------- #
def live_review(cfg: dict) -> dict:
    trades = read_jsonl(STATE / "trades.jsonl")
    signals = read_jsonl(STATE / "signals.jsonl")
    status = {}
    if (STATE / "status.json").exists():
        status = json.loads((STATE / "status.json").read_text(encoding="utf-8"))
    paired = pair_signals(trades, signals)
    enriched = []
    for tr, sig in zip(trades, paired):
        t = dict(tr)
        t["q_action"] = None if not sig else float(sig.get("q_action") or 0.0)
        t["exploratory"] = (t["q_action"] is not None and abs(t["q_action"]) < 1e-9)
        enriched.append(t)

    fees_veto = 0
    log_tail = ""
    logp = STATE / "bot.log"
    if logp.exists():
        try:
            with logp.open("r", encoding="utf-8", errors="ignore") as fh:
                for line in fh:
                    if "entrada omitida" in line:
                        fees_veto += 1
        except OSError:
            pass
        log_tail = logp.read_text(encoding="utf-8", errors="ignore")[-4000:]

    def by(key_fn):
        g = defaultdict(lambda: {"n": 0, "pnl": 0.0, "wins": 0})
        for t in enriched:
            k = key_fn(t)
            g[k]["n"] += 1
            g[k]["pnl"] += float(t.get("pnl") or 0.0)
            g[k]["wins"] += 1 if float(t.get("pnl") or 0.0) > 0 else 0
        return {str(k): {"n": v["n"], "pnl": round(v["pnl"], 2),
                         "win_rate": round(100 * v["wins"] / v["n"], 1) if v["n"] else 0.0}
                for k, v in sorted(g.items(), key=lambda kv: kv[1]["pnl"])}

    exp = [t for t in enriched if t["exploratory"]]
    learned = [t for t in enriched if t["q_action"] is not None and not t["exploratory"]]
    countertrend = [t for t in enriched
                    if (str(t.get("side")) == "SHORT" and str(t.get("regime", "")).startswith("bull_"))
                    or (str(t.get("side")) == "LONG" and str(t.get("regime", "")).startswith("bear_"))]

    q_info = {"active_rows": 0, "nonzero": 0, "top_rows": []}
    try:
        agent = Q.QAgent(magic=int(cfg["magic"]), state_path=STATE / f"qtable_{int(cfg['magic'])}.bin")
        if agent.load(STATE / f"qtable_{int(cfg['magic'])}.bin"):
            rows = []
            for st, row in enumerate(agent.q):
                if any(abs(v) > 1e-9 for v in row):
                    q_info["active_rows"] += 1
                    q_info["nonzero"] += sum(1 for v in row if abs(v) > 1e-9)
                    rows.append((st, [round(float(v), 3) for v in row]))
            rows.sort(key=lambda it: max(abs(x) for x in it[1]), reverse=True)
            q_info["top_rows"] = rows[:8]
            q_info["epsilon"] = round(float(agent.epsilon), 4)
            q_info["episodes"] = int(agent.episodes)
    except Exception as exc:  # noqa: BLE001
        q_info["error"] = str(exc)

    # contexto del HALT y de la última operación (para no confundir "pausado" con
    # "operando": un HALT antiguo congela el A/B mientras el control sigue sumando)
    halt_since = None
    hp = STATE / "HALT"
    if hp.exists():
        try:
            halt_since = datetime.fromtimestamp(hp.stat().st_mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        except OSError:
            halt_since = None
    last_trade_utc = None
    if enriched:
        try:
            lt = max(float(t.get("ts") or 0) for t in enriched)
            lt = lt / 1000 if lt > 1e11 else lt
            last_trade_utc = datetime.fromtimestamp(lt, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        except (TypeError, ValueError, OSError):
            last_trade_utc = None

    return {
        "halt_since": halt_since,
        "last_trade_utc": last_trade_utc,
        "overall": metrics(enriched, float(cfg["equity"])),
        "status": {k: status.get(k) for k in ("equity", "trades", "wins", "win_rate",
                                               "profit_factor", "epsilon", "paused",
                                               "pause_reason", "price", "regime", "state",
                                               "action", "position")},
        "exploratory": {"n": len(exp), **metrics(exp, float(cfg["equity"]))},
        "learned": {"n": len(learned), **metrics(learned, float(cfg["equity"]))},
        "countertrend": {"n": len(countertrend), **metrics(countertrend, float(cfg["equity"]))},
        "by_side": by(lambda t: t.get("side", "?")),
        "by_regime": by(lambda t: t.get("regime", "?")),
        "by_reason": by(lambda t: t.get("reason", "?")),
        "by_state": by(lambda t: t.get("state", "?")),
        "fees_veto": fees_veto,
        "q": q_info,
        "last_trades": enriched[-10:],
    }


# --------------------------------------------------------------------------- #
# 2. datos históricos (velas 5m Binance, caché incremental)
# --------------------------------------------------------------------------- #
def _fetch_klines(start_ms: int, limit: int = 1500) -> list[list]:
    params = f"symbol=BTCUSDT&interval=5m&limit={limit}&startTime={int(start_ms)}"
    req = urllib.request.Request(f"{BINANCE}?{params}", headers={"User-Agent": "BOT55AI-daily/1.0"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_history(days: int = 45) -> list[list]:
    now_ms = int(time.time() * 1000)
    cutoff = now_ms - days * 86400 * 1000
    cached: list[list] = []
    if CACHE.exists():
        try:
            cached = json.loads(CACHE.read_text(encoding="utf-8"))
            if not isinstance(cached, list) or (cached and len(cached[0]) < 7):
                cached = []
        except Exception:  # noqa: BLE001
            cached = []
    cached = [k for k in cached if k and int(k[0]) >= cutoff]
    if cached and now_ms - int(cached[-1][0]) < 3 * 86400 * 1000:
        start = int(cached[-1][0]) + INTERVAL_MS
        rows = list(cached)
    else:
        start = max(cutoff, now_ms - days * 86400 * 1000)
        rows = list(cached)
    fetched = 0
    for _ in range(40):
        if start >= now_ms - INTERVAL_MS:
            break
        try:
            batch = _fetch_klines(start)
        except Exception:  # noqa: BLE001
            break
        if not batch:
            break
        fetched += len(batch)
        rows.extend(batch)
        last = int(batch[-1][0])
        if last + INTERVAL_MS <= start:
            break
        start = last + INTERVAL_MS
        if len(batch) < 1500:
            break
    by_ts = {}
    for k in rows:
        if k and len(k) >= 7 and int(k[0]) >= cutoff:
            by_ts[int(k[0])] = [int(k[0]), float(k[1]), float(k[2]), float(k[3]),
                                float(k[4]), float(k[5]), int(k[6])]
    data = [by_ts[t] for t in sorted(by_ts)]
    # quitar la última vela si aún no cerró
    if data and int(data[-1][6]) > now_ms:
        data = data[:-1]
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass
    if not data:
        raise RuntimeError("no hay velas históricas disponibles (red/caché)")
    return data


def precompute_observations(data: list[list], lookback: int = 100) -> list[dict]:
    highs = [k[2] for k in data]
    lows = [k[3] for k in data]
    closes = [k[4] for k in data]
    out: list[dict] = []
    for i in range(START_INDEX, len(data)):
        s = max(0, i - (LOOKBACK_WIN - 1))
        try:
            o = Q.observe(highs[s:i + 1], lows[s:i + 1], closes[s:i + 1], lookback=lookback)
        except ValueError:
            continue
        out.append({"i": i, "state": int(o.state), "regime": str(o.regime),
                    "atr": float(o.detail.get("atr") or 0.0)})
    return out


# --------------------------------------------------------------------------- #
# 3. simulador fiel de Bot55AI
# --------------------------------------------------------------------------- #
def _apply_overrides(cfg: dict, overrides: dict) -> dict:
    c = deepcopy(cfg)
    for k, v in (overrides or {}).items():
        if isinstance(v, dict) and isinstance(c.get(k), dict):
            c[k].update(v)
        else:
            c[k] = v
    return c


def simulate(data: list[list], precomp: list[dict], cfg: dict,
             overrides: dict | None = None, seed: int = 20261217) -> list[dict]:
    c = _apply_overrides(cfg, overrides or {})
    ai = c["ai"]
    agent = Q.QAgent(
        magic=int(c["magic"]), alpha=float(ai["alpha"]), gamma=float(ai["gamma"]),
        epsilon_start=float(ai["epsilon_start"]), epsilon_min=float(ai["epsilon_min"]),
        epsilon_decay=float(ai["epsilon_decay"]), loss_weight=float(ai["loss_weight"]),
        quality_rr=float(ai["quality_rr"]), quality_bonus=float(ai["quality_bonus"]),
        risk={"drawdown_pct": 0.99, "min_trades": 10 ** 9,
              "min_win_rate": 0.0, "min_profit_factor": 0.0},
        state_path=ROOT / "state" / "_bt_tmp.bin",
        rng=random.Random(seed),
    )
    equity = float(c["equity"])
    position: dict | None = None
    trades: list[dict] = []

    def close_pos(exit_px: float, reason: str, exit_ts: int, next_state: int) -> None:
        nonlocal equity, position
        p = position
        if p is None:
            return
        sign = 1 if p["side"] == "LONG" else -1
        gross = sign * (exit_px - p["entry"]) * p["qty"]
        fees = (p["entry"] + exit_px) * p["qty"] * float(c["fee_pct"]) / 100.0
        pnl = round(gross - fees, 6)
        rr = abs(exit_px - p["entry"]) / abs(p["entry"] - p["sl"]) if p["entry"] != p["sl"] else 0.0
        equity = round(equity + pnl, 6)
        reward = Q.trade_reward(pnl, rr, loss_weight=float(ai["loss_weight"]),
                                quality_rr=float(ai["quality_rr"]),
                                quality_bonus=float(ai["quality_bonus"]))
        agent.learn(p["state"], p["action"], reward, next_state=next_state, done=True)
        agent.episodes += 1
        agent.decay_epsilon()
        trades.append({
            "entry_ts": p["entry_ts"], "exit_ts": exit_ts, "side": p["side"],
            "qty": p["qty"], "entry": round(p["entry"], 4), "exit": round(exit_px, 4),
            "sl": round(p["sl"], 4), "tp": round(p["tp"], 4), "pnl": pnl, "rr": round(rr, 3),
            "reason": reason, "regime": p["regime"], "state": p["state"],
            "action": p["action"], "reward": round(reward, 4), "equity": equity,
        })
        position = None

    for obs in precomp:
        i = obs["i"]
        bar = data[i]
        bar_open, high, low, close, close_time = int(bar[0]), float(bar[2]), float(bar[3]), float(bar[4]), int(bar[6])
        state, regime = obs["state"], obs["regime"]

        # a) salidas (SL antes que TP dentro de la misma vela, como el bot)
        if position is not None and bar_open > position["entry_time"]:
            exit_px, reason = None, None
            if position["side"] == "LONG":
                if low <= position["sl"]:
                    exit_px, reason = position["sl"], "stop_loss"
                elif high >= position["tp"]:
                    exit_px, reason = position["tp"], "take_profit"
            else:
                if high >= position["sl"]:
                    exit_px, reason = position["sl"], "stop_loss"
                elif low <= position["tp"]:
                    exit_px, reason = position["tp"], "take_profit"
            if exit_px is not None:
                close_pos(exit_px, reason, close_time, state)

        # b) decisión
        explore_actions = None
        if position is None and ai.get("explore_with_trend_only"):
            if regime.startswith("bull_"):
                explore_actions = [Q.BUY]
            elif regime.startswith("bear_"):
                explore_actions = [Q.SELL]
            else:
                explore_actions = []
        action = agent.decide(state, allow_explore=(position is None),
                              explore_actions=explore_actions)
        if ai.get("block_countertrend"):
            if (action == Q.BUY and regime.startswith("bear_")) or (
                    action == Q.SELL and regime.startswith("bull_")):
                action = Q.HOLD
        if action in (Q.BUY, Q.SELL) and regime in (ai.get("skip_regimes") or []):
            action = Q.HOLD
        if action in (Q.BUY, Q.SELL) and (
                ("LONG" if action == Q.BUY else "SHORT") in (ai.get("block_sides") or [])):
            action = Q.HOLD

        if action == Q.CLOSE and position is not None:
            close_pos(close, "signal_close", close_time, state)
        elif action in (Q.BUY, Q.SELL) and position is None:
            side = "LONG" if action == Q.BUY else "SHORT"
            params = Q.REGIME_PARAMS[regime]
            atr_v = obs["atr"] or close * 0.005
            sl_dist = atr_v * params["sl_mult"] * float(ai.get("sl_scale", 1.0))
            tp_dist = atr_v * params["tp_mult"] * float(ai.get("tp_scale", 1.0))
            risk_usdt = equity * float(c["risk_per_trade_pct"]) / 100.0 * params["lot_mult"]
            qty = risk_usdt / sl_dist if sl_dist > 0 else 0.0
            max_notional = equity * float(c["leverage"])
            if qty * close > max_notional:
                qty = max_notional / close
            qty = round(qty, 6)
            if qty <= 0:
                continue
            fee_rt = close * 2.0 * qty * float(c["fee_pct"]) / 100.0
            fee_r = fee_rt / risk_usdt if risk_usdt else 9.0
            if fee_r > float(c["max_fee_r"]):
                continue
            sl = close - sl_dist if action == Q.BUY else close + sl_dist
            tp = close + tp_dist if action == Q.BUY else close - tp_dist
            position = {
                "side": side, "qty": qty, "entry": close, "sl": sl, "tp": tp,
                "entry_time": bar_open, "entry_ts": close_time,
                "state": state, "action": action, "regime": regime,
            }

    if position is not None:
        last = data[precomp[-1]["i"]]
        close_pos(float(last[4]), "end_of_data", int(last[6]), precomp[-1]["state"])
    return trades


# --------------------------------------------------------------------------- #
# 4. evaluación de variantes
# --------------------------------------------------------------------------- #
VARIANTS: list[tuple[str, dict, str]] = [
    ("base", {}, "configuración actual"),
    ("explore_trend", {"ai": {"explore_with_trend_only": True}},
     "exploración solo a favor de tendencia (bull→BUY, bear→SELL, rango→no explora)"),
    ("block_countertrend", {"ai": {"block_countertrend": True}},
     "bloquea BUY en bear_* y SELL en bull_*"),
    ("fee_0.35", {"max_fee_r": 0.35}, "max_fee_r 0.35 (acepta stops algo más estrechos)"),
    ("fee_0.50", {"max_fee_r": 0.50}, "max_fee_r 0.50"),
    ("trend+block", {"ai": {"explore_with_trend_only": True, "block_countertrend": True}},
     "exploración con tendencia + bloqueo contra-tendencia"),
    ("trend+fee0.35", {"ai": {"explore_with_trend_only": True}, "max_fee_r": 0.35},
     "exploración con tendencia + max_fee_r 0.35"),
    ("block+fee0.35", {"ai": {"block_countertrend": True}, "max_fee_r": 0.35},
     "bloqueo contra-tendencia + max_fee_r 0.35"),
    ("long_only", {"ai": {"block_sides": ["SHORT"]}},
     "no abrir SHORT (el vivo acumula las pérdidas en el lado corto); solo LONG"),
    ("short_only", {"ai": {"block_sides": ["LONG"]}},
     "no abrir LONG (control simétrico de long_only)"),
]


def revert_skip_variants(cfg: dict) -> list[tuple[str, dict, str]]:
    """Variante que quita los vetos de régimen ya aplicados.

    Sin esto, un veto elegido un día concreto se queda para siempre: el baseline
    del optimizador ya lo incluye y ninguna variante vuelve a medirlo. Solo se
    ofrece si hay vetos activos; la puerta train+test decide si deben caer.
    """
    skips = (cfg.get("ai") or {}).get("skip_regimes") or []
    if not skips:
        return []
    return [("no_skip", {"ai": {"skip_regimes": []}},
             f"quitar los vetos actuales {list(skips)} (comprobar si siguen ayudando)")]


def add_skip_variants(cfg: dict, bad: list[str]) -> list[tuple[str, dict, str]]:
    """Candidatos de veto de régimen que CONSERVAN los vetos ya aplicados.

    Los candidatos deben partir de `skip_regimes` actual: un override con `[r]` a
    secas borraría el veto aceptado ayer sin que nadie haya medido el conjunto
    (el baseline ya lo incluye, pero el override lo pisa). Con la lista vacía el
    resultado es el mismo de antes: `[r]`.
    """
    cur = [str(x) for x in ((cfg.get("ai") or {}).get("skip_regimes") or [])]
    out: list[tuple[str, dict, str]] = []
    for r in bad:
        if r in cur:
            continue
        out.append((f"skip_{r}", {"ai": {"skip_regimes": cur + [r]}},
                    f"no abrir nuevas entradas en {r} sumado a los vetos activos {cur} "
                    "(régimen negativo en train; se aplica solo si además mejora PF y PnL "
                    "en train y test)"))
    union = sorted(set(cur) | set(bad))
    if len(union) > 1 and union != sorted(cur):
        out.append(("skip_bad_all", {"ai": {"skip_regimes": union}},
                    f"no operar en {union} (regímenes negativos en train + vetos activos)"))
    return out


def evaluate_variants(data: list[list], precomp: list[dict], cfg: dict) -> dict:
    split_i = int(len(precomp) * 0.65)
    split_ts = int(data[precomp[split_i]["i"]][0]) if precomp else 0

    def run_one(name: str, ov: dict, desc: str, trs: list[dict] | None = None) -> dict:
        if trs is None:
            trs = simulate(data, precomp, cfg, ov)
        train = [t for t in trs if t["entry_ts"] < split_ts]
        test = [t for t in trs if t["entry_ts"] >= split_ts]
        return {
            "name": name, "overrides": ov, "desc": desc,
            "full": metrics(trs), "train": metrics(train), "test": metrics(test),
        }

    base_trs = simulate(data, precomp, cfg, {})
    results = [run_one("base", {}, "configuración actual", base_trs)]

    # candidatos fijos
    for name, ov, desc in VARIANTS[1:]:
        results.append(run_one(name, ov, desc))
    # vetos ya aplicados: se reevalúa si siguen ayudando
    for name, ov, desc in revert_skip_variants(cfg):
        results.append(run_one(name, ov, desc))
    # escalas de SL/TP (a priori, sin mirar test)
    for sc in (0.85, 1.15):
        results.append(run_one(f"sl_{sc}", {"ai": {"sl_scale": sc}},
                               f"multiplicar todos los stops por {sc}"))
        results.append(run_one(f"tp_{sc}", {"ai": {"tp_scale": sc}},
                               f"multiplicar todos los objetivos por {sc}"))
    # regímenes malos detectados SOLO en train (el test queda fuera de muestra)
    reg_stats: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for t in base_trs:
        if t["entry_ts"] < split_ts:
            reg_stats[t["regime"]][0] += 1
            reg_stats[t["regime"]][1] += t["pnl"]
    bad = [r for r, (n, pnl) in reg_stats.items() if n >= 5 and pnl < 0]
    for name, ov, desc in add_skip_variants(cfg, bad):
        results.append(run_one(name, ov, desc))

    base = results[0]
    chosen = None
    for r in results:
        if r["name"] == "base":
            continue
        te, tr, fu = r["test"], r["train"], r["full"]
        bte, btr, bfu = base["test"], base["train"], base["full"]
        ok = (
            te["n"] >= 15
            and te["pf"] is not None and bte["pf"] is not None and te["pf"] > bte["pf"]
            and te["pnl"] > bte["pnl"]
            and tr["pf"] is not None and btr["pf"] is not None and tr["pf"] >= btr["pf"]
            and tr["pnl"] >= btr["pnl"]
            and fu["pnl"] > bfu["pnl"]
        )
        r["passes"] = bool(ok)
        if ok:
            score = min(tr["pf"] or 0.0, te["pf"] or 0.0)
            r["score"] = round(score, 3)
            if chosen is None or score > chosen["score"]:
                chosen = r
    return {"split_ts": split_ts, "split_mid": datetime.fromtimestamp(split_ts / 1000, timezone.utc).isoformat(),
            "first_ts": int(data[precomp[0]["i"]][0]) if precomp else 0,
            "last_ts": int(data[precomp[-1]["i"]][0]) if precomp else 0,
            "bars": len(data), "results": results, "chosen": chosen}


def apply_variant(cfg_path: Path, overrides: dict) -> dict:
    raw = json.loads(cfg_path.read_text(encoding="utf-8"))
    before = deepcopy(raw)
    for k, v in overrides.items():
        if isinstance(v, dict):
            raw.setdefault(k, {})
            raw[k].update(v)
        else:
            raw[k] = v
    cfg_path.write_text(json.dumps(raw, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return before


# --------------------------------------------------------------------------- #
# 5. tests, git, reinicio
# --------------------------------------------------------------------------- #
def run_tests() -> dict:
    try:
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
                           cwd=str(ROOT), capture_output=True, text=True, timeout=180)
        tail = (r.stderr or r.stdout or "").strip().splitlines()[-3:]
        return {"ok": r.returncode == 0, "tail": tail}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "tail": [str(exc)]}


def _scrub(text: str, token: str | None) -> str:
    if token:
        text = text.replace(token, "[REDACTED]")
    return text


def git_commit_push(files: list[str], message: str, push: bool = True) -> dict:
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    out = {"committed": False, "pushed": False, "commit": None, "push_error": None}
    try:
        subprocess.run(["git", "add", *files], cwd=str(ROOT), capture_output=True, text=True, timeout=30)
        st = subprocess.run(["git", "status", "--porcelain"], cwd=str(ROOT),
                            capture_output=True, text=True, timeout=30)
        if not st.stdout.strip():
            out["note"] = "sin cambios que commitear"
            return out
        r = subprocess.run(["git", "-c", "user.name=Hermes", "-c", "user.email=hermes@local",
                            "commit", "-m", message], cwd=str(ROOT), capture_output=True,
                           text=True, timeout=60)
        if r.returncode == 0:
            out["committed"] = True
            h = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(ROOT),
                               capture_output=True, text=True, timeout=15)
            out["commit"] = (h.stdout or "").strip()
        else:
            out["commit_error"] = (r.stderr or r.stdout or "").strip()[-400:]
            return out
    except Exception as exc:  # noqa: BLE001
        out["commit_error"] = str(exc)
        return out
    if not push or not out["committed"]:
        return out
    p = git_push()
    out["pushed"] = p["pushed"]
    out["push_error"] = p.get("push_error")
    return out


def git_push() -> dict:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    env = os.environ.copy()
    env["GIT_TERMINAL_PROMPT"] = "0"
    out = {"pushed": False, "push_error": None}
    try:
        if token:
            url = f"https://x-access-token:{token}@github.com/atenciaj/Bot55AI_AUT.git"
            cmd = ["git", "push", url, "HEAD:main"]
        else:
            cmd = ["git", "push", "origin", "HEAD:main"]
        r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True, timeout=90, env=env)
        out["pushed"] = (r.returncode == 0)
        if r.returncode != 0:
            out["push_error"] = _scrub((r.stderr or r.stdout or "").strip()[-500:], token)
    except Exception as exc:  # noqa: BLE001
        out["push_error"] = _scrub(str(exc), token)
    return out


def _proc_start_epoch(pid: int) -> float | None:
    try:
        with open(f"/proc/{pid}/stat", "r", encoding="utf-8") as fh:
            parts = fh.read().split()
        ticks = int(parts[21])
        hz = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
        btime = None
        with open("/proc/stat", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("btime "):
                    btime = int(line.split()[1])
                    break
        if btime:
            return btime + ticks / hz
    except Exception:  # noqa: BLE001
        return None
    return None


def restart_bot_if_needed(changed: bool, cfg_path: Path) -> dict:
    pending = STATE / "PENDING_RESTART"
    if not changed and not pending.exists():
        return {"status": "no requerido"}
    status = {}
    if (STATE / "status.json").exists():
        try:
            status = json.loads((STATE / "status.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            status = {}
    if status.get("position"):
        pending.write_text(json.dumps({
            "ts": int(time.time()), "reason": "posición abierta; reiniciar cuando esté plano",
        }), encoding="utf-8")
        return {"status": "diferido: posición abierta; state/PENDING_RESTART creado"}
    pid = None
    try:
        if (STATE / "bot.pid").exists():
            pid = int((STATE / "bot.pid").read_text(encoding="utf-8").strip())
    except Exception:  # noqa: BLE001
        pid = None
    alive = False
    if pid:
        try:
            os.kill(pid, 0)
            alive = True
        except OSError:
            alive = False
    if not alive:
        return {"status": "bot no estaba corriendo; no se reinicia"}
    try:
        os.kill(pid, signal.SIGTERM)
        for _ in range(30):
            time.sleep(0.2)
            try:
                os.kill(pid, 0)
            except OSError:
                break
        else:
            os.kill(pid, signal.SIGKILL)
    except OSError:
        pass
    py = "/opt/hermes/.venv/bin/python3" if os.path.exists("/opt/hermes/.venv/bin/python3") else sys.executable
    logp = STATE / "bot.log"
    with logp.open("a", encoding="utf-8") as logf:
        subprocess.Popen([py, "-u", str(ROOT / "bot55ai.py"), "--config", str(cfg_path)],
                         cwd=str(ROOT), stdout=logf, stderr=subprocess.STDOUT,
                         start_new_session=True)
    time.sleep(2.5)
    newpid = None
    try:
        if (STATE / "bot.pid").exists():
            newpid = int((STATE / "bot.pid").read_text(encoding="utf-8").strip())
    except Exception:  # noqa: BLE001
        newpid = None
    ok = False
    if newpid:
        try:
            os.kill(newpid, 0)
            ok = True
        except OSError:
            ok = False
    pending.unlink(missing_ok=True)
    return {"status": "reiniciado" if ok else "reinicio lanzado (pid no confirmado)",
            "old_pid": pid, "new_pid": newpid}


# --------------------------------------------------------------------------- #
# 6. informe
# --------------------------------------------------------------------------- #
def fmt(x, nd=2):
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:,.{nd}f}"
    return str(x)


def build_report(live: dict, bt: dict | None, cfg: dict, decision: dict, tests: dict,
                 git: dict, restart: dict, dry_run: bool) -> str:
    day = now_utc().strftime("%Y-%m-%d")
    ov = live["overall"]
    st = live["status"]
    L: list[str] = []
    L.append(f"# BOT55AI · Revisión diaria {day} (00:00 UTC)")
    L.append("")
    L.append("## 1. Resumen ejecutivo")
    L.append(f"- Cuenta: **{fmt(st.get('equity'), 2)} USDT** · {ov['n']} operaciones cerradas · "
             f"acierto {ov['win_rate']}% · PF **{fmt(ov['pf'])}** · PnL **{fmt(ov['pnl'])} USDT** · "
             f"DD máx {ov['max_dd_pct']}%.")
    L.append(f"- Posición abierta: {'sí (' + str(st.get('position')) + ')' if st.get('position') else 'no'} · "
             f"régimen {st.get('regime')} · estado {st.get('state')} · ε {st.get('epsilon')}.")
    if st.get("paused"):
        ctx = ""
        if live.get("halt_since"):
            ctx = f" `state/HALT` desde {live['halt_since']}"
            if live.get("last_trade_utc"):
                ctx += f"; última operación {live['last_trade_utc']}"
        L.append(f"- **BOT EN AUTO-PAUSA** ({st.get('pause_reason') or 'sin motivo registrado'}): no abrirá "
                 "entradas nuevas mientras exista `state/HALT` (Reanudar en el DESK)."
                 f"{ctx}. Las métricas vivas "
                 "están congeladas y el A/B no acumula datos.")
    if decision.get("chosen"):
        c = decision["chosen"]
        L.append(f"- Cambio aplicado: **{c['name']}** — {c['desc']}.")
    else:
        L.append("- Cambios: **ninguno** (ninguna variante superó al baseline en train y test).")
    if bt:
        L.append(f"- Backtest: {bt['bars']} velas 5m ({datetime.fromtimestamp(bt['first_ts']/1000, timezone.utc):%Y-%m-%d} → "
                 f"{datetime.fromtimestamp(bt['last_ts']/1000, timezone.utc):%Y-%m-%d}); corte train/test {bt['split_mid'][:16]} UTC.")
    L.append("")
    L.append("## 2. Operaciones en vivo")
    L.append(f"- Totales: n={ov['n']}, ganadas={ov['wins']}, acierto={ov['win_rate']}%, PF={fmt(ov['pf'])}, "
             f"PnL={fmt(ov['pnl'])}, media={fmt(ov['avg_pnl'], 3)}/op, DD={ov['max_dd_pct']}%.")
    L.append(f"- **Exploración (q_action=0)**: n={live['exploratory']['n']}, PnL={fmt(live['exploratory']['pnl'])}, "
             f"acierto={live['exploratory']['win_rate']}%.")
    L.append(f"- **Aprendidas (q_action≠0)**: n={live['learned']['n']}, PnL={fmt(live['learned']['pnl'])}, "
             f"acierto={live['learned']['win_rate']}%.")
    L.append(f"- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n={live['countertrend']['n']}, "
             f"PnL={fmt(live['countertrend']['pnl'])}, acierto={live['countertrend']['win_rate']}%.")
    L.append(f"- Vetos por comisiones (max_fee_r): **{live['fees_veto']}** entradas omitidas en el log.")
    L.append("")
    L.append("### Por régimen (peor primero)")
    L.append("| Régimen | n | PnL | Acierto |")
    L.append("|---|---:|---:|---:|")
    for k, v in live["by_regime"].items():
        L.append(f"| {k} | {v['n']} | {v['pnl']} | {v['win_rate']}% |")
    L.append("")
    L.append("### Por lado / motivo")
    L.append("| Lado | n | PnL | Acierto | | Motivo | n | PnL | Acierto |")
    L.append("|---|---:|---:|---:|---|---|---:|---:|---:|")
    sides = list(live["by_side"].items()); reasons = list(live["by_reason"].items())
    for i in range(max(len(sides), len(reasons))):
        a = sides[i] if i < len(sides) else ("", {"n": "", "pnl": "", "win_rate": ""})
        b = reasons[i] if i < len(reasons) else ("", {"n": "", "pnl": "", "win_rate": ""})
        L.append(f"| {a[0]} | {a[1]['n']} | {a[1]['pnl']} | {a[1]['win_rate']}% | | {b[0]} | {b[1]['n']} | {b[1]['pnl']} | {b[1]['win_rate']}% |")
    L.append("")
    if live["last_trades"]:
        L.append("### Últimas operaciones")
        L.append("| Entrada (UTC) | Lado | Régimen | Estado | Entrada | Salida | PnL | Motivo | q_action |")
        L.append("|---|---|---|---:|---:|---:|---:|---|---:|")
        for t in live["last_trades"]:
            ts = t.get("entry_ts") or t.get("ts") or 0
            tstr = datetime.fromtimestamp(int(ts) / 1000, timezone.utc).strftime("%m-%d %H:%M") if ts else "—"
            L.append(f"| {tstr} | {t.get('side')} | {t.get('regime')} | {t.get('state')} | "
                     f"{fmt(float(t.get('entry') or 0))} | {fmt(float(t.get('exit') or 0))} | "
                     f"{fmt(float(t.get('pnl') or 0))} | {t.get('reason')} | {fmt(t.get('q_action'), 3)} |")
        L.append("")
    L.append("## 3. Q-Table viva")
    q = live["q"]
    L.append(f"- Filas con memoria: {q.get('active_rows')}/100 · celdas no nulas: {q.get('nonzero')} · "
             f"ε={q.get('epsilon')} · episodios={q.get('episodes')}.")
    if q.get("top_rows"):
        L.append("- Filas más marcadas (HOLD, BUY, SELL, CLOSE):")
        for stt, row in q["top_rows"]:
            L.append(f"  - estado {stt}: {row}")
    L.append("")
    L.append("## 4. Conjeturas automáticas")
    conj = []
    if live["exploratory"]["n"] and live["exploratory"]["pnl"] < 0:
        conj.append(f"Las entradas por exploración (q_action=0) acumulan {live['exploratory']['pnl']} USDT en "
                    f"{live['exploratory']['n']} ops: la exploración aleatoria está costando dinero; "
                    "candidato: `explore_with_trend_only`.")
    if live["countertrend"]["n"] and live["countertrend"]["pnl"] < 0:
        conj.append(f"Las operaciones contra el régimen dominante acumulan {live['countertrend']['pnl']} USDT en "
                    f"{live['countertrend']['n']} ops; candidato: `block_countertrend`.")
    if live["fees_veto"] > 0:
        conj.append(f"Hay {live['fees_veto']} entradas vetadas por comisiones (max_fee_r={cfg.get('max_fee_r')}): "
                    "si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.")
    if (live.get("status") or {}).get("paused"):
        conj.append("Bot en auto-pausa (HALT): las cifras vivas no cambian hasta reanudarlo; "
                    "decidir en el DESK si se reanuda con la config nueva.")
    worst_reg = next(iter(live["by_regime"].items()), None)
    if worst_reg and worst_reg[1]["pnl"] < 0:
        conj.append(f"Peor régimen en vivo: {worst_reg[0]} ({worst_reg[1]['n']} ops, {worst_reg[1]['pnl']} USDT).")
    if not conj:
        conj.append("Sin patrones negativos claros con la muestra actual; se mantiene la configuración.")
    for c in conj:
        L.append(f"- {c}")
    L.append("")
    if bt:
        L.append("## 5. Backtests (simulador fiel, 45 días 5m)")
        L.append("Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, "
                 "≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.")
        L.append("")
        L.append("| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |")
        L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|")
        for r in bt["results"]:
            tr, te, fu = r["train"], r["test"], r["full"]
            verdict = "BASE" if r["name"] == "base" else ("PASA" if r.get("passes") else "no")
            L.append(f"| {r['name']} | {tr['n']} | {fmt(tr['pf'])} | {fmt(tr['pnl'])} | {te['n']} | "
                     f"{fmt(te['pf'])} | {fmt(te['pnl'])} | {te['max_dd_pct']}% | {fu['n']} | {fmt(fu['pnl'])} | {verdict} |")
        L.append("")
    L.append("## 6. Cambios y verificación")
    _mode = ('DRY-RUN (sin aplicar)' if dry_run else
             ('REVIEW-ONLY (bot congelado)' if str(decision.get('note') or '').startswith('review-only') else 'REAL'))
    L.append(f"- Modo: {_mode}.")
    L.append(f"- Config aplicada: {json.dumps(decision.get('overrides') or {}, ensure_ascii=False)}")
    L.append(f"- Tests: {'OK' if tests.get('ok') else 'FALLAN'} — {tests.get('tail')}")
    if git.get("commit"):
        L.append(f"- Git: commit local OK · push {'OK' if git.get('pushed') else 'NO'} "
                 f"{('(' + str(git.get('push_error') or git.get('commit_error')) + ')') if not git.get('pushed') and (git.get('push_error') or git.get('commit_error')) else ''}")
    else:
        L.append("- Git: sin cambios de config/código que commitear; este informe se commitea y se "
                 "pushea a continuación (ver `git log -1` y el remoto).")
    L.append(f"- Reinicio: {restart.get('status')}")
    L.append("")
    L.append("## 7. Próximos pasos / hipótesis a vigilar")
    L.append("- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 "
             "durante 3 revisiones seguidas, replantear la exploración y el sizing.")
    L.append("- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.")
    L.append("")
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #
def main() -> int:
    ap = argparse.ArgumentParser(description="BOT55AI daily review & optimizer")
    ap.add_argument("--days", type=int, default=45)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--review-only", action="store_true",
                    help="solo informe/backtest; no aplica config ni reinicia el bot (congelado)")
    ap.add_argument("--no-push", action="store_true")
    ap.add_argument("--no-restart", action="store_true")
    args = ap.parse_args()

    os.chdir(ROOT)
    # evita dos revisiones simultáneas (cron + manual): una sola escribe config/git
    lock_fp = (STATE / "daily_review.lock").open("w", encoding="utf-8")
    try:
        fcntl.flock(lock_fp, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("Otra revisión de BOT55AI está en curso; este proceso sale sin tocar nada.")
        return 0
    cfg_path = ROOT / "config.json"
    cfg = load_config(cfg_path)
    day = now_utc().strftime("%Y-%m-%d")
    DAILY.mkdir(parents=True, exist_ok=True)

    live = live_review(cfg)

    bt = None
    data_err = None
    try:
        data = load_history(days=args.days)
        precomp = precompute_observations(data, lookback=int(cfg["ai"].get("lookback", 100)))
        if len(precomp) < 500:
            raise RuntimeError(f"muy pocas velas para backtest ({len(precomp)})")
        bt = evaluate_variants(data, precomp, cfg)
    except Exception as exc:  # noqa: BLE001
        data_err = str(exc)

    decision: dict = {"chosen": None, "overrides": {}, "note": None}
    if bt:
        chosen = bt.get("chosen")
        if chosen and not args.dry_run and not args.review_only:
            overrides = chosen.get("overrides") or {}
            # solo palancas permitidas
            allowed_ai = {"explore_with_trend_only", "block_countertrend",
                          "skip_regimes", "block_sides", "sl_scale", "tp_scale"}
            safe: dict = {}
            for k, v in overrides.items():
                if k == "max_fee_r":
                    safe[k] = float(v)
                elif k == "ai":
                    safe[k] = {}
                    for kk, vv in v.items():
                        if kk not in allowed_ai:
                            continue
                        if kk == "skip_regimes":
                            safe[k][kk] = [str(x) for x in (vv or [])]
                        elif kk == "block_sides":
                            safe[k][kk] = [str(x).upper() for x in (vv or [])
                                           if str(x).upper() in ("LONG", "SHORT")]
                        elif kk in ("sl_scale", "tp_scale"):
                            safe[k][kk] = float(vv)
                        else:
                            safe[k][kk] = bool(vv)
            if safe:
                apply_variant(cfg_path, safe)
                decision = {"chosen": chosen, "overrides": safe}
                cfg = load_config(cfg_path)
            else:
                decision["note"] = "variante sin palancas aplicables"
        elif chosen:
            decision = {"chosen": chosen, "overrides": chosen.get("overrides") or {},
                        "note": ("review-only: no aplicado (bot congelado)" if args.review_only
                                 else "dry-run: no aplicado")}
        else:
            decision["note"] = "ninguna variante cumplió el criterio train+test"

    tests = run_tests() if not args.dry_run else {"ok": True, "tail": ["(dry-run)"]}
    if not tests.get("ok") and not args.dry_run:
        # revertir config si los tests fallan
        if decision.get("overrides"):
            try:
                subprocess.run(["git", "checkout", "--", "config.json"], cwd=str(ROOT), timeout=30)
            except Exception:  # noqa: BLE001
                pass
            decision["note"] = "cambio revertido: tests fallaron"
            decision["overrides"] = {}
            cfg = load_config(cfg_path)

    restart = {"status": "dry-run"}
    git = {"committed": False, "pushed": False, "commit": None, "push_error": None}
    if not args.dry_run:
        changed = bool(decision.get("overrides"))
        if args.review_only:
            restart = {"status": "omitido (review-only)"}
        elif not args.no_restart:
            restart = restart_bot_if_needed(changed, cfg_path)
        else:
            restart = {"status": "omitido (--no-restart)"}
        # 1) commit único de config/código/tests (sin informe) y push.
        #    El informe se escribe y commitea DESPUÉS, en un commit propio, ya con
        #    el estado real de git/reinicio. Nunca --amend tras un push: deja el
        #    remoto con el informe viejo y bloquea todo push futuro (commits
        #    gemelos: mismo mensaje, distinto hash, non-fast-forward silenciado).
        git = git_commit_push(
            ["config.json", "daily_review.py", "qlearn55.py", "bot55ai.py", "tests", "README.md"],
            f"BOT55AI revision diaria {day}: "
            f"{decision['chosen']['name'] if (decision.get('chosen') and decision.get('overrides')) else ('review-only' if args.review_only else 'sin cambios')}",
            push=not args.no_push,
        )

    # escribir informe final (con estado real de git/reinicio salvo en dry-run)
    report = build_report(live, bt, cfg, decision, tests, git, restart, args.dry_run)
    if data_err:
        report += f"\n> Backtest no ejecutado: {data_err}\n"
    (DAILY / f"{day}.md").write_text(report, encoding="utf-8")
    (REPORTS / "latest.md").write_text(report, encoding="utf-8")
    (DAILY / f"{day}.json").write_text(json.dumps({
        "date": day, "dry_run": args.dry_run, "live": live, "backtest": bt,
        "decision": decision, "tests": tests, "git": git, "restart": restart,
    }, ensure_ascii=False, default=str), encoding="utf-8")
    idx = REPORTS / "INDEX.md"
    lines = idx.read_text(encoding="utf-8").splitlines() if idx.exists() else ["# BOT55AI · índice de revisiones diarias", ""]
    lines.append(f"- {day}: reports/daily/{day}.md")
    idx.write_text("\n".join(lines) + "\n", encoding="utf-8")

    if not args.dry_run:
        # 2) commit del informe (push propio). Sin --amend ni segundo push del
        #    mismo commit; si no hay nada que commitear se conserva el estado de
        #    git del commit sustantivo.
        r2 = git_commit_push(
            ["reports/daily", "reports/latest.md", "reports/INDEX.md"],
            f"BOT55AI revision diaria {day}: informe final",
            push=not args.no_push,
        )
        if r2.get("committed"):
            git = {"committed": True, "pushed": r2.get("pushed", git.get("pushed")),
                   "commit": r2.get("commit") or git.get("commit"),
                   "push_error": r2.get("push_error")}
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
