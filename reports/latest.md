# BOT55AI · Revisión diaria 2026-12-28 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **954.21 USDT** · 60 operaciones cerradas · acierto 40.0% · PF **0.73** · PnL **-34.53 USDT** · DD máx 3.54%.
- Posición abierta: no · régimen bear_volatile · estado 21 · ε 0.1851.
- **BOT EN AUTO-PAUSA** (profit factor 0.74 < 0.80): no abrirá entradas nuevas mientras exista `state/HALT` (Reanudar en el DESK). Las métricas vivas están congeladas y el A/B no acumula datos.
- Cambio aplicado: **skip_bad_all** — no operar en ['bear_calm', 'bear_normal', 'bear_volatile', 'bull_calm', 'bull_normal', 'transition', 'volatile_range'] (regímenes negativos en train + vetos activos).
- Backtest: 12959 velas 5m (2026-11-13 → 2026-12-27); corte train/test 2026-12-12T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=60, ganadas=24, acierto=40.0%, PF=0.73, PnL=-34.53, media=-0.575/op, DD=3.54%.
- **Exploración (q_action=0)**: n=10, PnL=-15.53, acierto=30.0%.
- **Aprendidas (q_action≠0)**: n=50, PnL=-19.00, acierto=42.0%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **60** entradas omitidas en el log.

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
- Hay 60 entradas vetadas por comisiones (max_fee_r=0.35): si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.
- Bot en auto-pausa (HALT): las cifras vivas no cambian hasta reanudarlo; decidir en el DESK si se reanuda con la config nueva.
- Peor régimen en vivo: transition (17 ops, -40.27 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 266 | 0.80 | -129.84 | 119 | 0.94 | -15.07 | 5.83% | 385 | -144.91 | BASE |
| explore_trend | 266 | 0.80 | -129.84 | 119 | 0.94 | -15.07 | 5.83% | 385 | -144.91 | no |
| block_countertrend | 266 | 0.80 | -129.84 | 119 | 0.94 | -15.07 | 5.83% | 385 | -144.91 | no |
| fee_0.35 | 266 | 0.80 | -129.84 | 119 | 0.94 | -15.07 | 5.83% | 385 | -144.91 | no |
| fee_0.50 | 333 | 0.71 | -254.87 | 122 | 0.79 | -56.27 | 7.42% | 455 | -311.14 | no |
| trend+block | 266 | 0.80 | -129.84 | 119 | 0.94 | -15.07 | 5.83% | 385 | -144.91 | no |
| trend+fee0.35 | 266 | 0.80 | -129.84 | 119 | 0.94 | -15.07 | 5.83% | 385 | -144.91 | no |
| block+fee0.35 | 266 | 0.80 | -129.84 | 119 | 0.94 | -15.07 | 5.83% | 385 | -144.91 | no |
| no_skip | 278 | 0.79 | -149.82 | 111 | 0.94 | -13.97 | 4.95% | 389 | -163.79 | no |
| sl_0.85 | 252 | 0.74 | -161.80 | 100 | 1.04 | 9.29 | 3.08% | 352 | -152.51 | no |
| tp_0.85 | 288 | 0.88 | -77.12 | 113 | 0.72 | -72.42 | 9.55% | 401 | -149.54 | no |
| sl_1.15 | 261 | 0.65 | -225.42 | 128 | 0.90 | -22.84 | 5.45% | 389 | -248.27 | no |
| tp_1.15 | 236 | 0.76 | -151.14 | 107 | 0.94 | -14.60 | 4.07% | 343 | -165.74 | no |
| skip_bear_volatile | 154 | 0.74 | -121.44 | 87 | 1.07 | 14.59 | 2.78% | 241 | -106.86 | no |
| skip_bull_normal | 251 | 0.82 | -102.34 | 99 | 0.89 | -21.94 | 3.82% | 350 | -124.27 | no |
| skip_transition | 260 | 0.79 | -130.41 | 103 | 0.82 | -40.59 | 4.81% | 363 | -171.00 | no |
| skip_bear_normal | 234 | 0.95 | -26.48 | 106 | 0.71 | -73.71 | 8.11% | 340 | -100.19 | no |
| skip_bull_calm | 252 | 0.79 | -127.79 | 105 | 0.99 | -1.49 | 3.76% | 357 | -129.28 | no |
| skip_volatile_range | 259 | 0.86 | -91.25 | 109 | 0.98 | -4.96 | 4.74% | 368 | -96.21 | PASA |
| skip_bad_all | 71 | 1.02 | 2.89 | 58 | 1.06 | 7.30 | 2.62% | 129 | 10.19 | PASA |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {"ai": {"skip_regimes": ["bear_calm", "bear_normal", "bear_volatile", "bull_calm", "bull_normal", "transition", "volatile_range"]}}
- Tests: OK — ['Ran 32 tests in 4.448s', '', 'OK']
- Git: commit local OK · push OK 
- Reinicio: reiniciado

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.


## 8. Anexo · hipótesis de lado (SHORT vs LONG) verificada en backtest
- En vivo AUT: SHORT 24 ops −62.85 USDT (acierto 12.5%) vs LONG 36 ops +28.32 (58.3%).
- Se añadió la palanca `ai.block_sides` (default `[]`, sin efecto) al bot y al simulador, con variantes `long_only` (bloquea SHORT) y `short_only` (bloquea LONG) en el optimizador (+3 tests, 35 en verde).
- Dry-run sobre la config ya aplicada (skip_bad_all): base 129 ops, +10.19 USDT; `long_only` idéntico a base y `short_only` con 0 ops → con los 7 regímenes vetados el bot ya no abre ningún SHORT en la ventana, así que el sesgo de lado lo explica el veto de régimen. No se aplica nada.
- `fee_0.50` pasó la puerta en ese dry-run (test PF 1.12 vs 1.06, +14.42 vs +7.30) pero en train quedó idéntico al base y en la corrida de las 00:00 UTC del mismo día daba PF 0.71/0.79: se deja sin aplicar y se vigila mañana.
- Sin cambios de config; el bot sigue en auto-pausa (PF 0.74 < 0.80) hasta que se reanude en el DESK.
