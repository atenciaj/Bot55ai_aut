# BOT55AI · Revisión diaria 2026-12-24 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **971.78 USDT** · 30 operaciones cerradas · acierto 40.0% · PF **0.73** · PnL **-16.96 USDT** · DD máx 2.42%.
- Posición abierta: no · régimen quiet_range · estado 52 · ε 0.2151.
- Cambios: **ninguno** (ninguna variante superó al baseline en train y test).
- Backtest: 12959 velas 5m (2026-11-09 → 2026-12-23); corte train/test 2026-12-08T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=30, ganadas=12, acierto=40.0%, PF=0.73, PnL=-16.96, media=-0.565/op, DD=2.42%.
- **Exploración (q_action=0)**: n=8, PnL=-8.12, acierto=37.5%.
- **Aprendidas (q_action≠0)**: n=22, PnL=-8.84, acierto=40.9%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **8** entradas omitidas en el log.

### Por régimen (peor primero)
| Régimen | n | PnL | Acierto |
|---|---:|---:|---:|
| transition | 7 | -17.39 | 14.3% |
| bear_volatile | 7 | -11.46 | 28.6% |
| bull_normal | 2 | -7.08 | 0.0% |
| quiet_range | 2 | 0.94 | 50.0% |
| bull_calm | 1 | 1.39 | 100.0% |
| volatile_range | 4 | 1.84 | 50.0% |
| bull_volatile | 7 | 14.8 | 71.4% |

### Por lado / motivo
| Lado | n | PnL | Acierto | | Motivo | n | PnL | Acierto |
|---|---:|---:|---:|---|---|---:|---:|---:|
| SHORT | 15 | -36.17 | 13.3% | | stop_loss | 17 | -60.63 | 0.0% |
| LONG | 15 | 19.21 | 66.7% | | signal_close | 3 | 1.87 | 66.7% |
|  |  |  | % | | take_profit | 10 | 41.79 | 100.0% |

### Últimas operaciones
| Entrada (UTC) | Lado | Régimen | Estado | Entrada | Salida | PnL | Motivo | q_action |
|---|---|---|---:|---:|---:|---:|---|---:|
| 12-18 15:25 | LONG | bull_volatile | 98 | 45,192.90 | 44,841.55 | -3.28 | stop_loss | -0.285 |
| 12-18 15:45 | LONG | bull_volatile | 99 | 44,920.10 | 45,492.74 | 4.44 | take_profit | -0.528 |
| 12-18 16:35 | LONG | quiet_range | 89 | 45,489.10 | 46,111.47 | 4.49 | take_profit | -0.212 |
| 12-19 00:50 | LONG | bull_volatile | 93 | 46,085.50 | 46,318.01 | 4.10 | take_profit | 0.702 |
| 12-19 01:05 | LONG | bull_volatile | 99 | 46,288.40 | 46,693.85 | 4.33 | take_profit | 0.885 |
| 12-19 01:40 | LONG | bull_volatile | 92 | 47,031.90 | 46,711.25 | -3.38 | stop_loss | 0.000 |
| 12-19 18:10 | SHORT | transition | 47 | 46,695.70 | 46,873.61 | -3.71 | stop_loss | -0.746 |
| 12-19 21:25 | LONG | transition | 41 | 47,250.00 | 47,111.88 | -3.92 | stop_loss | 1.056 |
| 12-20 03:05 | SHORT | bear_volatile | 20 | 46,390.70 | 46,099.22 | 4.09 | take_profit | -0.537 |
| 12-20 03:20 | SHORT | bear_volatile | 22 | 46,306.80 | 46,512.36 | -3.59 | stop_loss | -0.231 |

## 3. Q-Table viva
- Filas con memoria: 17/100 · celdas no nulas: 26 · ε=0.2151 · episodios=53.
- Filas más marcadas (HOLD, BUY, SELL, CLOSE):
  - estado 21: [0.0, -0.021, -0.96, 0.0]
  - estado 93: [0.0, 0.653, -0.188, 0.0]
  - estado 22: [0.0, -0.163, -0.635, 0.0]
  - estado 20: [0.0, -0.283, -0.492, 0.0]
  - estado 46: [0.0, -0.309, 0.417, 0.0]
  - estado 48: [0.0, -0.126, -0.313, 0.0]
  - estado 92: [0.0, 0.0, -0.31, 0.0]
  - estado 16: [0.0, 0.0, -0.283, 0.0]

## 4. Conjeturas automáticas
- Las entradas por exploración (q_action=0) acumulan -8.12 USDT en 8 ops: la exploración aleatoria está costando dinero; candidato: `explore_with_trend_only`.
- Las operaciones contra el régimen dominante acumulan -4.84 USDT en 3 ops; candidato: `block_countertrend`.
- Hay 8 entradas vetadas por comisiones (max_fee_r=0.35): si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.
- Peor régimen en vivo: transition (7 ops, -17.39 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 261 | 0.97 | -17.21 | 99 | 0.83 | -38.32 | 4.88% | 360 | -55.53 | BASE |
| explore_trend | 261 | 0.97 | -17.21 | 99 | 0.83 | -38.32 | 4.88% | 360 | -55.53 | no |
| block_countertrend | 261 | 0.97 | -17.21 | 99 | 0.83 | -38.32 | 4.88% | 360 | -55.53 | no |
| fee_0.35 | 261 | 0.97 | -17.21 | 99 | 0.83 | -38.32 | 4.88% | 360 | -55.53 | no |
| fee_0.50 | 302 | 0.78 | -172.68 | 124 | 0.92 | -21.77 | 5.72% | 426 | -194.45 | no |
| trend+block | 261 | 0.97 | -17.21 | 99 | 0.83 | -38.32 | 4.88% | 360 | -55.53 | no |
| trend+fee0.35 | 261 | 0.97 | -17.21 | 99 | 0.83 | -38.32 | 4.88% | 360 | -55.53 | no |
| block+fee0.35 | 261 | 0.97 | -17.21 | 99 | 0.83 | -38.32 | 4.88% | 360 | -55.53 | no |
| no_skip | 270 | 0.79 | -138.18 | 114 | 0.75 | -62.39 | 7.62% | 384 | -200.57 | no |
| sl_0.85 | 237 | 0.94 | -33.40 | 96 | 0.41 | -153.75 | 15.81% | 333 | -187.16 | no |
| tp_0.85 | 260 | 0.82 | -100.64 | 101 | 0.77 | -45.88 | 6.29% | 361 | -146.52 | no |
| sl_1.15 | 259 | 0.81 | -112.32 | 108 | 0.78 | -48.95 | 6.13% | 367 | -161.27 | no |
| tp_1.15 | 240 | 1.00 | -0.97 | 104 | 0.70 | -83.11 | 9.21% | 344 | -84.09 | no |
| skip_bull_volatile | 214 | 0.87 | -68.55 | 70 | 0.56 | -82.51 | 8.64% | 284 | -151.06 | no |
| skip_bear_normal | 247 | 1.07 | 37.06 | 91 | 0.66 | -71.02 | 8.39% | 338 | -33.95 | no |
| skip_transition | 245 | 0.76 | -142.93 | 96 | 0.82 | -35.87 | 4.71% | 341 | -178.81 | no |
| skip_bad_all | 192 | 0.91 | -43.16 | 62 | 0.41 | -92.02 | 9.34% | 254 | -135.17 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {}
- Tests: OK — ['Ran 32 tests in 4.676s', '', 'OK']
- Git: sin commit · push NO 
- Reinicio: no requerido

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

