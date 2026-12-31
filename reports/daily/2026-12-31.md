# BOT55AI · Revisión diaria 2026-12-31 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **954.21 USDT** · 60 operaciones cerradas · acierto 40.0% · PF **0.73** · PnL **-34.53 USDT** · DD máx 3.54%.
- Posición abierta: no · régimen bull_volatile · estado 98 · ε 0.1851.
- **BOT EN AUTO-PAUSA** (sin motivo registrado): no abrirá entradas nuevas mientras exista `state/HALT` (Reanudar en el DESK). `state/HALT` desde 2026-12-29 00:01 UTC; última operación 2026-12-27 22:09 UTC. Las métricas vivas están congeladas y el A/B no acumula datos.
- Cambios: **ninguno** (ninguna variante superó al baseline en train y test).
- Backtest: 12959 velas 5m (2026-11-16 → 2026-12-30); corte train/test 2026-12-15T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=60, ganadas=24, acierto=40.0%, PF=0.73, PnL=-34.53, media=-0.575/op, DD=3.54%.
- **Exploración (q_action=0)**: n=10, PnL=-15.53, acierto=30.0%.
- **Aprendidas (q_action≠0)**: n=50, PnL=-19.00, acierto=42.0%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **0** entradas omitidas en el log.

### Por régimen (peor primero)
| Régimen | n | PnL | Acierto |
|---|---:|---:|---:|
| transition | 17 | -40.27 | 17.6% |
| bear_volatile | 12 | -21.97 | 25.0% |
| bull_normal | 3 | -2.96 | 33.3% |
| quiet_range | 3 | -2.59 | 33.3% |
| volatile_range | 5 | -1.77 | 40.0% |
| bull_calm | 1 | 1.39 | 100.0% |
| bull_volatile | 19 | 33.63 | 68.4% |

### Por lado / motivo
| Lado | n | PnL | Acierto | | Motivo | n | PnL | Acierto |
|---|---:|---:|---:|---|---|---:|---:|---:|
| SHORT | 24 | -62.85 | 12.5% | | stop_loss | 35 | -128.22 | 0.0% |
| LONG | 36 | 28.32 | 58.3% | | signal_close | 3 | 1.87 | 66.7% |
|  |  |  | % | | take_profit | 22 | 91.82 | 100.0% |

### Últimas operaciones
| Entrada (UTC) | Lado | Régimen | Estado | Entrada | Salida | PnL | Motivo | q_action |
|---|---|---|---:|---:|---:|---:|---|---:|
| 12-26 03:24 | SHORT | bear_volatile | 20 | 49,434.10 | 49,100.90 | 4.16 | take_profit | -0.531 |
| 12-26 04:00 | SHORT | transition | 53 | 49,000.00 | 49,229.39 | -3.57 | stop_loss | -0.724 |
| 12-26 22:30 | SHORT | bear_volatile | 22 | 49,119.30 | 49,261.12 | -3.95 | stop_loss | -0.961 |
| 12-27 09:19 | LONG | bull_volatile | 91 | 49,771.00 | 49,624.19 | -3.91 | stop_loss | 0.305 |
| 12-27 12:10 | LONG | bull_volatile | 97 | 49,947.00 | 49,789.96 | -3.83 | stop_loss | -0.021 |
| 12-27 12:25 | LONG | transition | 46 | 49,820.00 | 49,662.24 | -3.81 | stop_loss | 0.000 |
| 12-27 14:49 | LONG | bull_volatile | 94 | 49,927.70 | 50,279.35 | 4.12 | take_profit | -0.313 |
| 12-27 18:25 | LONG | transition | 51 | 50,189.80 | 50,022.82 | -3.76 | stop_loss | 0.373 |
| 12-27 21:25 | SHORT | bear_volatile | 21 | 49,468.00 | 49,657.00 | -3.64 | stop_loss | -0.935 |
| 12-27 21:40 | SHORT | bear_volatile | 17 | 49,509.30 | 49,717.00 | -3.56 | stop_loss | -1.162 |

## 3. Q-Table viva
- Filas con memoria: 18/100 · celdas no nulas: 28 · ε=0.1851 · episodios=83.
- Filas más marcadas (HOLD, BUY, SELL, CLOSE):
  - estado 21: [0.0, -0.021, -1.329, 0.0]
  - estado 20: [0.0, -0.283, -1.128, 0.0]
  - estado 22: [0.0, -0.163, -0.635, 0.0]
  - estado 72: [0.0, 0.438, 0.0, 0.0]
  - estado 48: [0.0, -0.126, -0.313, 0.0]
  - estado 92: [0.0, -0.285, -0.31, 0.0]
  - estado 46: [0.0, -0.309, -0.274, 0.0]
  - estado 97: [0.0, -0.293, 0.0, 0.0]

## 4. Conjeturas automáticas
- Las entradas por exploración (q_action=0) acumulan -15.53 USDT en 10 ops: la exploración aleatoria está costando dinero; candidato: `explore_with_trend_only`.
- Las operaciones contra el régimen dominante acumulan -4.84 USDT en 3 ops; candidato: `block_countertrend`.
- Bot en auto-pausa (HALT): las cifras vivas no cambian hasta reanudarlo; decidir en el DESK si se reanuda con la config nueva.
- Peor régimen en vivo: transition (17 ops, -40.27 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 69 | 0.89 | -15.31 | 68 | 0.99 | -1.59 | 3.47% | 137 | -16.90 | BASE |
| explore_trend | 69 | 0.89 | -15.31 | 68 | 0.99 | -1.59 | 3.47% | 137 | -16.90 | no |
| block_countertrend | 69 | 0.89 | -15.31 | 68 | 0.99 | -1.59 | 3.47% | 137 | -16.90 | no |
| fee_0.35 | 69 | 0.89 | -15.31 | 66 | 0.98 | -2.48 | 3.61% | 135 | -17.79 | no |
| fee_0.50 | 69 | 0.89 | -15.31 | 68 | 0.99 | -1.59 | 3.47% | 137 | -16.90 | no |
| trend+block | 69 | 0.89 | -15.31 | 68 | 0.99 | -1.59 | 3.47% | 137 | -16.90 | no |
| trend+fee0.35 | 69 | 0.89 | -15.31 | 66 | 0.98 | -2.48 | 3.61% | 135 | -17.79 | no |
| block+fee0.35 | 69 | 0.89 | -15.31 | 66 | 0.98 | -2.48 | 3.61% | 135 | -17.79 | no |
| long_only | 69 | 0.89 | -15.31 | 68 | 0.99 | -1.59 | 3.47% | 137 | -16.90 | no |
| short_only | 0 | — | 0.00 | 0 | — | 0.00 | 0.0% | 0 | 0.00 | no |
| no_skip | 355 | 0.81 | -178.72 | 130 | 0.82 | -59.37 | 7.98% | 485 | -238.09 | no |
| sl_0.85 | 78 | 0.83 | -29.82 | 71 | 0.92 | -13.00 | 2.76% | 149 | -42.81 | no |
| tp_0.85 | 81 | 0.81 | -31.07 | 69 | 0.90 | -12.29 | 3.26% | 150 | -43.36 | no |
| sl_1.15 | 64 | 0.90 | -12.27 | 64 | 0.81 | -24.02 | 3.74% | 128 | -36.29 | no |
| tp_1.15 | 61 | 0.87 | -17.72 | 57 | 1.06 | 7.40 | 2.74% | 118 | -10.32 | no |
| skip_bull_volatile | 0 | — | 0.00 | 0 | — | 0.00 | 0.0% | 0 | 0.00 | no |
| skip_bad_all | 0 | — | 0.00 | 0 | — | 0.00 | 0.0% | 0 | 0.00 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {}
- Tests: OK — ['Ran 37 tests in 5.884s', '', 'OK']
- Git: sin cambios de config/código que commitear; este informe se commitea y se pushea a continuación (ver `git log -1` y el remoto).
- Reinicio: no requerido

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

