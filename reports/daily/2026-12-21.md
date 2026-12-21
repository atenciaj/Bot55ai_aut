# BOT55AI · Revisión diaria 2026-12-21 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **971.78 USDT** · 30 operaciones cerradas · acierto 40.0% · PF **0.73** · PnL **-16.96 USDT** · DD máx 2.42%.
- Posición abierta: no · régimen transition · estado 43 · ε 0.2151.
- Cambios: **ninguno** (ninguna variante superó al baseline en train y test).
- Backtest: 12959 velas 5m (2026-11-06 → 2026-12-20); corte train/test 2026-12-05T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=30, ganadas=12, acierto=40.0%, PF=0.73, PnL=-16.96, media=-0.565/op, DD=2.42%.
- **Exploración (q_action=0)**: n=8, PnL=-8.12, acierto=37.5%.
- **Aprendidas (q_action≠0)**: n=22, PnL=-8.84, acierto=40.9%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **38** entradas omitidas en el log.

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
- Hay 38 entradas vetadas por comisiones (max_fee_r=0.35): si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.
- Peor régimen en vivo: transition (7 ops, -17.39 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 220 | 1.03 | 13.50 | 118 | 0.61 | -130.67 | 14.21% | 338 | -117.17 | BASE |
| explore_trend | 220 | 1.03 | 13.50 | 118 | 0.61 | -130.67 | 14.21% | 338 | -117.17 | no |
| block_countertrend | 220 | 1.03 | 13.50 | 118 | 0.61 | -130.67 | 14.21% | 338 | -117.17 | no |
| fee_0.35 | 220 | 1.03 | 13.50 | 118 | 0.61 | -130.67 | 14.21% | 338 | -117.17 | no |
| fee_0.50 | 274 | 0.72 | -190.24 | 134 | 0.84 | -51.88 | 7.09% | 408 | -242.12 | no |
| trend+block | 220 | 1.03 | 13.50 | 118 | 0.61 | -130.67 | 14.21% | 338 | -117.17 | no |
| trend+fee0.35 | 220 | 1.03 | 13.50 | 118 | 0.61 | -130.67 | 14.21% | 338 | -117.17 | no |
| block+fee0.35 | 220 | 1.03 | 13.50 | 118 | 0.61 | -130.67 | 14.21% | 338 | -117.17 | no |
| sl_0.85 | 204 | 0.94 | -25.58 | 114 | 0.67 | -97.26 | 10.72% | 318 | -122.84 | no |
| tp_0.85 | 223 | 0.80 | -94.66 | 124 | 0.71 | -83.94 | 10.29% | 347 | -178.60 | no |
| sl_1.15 | 218 | 0.81 | -88.15 | 131 | 0.80 | -60.51 | 8.0% | 349 | -148.66 | no |
| tp_1.15 | 218 | 0.91 | -47.42 | 112 | 0.87 | -35.90 | 5.71% | 330 | -83.31 | no |
| skip_bear_volatile | 109 | 0.74 | -86.96 | 102 | 0.76 | -69.55 | 10.28% | 211 | -156.51 | no |
| skip_bull_volatile | 195 | 0.97 | -15.46 | 123 | 0.68 | -123.24 | 13.86% | 318 | -138.71 | no |
| skip_bad_all | 70 | 0.81 | -48.69 | 97 | 0.71 | -104.71 | 11.99% | 167 | -153.40 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {}
- Tests: OK — ['Ran 25 tests in 6.004s', '', 'OK']
- Git: sin commit · push NO 
- Reinicio: no requerido

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

