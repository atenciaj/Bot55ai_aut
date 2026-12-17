#!/usr/bin/env python3
"""qlearn55.py — capa de IA Q-Learning estilo vídeo (StratOS / Ignacio Ayago).

Implementación autónoma en Python puro (sin dependencias) de lo que el vídeo
"¿Puede un Bot aprender a trade solo? Q-Learning Paso a Paso" describe:

  * Indicadores: EMA, ADX/DI (14), ATR/NATR (14), RSI (14), Bollinger (20, 2).
    Se leen sobre la última vela CERRADA (shift 1), nunca la vela en formación.
  * 10 regímenes de mercado: 3 alcistas (calma/normal/volátil), 3 bajistas,
    rango tranquilo, rango volátil, caos volátil y fase de transición.
  * Codificación de estado: tendencia (4) x volatilidad (5) x momentum (5)
    -> un entero 0..99 que indexa la fila de la Q-Table.
  * Q-Table 100 x 4 (0=HOLD, 1=BUY, 2=SELL, 3=CLOSE) con regla de aprendizaje
    tabular Q[s,a] += alpha * (r + gamma * max Q[s'] - Q[s,a]).
  * Recompensa: raíz cuadrada para suavizar extremos, pérdida penalizada más
    que la ganancia equivalente (loss_weight) y bonus x1.25 si R:R > 1.5.
  * Ajuste de SL/TP/lote por régimen (multiplicadores sobre los del bot).
  * Auto-pausa con 3 alarmas: drawdown, win rate y profit factor.
  * Exploración epsilon-greedy con decaimiento.
  * Persistencia binaria de la Q-Table + epsilon + episodios + recompensa
    acumulada + estadísticas, con el "número mágico" como matrícula.

Uso mínimo (ver README.md para el injerto en BOT55):

    from qlearn55 import QAgent
    agent = QAgent(magic=5501, state_path="state/qtable_5501.bin")
    agent.load()
    obs = agent.observe(highs, lows, closes)      # velas cerradas
    action = agent.decide(obs.state)              # 0..3
    params = agent.regime_params(obs.regime)      # {"sl_mult", "tp_mult", "lot_mult"}
    # ... ejecutar la orden con esos SL/TP/lote ...
    agent.record_result(pnl_pips=12.5, rr=1.8, equity=equity)
    agent.learn(obs.state, action, reward, next_state, done=True)
    agent.save()
"""

from __future__ import annotations

import math
import random
import struct
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

# ---------------------------------------------------------------------------
# Acciones (columnas de la Q-Table)
# ---------------------------------------------------------------------------
HOLD, BUY, SELL, CLOSE = 0, 1, 2, 3
ACTION_NAMES = {HOLD: "HOLD", BUY: "BUY", SELL: "SELL", CLOSE: "CLOSE"}
N_STATES = 100
N_ACTIONS = 4

# ---------------------------------------------------------------------------
# Los 10 regímenes del vídeo
# ---------------------------------------------------------------------------
REGIMES = (
    "bull_calm",
    "bull_normal",
    "bull_volatile",
    "bear_calm",
    "bear_normal",
    "bear_volatile",
    "quiet_range",
    "volatile_range",
    "volatile_chaos",
    "transition",
)

# Multiplicadores por régimen (SL y TP en unidades de ATR, lote relativo).
# Criterio del vídeo: tendencia calmada -> SL ajustado y TP amplio; tendencia
# volátil -> ambos más anchos y lote menor; rango tranquilo -> objetivos y SL
# cortos; caos volátil -> SL con más aire, lote muy reducido; transición ->
# parámetros normalizados y algo menos de tamaño.
REGIME_PARAMS: dict[str, dict[str, float]] = {
    "bull_calm":       {"sl_mult": 0.8, "tp_mult": 2.4, "lot_mult": 1.00},
    "bull_normal":     {"sl_mult": 1.0, "tp_mult": 2.0, "lot_mult": 1.00},
    "bull_volatile":   {"sl_mult": 1.5, "tp_mult": 2.5, "lot_mult": 0.60},
    "bear_calm":       {"sl_mult": 0.8, "tp_mult": 2.4, "lot_mult": 1.00},
    "bear_normal":     {"sl_mult": 1.0, "tp_mult": 2.0, "lot_mult": 1.00},
    "bear_volatile":   {"sl_mult": 1.5, "tp_mult": 2.5, "lot_mult": 0.60},
    "quiet_range":     {"sl_mult": 0.6, "tp_mult": 1.2, "lot_mult": 0.80},
    "volatile_range":  {"sl_mult": 1.2, "tp_mult": 1.5, "lot_mult": 0.60},
    "volatile_chaos":  {"sl_mult": 2.0, "tp_mult": 2.0, "lot_mult": 0.35},
    "transition":      {"sl_mult": 1.0, "tp_mult": 1.5, "lot_mult": 0.70},
}


# ---------------------------------------------------------------------------
# Indicadores (sobre listas de floats, la última posición es la vela cerrada)
# ---------------------------------------------------------------------------
def ema(values: Sequence[float], n: int) -> list[float]:
    """EMA clásica; devuelve la misma longitud (NaN al inicio sin datos)."""
    if n <= 0 or not values:
        return []
    k = 2.0 / (n + 1.0)
    out: list[float] = [float("nan")] * len(values)
    if len(values) < n:
        return out
    seed = sum(values[:n]) / n
    out[n - 1] = seed
    prev = seed
    for i in range(n, len(values)):
        prev = values[i] * k + prev * (1.0 - k)
        out[i] = prev
    return out


def _wilder_smooth(values: Sequence[float], n: int) -> list[float]:
    out: list[float] = [float("nan")] * len(values)
    if len(values) < n:
        return out
    prev = sum(values[:n])
    out[n - 1] = prev
    for i in range(n, len(values)):
        prev = prev - prev / n + values[i]
        out[i] = prev
    return out


def rsi(closes: Sequence[float], n: int = 14) -> list[float]:
    """RSI de Wilder; NaN donde no hay datos suficientes."""
    out: list[float] = [float("nan")] * len(closes)
    if len(closes) <= n:
        return out
    gains = [0.0] * len(closes)
    losses = [0.0] * len(closes)
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        gains[i] = d if d > 0 else 0.0
        losses[i] = -d if d < 0 else 0.0
    avg_g = sum(gains[1:n + 1]) / n
    avg_l = sum(losses[1:n + 1]) / n
    out[n] = 100.0 if avg_l == 0 else 100.0 - 100.0 / (1.0 + avg_g / avg_l)
    for i in range(n + 1, len(closes)):
        avg_g = (avg_g * (n - 1) + gains[i]) / n
        avg_l = (avg_l * (n - 1) + losses[i]) / n
        out[i] = 100.0 if avg_l == 0 else 100.0 - 100.0 / (1.0 + avg_g / avg_l)
    return out


def true_range(highs: Sequence[float], lows: Sequence[float],
               closes: Sequence[float]) -> list[float]:
    tr: list[float] = [float("nan")] * len(closes)
    for i in range(len(closes)):
        if i == 0:
            tr[i] = highs[i] - lows[i]
        else:
            tr[i] = max(highs[i] - lows[i],
                        abs(highs[i] - closes[i - 1]),
                        abs(lows[i] - closes[i - 1]))
    return tr


def atr(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],
        n: int = 14) -> list[float]:
    """ATR de Wilder (SMMA del True Range)."""
    tr = true_range(highs, lows, closes)
    sm = _wilder_smooth(tr, n)
    return [v / n if not math.isnan(v) else v for v in sm]


def natr(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],
         n: int = 14) -> list[float]:
    """ATR expresado en % del precio (salida NATR del vídeo)."""
    a = atr(highs, lows, closes, n)
    return [a[i] / closes[i] * 100.0 if closes[i] else float("nan")
            for i in range(len(a))]


def adx_di(highs: Sequence[float], lows: Sequence[float], closes: Sequence[float],
           n: int = 14) -> dict[str, list[float]]:
    """ADX con +DI y -DI (Wilder). Longitud = len(closes), NaN al inicio."""
    m = len(closes)
    adx_out = [float("nan")] * m
    pdi_out = [float("nan")] * m
    mdi_out = [float("nan")] * m
    if m < 2 * n + 1:
        return {"adx": adx_out, "plus_di": pdi_out, "minus_di": mdi_out}

    tr = true_range(highs, lows, closes)
    plus_dm = [0.0] * m
    minus_dm = [0.0] * m
    for i in range(1, m):
        up = highs[i] - highs[i - 1]
        down = lows[i - 1] - lows[i]
        plus_dm[i] = up if (up > down and up > 0) else 0.0
        minus_dm[i] = down if (down > up and down > 0) else 0.0

    # Wilder sobre desde i=1
    tr_s = _wilder_smooth(tr[1:], n)
    p_s = _wilder_smooth(plus_dm[1:], n)
    m_s = _wilder_smooth(minus_dm[1:], n)

    dx: list[float] = []
    for j in range(len(tr_s)):
        if math.isnan(tr_s[j]) or tr_s[j] == 0:
            dx.append(float("nan"))
            continue
        pdi = 100.0 * p_s[j] / tr_s[j]
        mdi = 100.0 * m_s[j] / tr_s[j]
        idx = j + 1
        pdi_out[idx] = pdi
        mdi_out[idx] = mdi
        denom = pdi + mdi
        dx.append(100.0 * abs(pdi - mdi) / denom if denom else 0.0)

    # Primer ADX: media de los primeros n DX válidos
    # dx[0] corresponde a i=1+n-1 = n ; ADX(1er valor) en i = 2n
    start = None
    for j, v in enumerate(dx):
        if not math.isnan(v):
            start = j
            break
    if start is None or len(dx) - start < n:
        return {"adx": adx_out, "plus_di": pdi_out, "minus_di": mdi_out}
    window = [v for v in dx[start:start + n] if not math.isnan(v)]
    if len(window) < n:
        return {"adx": adx_out, "plus_di": pdi_out, "minus_di": mdi_out}
    prev = sum(window) / n
    adx_out[start + n] = prev
    for j in range(start + n, len(dx)):
        v = dx[j]
        if math.isnan(v):
            continue
        prev = (prev * (n - 1) + v) / n
        adx_out[j + 1] = prev
    return {"adx": adx_out, "plus_di": pdi_out, "minus_di": mdi_out}


def bollinger(closes: Sequence[float], n: int = 20, k: float = 2.0):
    """Devuelve (mid, upper, lower) con la misma longitud."""
    m = len(closes)
    mid = [float("nan")] * m
    up = [float("nan")] * m
    lo = [float("nan")] * m
    for i in range(n - 1, m):
        w = closes[i - n + 1:i + 1]
        mu = sum(w) / n
        var = sum((x - mu) ** 2 for x in w) / n
        sd = math.sqrt(var)
        mid[i], up[i], lo[i] = mu, mu + k * sd, mu - k * sd
    return mid, up, lo


# ---------------------------------------------------------------------------
# Observación: régimen + estado discreto
# ---------------------------------------------------------------------------
@dataclass
class Observation:
    state: int
    regime: str
    detail: dict = field(default_factory=dict)


def _rank_last(series: Sequence[float], lookback: int = 100) -> float:
    """Percentil (0..100) del último valor válido dentro de la ventana."""
    vals = [v for v in series[-lookback:] if not math.isnan(v)]
    if len(vals) < 2:
        return 50.0
    last = vals[-1]
    below = sum(1 for v in vals[:-1] if v <= last)
    return 100.0 * below / (len(vals) - 1)


def observe(highs: Sequence[float], lows: Sequence[float],
            closes: Sequence[float], *, lookback: int = 100) -> Observation:
    """Clasifica el régimen y codifica el estado 0..99.

    Requiere al menos ~60 velas cerradas (idealmente 150+ para el percentil
    de volatilidad). Lanza ValueError si no hay datos suficientes para ADX/RSI.
    """
    if not (len(highs) == len(lows) == len(closes)) or len(closes) < 60:
        raise ValueError("se necesitan al menos 60 velas OHLC alineadas")

    a = atr(highs, lows, closes, 14)
    na = natr(highs, lows, closes, 14)
    d = adx_di(highs, lows, closes, 14)
    r = rsi(closes, 14)
    bmid, bup, blo = bollinger(closes, 20, 2.0)
    e_fast = ema(closes, 20)
    e_slow = ema(closes, 50)

    i = len(closes) - 1
    if math.isnan(a[i]) or math.isnan(d["adx"][i]) or math.isnan(r[i]) or math.isnan(bmid[i]):
        raise ValueError("indicadores aún sin calentar (hacen falta más velas)")

    close = closes[i]
    atr_v = a[i]
    adx_v = d["adx"][i]
    pdi = d["plus_di"][i] if not math.isnan(d["plus_di"][i]) else 0.0
    mdi = d["minus_di"][i] if not math.isnan(d["minus_di"][i]) else 0.0
    rsi_v = r[i]
    mid_v, up_v, lo_v = bmid[i], bup[i], blo[i]
    width = (up_v - lo_v) / mid_v if mid_v else 0.0

    atr_rank = _rank_last(na, lookback)
    width_rank = _rank_last(
        [(bup[j] - blo[j]) / bmid[j] if bmid[j] and not math.isnan(bmid[j]) else float("nan")
         for j in range(len(closes))], lookback)

    fast_v = e_fast[i]
    slow_v = e_slow[i]
    ma_up = (not math.isnan(fast_v) and not math.isnan(slow_v) and fast_v > slow_v)
    ma_down = (not math.isnan(fast_v) and not math.isnan(slow_v) and fast_v < slow_v)

    if atr_rank < 33.0:
        vol_level = "calm"
    elif atr_rank > 66.0:
        vol_level = "volatile"
    else:
        vol_level = "normal"

    # --- Clasificación del régimen (prioridad explícita) ---
    if atr_rank >= 90.0 and adx_v < 20.0 and width_rank >= 80.0:
        regime = "volatile_chaos"
    elif adx_v >= 25.0:
        if pdi > mdi and close > slow_v and ma_up:
            regime = f"bull_{vol_level}"
        elif mdi > pdi and close < slow_v and ma_down:
            regime = f"bear_{vol_level}"
        else:
            regime = "transition"          # ADX fuerte pero señales en conflicto
    elif adx_v < 20.0:
        if vol_level == "volatile":
            regime = "volatile_range"
        else:
            regime = "quiet_range"
    else:
        regime = "transition"              # 20 <= ADX < 25: zona gris

    # --- Codificación del estado 0..99: tendencia x volatilidad x momentum ---
    # Tendencia: 4 buckets a partir de DI y MAs (score -2..+2)
    di_score = max(-1.0, min(1.0, (pdi - mdi) / 25.0))
    ma_score = 0.0
    if not math.isnan(slow_v):
        ma_score += 0.5 if close > slow_v else -0.5
        if not math.isnan(fast_v):
            ma_score += 0.5 if ma_up else -0.5
    t_score = max(-2.0, min(2.0, di_score + ma_score))
    if t_score <= -1.0:
        t_bucket = 0          # bajista fuerte
    elif t_score < 0.0:
        t_bucket = 1          # bajista suave
    elif t_score < 1.0:
        t_bucket = 2          # alcista suave
    else:
        t_bucket = 3          # alcista fuerte

    # Volatilidad: 5 buckets por percentil de NATR
    v_bucket = max(0, min(4, int(atr_rank // 20)))

    # Momentum: 5 buckets con RSI (60%) y posición en Bandas de Bollinger (40%)
    pct_b = 0.5
    if up_v > lo_v:
        pct_b = max(0.0, min(1.0, (close - lo_v) / (up_v - lo_v)))
    mom_score = 0.6 * rsi_v + 0.4 * (pct_b * 100.0)
    m_bucket = max(0, min(4, int(mom_score // 20)))

    state = t_bucket * 25 + v_bucket * 5 + m_bucket
    detail = {
        "close": close, "atr": atr_v, "natr": na[i], "adx": adx_v,
        "plus_di": pdi, "minus_di": mdi, "rsi": rsi_v,
        "bb_width": width, "atr_rank": atr_rank, "width_rank": width_rank,
        "trend_bucket": t_bucket, "vol_bucket": v_bucket,
        "momentum_bucket": m_bucket,
    }
    return Observation(state=state, regime=regime, detail=detail)


# ---------------------------------------------------------------------------
# Recompensa
# ---------------------------------------------------------------------------
def trade_reward(pnl_pips: float, rr: float, *, loss_weight: float = 1.5,
                 quality_rr: float = 1.5, quality_bonus: float = 1.25) -> float:
    """Recompensa adaptativa del vídeo.

    - Ganancia: sqrt(pips) para suavizar extremos.
    - Pérdida: -sqrt(|pips|) * loss_weight (pesa más que la ganancia).
    - Si R:R > 1.5 y la operación cerró en verde, se multiplica por 1.25.
    """
    if pnl_pips >= 0:
        r = math.sqrt(pnl_pips)
        if rr > quality_rr:
            r *= quality_bonus
        return r
    return -math.sqrt(-pnl_pips) * loss_weight


# ---------------------------------------------------------------------------
# Auto-pausa
# ---------------------------------------------------------------------------
@dataclass
class RiskAlarm:
    name: str
    message: str
    value: float


class RiskGuard:
    """Tres alarmas: drawdown, win rate y profit factor.

    - drawdown_pct: fracción (0.10 = 10%) sobre `equity` si se aporta;
      si no se aporta equity, se usa `max_drawdown_pips` (opcional).
    - min_trades: número mínimo de operaciones antes de evaluar win rate/PF.
    """

    def __init__(self, *, drawdown_pct: float = 0.10,
                 max_drawdown_pips: float | None = None,
                 min_trades: int = 30, min_win_rate: float = 0.35,
                 min_profit_factor: float = 0.80) -> None:
        self.drawdown_pct = drawdown_pct
        self.max_drawdown_pips = max_drawdown_pips
        self.min_trades = min_trades
        self.min_win_rate = min_win_rate
        self.min_profit_factor = min_profit_factor
        self.reset()

    def reset(self, keep_stats: bool = False) -> None:
        self.paused = False
        self.alarm: RiskAlarm | None = None
        self.peak_equity: float | None = None
        self.cum_pips = 0.0
        self.peak_pips = 0.0
        self.max_dd_pips = 0.0
        if not keep_stats:
            self.trades = 0
            self.wins = 0
            self.gross_win = 0.0
            self.gross_loss = 0.0
            self.max_dd_pct = 0.0

    def update(self, pnl_pips: float, equity: float | None = None) -> RiskAlarm | None:
        self.trades += 1
        if pnl_pips >= 0:
            self.wins += 1
            self.gross_win += pnl_pips
        else:
            self.gross_loss += -pnl_pips
        self.cum_pips += pnl_pips
        self.peak_pips = max(self.peak_pips, self.cum_pips)
        self.max_dd_pips = max(self.max_dd_pips, self.peak_pips - self.cum_pips)

        # --- Alarma 1: drawdown ---
        dd_pct = None
        if equity is not None:
            if self.peak_equity is None or equity > self.peak_equity:
                self.peak_equity = equity
            if self.peak_equity and self.peak_equity > 0:
                dd_pct = (self.peak_equity - equity) / self.peak_equity
                self.max_dd_pct = max(self.max_dd_pct, dd_pct)
                if dd_pct > self.drawdown_pct:
                    return self._pause("drawdown", f"drawdown {dd_pct:.1%} > {self.drawdown_pct:.0%}", dd_pct)
        if self.max_drawdown_pips is not None and self.peak_pips - self.cum_pips > self.max_drawdown_pips:
            return self._pause("drawdown",
                               f"drawdown {self.peak_pips - self.cum_pips:.1f} pips > {self.max_drawdown_pips}",
                               self.peak_pips - self.cum_pips)

        if self.trades >= self.min_trades:
            # --- Alarma 2: win rate ---
            wr = self.wins / self.trades
            if wr < self.min_win_rate:
                return self._pause("win_rate", f"win rate {wr:.1%} < {self.min_win_rate:.0%}", wr)
            # --- Alarma 3: profit factor ---
            pf = (self.gross_win / self.gross_loss) if self.gross_loss > 0 else float("inf")
            if pf < self.min_profit_factor:
                return self._pause("profit_factor", f"profit factor {pf:.2f} < {self.min_profit_factor:.2f}", pf)
        return None

    def _pause(self, name: str, message: str, value: float) -> RiskAlarm:
        self.paused = True
        self.alarm = RiskAlarm(name, message, value)
        return self.alarm


# ---------------------------------------------------------------------------
# Persistencia binaria (.bin)
# ---------------------------------------------------------------------------
_FILE_MAGIC = b"QTB1"
_HEADER = "<4sI" + "d" * (N_STATES * N_ACTIONS) + "ddQ" + "BQQddddd"
_HEADER_SIZE = struct.calcsize(_HEADER)


# ---------------------------------------------------------------------------
# Agente
# ---------------------------------------------------------------------------
class QAgent:
    """Agente Q-Learning tabular (100 estados x 4 acciones) + riesgo."""

    def __init__(self, *, magic: int = 5501, alpha: float = 0.10,
                 gamma: float = 0.90, epsilon_start: float = 0.90,
                 epsilon_min: float = 0.05, epsilon_decay: float = 0.995,
                 loss_weight: float = 1.5, quality_rr: float = 1.5,
                 quality_bonus: float = 1.25,
                 risk: dict | None = None,
                 state_path: str | os.PathLike | None = None,
                 rng: random.Random | None = None) -> None:
        self.magic = int(magic) & 0xFFFFFFFF
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon_start
        self.epsilon_start = epsilon_start
        self.epsilon_min = epsilon_min
        self.epsilon_decay = epsilon_decay
        self.loss_weight = loss_weight
        self.quality_rr = quality_rr
        self.quality_bonus = quality_bonus
        self.q: list[list[float]] = [[0.0] * N_ACTIONS for _ in range(N_STATES)]
        self.episodes = 0
        self.cum_reward = 0.0
        self.guard = RiskGuard(**(risk or {}))
        self.state_path = Path(state_path) if state_path else Path(f"state/qtable_{self.magic}.bin")
        self.rng = rng or random.Random()

    # -- observación -------------------------------------------------------
    @staticmethod
    def observe(highs: Sequence[float], lows: Sequence[float],
                closes: Sequence[float], *, lookback: int = 100) -> Observation:
        return observe(highs, lows, closes, lookback=lookback)

    @staticmethod
    def regime_params(regime: str) -> dict[str, float]:
        try:
            return dict(REGIME_PARAMS[regime])
        except KeyError:
            raise ValueError(f"régimen desconocido: {regime}") from None

    # -- decisión ----------------------------------------------------------
    def decide(self, state: int, *, training: bool = True,
               allow_explore: bool = True,
               explore_actions: list[int] | None = None) -> int:
        """Devuelve 0..3. Si el bot está en auto-pausa, siempre HOLD.

        explore_actions: si se da una lista, la exploración epsilon solo elige
        entre esas acciones ([] = no explora y devuelve HOLD). Se usa para no
        abrir entradas aleatorias contra la tendencia.
        """
        if self.guard.paused:
            return HOLD
        if training and allow_explore and self.rng.random() < self.epsilon:
            if explore_actions is not None:
                if not explore_actions:
                    return HOLD
                return self.rng.choice(list(explore_actions))
            return self.rng.randrange(N_ACTIONS)
        row = self.q[state]
        best = max(range(N_ACTIONS), key=lambda a: row[a])
        return best

    def decay_epsilon(self) -> float:
        self.epsilon = max(self.epsilon_min, self.epsilon * self.epsilon_decay)
        return self.epsilon

    # -- aprendizaje -------------------------------------------------------
    def learn(self, state: int, action: int, reward: float,
              next_state: int | None = None, *, done: bool = False) -> float:
        """Actualiza Q[s,a] y acumula recompensa. Devuelve el nuevo valor Q."""
        row = self.q[state]
        future = 0.0 if (done or next_state is None) else max(self.q[next_state])
        new_val = row[action] + self.alpha * (reward + self.gamma * future - row[action])
        row[action] = new_val
        self.cum_reward += reward
        return new_val

    def record_result(self, pnl_pips: float, rr: float = 0.0,
                      equity: float | None = None, *, done: bool = True,
                      next_state: int | None = None, state: int | None = None,
                      action: int | None = None) -> float:
        """Cierra el ciclo de una operación: recompensa + aprendizaje + riesgo.

        Si se pasan `state` y `action`, aplica `learn` con la recompensa
        calculada; si no, solo devuelve la recompensa y actualiza el riesgo.
        """
        reward = trade_reward(pnl_pips, rr, loss_weight=self.loss_weight,
                              quality_rr=self.quality_rr,
                              quality_bonus=self.quality_bonus)
        if state is not None and action is not None:
            self.learn(state, action, reward, next_state, done=done)
        self.guard.update(pnl_pips, equity=equity)
        self.episodes += 1
        self.decay_epsilon()
        return reward

    def is_paused(self) -> bool:
        return self.guard.paused

    def pause_reason(self) -> str | None:
        return self.guard.alarm.message if self.guard.alarm else None

    def reset_pause(self, *, keep_stats: bool = False) -> None:
        self.guard.reset(keep_stats=keep_stats)

    # -- persistencia ------------------------------------------------------
    def to_bytes(self) -> bytes:
        flat = [v for row in self.q for v in row]
        return struct.pack(
            _HEADER, _FILE_MAGIC, self.magic, *flat,
            self.epsilon, self.cum_reward, self.episodes,
            int(self.guard.paused),
            self.guard.trades, self.guard.wins,
            self.guard.gross_win, self.guard.gross_loss,
            self.guard.max_dd_pct, self.guard.max_dd_pips,
            self.guard.cum_pips,
        )

    def save(self, path: str | os.PathLike | None = None) -> Path:
        p = Path(path) if path else self.state_path
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(p.suffix + ".tmp")
        tmp.write_bytes(self.to_bytes())
        os.replace(tmp, p)
        return p

    def load(self, path: str | os.PathLike | None = None) -> bool:
        """Carga el .bin. Devuelve True si cargó; False si no existe.

        Lanza ValueError si el archivo es de otro número mágico (no se mezclan
        cerebros entre bots) o si está corrupto.
        """
        p = Path(path) if path else self.state_path
        if not p.exists():
            return False
        raw = p.read_bytes()
        if len(raw) != _HEADER_SIZE:
            raise ValueError(f"archivo Q-Table corrupto (tamaño {len(raw)} != {_HEADER_SIZE})")
        vals = struct.unpack(_HEADER, raw)
        magic_file = vals[1]
        if magic_file != self.magic:
            raise ValueError(
                f"número mágico del .bin ({magic_file}) != agente ({self.magic}); "
                "usa otro archivo o cambia el magic")
        flat = vals[2:2 + N_STATES * N_ACTIONS]
        self.q = [list(flat[s * N_ACTIONS:(s + 1) * N_ACTIONS]) for s in range(N_STATES)]
        idx = 2 + N_STATES * N_ACTIONS
        self.epsilon = vals[idx]
        self.cum_reward = vals[idx + 1]
        self.episodes = int(vals[idx + 2])
        self.guard.paused = bool(vals[idx + 3])
        self.guard.trades = int(vals[idx + 4])
        self.guard.wins = int(vals[idx + 5])
        self.guard.gross_win = vals[idx + 6]
        self.guard.gross_loss = vals[idx + 7]
        self.guard.max_dd_pct = vals[idx + 8]
        self.guard.max_dd_pips = vals[idx + 9]
        self.guard.cum_pips = vals[idx + 10]
        return True
