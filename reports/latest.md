# BOT55AI · Revisión diaria 2026-12-17 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **985.65 USDT** · 15 operaciones cerradas · acierto 46.7% · PF **0.89** · PnL **-3.09 USDT** · DD máx 1.63%.
- Posición abierta: no · régimen quiet_range · estado 1 · ε 0.2319.
- Cambios: **ninguno** (ninguna variante superó al baseline en train y test).
- Backtest: 12959 velas 5m (2026-11-03 → 2026-12-17); corte train/test 2026-12-02T08:30 UTC.

## 2. Operaciones en vivo
- Totales: n=15, ganadas=7, acierto=46.7%, PF=0.89, PnL=-3.09, media=-0.206/op, DD=1.63%.
- **Exploración (q_action=0)**: n=7, PnL=-4.74, acierto=42.9%.
- **Aprendidas (q_action≠0)**: n=8, PnL=1.65, acierto=50.0%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **0** entradas omitidas en el log.

### Por régimen (peor primero)
| Régimen | n | PnL | Acierto |
|---|---:|---:|---:|
| bull_normal | 2 | -7.08 | 0.0% |
| transition | 4 | -6.32 | 25.0% |
| quiet_range | 1 | -3.55 | 0.0% |
| bear_volatile | 2 | -1.37 | 50.0% |
| bull_calm | 1 | 1.39 | 100.0% |
| volatile_range | 3 | 5.26 | 66.7% |
| bull_volatile | 2 | 8.58 | 100.0% |

### Por lado / motivo
| Lado | n | PnL | Acierto | | Motivo | n | PnL | Acierto |
|---|---:|---:|---:|---|---|---:|---:|---:|
| SHORT | 7 | -15.52 | 14.3% | | stop_loss | 7 | -25.31 | 0.0% |
| LONG | 8 | 12.43 | 75.0% | | signal_close | 3 | 1.87 | 66.7% |
|  |  |  | % | | take_profit | 5 | 20.35 | 100.0% |

### Últimas operaciones
| Entrada (UTC) | Lado | Régimen | Estado | Entrada | Salida | PnL | Motivo | q_action |
|---|---|---|---:|---:|---:|---:|---|---:|
| 12-16 16:49 | LONG | bear_volatile | 22 | 42,676.10 | 42,918.10 | 2.10 | signal_close | -0.184 |
| 12-16 17:59 | SHORT | volatile_range | 16 | 42,971.50 | 42,692.01 | 4.33 | take_profit | 0.000 |
| 12-16 18:39 | SHORT | quiet_range | 37 | 42,638.30 | 42,841.28 | -3.55 | stop_loss | 0.000 |
| 12-16 20:19 | LONG | bull_calm | 83 | 43,532.10 | 43,708.70 | 1.39 | signal_close | 0.000 |
| 12-17 01:10 | LONG | bull_volatile | 99 | 44,604.40 | 45,043.99 | 4.39 | take_profit | 0.118 |
| 12-17 11:00 | LONG | bull_volatile | 99 | 45,408.40 | 45,724.24 | 4.20 | take_profit | 0.368 |
| 12-17 11:25 | LONG | bull_normal | 91 | 45,769.80 | 45,563.70 | -3.61 | stop_loss | 0.000 |
| 12-17 15:45 | LONG | volatile_range | 93 | 45,512.10 | 45,837.80 | 4.43 | take_profit | 0.000 |
| 12-17 16:55 | LONG | transition | 99 | 45,776.00 | 46,020.03 | 3.00 | take_profit | 0.587 |
| 12-17 17:15 | SHORT | bull_normal | 93 | 46,111.20 | 46,386.36 | -3.47 | stop_loss | 0.000 |

## 3. Q-Table viva
- Filas con memoria: 17/100 · celdas no nulas: 25 · ε=0.2319 · episodios=38.
- Filas más marcadas (HOLD, BUY, SELL, CLOSE):
  - estado 93: [0.0, 0.702, -0.188, 0.0]
  - estado 46: [0.0, -0.309, 0.417, 0.0]
  - estado 48: [0.0, -0.126, -0.313, 0.0]
  - estado 92: [0.0, 0.0, -0.31, 0.0]
  - estado 98: [0.0, -0.285, -0.158, 0.0]
  - estado 16: [0.0, 0.0, -0.283, 0.0]
  - estado 20: [0.0, -0.283, -0.278, 0.0]
  - estado 99: [0.0, 0.0, -0.279, 0.0]

## 4. Conjeturas automáticas
- Las entradas por exploración (q_action=0) acumulan -4.74 USDT en 7 ops: la exploración aleatoria está costando dinero; candidato: `explore_with_trend_only`.
- Las operaciones contra el régimen dominante acumulan -4.84 USDT en 3 ops; candidato: `block_countertrend`.
- Peor régimen en vivo: bull_normal (2 ops, -7.08 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 212 | 0.92 | -38.77 | 153 | 0.76 | -100.19 | 13.91% | 365 | -138.96 | BASE |
| explore_trend | 212 | 0.92 | -38.77 | 153 | 0.76 | -100.19 | 13.91% | 365 | -138.96 | no |
| block_countertrend | 212 | 0.92 | -38.77 | 153 | 0.76 | -100.19 | 13.91% | 365 | -138.96 | no |
| fee_0.35 | 212 | 0.92 | -38.77 | 153 | 0.76 | -100.19 | 13.91% | 365 | -138.96 | no |
| fee_0.50 | 276 | 0.67 | -236.94 | 147 | 0.78 | -73.75 | 9.71% | 423 | -310.68 | no |
| trend+block | 212 | 0.92 | -38.77 | 153 | 0.76 | -100.19 | 13.91% | 365 | -138.96 | no |
| trend+fee0.35 | 212 | 0.92 | -38.77 | 153 | 0.76 | -100.19 | 13.91% | 365 | -138.96 | no |
| block+fee0.35 | 212 | 0.92 | -38.77 | 153 | 0.76 | -100.19 | 13.91% | 365 | -138.96 | no |
| sl_0.85 | 193 | 0.85 | -65.99 | 139 | 0.69 | -117.34 | 15.35% | 332 | -183.33 | no |
| tp_0.85 | 216 | 0.77 | -106.83 | 161 | 0.86 | -50.91 | 9.11% | 377 | -157.74 | no |
| sl_1.15 | 211 | 0.90 | -45.94 | 155 | 0.95 | -17.62 | 7.35% | 366 | -63.57 | no |
| tp_1.15 | 189 | 0.85 | -68.97 | 141 | 0.80 | -82.54 | 11.24% | 330 | -151.51 | no |
| skip_bear_volatile | 102 | 0.79 | -60.01 | 123 | 0.70 | -117.24 | 15.19% | 225 | -177.25 | no |
| skip_bull_volatile | 160 | 0.83 | -66.33 | 148 | 0.82 | -75.49 | 12.62% | 308 | -141.82 | no |
| skip_volatile_range | 206 | 0.88 | -59.62 | 135 | 0.79 | -71.39 | 11.77% | 341 | -131.01 | no |
| skip_bull_normal | 199 | 0.87 | -54.73 | 140 | 0.80 | -67.78 | 9.87% | 339 | -122.51 | no |
| skip_bad_all | 28 | 0.64 | -41.99 | 75 | 0.77 | -64.93 | 10.19% | 103 | -106.93 | no |

## 6. Cambios y verificación
- Modo: DRY-RUN (sin aplicar).
- Config aplicada: {}
- Tests: OK — ['(dry-run)']
- Git: sin commit · push NO 
- Reinicio: pendiente

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

