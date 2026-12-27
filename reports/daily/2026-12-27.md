# BOT55AI · Revisión diaria 2026-12-27 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **972.59 USDT** · 53 operaciones cerradas · acierto 43.4% · PF **0.85** · PnL **-16.14 USDT** · DD máx 2.42%.
- Posición abierta: no · régimen quiet_range · estado 43 · ε 0.1917.
- Cambio aplicado: **skip_bear_calm** — no abrir nuevas entradas en bear_calm sumado a los vetos activos [] (régimen negativo en train; se aplica solo si además mejora PF y PnL en train y test).
- Backtest: 12959 velas 5m (2026-11-12 → 2026-12-26); corte train/test 2026-12-11T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=53, ganadas=23, acierto=43.4%, PF=0.85, PnL=-16.14, media=-0.305/op, DD=2.42%.
- **Exploración (q_action=0)**: n=9, PnL=-11.73, acierto=33.3%.
- **Aprendidas (q_action≠0)**: n=44, PnL=-4.42, acierto=45.5%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **4** entradas omitidas en el log.

### Por régimen (peor primero)
| Régimen | n | PnL | Acierto |
|---|---:|---:|---:|
| transition | 15 | -32.7 | 20.0% |
| bear_volatile | 10 | -14.77 | 30.0% |
| bull_normal | 3 | -2.96 | 33.3% |
| quiet_range | 3 | -2.59 | 33.3% |
| volatile_range | 5 | -1.77 | 40.0% |
| bull_calm | 1 | 1.39 | 100.0% |
| bull_volatile | 16 | 37.25 | 75.0% |

### Por lado / motivo
| Lado | n | PnL | Acierto | | Motivo | n | PnL | Acierto |
|---|---:|---:|---:|---|---|---:|---:|---:|
| SHORT | 22 | -55.65 | 13.6% | | stop_loss | 29 | -105.71 | 0.0% |
| LONG | 31 | 39.5 | 64.5% | | signal_close | 3 | 1.87 | 66.7% |
|  |  |  | % | | take_profit | 21 | 87.7 | 100.0% |

### Últimas operaciones
| Entrada (UTC) | Lado | Régimen | Estado | Entrada | Salida | PnL | Motivo | q_action |
|---|---|---|---:|---:|---:|---:|---|---:|
| 12-25 09:55 | LONG | bull_volatile | 93 | 50,198.00 | 50,589.89 | 4.29 | take_profit | 0.866 |
| 12-25 10:34 | LONG | bull_volatile | 92 | 50,517.30 | 50,281.03 | -3.60 | stop_loss | 0.462 |
| 12-25 11:24 | LONG | volatile_range | 16 | 50,249.70 | 50,022.90 | -3.61 | stop_loss | 0.000 |
| 12-25 13:30 | SHORT | bear_volatile | 21 | 49,561.00 | 49,815.91 | -3.52 | stop_loss | -0.492 |
| 12-25 22:00 | LONG | bull_volatile | 99 | 49,794.90 | 50,129.16 | 4.16 | take_profit | 0.132 |
| 12-25 22:14 | LONG | bull_volatile | 97 | 50,097.80 | 49,853.33 | -3.55 | stop_loss | 1.039 |
| 12-25 23:04 | LONG | quiet_range | 36 | 49,992.60 | 49,741.36 | -3.52 | stop_loss | 0.652 |
| 12-26 03:24 | SHORT | bear_volatile | 20 | 49,434.10 | 49,100.90 | 4.16 | take_profit | -0.531 |
| 12-26 04:00 | SHORT | transition | 53 | 49,000.00 | 49,229.39 | -3.57 | stop_loss | -0.724 |
| 12-26 22:30 | SHORT | bear_volatile | 22 | 49,119.30 | 49,261.12 | -3.95 | stop_loss | -0.961 |

## 3. Q-Table viva
- Filas con memoria: 17/100 · celdas no nulas: 27 · ε=0.1917 · episodios=76.
- Filas más marcadas (HOLD, BUY, SELL, CLOSE):
  - estado 21: [0.0, -0.021, -1.162, 0.0]
  - estado 20: [0.0, -0.283, -0.935, 0.0]
  - estado 22: [0.0, -0.163, -0.635, 0.0]
  - estado 72: [0.0, 0.438, 0.0, 0.0]
  - estado 93: [0.0, 0.373, -0.188, 0.0]
  - estado 48: [0.0, -0.126, -0.313, 0.0]
  - estado 92: [0.0, -0.285, -0.31, 0.0]
  - estado 46: [0.0, -0.309, -0.274, 0.0]

## 4. Conjeturas automáticas
- Las entradas por exploración (q_action=0) acumulan -11.73 USDT en 9 ops: la exploración aleatoria está costando dinero; candidato: `explore_with_trend_only`.
- Las operaciones contra el régimen dominante acumulan -4.84 USDT en 3 ops; candidato: `block_countertrend`.
- Hay 4 entradas vetadas por comisiones (max_fee_r=0.35): si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.
- Peor régimen en vivo: transition (15 ops, -32.7 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 285 | 0.89 | -81.80 | 100 | 0.78 | -50.27 | 5.38% | 385 | -132.07 | BASE |
| explore_trend | 285 | 0.89 | -81.80 | 100 | 0.78 | -50.27 | 5.38% | 385 | -132.07 | no |
| block_countertrend | 285 | 0.89 | -81.80 | 100 | 0.78 | -50.27 | 5.38% | 385 | -132.07 | no |
| fee_0.35 | 285 | 0.89 | -81.80 | 100 | 0.78 | -50.27 | 5.38% | 385 | -132.07 | no |
| fee_0.50 | 346 | 0.72 | -258.76 | 138 | 0.71 | -88.65 | 9.41% | 484 | -347.41 | no |
| trend+block | 285 | 0.89 | -81.80 | 100 | 0.78 | -50.27 | 5.38% | 385 | -132.07 | no |
| trend+fee0.35 | 285 | 0.89 | -81.80 | 100 | 0.78 | -50.27 | 5.38% | 385 | -132.07 | no |
| block+fee0.35 | 285 | 0.89 | -81.80 | 100 | 0.78 | -50.27 | 5.38% | 385 | -132.07 | no |
| sl_0.85 | 281 | 0.83 | -128.76 | 104 | 0.79 | -49.70 | 8.86% | 385 | -178.46 | no |
| tp_0.85 | 313 | 0.88 | -85.87 | 100 | 0.98 | -4.72 | 4.34% | 413 | -90.59 | no |
| sl_1.15 | 307 | 0.85 | -115.29 | 107 | 0.77 | -56.12 | 7.0% | 414 | -171.41 | no |
| tp_1.15 | 256 | 0.88 | -78.38 | 100 | 0.72 | -70.91 | 8.93% | 356 | -149.29 | no |
| skip_bear_normal | 262 | 0.85 | -97.45 | 96 | 0.80 | -40.22 | 5.08% | 358 | -137.66 | no |
| skip_bull_volatile | 245 | 0.76 | -164.20 | 87 | 0.79 | -42.45 | 6.43% | 332 | -206.65 | no |
| skip_volatile_range | 282 | 0.86 | -101.91 | 101 | 0.92 | -17.59 | 3.78% | 383 | -119.50 | no |
| skip_transition | 282 | 0.90 | -67.98 | 98 | 0.67 | -78.76 | 10.06% | 380 | -146.74 | no |
| skip_bull_normal | 277 | 0.93 | -45.77 | 94 | 0.73 | -58.78 | 7.06% | 371 | -104.55 | no |
| skip_bull_calm | 282 | 0.87 | -88.51 | 92 | 0.71 | -62.52 | 7.22% | 374 | -151.03 | no |
| skip_bear_calm | 281 | 0.97 | -18.19 | 114 | 1.08 | 20.66 | 6.49% | 395 | 2.46 | PASA |
| skip_bad_all | 151 | 1.05 | 14.53 | 60 | 0.37 | -101.47 | 10.6% | 211 | -86.94 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {"ai": {"skip_regimes": ["bear_calm"]}}
- Tests: OK — ['Ran 32 tests in 4.865s', '', 'OK']
- Git: commit local OK · push OK 
- Reinicio: reiniciado

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

