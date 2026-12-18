# BOT55AI · Revisión diaria 2026-12-18 (00:00 UTC)

## 1. Resumen ejecutivo
- Cuenta: **985.65 USDT** · 15 operaciones cerradas · acierto 46.7% · PF **0.89** · PnL **-3.09 USDT** · DD máx 1.63%.
- Posición abierta: sí ({'side': 'SHORT', 'qty': 0.011545, 'entry': 44820.2, 'sl': 45076.3135, 'tp': 44393.3441, 'entry_time': 1797551700000, 'entry_ts': 1797552031771, 'state': 21, 'action': 2, 'regime': 'bear_volatile', 'sl_mult': 1.5, 'tp_mult': 2.5}) · régimen bear_volatile · estado 21 · ε 0.2319.
- Cambios: **ninguno** (ninguna variante superó al baseline en train y test).
- Backtest: 12959 velas 5m (2026-11-03 → 2026-12-17); corte train/test 2026-12-02T10:20 UTC.

## 2. Operaciones en vivo
- Totales: n=15, ganadas=7, acierto=46.7%, PF=0.89, PnL=-3.09, media=-0.206/op, DD=1.63%.
- **Exploración (q_action=0)**: n=7, PnL=-4.74, acierto=42.9%.
- **Aprendidas (q_action≠0)**: n=8, PnL=1.65, acierto=50.0%.
- **Contra-tendencia** (SHORT en bull_* o LONG en bear_*): n=3, PnL=-4.84, acierto=33.3%.
- Vetos por comisiones (max_fee_r): **4** entradas omitidas en el log.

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
- Hay 4 entradas vetadas por comisiones (max_fee_r=0.35): si el edge bruto es positivo, relajar max_fee_r podría aumentar muestra; se prueba en backtest.
- Peor régimen en vivo: bull_normal (2 ops, -7.08 USDT).

## 5. Backtests (simulador fiel, 45 días 5m)
Criterio de aceptación: mejora de PF y PnL en **train y test** frente al baseline, ≥15 ops en test, y PnL total superior. Todo lo demás se rechaza.

| Variante | n train | PF train | PnL train | n test | PF test | PnL test | DD test | n full | PnL full | Veredicto |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| base | 201 | 1.04 | 15.64 | 158 | 0.85 | -66.94 | 10.63% | 359 | -51.30 | BASE |
| explore_trend | 201 | 1.04 | 15.64 | 158 | 0.85 | -66.94 | 10.63% | 359 | -51.30 | no |
| block_countertrend | 201 | 1.04 | 15.64 | 158 | 0.85 | -66.94 | 10.63% | 359 | -51.30 | no |
| fee_0.35 | 201 | 1.04 | 15.64 | 158 | 0.85 | -66.94 | 10.63% | 359 | -51.30 | no |
| fee_0.50 | 285 | 0.65 | -258.68 | 157 | 0.80 | -68.92 | 8.98% | 442 | -327.60 | no |
| trend+block | 201 | 1.04 | 15.64 | 158 | 0.85 | -66.94 | 10.63% | 359 | -51.30 | no |
| trend+fee0.35 | 201 | 1.04 | 15.64 | 158 | 0.85 | -66.94 | 10.63% | 359 | -51.30 | no |
| block+fee0.35 | 201 | 1.04 | 15.64 | 158 | 0.85 | -66.94 | 10.63% | 359 | -51.30 | no |
| sl_0.85 | 188 | 0.86 | -62.86 | 151 | 0.99 | -2.41 | 8.72% | 339 | -65.27 | no |
| tp_0.85 | 219 | 0.88 | -53.82 | 170 | 0.84 | -67.18 | 10.52% | 389 | -121.00 | no |
| sl_1.15 | 208 | 0.70 | -139.49 | 149 | 0.85 | -49.26 | 7.82% | 357 | -188.75 | no |
| tp_1.15 | 193 | 0.93 | -31.25 | 138 | 0.74 | -105.89 | 12.2% | 331 | -137.14 | no |
| skip_bull_volatile | 172 | 0.82 | -72.86 | 152 | 0.81 | -81.39 | 12.79% | 324 | -154.25 | no |
| skip_transition | 203 | 0.92 | -36.14 | 145 | 0.86 | -53.35 | 10.76% | 348 | -89.49 | no |
| skip_bad_all | 163 | 0.99 | -3.76 | 153 | 0.87 | -56.94 | 13.24% | 316 | -60.70 | no |

## 6. Cambios y verificación
- Modo: REAL.
- Config aplicada: {}
- Tests: OK — ['Ran 25 tests in 3.762s', '', 'OK']
- Git: commit local OK · push NO (https://github.com/atenciaj/Bot55AI.git
 ! [rejected]        HEAD -> main (fetch first)
error: failed to push some refs to 'https://github.com/atenciaj/Bot55AI.git'
hint: Updates were rejected because the remote contains work that you do not
hint: have locally. This is usually caused by another repository pushing to
hint: the same ref. If you want to integrate the remote changes, use
hint: 'git pull' before pushing again.
hint: See the 'Note about fast-forwards' in 'git push --help' for details.)
- Reinicio: no requerido

## 7. Próximos pasos / hipótesis a vigilar
- Seguir comparando cada día el forward con el backtest; si el PF forward cae por debajo de 0.85 durante 3 revisiones seguidas, replantear la exploración y el sizing.
- Revisar mañana si las operaciones contra-tendencia o exploratorias cambian tras el ajuste.

