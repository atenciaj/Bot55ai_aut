# BOT55AI · Revisión diaria 2026-12-20 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **971.28 USDT** · 28 operaciones cerradas · acierto 39.3% · PF **0.70** · PnL **-17.46 USDT** · DD máx 2.42%.
- Posición abierta: no · régimen quiet_range · estado 52 · ε 0.2173.
- Cambios: **ninguno** (ninguna variante superó al baseline en train y test).
- Backtest: 12959 velas 5m (2026-11-05 → 2026-12-19); corte train/test 2026-12-04T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=28, ganadas=11, acierto=39.3%, PF=0.70, PnL=-17.46, media=-0.624/op, DD=2.42%.
- **Exploración (q_action=0)**: n=8, PnL=-8.12, acierto=37.5%.
- **Aprendidas (q_action≠0)**: n=20, PnL=-9.34, acierto=40.0%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **20** entradas omitidas en el log.

### Por régimen (peor primero)
| Régimen | n | PnL | Acierto |
|---|---:|---:|---:|
| transition | 7 | -17.39 | 14.3% |
| bear_volatile | 5 | -11.96 | 20.0% |
| bull_normal | 2 | -7.08 | 0.0% |
| quiet_range | 2 | 0.94 | 50.0% |
| bull_calm | 1 | 1.39 | 100.0% |
| volatile_range | 4 | 1.84 | 50.0% |
| bull_volatile | 7 | 14.8 | 71.4% |

### Por lado / motivo
| Lado | n | PnL | Acierto | | Motivo | n | PnL | Acierto |
|---|---:|---:|---:|---|---|---:|---:|---:|
| SHORT | 13 | -36.67 | 7.7% | | stop_loss | 16 | -57.04 | 0.0% |
| LONG | 15 | 19.21 | 66.7% | | signal_close | 3 | 1.87 | 66.7% |
|  |  |  | % | | take_profit | 9 | 37.71 | 100.0% |

### Últimas operaciones
| Entrada (UTC) | Lado | Régimen | Estado | Entrada | Salida | PnL | Motivo | q_action |
|---|---|---|---:|---:|---:|---:|---|---:|
| 12-18 02:55 | SHORT | transition | 38 | 44,512.70 | 44,767.76 | -3.44 | stop_loss | -0.520 |
| 12-18 13:20 | SHORT | bear_volatile | 22 | 43,999.60 | 44,170.49 | -3.67 | stop_loss | -0.278 |
| 12-18 15:25 | LONG | bull_volatile | 98 | 45,192.90 | 44,841.55 | -3.28 | stop_loss | -0.285 |
| 12-18 15:45 | LONG | bull_volatile | 99 | 44,920.10 | 45,492.74 | 4.44 | take_profit | -0.528 |
| 12-18 16:35 | LONG | quiet_range | 89 | 45,489.10 | 46,111.47 | 4.49 | take_profit | -0.212 |
| 12-19 00:50 | LONG | bull_volatile | 93 | 46,085.50 | 46,318.01 | 4.10 | take_profit | 0.702 |
| 12-19 01:05 | LONG | bull_volatile | 99 | 46,288.40 | 46,693.85 | 4.33 | take_profit | 0.885 |
| 12-19 01:40 | LONG | bull_volatile | 92 | 47,031.90 | 46,711.25 | -3.38 | stop_loss | 0.000 |
| 12-19 18:10 | SHORT | transition | 47 | 46,695.70 | 46,873.61 | -3.71 | stop_loss | -0.746 |
| 12-19 21:25 | LONG | transition | 41 | 47,250.00 | 47,111.88 | -3.92 | stop_loss | 1.056 |

## 3. Q-Table viva
- Filas con memoria: 17/100 · celdas no nulas: 26 · ε=0.2173 · episodios=51.
- Filas más marcadas (HOLD, BUY, SELL, CLOSE):
  - estado 21: [0.0, -0.021, -0.96, 0.0]
  - estado 93: [0.0, 0.653, -0.188, 0.0]
  - estado 22: [0.0, -0.163, -0.635, 0.0]
  - estado 20: [0.0, -0.283, -0.537, 0.0]
  - estado 46: [0.0, -0.309, 0.417, 0.0]
  - estado 48: [0.0, -0.126, -0.313, 0.0]
  - estado 92: [0.0, 0.0, -0.31, 0.0]
  - estado 16: [0.0, 0.0, -0.283, 0.0]

## 4. Conjeturas automáticas
- Las entradas por exploración (q_action=0) acumulan -8.12 USDT en 8 ops: la exploración aleatoria está costando dinero; candidato: `explore_with_trend_only`.
- Las operaciones contra el régimen dominante acumulan -4.84 USDT en 3 ops; candidato: `block_countertrend`.
- Hay 20 entradas vetadas por comisiones (max_fee_r=0.35): si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.
- Peor régimen en vivo: transition (7 ops, -17.39 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 206 | 0.86 | -64.26 | 115 | 0.82 | -53.52 | 8.89% | 321 | -117.78 | BASE |
| explore_trend | 206 | 0.86 | -64.26 | 115 | 0.82 | -53.52 | 8.89% | 321 | -117.78 | no |
| block_countertrend | 206 | 0.86 | -64.26 | 115 | 0.82 | -53.52 | 8.89% | 321 | -117.78 | no |
| fee_0.35 | 206 | 0.86 | -64.26 | 115 | 0.82 | -53.52 | 8.89% | 321 | -117.78 | no |
| fee_0.50 | 269 | 0.76 | -164.52 | 135 | 0.84 | -52.88 | 9.02% | 404 | -217.40 | no |
| trend+block | 206 | 0.86 | -64.26 | 115 | 0.82 | -53.52 | 8.89% | 321 | -117.78 | no |
| trend+fee0.35 | 206 | 0.86 | -64.26 | 115 | 0.82 | -53.52 | 8.89% | 321 | -117.78 | no |
| block+fee0.35 | 206 | 0.86 | -64.26 | 115 | 0.82 | -53.52 | 8.89% | 321 | -117.78 | no |
| sl_0.85 | 193 | 0.84 | -68.73 | 108 | 0.86 | -39.49 | 10.99% | 301 | -108.23 | no |
| tp_0.85 | 212 | 0.71 | -127.80 | 128 | 0.98 | -6.57 | 7.08% | 340 | -134.38 | no |
| sl_1.15 | 204 | 0.78 | -99.00 | 130 | 0.71 | -96.16 | 13.58% | 334 | -195.16 | no |
| tp_1.15 | 190 | 0.72 | -130.06 | 115 | 0.77 | -67.90 | 9.83% | 305 | -197.96 | no |
| skip_bear_volatile | 106 | 0.76 | -77.58 | 110 | 0.73 | -91.02 | 10.95% | 216 | -168.60 | no |
| skip_bear_normal | 222 | 0.93 | -34.46 | 137 | 0.78 | -78.38 | 8.57% | 359 | -112.85 | no |
| skip_bull_volatile | 191 | 0.88 | -55.96 | 129 | 0.79 | -80.94 | 11.57% | 320 | -136.90 | no |
| skip_bad_all | 31 | 0.59 | -56.31 | 71 | 0.80 | -51.31 | 7.15% | 102 | -107.62 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {}
- Tests: OK — ['Ran 25 tests in 5.740s', '', 'OK']
- Git: sin commit · push NO 
- Reinicio: no requerido

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

