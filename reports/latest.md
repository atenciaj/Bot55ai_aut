# BOT55AI · Revisión diaria 2026-12-23 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **971.78 USDT** · 30 operaciones cerradas · acierto 40.0% · PF **0.73** · PnL **-16.96 USDT** · DD máx 2.42%.
- Posición abierta: no · régimen bull_volatile · estado 91 · ε 0.2151.
- **BOT EN AUTO-PAUSA** (sin motivo registrado): no abrirá entradas nuevas mientras exista `state/HALT` (Reanudar en el DESK). Las métricas vivas están congeladas y el A/B no acumula datos.
- Cambio aplicado: **skip_bull_normal** — no abrir nuevas entradas en bull_normal (régimen negativo en train; se aplica solo si además mejora PF y PnL en train y test).
- Backtest: 12959 velas 5m (2026-11-08 → 2026-12-22); corte train/test 2026-12-07T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=30, ganadas=12, acierto=40.0%, PF=0.73, PnL=-16.96, media=-0.565/op, DD=2.42%.
- **Exploración (q_action=0)**: n=8, PnL=-8.12, acierto=37.5%.
- **Aprendidas (q_action≠0)**: n=22, PnL=-8.84, acierto=40.9%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **0** entradas omitidas en el log.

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
- Bot en auto-pausa (HALT): las cifras vivas no cambian hasta reanudarlo; decidir en el DESK si se reanuda con la config nueva.
- Peor régimen en vivo: transition (7 ops, -17.39 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 250 | 0.81 | -113.26 | 104 | 0.54 | -117.79 | 13.15% | 354 | -231.05 | BASE |
| explore_trend | 250 | 0.81 | -113.26 | 104 | 0.54 | -117.79 | 13.15% | 354 | -231.05 | no |
| block_countertrend | 250 | 0.81 | -113.26 | 104 | 0.54 | -117.79 | 13.15% | 354 | -231.05 | no |
| fee_0.35 | 250 | 0.81 | -113.26 | 104 | 0.54 | -117.79 | 13.15% | 354 | -231.05 | no |
| fee_0.50 | 306 | 0.62 | -297.65 | 129 | 0.90 | -24.03 | 4.1% | 435 | -321.68 | no |
| trend+block | 250 | 0.81 | -113.26 | 104 | 0.54 | -117.79 | 13.15% | 354 | -231.05 | no |
| trend+fee0.35 | 250 | 0.81 | -113.26 | 104 | 0.54 | -117.79 | 13.15% | 354 | -231.05 | no |
| block+fee0.35 | 250 | 0.81 | -113.26 | 104 | 0.54 | -117.79 | 13.15% | 354 | -231.05 | no |
| no_skip | 266 | 0.79 | -136.69 | 116 | 0.69 | -76.46 | 8.57% | 382 | -213.15 | no |
| sl_0.85 | 242 | 0.75 | -154.78 | 100 | 0.63 | -86.24 | 10.85% | 342 | -241.02 | no |
| tp_0.85 | 269 | 0.78 | -131.10 | 113 | 0.72 | -63.96 | 7.31% | 382 | -195.06 | no |
| sl_1.15 | 250 | 0.74 | -148.00 | 117 | 0.85 | -36.35 | 6.13% | 367 | -184.34 | no |
| tp_1.15 | 220 | 0.94 | -32.57 | 121 | 0.69 | -97.59 | 10.67% | 341 | -130.16 | PASA |
| skip_bear_volatile | 147 | 0.70 | -138.35 | 82 | 1.15 | 26.43 | 3.16% | 229 | -111.91 | no |
| skip_bull_volatile | 232 | 0.86 | -84.21 | 94 | 0.60 | -99.25 | 11.65% | 326 | -183.46 | PASA |
| skip_bear_normal | 254 | 0.76 | -149.39 | 118 | 0.89 | -25.43 | 4.85% | 372 | -174.82 | no |
| skip_bull_normal | 243 | 0.99 | -6.61 | 113 | 0.89 | -28.40 | 4.77% | 356 | -35.01 | PASA |
| skip_transition | 259 | 0.83 | -112.10 | 115 | 0.76 | -62.59 | 8.1% | 374 | -174.69 | PASA |
| skip_bear_calm | 260 | 0.84 | -99.55 | 117 | 0.76 | -60.63 | 7.02% | 377 | -160.18 | PASA |
| skip_bad_all | 26 | 0.64 | -45.09 | 5 | 0.49 | -12.98 | 2.53% | 31 | -58.07 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {"ai": {"skip_regimes": ["bull_normal"]}}
- Tests: OK — ['Ran 29 tests in 4.884s', '', 'OK']
- Git: commit local OK · push OK 
- Reinicio: reiniciado

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

