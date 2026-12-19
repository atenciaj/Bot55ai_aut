# BOT55AI · Revisión diaria 2026-12-19 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **973.86 USDT** · 23 operaciones cerradas · acierto 39.1% · PF **0.69** · PnL **-14.87 USDT** · DD máx 2.42%.
- Posición abierta: no · régimen quiet_range · estado 77 · ε 0.2228.
- Cambio aplicado: **skip_bull_normal** — no abrir nuevas entradas en bull_normal (negativo en train).
- Backtest: 12959 velas 5m (2026-11-04 → 2026-12-18); corte train/test 2026-12-03T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=23, ganadas=9, acierto=39.1%, PF=0.69, PnL=-14.87, media=-0.647/op, DD=2.42%.
- **Exploración (q_action=0)**: n=7, PnL=-4.74, acierto=42.9%.
- **Aprendidas (q_action≠0)**: n=16, PnL=-10.14, acierto=37.5%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **6** entradas omitidas en el log.

### Por régimen (peor primero)
| Régimen | n | PnL | Acierto |
|---|---:|---:|---:|
| bear_volatile | 5 | -11.96 | 20.0% |
| transition | 5 | -9.76 | 20.0% |
| bull_normal | 2 | -7.08 | 0.0% |
| quiet_range | 2 | 0.94 | 50.0% |
| bull_calm | 1 | 1.39 | 100.0% |
| volatile_range | 4 | 1.84 | 50.0% |
| bull_volatile | 4 | 9.75 | 75.0% |

### Por lado / motivo
| Lado | n | PnL | Acierto | | Motivo | n | PnL | Acierto |
|---|---:|---:|---:|---|---|---:|---:|---:|
| SHORT | 12 | -32.96 | 8.3% | | stop_loss | 13 | -46.03 | 0.0% |
| LONG | 11 | 18.08 | 72.7% | | signal_close | 3 | 1.87 | 66.7% |
|  |  |  | % | | take_profit | 7 | 29.28 | 100.0% |

### Últimas operaciones
| Entrada (UTC) | Lado | Régimen | Estado | Entrada | Salida | PnL | Motivo | q_action |
|---|---|---|---:|---:|---:|---:|---|---:|
| 12-17 16:55 | LONG | transition | 99 | 45,776.00 | 46,020.03 | 3.00 | take_profit | 0.587 |
| 12-17 17:15 | SHORT | bull_normal | 93 | 46,111.20 | 46,386.36 | -3.47 | stop_loss | 0.000 |
| 12-18 00:00 | SHORT | bear_volatile | 21 | 44,820.20 | 45,076.31 | -3.48 | stop_loss | -0.267 |
| 12-18 00:10 | SHORT | bear_volatile | 22 | 45,157.80 | 45,426.54 | -3.44 | stop_loss | -0.133 |
| 12-18 00:25 | SHORT | volatile_range | 43 | 45,208.90 | 45,486.27 | -3.42 | stop_loss | -0.398 |
| 12-18 02:55 | SHORT | transition | 38 | 44,512.70 | 44,767.76 | -3.44 | stop_loss | -0.520 |
| 12-18 13:20 | SHORT | bear_volatile | 22 | 43,999.60 | 44,170.49 | -3.67 | stop_loss | -0.278 |
| 12-18 15:25 | LONG | bull_volatile | 98 | 45,192.90 | 44,841.55 | -3.28 | stop_loss | -0.285 |
| 12-18 15:45 | LONG | bull_volatile | 99 | 44,920.10 | 45,492.74 | 4.44 | take_profit | -0.528 |
| 12-18 16:35 | LONG | quiet_range | 89 | 45,489.10 | 46,111.47 | 4.49 | take_profit | -0.212 |

## 3. Q-Table viva
- Filas con memoria: 17/100 · celdas no nulas: 25 · ε=0.2228 · episodios=46.
- Filas más marcadas (HOLD, BUY, SELL, CLOSE):
  - estado 21: [0.0, -0.021, -0.746, 0.0]
  - estado 93: [0.0, 0.702, -0.188, 0.0]
  - estado 22: [0.0, -0.163, -0.635, 0.0]
  - estado 20: [0.0, -0.283, -0.537, 0.0]
  - estado 46: [0.0, -0.309, 0.417, 0.0]
  - estado 48: [0.0, -0.126, -0.313, 0.0]
  - estado 92: [0.0, 0.0, -0.31, 0.0]
  - estado 16: [0.0, 0.0, -0.283, 0.0]

## 4. Conjeturas automáticas
- Las entradas por exploración (q_action=0) acumulan -4.74 USDT en 7 ops: la exploración aleatoria está costando dinero; candidato: `explore_with_trend_only`.
- Las operaciones contra el régimen dominante acumulan -4.84 USDT en 3 ops; candidato: `block_countertrend`.
- Hay 6 entradas vetadas por comisiones (max_fee_r=0.35): si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.
- Peor régimen en vivo: bear_volatile (5 ops, -11.96 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 205 | 0.79 | -97.23 | 153 | 0.74 | -99.34 | 10.49% | 358 | -196.57 | BASE |
| explore_trend | 205 | 0.79 | -97.23 | 153 | 0.74 | -99.34 | 10.49% | 358 | -196.57 | no |
| block_countertrend | 205 | 0.79 | -97.23 | 153 | 0.74 | -99.34 | 10.49% | 358 | -196.57 | no |
| fee_0.35 | 205 | 0.79 | -97.23 | 153 | 0.74 | -99.34 | 10.49% | 358 | -196.57 | no |
| fee_0.50 | 284 | 0.66 | -245.57 | 155 | 0.86 | -49.09 | 6.75% | 439 | -294.66 | no |
| trend+block | 205 | 0.79 | -97.23 | 153 | 0.74 | -99.34 | 10.49% | 358 | -196.57 | no |
| trend+fee0.35 | 205 | 0.79 | -97.23 | 153 | 0.74 | -99.34 | 10.49% | 358 | -196.57 | no |
| block+fee0.35 | 205 | 0.79 | -97.23 | 153 | 0.74 | -99.34 | 10.49% | 358 | -196.57 | no |
| sl_0.85 | 196 | 0.86 | -64.48 | 139 | 0.79 | -79.45 | 11.68% | 335 | -143.92 | PASA |
| tp_0.85 | 204 | 0.77 | -99.33 | 169 | 0.76 | -98.80 | 10.77% | 373 | -198.13 | no |
| sl_1.15 | 225 | 0.82 | -90.12 | 140 | 0.76 | -85.84 | 8.97% | 365 | -175.96 | PASA |
| tp_1.15 | 198 | 0.89 | -53.48 | 159 | 0.84 | -71.59 | 8.85% | 357 | -125.06 | PASA |
| skip_bull_volatile | 177 | 0.94 | -26.91 | 135 | 0.71 | -121.96 | 14.05% | 312 | -148.87 | no |
| skip_bear_volatile | 100 | 0.77 | -64.92 | 119 | 0.64 | -132.60 | 16.33% | 219 | -197.53 | no |
| skip_volatile_range | 209 | 1.02 | 8.73 | 158 | 0.86 | -59.08 | 9.32% | 367 | -50.35 | PASA |
| skip_bull_normal | 192 | 0.90 | -40.83 | 151 | 0.87 | -49.64 | 11.48% | 343 | -90.47 | PASA |
| skip_bad_all | 29 | 0.64 | -43.67 | 73 | 0.62 | -109.43 | 12.41% | 102 | -153.10 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {"ai": {"skip_regimes": ["bull_normal"]}}
- Tests: OK — ['Ran 25 tests in 3.379s', '', 'OK']
- Git: commit local OK · push OK 
- Reinicio: reiniciado

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

