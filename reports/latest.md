# BOT55AI · Revisión diaria 2026-12-26 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **979.47 USDT** · 49 operaciones cerradas · acierto 44.9% · PF **0.90** · PnL **-9.26 USDT** · DD máx 2.42%.
- Posición abierta: sí ({'side': 'LONG', 'qty': 0.011696, 'entry': 49992.6, 'sl': 49741.3606, 'tp': 50411.3324, 'entry_time': 1798239600000, 'entry_ts': 1798239889341, 'state': 98, 'action': 1, 'regime': 'bull_volatile', 'sl_mult': 1.5, 'tp_mult': 2.5}) · régimen quiet_range · estado 92 · ε 0.1956.
- Cambio aplicado: **no_skip** — quitar los vetos actuales ['bull_normal', 'transition'] (comprobar si siguen ayudando).
- Backtest: 12959 velas 5m (2026-11-11 → 2026-12-25); corte train/test 2026-12-10T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=49, ganadas=22, acierto=44.9%, PF=0.90, PnL=-9.26, media=-0.189/op, DD=2.42%.
- **Exploración (q_action=0)**: n=9, PnL=-11.73, acierto=33.3%.
- **Aprendidas (q_action≠0)**: n=40, PnL=2.46, acierto=47.5%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **3** entradas omitidas en el log.

### Por régimen (peor primero)
| Régimen | n | PnL | Acierto |
|---|---:|---:|---:|
| transition | 14 | -29.13 | 21.4% |
| bear_volatile | 8 | -14.98 | 25.0% |
| bull_normal | 3 | -2.96 | 33.3% |
| volatile_range | 5 | -1.77 | 40.0% |
| quiet_range | 2 | 0.94 | 50.0% |
| bull_calm | 1 | 1.39 | 100.0% |
| bull_volatile | 16 | 37.25 | 75.0% |

### Por lado / motivo
| Lado | n | PnL | Acierto | | Motivo | n | PnL | Acierto |
|---|---:|---:|---:|---|---|---:|---:|---:|
| SHORT | 19 | -52.29 | 10.5% | | stop_loss | 26 | -94.68 | 0.0% |
| LONG | 30 | 43.03 | 66.7% | | signal_close | 3 | 1.87 | 66.7% |
|  |  |  | % | | take_profit | 20 | 83.54 | 100.0% |

### Últimas operaciones
| Entrada (UTC) | Lado | Régimen | Estado | Entrada | Salida | PnL | Motivo | q_action |
|---|---|---|---:|---:|---:|---:|---|---:|
| 12-24 15:20 | LONG | bull_volatile | 98 | 49,238.80 | 49,880.27 | 4.54 | take_profit | 0.875 |
| 12-24 16:19 | LONG | transition | 66 | 49,819.40 | 49,446.36 | -3.36 | stop_loss | 1.054 |
| 12-24 19:09 | SHORT | transition | 53 | 48,384.40 | 48,705.38 | -3.40 | stop_loss | -0.283 |
| 12-25 08:00 | LONG | bull_volatile | 99 | 49,807.70 | 50,237.61 | 4.33 | take_profit | 0.673 |
| 12-25 09:55 | LONG | bull_volatile | 93 | 50,198.00 | 50,589.89 | 4.29 | take_profit | 0.866 |
| 12-25 10:34 | LONG | bull_volatile | 92 | 50,517.30 | 50,281.03 | -3.60 | stop_loss | 0.462 |
| 12-25 11:24 | LONG | volatile_range | 16 | 50,249.70 | 50,022.90 | -3.61 | stop_loss | 0.000 |
| 12-25 13:30 | SHORT | bear_volatile | 21 | 49,561.00 | 49,815.91 | -3.52 | stop_loss | -0.492 |
| 12-25 22:00 | LONG | bull_volatile | 99 | 49,794.90 | 50,129.16 | 4.16 | take_profit | 0.132 |
| 12-25 22:14 | LONG | bull_volatile | 97 | 50,097.80 | 49,853.33 | -3.55 | stop_loss | 1.039 |

## 3. Q-Table viva
- Filas con memoria: 17/100 · celdas no nulas: 27 · ε=0.1956 · episodios=72.
- Filas más marcadas (HOLD, BUY, SELL, CLOSE):
  - estado 21: [0.0, -0.021, -0.96, 0.0]
  - estado 20: [0.0, -0.283, -0.724, 0.0]
  - estado 98: [0.0, 0.652, -0.158, 0.0]
  - estado 22: [0.0, -0.163, -0.635, 0.0]
  - estado 16: [0.0, 0.0, -0.531, 0.0]
  - estado 72: [0.0, 0.438, 0.0, 0.0]
  - estado 93: [0.0, 0.373, -0.188, 0.0]
  - estado 48: [0.0, -0.126, -0.313, 0.0]

## 4. Conjeturas automáticas
- Las entradas por exploración (q_action=0) acumulan -11.73 USDT en 9 ops: la exploración aleatoria está costando dinero; candidato: `explore_with_trend_only`.
- Las operaciones contra el régimen dominante acumulan -4.84 USDT en 3 ops; candidato: `block_countertrend`.
- Hay 3 entradas vetadas por comisiones (max_fee_r=0.35): si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.
- Peor régimen en vivo: transition (14 ops, -29.13 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 273 | 0.87 | -86.56 | 105 | 0.68 | -74.38 | 8.19% | 378 | -160.94 | BASE |
| explore_trend | 273 | 0.87 | -86.56 | 105 | 0.68 | -74.38 | 8.19% | 378 | -160.94 | no |
| block_countertrend | 273 | 0.87 | -86.56 | 105 | 0.68 | -74.38 | 8.19% | 378 | -160.94 | no |
| fee_0.35 | 273 | 0.87 | -86.56 | 105 | 0.68 | -74.38 | 8.19% | 378 | -160.94 | no |
| fee_0.50 | 324 | 0.81 | -152.39 | 106 | 0.66 | -89.61 | 9.5% | 430 | -241.99 | no |
| trend+block | 273 | 0.87 | -86.56 | 105 | 0.68 | -74.38 | 8.19% | 378 | -160.94 | no |
| trend+fee0.35 | 273 | 0.87 | -86.56 | 105 | 0.68 | -74.38 | 8.19% | 378 | -160.94 | no |
| block+fee0.35 | 273 | 0.87 | -86.56 | 105 | 0.68 | -74.38 | 8.19% | 378 | -160.94 | no |
| no_skip | 284 | 0.88 | -80.66 | 97 | 0.82 | -40.20 | 5.83% | 381 | -120.86 | PASA |
| sl_0.85 | 241 | 0.99 | -7.01 | 97 | 0.57 | -107.08 | 10.71% | 338 | -114.09 | no |
| tp_0.85 | 278 | 0.90 | -63.90 | 97 | 0.64 | -80.48 | 8.66% | 375 | -144.38 | no |
| sl_1.15 | 255 | 0.89 | -66.64 | 102 | 0.67 | -75.61 | 8.71% | 357 | -142.25 | no |
| tp_1.15 | 232 | 0.88 | -75.22 | 102 | 0.67 | -79.63 | 8.1% | 334 | -154.85 | no |
| skip_bull_volatile | 217 | 0.89 | -64.98 | 73 | 0.76 | -40.72 | 5.67% | 290 | -105.70 | PASA |
| skip_bear_volatile | 143 | 0.85 | -64.57 | 76 | 0.94 | -10.62 | 3.26% | 219 | -75.19 | no |
| skip_bear_normal | 255 | 0.99 | -7.50 | 102 | 0.65 | -79.24 | 8.74% | 357 | -86.74 | no |
| skip_volatile_range | 257 | 0.99 | -6.36 | 98 | 0.71 | -63.74 | 8.88% | 355 | -70.10 | PASA |
| skip_bull_calm | 244 | 0.86 | -75.42 | 93 | 0.62 | -79.57 | 7.96% | 337 | -154.98 | no |
| skip_bear_calm | 251 | 0.86 | -82.42 | 105 | 0.84 | -34.67 | 5.2% | 356 | -117.09 | no |
| skip_quiet_range | 254 | 0.89 | -66.65 | 100 | 0.79 | -44.01 | 5.14% | 354 | -110.66 | PASA |
| skip_bad_all | 0 | — | 0.00 | 0 | — | 0.00 | 0.0% | 0 | 0.00 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {"ai": {"skip_regimes": []}}
- Tests: OK — ['Ran 32 tests in 4.712s', '', 'OK']
- Git: commit local OK · push OK 
- Reinicio: diferido: posición abierta; state/PENDING_RESTART creado

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

