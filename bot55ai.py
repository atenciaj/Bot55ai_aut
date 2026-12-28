#!/usr/bin/env python3
"""bot55ai.py — BOT55AI: bot de futuros con Q-Learning (estilo vídeo StratOS).

Modos:
  paper    velas reales de fapi.binance.com y ejecución simulada local.
  testnet  velas reales + órdenes MARKET firmadas en testnet.binancefuture.com
           (claves en el entorno de hPanel: BINANCE_TESTNET_KEY/SECRET).

Uso:
  python3 bot55ai.py --config config.json            # bucle continuo
  python3 bot55ai.py --config config.json --once     # un solo tick (panel/tests)
  python3 bot55ai.py --config config.json --reset-pause
  python3 bot55ai.py --config config.json --status
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import signal
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from qlearn55 import (  # noqa: E402
    BUY, CLOSE, HOLD, SELL, N_ACTIONS, N_STATES, QAgent, Observation, RiskGuard,
    REGIME_PARAMS,
)
from exchange55 import (  # noqa: E402
    BinanceFutures, ExchangeError, fetch_klines, load_dotenv, testnet_keys_from_env,
)

load_dotenv()  # claves testnet del .env del proyecto (si existe)

DEFAULT_CONFIG: dict = {
    "symbol": "BTCUSDT",
    "interval": "5m",
    "mode": "paper",
    "magic": 5501,
    "poll_seconds": 30,
    "equity": 1000.0,
    "risk_per_trade_pct": 0.5,
    "leverage": 5,
    "fee_pct": 0.05,
    "max_fee_r": 0.25,
    "ai": {
        "alpha": 0.10, "gamma": 0.90,
        "epsilon_start": 0.90, "epsilon_min": 0.05, "epsilon_decay": 0.995,
        "loss_weight": 1.5, "quality_rr": 1.5, "quality_bonus": 1.25,
        "lookback": 100,
        "explore_with_trend_only": False, "block_countertrend": False,
        "skip_regimes": [], "block_sides": [], "sl_scale": 1.0, "tp_scale": 1.0,
    },
    "risk": {
        "drawdown_pct": 0.10, "min_trades": 30,
        "min_win_rate": 0.35, "min_profit_factor": 0.80,
    },
    "state_dir": "state",
}

INTERVALS = {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d"}
_SYMBOL_RE = re.compile(r"^[A-Z0-9]{3,20}$")


def _deep_merge(base: dict, extra: dict) -> dict:
    out = json.loads(json.dumps(base))
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path: str | os.PathLike) -> dict:
    p = Path(path)
    if not p.exists():
        return json.loads(json.dumps(DEFAULT_CONFIG))
    raw = json.loads(p.read_text(encoding="utf-8") or "{}")
    return _deep_merge(DEFAULT_CONFIG, raw)


def validate_config(cfg: dict) -> dict:
    """Valida y normaliza la configuración; lanza ValueError con un mensaje claro."""
    out = _deep_merge(DEFAULT_CONFIG, cfg)
    if not _SYMBOL_RE.match(str(out["symbol"]).upper()):
        raise ValueError("symbol inválido (usa p.ej. BTCUSDT)")
    out["symbol"] = str(out["symbol"]).upper()
    if out["interval"] not in INTERVALS:
        raise ValueError(f"interval inválido (usa uno de {sorted(INTERVALS)})")
    if out["mode"] not in ("paper", "testnet"):
        raise ValueError("mode debe ser paper o testnet")
    if not (1 <= int(out["magic"]) <= 0xFFFFFFFF):
        raise ValueError("magic debe estar entre 1 y 4294967295")
    out["magic"] = int(out["magic"])
    out["equity"] = float(out["equity"])
    if not (1 <= out["equity"] <= 1e9):
        raise ValueError("equity debe estar entre 1 y 1e9")
    out["risk_per_trade_pct"] = float(out["risk_per_trade_pct"])
    if not (0.01 <= out["risk_per_trade_pct"] <= 5.0):
        raise ValueError("risk_per_trade_pct debe estar entre 0.01 y 5")
    out["leverage"] = int(out["leverage"])
    if not (1 <= out["leverage"] <= 50):
        raise ValueError("leverage entre 1 y 50")
    out["poll_seconds"] = int(out["poll_seconds"])
    if not (5 <= out["poll_seconds"] <= 3600):
        raise ValueError("poll_seconds entre 5 y 3600")
    out["fee_pct"] = float(out["fee_pct"])
    if not (0.0 <= out["fee_pct"] <= 1.0):
        raise ValueError("fee_pct fuera de rango")
    out["max_fee_r"] = float(out.get("max_fee_r", 0.25))
    if not (0.0 <= out["max_fee_r"] <= 1.0):
        raise ValueError("max_fee_r debe estar entre 0 y 1 (fracción del riesgo)")
    ai = out["ai"]
    for k in ("alpha", "epsilon_start", "epsilon_min", "epsilon_decay"):
        ai[k] = float(ai[k])
    if not (0 < ai["alpha"] <= 1):
        raise ValueError("ai.alpha debe estar en (0,1]")
    if not (0 <= ai["gamma"] <= 1):
        raise ValueError("ai.gamma debe estar entre 0 y 1")
    if not (0 < ai["epsilon_min"] <= ai["epsilon_start"] <= 1):
        raise ValueError("epsilon_min <= epsilon_start en (0,1]")
    if not (0 < ai["epsilon_decay"] <= 1):
        raise ValueError("ai.epsilon_decay en (0,1]")
    if not (1 <= int(ai["lookback"]) <= 500):
        raise ValueError("ai.lookback entre 1 y 500")
    ai["lookback"] = int(ai["lookback"])
    ai["explore_with_trend_only"] = bool(ai.get("explore_with_trend_only", False))
    ai["block_countertrend"] = bool(ai.get("block_countertrend", False))
    ai["skip_regimes"] = [str(x) for x in (ai.get("skip_regimes") or []) if str(x) in REGIME_PARAMS]
    # vetos por lado: "SHORT" o "LONG" (cualquier otro valor se ignora)
    seen_sides: list[str] = []
    for x in (ai.get("block_sides") or []):
        s = str(x).strip().upper()
        if s in ("LONG", "SHORT") and s not in seen_sides:
            seen_sides.append(s)
    ai["block_sides"] = seen_sides
    ai["sl_scale"] = float(ai.get("sl_scale", 1.0))
    ai["tp_scale"] = float(ai.get("tp_scale", 1.0))
    if not (0.5 <= ai["sl_scale"] <= 2.0) or not (0.5 <= ai["tp_scale"] <= 2.0):
        raise ValueError("ai.sl_scale y ai.tp_scale deben estar entre 0.5 y 2.0")
    r = out["risk"]
    for k in ("drawdown_pct", "min_win_rate", "min_profit_factor"):
        r[k] = float(r[k])
    if not (0 < r["drawdown_pct"] <= 0.9):
        raise ValueError("risk.drawdown_pct debe estar en (0,0.9)")
    r["min_trades"] = int(r["min_trades"])
    if r["min_trades"] < 1:
        raise ValueError("risk.min_trades >= 1")
    sd = out.get("state_dir", "state")
    if not isinstance(sd, str) or not sd.strip() or Path(sd).is_absolute() or ".." in Path(sd).parts:
        raise ValueError("state_dir debe ser una ruta relativa dentro del proyecto")
    return out


# ---------------------------------------------------------------------------
# Cuenta paper
# ---------------------------------------------------------------------------
class PaperAccount:
    def __init__(self, path: Path, initial_equity: float) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.data = {"equity": float(initial_equity), "position": None}
        if path.exists():
            try:
                self.data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                pass
        self.data.setdefault("equity", float(initial_equity))
        self.data.setdefault("position", None)

    def save(self) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    @property
    def equity(self) -> float:
        return float(self.data["equity"])

    @property
    def position(self) -> dict | None:
        return self.data.get("position")


# ---------------------------------------------------------------------------
# Bot
# ---------------------------------------------------------------------------
def _now_ms() -> int:
    return int(time.time() * 1000)


class Bot55AI:
    def __init__(self, config_path: str | os.PathLike = "config.json") -> None:
        self.config_path = Path(config_path)
        self.cfg = validate_config(load_config(self.config_path))
        self.root = ROOT
        self.state_dir = (ROOT / self.cfg["state_dir"]).resolve()
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.log = self._setup_log()
        ai = self.cfg["ai"]
        self.agent = QAgent(
            magic=self.cfg["magic"],
            alpha=ai["alpha"], gamma=ai["gamma"],
            epsilon_start=ai["epsilon_start"], epsilon_min=ai["epsilon_min"],
            epsilon_decay=ai["epsilon_decay"],
            loss_weight=ai["loss_weight"], quality_rr=ai["quality_rr"],
            quality_bonus=ai["quality_bonus"],
            risk=dict(self.cfg["risk"]),
            state_path=self.state_dir / f"qtable_{self.cfg['magic']}.bin",
        )
        self.loaded = self.agent.load()
        self.acct = PaperAccount(self.state_dir / "account.json", self.cfg["equity"])
        self.client: BinanceFutures | None = None
        if self.cfg["mode"] == "testnet":
            key, sec = testnet_keys_from_env()
            self.client = BinanceFutures(key, sec) if key and sec else None
        self._sync_halt()
        self._in_warmup = False
        self.last_error: str | None = None
        lc = self.state_dir / "last_candle"
        try:
            self.last_candle_ts: int | None = int(lc.read_text().strip())
        except (OSError, ValueError):
            self.last_candle_ts = None

    # -- utilidades --------------------------------------------------------
    def _setup_log(self) -> logging.Logger:
        logger = logging.getLogger("bot55ai")
        logger.setLevel(logging.INFO)
        for h in list(logger.handlers):
            try:
                h.close()
            except Exception:  # noqa: BLE001
                pass
        logger.handlers.clear()
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        fh = RotatingFileHandler(self.state_dir / "bot.log", maxBytes=2_000_000,
                                 backupCount=2, encoding="utf-8")
        fh.setFormatter(fmt)
        sh = logging.StreamHandler(sys.stderr)
        sh.setFormatter(fmt)
        logger.addHandler(fh)
        logger.addHandler(sh)
        logger.propagate = False
        return logger

    def _sync_halt(self) -> None:
        halt = self.state_dir / "HALT"
        if self.agent.guard.paused:
            halt.write_text(self.agent.pause_reason() or "auto-pausa", encoding="utf-8")
        elif halt.exists():
            halt.unlink()

    def _write_status(self, status: dict) -> None:
        tmp = self.state_dir / "status.json.tmp"
        tmp.write_text(json.dumps(status, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, self.state_dir / "status.json")
        (self.state_dir / "heartbeat").write_text(str(int(time.time())), encoding="utf-8")

    def _append_trade(self, trade: dict) -> None:
        with (self.state_dir / "trades.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(trade, ensure_ascii=False) + "\n")

    # -- ejecución ---------------------------------------------------------
    def _open(self, action: int, price: float, obs: Observation,
              candle_open_time: int, signal_ts: int | None = None) -> None:
        side = "LONG" if action == BUY else "SHORT"
        params = self.agent.regime_params(obs.regime)
        atr_v = float(obs.detail.get("atr") or price * 0.005)
        sl_dist = atr_v * params["sl_mult"] * float(self.cfg["ai"].get("sl_scale", 1.0))
        tp_dist = atr_v * params["tp_mult"] * float(self.cfg["ai"].get("tp_scale", 1.0))
        risk_usdt = self.acct.equity * self.cfg["risk_per_trade_pct"] / 100.0 * params["lot_mult"]
        qty = risk_usdt / sl_dist if sl_dist > 0 else 0.0
        max_notional = self.acct.equity * self.cfg["leverage"]
        if qty * price > max_notional:
            qty = max_notional / price
        qty = round(qty, 6)
        if qty <= 0:
            self.log.warning("tamaño de posición nulo; no se abre")
            return
        # Coste de ida y vuelta frente al riesgo: si las comisiones se comen
        # más de max_fee_r del riesgo, la entrada no compensa.
        fee_rt = (price * 2.0) * qty * self.cfg["fee_pct"] / 100.0
        fee_r = fee_rt / risk_usdt if risk_usdt else 9.0
        if fee_r > self.cfg.get("max_fee_r", 0.25):
            self.log.info("entrada omitida: comisiones %.2f%% del riesgo > %.0f%%",
                          fee_r * 100, self.cfg["max_fee_r"] * 100)
            return
        sl = price - sl_dist if action == BUY else price + sl_dist
        tp = price + tp_dist if action == BUY else price - tp_dist

        if self.cfg["mode"] == "testnet" and not self._in_warmup:
            if self.client is None:
                raise ExchangeError("modo testnet sin claves BINANCE_TESTNET_KEY/SECRET en el entorno")
            order = self.client.market_order(self.cfg["symbol"],
                                             "BUY" if action == BUY else "SELL", qty)
            self.log.info("testnet orden abierta: %s", order.get("orderId"))
        self.acct.data["position"] = {
            "side": side, "qty": qty, "entry": price,
            "sl": round(sl, 4), "tp": round(tp, 4),
            "entry_time": candle_open_time, "entry_ts": _now_ms(),
            "state": obs.state, "action": action, "regime": obs.regime,
            "sl_mult": params["sl_mult"], "tp_mult": params["tp_mult"],
        }
        self.acct.save()
        signal = {
            "ts": int(signal_ts or candle_open_time or _now_ms()),
            "symbol": self.cfg["symbol"], "side": 1 if action == BUY else -1,
            "side_name": side, "action": int(action), "entry": price,
            "sl": round(sl, 4), "tp": round(tp, 4), "qty": qty,
            "regime": obs.regime, "state": obs.state, "reason": "entry",
            "q_action": round(float(self.agent.q[obs.state][action]), 4),
        }
        with (self.state_dir / "signals.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(signal, ensure_ascii=False) + "\n")
        self.log.info("ABRE %s qty=%.6f entry=%.4f sl=%.4f tp=%.4f régimen=%s estado=%d",
                      side, qty, price, sl, tp, obs.regime, obs.state)

    def _close(self, exit_price: float, reason: str, obs: Observation,
               ts_ms: int | None = None) -> None:
        pos = self.acct.position
        if not pos:
            return
        sign = 1 if pos["side"] == "LONG" else -1
        gross = sign * (exit_price - pos["entry"]) * pos["qty"]
        fees = (pos["entry"] + exit_price) * pos["qty"] * self.cfg["fee_pct"] / 100.0
        pnl = round(gross - fees, 6)
        rr = abs(exit_price - pos["entry"]) / abs(pos["entry"] - pos["sl"]) if pos["entry"] != pos["sl"] else 0.0
        if self.cfg["mode"] == "testnet" and not self._in_warmup:
            if self.client is None:
                raise ExchangeError("modo testnet sin claves en el entorno")
            self.client.market_order(self.cfg["symbol"],
                                     "SELL" if pos["side"] == "LONG" else "BUY",
                                     pos["qty"], reduce_only=True)
        self.acct.data["equity"] = round(self.acct.equity + pnl, 6)
        reward = self.agent.record_result(
            pnl_pips=pnl, rr=rr, equity=self.acct.equity,
            state=pos["state"], action=pos["action"], next_state=obs.state,
            done=True,
        )
        trade = {
            "ts": int(ts_ms or _now_ms()), "entry_ts": int(pos.get("entry_ts") or pos.get("entry_time") or 0),
            "symbol": self.cfg["symbol"], "side": pos["side"],
            "qty": pos["qty"], "entry": pos["entry"], "exit": exit_price,
            "sl": pos["sl"], "tp": pos["tp"], "pnl": pnl, "rr": round(rr, 4),
            "reason": reason, "regime": obs.regime, "state": obs.state,
            "reward": round(reward, 4), "equity": self.acct.equity,
        }
        self._append_trade(trade)
        self.acct.data["position"] = None
        self.acct.save()
        self.agent.save()
        self._sync_halt()
        self.log.info("CIERRA %s %s qty=%.6f entry=%.4f exit=%.4f pnl=%.4f rr=%.2f eq=%.2f%s",
                      pos["side"], reason, pos["qty"], pos["entry"], exit_price,
                      pnl, rr, self.acct.equity,
                      " [AUTO-PAUSA]" if self.agent.is_paused() else "")

    def _check_exit(self, closed: list[dict], obs: Observation) -> None:
        pos = self.acct.position
        if not pos:
            return
        for k in closed:
            if k["open_time"] <= pos["entry_time"]:
                continue
            if pos["side"] == "LONG":
                if k["low"] <= pos["sl"]:
                    self._close(pos["sl"], "stop_loss", obs, ts_ms=k.get("close_time"))
                    return
                if k["high"] >= pos["tp"]:
                    self._close(pos["tp"], "take_profit", obs, ts_ms=k.get("close_time"))
                    return
            else:
                if k["high"] >= pos["sl"]:
                    self._close(pos["sl"], "stop_loss", obs, ts_ms=k.get("close_time"))
                    return
                if k["low"] <= pos["tp"]:
                    self._close(pos["tp"], "take_profit", obs, ts_ms=k.get("close_time"))
                    return

    # -- tick --------------------------------------------------------------
    def _process(self, closed: list[dict], *, write_status: bool = True,
                 log_tick: bool = True, allow_actions: bool = True) -> dict:
        """Un paso sobre velas ya cerradas: salidas, decisión, estado."""
        c = self.cfg
        if len(closed) < 60:
            raise ExchangeError("velas insuficientes")
        candle_ts = closed[-1]["open_time"]
        new_candle = (self.last_candle_ts != candle_ts)
        highs = [k["high"] for k in closed]
        lows = [k["low"] for k in closed]
        closes = [k["close"] for k in closed]
        obs = self.agent.observe(highs, lows, closes, lookback=c["ai"]["lookback"])
        price = closes[-1]

        # orden de Flatten encolada por el DESK/panel: cerrar al precio actual
        flat_cmd = self.state_dir / "FLATTEN"
        flat_done = False
        if flat_cmd.exists():
            if self.acct.position:
                self._close(price, "desk_flatten", obs,
                            ts_ms=closed[-1].get("close_time"))
            flat_cmd.unlink(missing_ok=True)
            flat_done = True

        action = HOLD
        if allow_actions and new_candle:
            # 1) gestión de salidas de la posición abierta (SL/TP por vela cerrada)
            self._check_exit(closed, obs)
            if not flat_done:
                # 2) decisión de la IA (una sola vez por vela cerrada).
                # Con posición abierta NO se explora: un CLOSE aleatorio de
                # epsilon cerraba operaciones ganadoras a mitad de tendencia.
                explore_actions = None
                if not self.acct.position and c["ai"].get("explore_with_trend_only"):
                    if obs.regime.startswith("bull_"):
                        explore_actions = [BUY]
                    elif obs.regime.startswith("bear_"):
                        explore_actions = [SELL]
                    else:
                        explore_actions = []
                action = self.agent.decide(obs.state, allow_explore=not self.acct.position,
                                           explore_actions=explore_actions)
                if c["ai"].get("block_countertrend"):
                    if (action == BUY and obs.regime.startswith("bear_")) or \
                       (action == SELL and obs.regime.startswith("bull_")):
                        action = HOLD
                if action in (BUY, SELL) and obs.regime in c["ai"].get("skip_regimes", []):
                    action = HOLD
                if action in (BUY, SELL) and ("LONG" if action == BUY else "SHORT") in c["ai"].get("block_sides", []):
                    action = HOLD
                # HALT manual (p.ej. botón HALT del BOT DESK): no abrir nuevas entradas
                if (self.state_dir / "HALT").exists() and not self.agent.is_paused() \
                        and action in (BUY, SELL):
                    action = HOLD
                if action == CLOSE and self.acct.position:
                    self._close(price, "signal_close", obs, ts_ms=closed[-1].get("close_time"))
                elif action == BUY and not self.acct.position:
                    self._open(BUY, price, obs, candle_open_time=closed[-1]["open_time"],
                               signal_ts=closed[-1].get("close_time"))
                elif action == SELL and not self.acct.position:
                    self._open(SELL, price, obs, candle_open_time=closed[-1]["open_time"],
                               signal_ts=closed[-1].get("close_time"))
            self.last_candle_ts = candle_ts
            (self.state_dir / "last_candle").write_text(str(candle_ts), encoding="utf-8")
        elif not allow_actions and new_candle:
            self.last_candle_ts = candle_ts
            (self.state_dir / "last_candle").write_text(str(candle_ts), encoding="utf-8")

        # 3) persistencia y estado
        self.agent.save()
        pos = self.acct.position
        open_pnl = 0.0
        if pos:
            sign = 1 if pos["side"] == "LONG" else -1
            open_pnl = sign * (price - pos["entry"]) * pos["qty"]
        g = self.agent.guard
        pf = (g.gross_win / g.gross_loss) if g.gross_loss > 0 else (float("inf") if g.gross_win > 0 else 0.0)
        status = {
            "ts": _now_ms(), "symbol": c["symbol"], "interval": c["interval"],
            "mode": c["mode"], "magic": c["magic"], "price": price,
            "regime": obs.regime, "state": obs.state, "action": action,
            "detail": {k: round(v, 4) if isinstance(v, float) else v
                       for k, v in obs.detail.items()},
            "position": pos, "equity": self.acct.equity, "open_pnl": round(open_pnl, 4),
            "trades": g.trades, "wins": g.wins,
            "win_rate": round(g.wins / g.trades, 4) if g.trades else 0.0,
            "profit_factor": round(pf, 4) if pf != float("inf") else None,
            "drawdown": round(g.max_dd_pct, 4), "max_dd_pips": round(g.max_dd_pips, 4),
            "paused": self.agent.is_paused(), "pause_reason": self.agent.pause_reason(),
            "epsilon": round(self.agent.epsilon, 4), "episodes": self.agent.episodes,
            "cum_reward": round(self.agent.cum_reward, 4),
            "q_nonzero": sum(1 for row in self.agent.q for v in row if abs(v) > 1e-9),
            "loaded_brain": self.loaded, "last_error": self.last_error,
            "pid": os.getpid(),
        }
        if write_status:
            self._write_status(status)
        if log_tick:
            self.log.info("tick %s px=%.2f rég=%s est=%d acc=%s eq=%.2f %s",
                          c["symbol"], price, obs.regime, obs.state,
                          ("HOLD", "BUY", "SELL", "CLOSE")[action], self.acct.equity,
                          "PAUSADO" if self.agent.is_paused() else "")
        return status

    def tick(self) -> dict:
        c = self.cfg
        # señal de reanudación desde el panel
        resume = self.state_dir / "RESUME"
        if resume.exists():
            self.agent.reset_pause()
            resume.unlink(missing_ok=True)
            self._sync_halt()
            self.log.info("auto-pausa reanudada desde el panel")

        halt = self.state_dir / "HALT"
        if self.agent.is_paused() and not halt.exists():
            self.agent.reset_pause()
            self.agent.save()
            self._sync_halt()
            self.log.info("auto-pausa reanudada (HALT eliminado desde el panel/DESK)")

        klines = fetch_klines(c["symbol"], c["interval"],
                              limit=max(150, c["ai"]["lookback"] + 50))
        closed = klines[:-1]  # la última vela puede estar en formación (shift 1)
        return self._process(closed)

    def warmup(self, steps: int = 300) -> dict:
        """Aprende reproduciendo las últimas `steps` velas cerradas (paper).

        No toca testnet: sirve para llegar al modo vivo con la Q-Table ya
        entrenada, como el aprendizaje en demo del vídeo.
        """
        steps = max(20, min(900, int(steps)))
        c = self.cfg
        # warmup parte de cero: cuenta paper y Q-Table nuevas (no toca testnet)
        for name in ("account.json", "trades.jsonl", "signals.jsonl",
                     f"qtable_{c['magic']}.bin", "HALT", "RESUME", "FLATTEN"):
            (self.state_dir / name).unlink(missing_ok=True)
        ai = c["ai"]
        self.agent = QAgent(
            magic=c["magic"], alpha=ai["alpha"], gamma=ai["gamma"],
            epsilon_start=ai["epsilon_start"], epsilon_min=ai["epsilon_min"],
            epsilon_decay=ai["epsilon_decay"], loss_weight=ai["loss_weight"],
            quality_rr=ai["quality_rr"], quality_bonus=ai["quality_bonus"],
            risk=dict(c["risk"]), state_path=self.state_dir / f"qtable_{c['magic']}.bin",
        )
        self.loaded = False
        self.acct = PaperAccount(self.state_dir / "account.json", c["equity"])
        klines = fetch_klines(c["symbol"], c["interval"], limit=min(1000, steps + 80))
        closed = klines[:-1]
        if len(closed) < 70:
            raise ExchangeError("no hay velas suficientes para el warmup")
        start = max(59, len(closed) - steps)
        # Durante el entrenamiento las alarmas de riesgo están desactivadas:
        # si no, la auto-pausa corta el aprendizaje a los min_trades y la
        # Q-Table se queda a medias (y el bot arranca en HALT). Tampoco se
        # manda ninguna orden: el warmup es siempre paper, aunque mode=testnet.
        self.agent.guard = RiskGuard(drawdown_pct=0.99, min_trades=10**9,
                                     min_win_rate=0.0, min_profit_factor=0.0)
        self._in_warmup = True
        last = None
        try:
            for i in range(start, len(closed)):
                last = self._process(closed[:i + 1], write_status=False, log_tick=False)
            # Cerrar la posición que el warmup pudiera dejar abierta al final.
            if self.acct.position:
                obs_last = self.agent.observe(
                    [k["high"] for k in closed], [k["low"] for k in closed],
                    [k["close"] for k in closed], lookback=c["ai"]["lookback"])
                self._close(closed[-1]["close"], "warmup_end", obs_last,
                            ts_ms=closed[-1].get("close_time"))
                last = self._process(closed, write_status=False, log_tick=False)
        finally:
            self._in_warmup = False
        # El historial del warmup es entrenamiento, no operativa: se archiva
        # aparte para que el DESK muestre solo operaciones y señales vivas.
        for src, dst in (("trades.jsonl", "warmup_trades.jsonl"),
                         ("signals.jsonl", "warmup_signals.jsonl")):
            sp = self.state_dir / src
            if sp.exists():
                os.replace(sp, self.state_dir / dst)
        # Exploración residual tras entrenar: ya ha visto 30-60 trades y debe
        # explotar lo aprendido (menos ruido y menos comisiones tiradas).
        self.agent.epsilon = max(self.agent.epsilon_min, min(self.agent.epsilon, 0.25))
        # Fuera de entrenamiento: contadores de riesgo limpios y sin HALT.
        self.agent.guard = RiskGuard(**c["risk"])
        self.agent.save()
        self._sync_halt()
        self.log.info("warmup terminado: %d velas, trades=%d eq=%.2f eps=%.3f",
                      len(closed) - start, self.agent.episodes,
                      self.acct.equity, self.agent.epsilon)
        assert last is not None
        last["paused"] = self.agent.is_paused()
        last["pause_reason"] = self.agent.pause_reason()
        last["trades"] = 0
        last["wins"] = 0
        last["win_rate"] = 0.0
        last["profit_factor"] = None
        last["drawdown"] = 0.0
        last["epsilon"] = round(self.agent.epsilon, 4)
        last["q_nonzero"] = sum(1 for row in self.agent.q for v in row if abs(v) > 1e-9)
        self._write_status(last)
        return last

    def run(self, stop: list[bool]) -> None:
        pid_path = self.state_dir / "bot.pid"
        if pid_path.exists():
            try:
                old = int(pid_path.read_text().strip())
                if old != os.getpid() and _alive(old):
                    raise SystemExit(f"ya hay un Bot55AI corriendo (pid {old})")
            except (ValueError, OSError):
                pass
        pid_path.write_text(str(os.getpid()))
        self.log.info("Bot55AI inicia pid=%d modo=%s %s %s mágico=%d",
                      os.getpid(), self.cfg["mode"], self.cfg["symbol"],
                      self.cfg["interval"], self.cfg["magic"])
        try:
            while not stop[0]:
                try:
                    self.tick()
                    self.last_error = None
                except Exception as e:  # noqa: BLE001 — un fallo no debe tumbar el bot
                    self.last_error = f"{type(e).__name__}: {e}"
                    self.log.error("error en tick: %s", self.last_error)
                for _ in range(self.cfg["poll_seconds"]):
                    if stop[0]:
                        break
                    time.sleep(1)
        finally:
            pid_path.unlink(missing_ok=True)
            self.log.info("Bot55AI detenido")


def _alive(pid: int) -> bool:
    """True si el PID vive. En Windows usa OpenProcess (os.kill(pid,0) mataría)."""
    if not pid:
        return False
    if os.name == "nt":
        try:
            import ctypes
            PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
            h = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,
                                                   False, int(pid))
            if not h:
                return False
            code = ctypes.c_ulong()
            ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
            ctypes.windll.kernel32.CloseHandle(h)
            return bool(ok and code.value == 259)  # STILL_ACTIVE
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, ValueError):
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="BOT55AI")
    ap.add_argument("--config", default=str(ROOT / "config.json"))
    ap.add_argument("--once", action="store_true", help="un solo tick")
    ap.add_argument("--warmup", type=int, default=0, help="aprende con las últimas N velas cerradas")
    ap.add_argument("--reset-pause", action="store_true")
    ap.add_argument("--flatten", action="store_true", help="cierra la posición abierta al precio actual")
    ap.add_argument("--status", action="store_true")
    args = ap.parse_args()

    if args.status:
        p = ROOT / load_config(args.config)["state_dir"] / "status.json"
        print(p.read_text(encoding="utf-8") if p.exists() else "sin estado")
        return 0

    if args.reset_pause:
        bot = Bot55AI(args.config)
        bot.agent.reset_pause()
        bot.agent.save()
        (bot.state_dir / "RESUME").unlink(missing_ok=True)
        bot._sync_halt()
        print("auto-pausa reanudada")
        return 0

    bot = Bot55AI(args.config)
    if args.flatten:
        try:
            c = bot.cfg
            klines = fetch_klines(c["symbol"], c["interval"], limit=max(150, c["ai"]["lookback"] + 50))
            closed = klines[:-1]
            obs = bot.agent.observe([k["high"] for k in closed], [k["low"] for k in closed],
                                    [k["close"] for k in closed], lookback=c["ai"]["lookback"])
            if bot.acct.position:
                bot._close(closed[-1]["close"], "desk_flatten", obs,
                           ts_ms=closed[-1].get("close_time"))
                print("posición cerrada")
            else:
                print("sin posición abierta")
            bot.agent.save()
            return 0
        except Exception as e:  # noqa: BLE001
            print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
            return 1

    if args.warmup:
        try:
            st = bot.warmup(args.warmup)
            print(json.dumps(st, indent=2, ensure_ascii=False))
            return 0
        except Exception as e:  # noqa: BLE001
            print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
            return 1

    if args.once:
        try:
            st = bot.tick()
            print(json.dumps(st, indent=2, ensure_ascii=False))
            return 0
        except Exception as e:  # noqa: BLE001
            print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
            return 1

    stop = [False]

    def _sig(*_a):
        stop[0] = True
    signal.signal(signal.SIGTERM, _sig)
    signal.signal(signal.SIGINT, _sig)
    bot.run(stop)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())