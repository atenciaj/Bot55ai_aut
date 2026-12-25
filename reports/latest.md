# BOT55AI · Revisión diaria 2026-12-25 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **980.97 USDT** · 42 operaciones cerradas · acierto 45.2% · PF **0.91** · PnL **-7.77 USDT** · DD máx 2.42%.
- Posición abierta: no · régimen bull_calm · estado 82 · ε 0.2025.
- Cambio aplicado: **skip_transition** — no abrir nuevas entradas en transition sumado a los vetos activos ['bull_normal'] (régimen negativo en train; se aplica solo si además mejora PF y PnL en train y test).
- Backtest: 12959 velas 5m (2026-11-10 → 2026-12-24); corte train/test 2026-12-09T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=42, ganadas=19, acierto=45.2%, PF=0.91, PnL=-7.77, media=-0.185/op, DD=2.42%.
- **Exploración (q_action=0)**: n=8, PnL=-8.12, acierto=37.5%.
- **Aprendidas (q_action≠0)**: n=34, PnL=0.35, acierto=47.1%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **12** entradas omitidas en el log.

### Por régimen (peor primero)
| Régimen | n | PnL | Acierto |
|---|---:|---:|---:|
| transition | 14 | -29.13 | 21.4% |
| bear_volatile | 7 | -11.46 | 28.6% |
| bull_normal | 3 | -2.96 | 33.3% |
| quiet_range | 2 | 0.94 | 50.0% |
| bull_calm | 1 | 1.39 | 100.0% |
| volatile_range | 4 | 1.84 | 50.0% |
| bull_volatile | 11 | 31.61 | 81.8% |

### Por lado / motivo
| Lado | n | PnL | Acierto | | Motivo | n | PnL | Acierto |
|---|---:|---:|---:|---|---|---:|---:|---:|
| SHORT | 18 | -48.77 | 11.1% | | stop_loss | 22 | -80.39 | 0.0% |
| LONG | 24 | 41.0 | 70.8% | | signal_close | 3 | 1.87 | 66.7% |
|  |  |  | % | | take_profit | 17 | 70.75 | 100.0% |

### Últimas operaciones
| Entrada (UTC) | Lado | Régimen | Estado | Entrada | Salida | PnL | Motivo | q_action |
|---|---|---|---:|---:|---:|---:|---|---:|
| 12-24 08:39 | LONG | bull_normal | 88 | 48,118.80 | 48,419.80 | 4.11 | take_profit | 0.319 |
| 12-24 13:15 | LONG | transition | 46 | 48,522.50 | 48,354.75 | -3.80 | stop_loss | 0.839 |
| 12-24 14:35 | SHORT | transition | 46 | 48,239.30 | 48,377.60 | -4.63 | stop_loss | 0.417 |
| 12-24 14:40 | SHORT | transition | 72 | 48,346.90 | 48,489.58 | -4.57 | stop_loss | 0.052 |
| 12-24 14:45 | LONG | transition | 98 | 48,456.70 | 48,674.58 | 3.96 | take_profit | 0.210 |
| 12-24 14:50 | LONG | transition | 98 | 48,778.90 | 49,017.53 | 4.07 | take_profit | 0.541 |
| 12-24 14:54 | LONG | bull_volatile | 99 | 48,897.00 | 49,156.66 | 4.17 | take_profit | 0.689 |
| 12-24 15:20 | LONG | bull_volatile | 98 | 49,238.80 | 49,880.27 | 4.54 | take_profit | 0.875 |
| 12-24 16:19 | LONG | transition | 66 | 49,819.40 | 49,446.36 | -3.36 | stop_loss | 1.054 |
| 12-24 19:09 | SHORT | transition | 53 | 48,384.40 | 48,705.38 | -3.40 | stop_loss | -0.283 |

## 3. Q-Table viva
- Filas con memoria: 17/100 · celdas no nulas: 26 · ε=0.2025 · episodios=65.
- Filas más marcadas (HOLD, BUY, SELL, CLOSE):
  - estado 21: [0.0, -0.021, -0.96, 0.0]
  - estado 98: [0.0, 0.674, -0.158, 0.0]
  - estado 22: [0.0, -0.163, -0.635, 0.0]
  - estado 16: [0.0, 0.0, -0.531, 0.0]
  - estado 20: [0.0, -0.283, -0.492, 0.0]
  - estado 93: [0.0, 0.462, -0.188, 0.0]
  - estado 72: [0.0, 0.438, 0.0, 0.0]
  - estado 48: [0.0, -0.126, -0.313, 0.0]

## 4. Conjeturas automáticas
- Las entradas por exploración (q_action=0) acumulan -8.12 USDT en 8 ops: la exploración aleatoria está costando dinero; candidato: `explore_with_trend_only`.
- Las operaciones contra el régimen dominante acumulan -4.84 USDT en 3 ops; candidato: `block_countertrend`.
- Hay 12 entradas vetadas por comisiones (max_fee_r=0.35): si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.
- Peor régimen en vivo: transition (14 ops, -29.13 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 262 | 0.94 | -38.02 | 113 | 0.89 | -27.54 | 4.46% | 375 | -65.56 | BASE |
| explore_trend | 262 | 0.94 | -38.02 | 113 | 0.89 | -27.54 | 4.46% | 375 | -65.56 | no |
| block_countertrend | 262 | 0.94 | -38.02 | 113 | 0.89 | -27.54 | 4.46% | 375 | -65.56 | no |
| fee_0.35 | 262 | 0.94 | -38.02 | 113 | 0.89 | -27.54 | 4.46% | 375 | -65.56 | no |
| fee_0.50 | 313 | 0.78 | -177.09 | 120 | 0.72 | -78.94 | 10.47% | 433 | -256.04 | no |
| trend+block | 262 | 0.94 | -38.02 | 113 | 0.89 | -27.54 | 4.46% | 375 | -65.56 | no |
| trend+fee0.35 | 262 | 0.94 | -38.02 | 113 | 0.89 | -27.54 | 4.46% | 375 | -65.56 | no |
| block+fee0.35 | 262 | 0.94 | -38.02 | 113 | 0.89 | -27.54 | 4.46% | 375 | -65.56 | no |
| no_skip | 279 | 0.81 | -132.49 | 111 | 0.80 | -48.70 | 6.62% | 390 | -181.19 | no |
| sl_0.85 | 247 | 1.02 | 9.57 | 100 | 0.60 | -103.64 | 11.0% | 347 | -94.07 | no |
| tp_0.85 | 271 | 0.94 | -33.67 | 108 | 0.79 | -47.74 | 7.04% | 379 | -81.41 | no |
| sl_1.15 | 251 | 0.85 | -87.46 | 109 | 0.70 | -73.32 | 8.77% | 360 | -160.78 | no |
| tp_1.15 | 229 | 0.94 | -31.58 | 108 | 0.79 | -55.46 | 6.81% | 337 | -87.04 | no |
| skip_bull_volatile | 209 | 0.88 | -64.60 | 74 | 0.73 | -49.17 | 5.7% | 283 | -113.77 | no |
| skip_volatile_range | 259 | 0.95 | -32.75 | 105 | 0.88 | -28.20 | 5.91% | 364 | -60.95 | no |
| skip_bear_normal | 249 | 0.93 | -39.85 | 93 | 0.77 | -45.16 | 6.27% | 342 | -85.01 | no |
| skip_transition | 258 | 0.97 | -17.42 | 103 | 0.89 | -25.99 | 4.12% | 361 | -43.42 | PASA |
| skip_bull_calm | 241 | 0.91 | -48.11 | 92 | 0.81 | -40.26 | 5.08% | 333 | -88.38 | no |
| skip_bear_calm | 253 | 0.92 | -44.49 | 105 | 0.69 | -76.71 | 7.84% | 358 | -121.20 | no |
| skip_bad_all | 145 | 0.94 | -16.06 | 65 | 0.50 | -78.16 | 8.34% | 210 | -94.22 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {"ai": {"skip_regimes": ["bull_normal", "transition"]}}
- Tests: OK — ['Ran 32 tests in 4.735s', '', 'OK']
- Git: commit local OK · push OK 
- Reinicio: reiniciado

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

