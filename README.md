# Bot55AI

Bot nuevo de futuros con **Q-Learning tabular** (100 estados × 4 acciones, 10
regímenes, auto-pausa, ε-greedy y Q-Table persistida) y **app web de
despliegue** para configurarlo, arrancarlo, pararlo y verlo en vivo.

Nace de la especificación del vídeo *«¿Puede un Bot aprender a tradear solo?
Q-Learning Paso a Paso»* (https://youtu.be/1Ti0FoFmFg4) portada a Python
puro, sin dependencias externas. No es el EA MQL5 de StratOS/MetaTrader: es un
bot de futuros Binance (herencia BOT55/57) con esa misma capa de IA.

## Estructura

| Archivo | Qué hace |
|---|---|
| `qlearn55.py` | Indicadores (EMA, ADX/DI 14, ATR/NATR 14, RSI 14, Bollinger 20-2), 10 regímenes, estado 0–99, Q-Table 100×4, recompensa (sqrt, pérdida ×1,5, bonus ×1,25 si R:R>1,5), `RiskGuard` (auto-pausa), persistencia `.bin` con número mágico. |
| `exchange55.py` | Velas públicas de `fapi.binance.com` + cliente firmado de testnet (`BINANCE_TESTNET_KEY/SECRET`). |
| `bot55ai.py` | Bot: tick por vela cerrada, gestión SL/TP por régimen, ejecución paper/testnet, `state/` (status, heartbeat, HALT, trades, Q-Table), `--once`, `--warmup N`, `--reset-pause`. |
| `web/app.py` | App web (stdlib `http.server`): sirve el panel y la API REST. |
| `web/index.html` | Panel oscuro: configuración, botones de despliegue, estado, heatmap Q-Table, operaciones, logs. |
| `config.json` | Configuración activa. |
| `deploy.sh`, `Dockerfile`, `docker-compose.yml` | Formas de desplegar el panel. |
| `tests/test_bot55ai.py` | 18 pruebas (config, cuenta paper, ejecución, API web). |

## Arranque rápido

```bash
python3 web/app.py --port 8755          # panel en http://127.0.0.1:8755
# o
./deploy.sh                              # mismo panel en segundo plano
BOT55AI_TOKEN=secreto ./deploy.sh        # exige ?token=secreto en /api/*
```

Todo es biblioteca estándar de Python (3.10+); no hay `pip install`.

### Panel web

- **Despliegue**: editar símbolo, intervalo, modo (`paper`/`testnet`), número
  mágico, equity, riesgo, parámetros de IA y de auto-pausa; **Guardar config**,
  **Desplegar bot** (arranca el proceso), **Detener**, **Ejecutar 1 tick**.
- **Aprender historial (300 velas)**: borra la cuenta paper y la Q-Table y
  reentrena reproduciendo las últimas 300 velas cerradas reales (equivalente
  al aprendizaje en demo del vídeo). Deja `state/status.json` y la Q-Table
  poblada. Exige el bot detenido.
- **Reanudar pausa**: limpia la auto-pausa (borra `state/HALT`/`RESUME`).
- **Reiniciar Q-Table**: borra el `.bin` del número mágico actual (con confirmación).
- **Estado**: régimen, estado 0–99, acción, posición, equity, PnL, win rate,
  profit factor, drawdown, ε, episodios, recompensa, celdas Q activas.
- **Q-Table**: heatmap 100×4 (verde positivo, rojo negativo).
- **Últimas operaciones** y **log del bot**.

### API REST

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/api/health` | `{ok:true}` sin auth. |
| GET | `/api/status` | Estado del bot + `running`, `pid`, `heartbeat`, presencia de claves testnet (solo booleano). |
| GET/POST | `/api/config` | Leer / validar y guardar la configuración. |
| POST | `/api/deploy` | Guarda config (opcional) y arranca el bot en segundo plano. |
| POST | `/api/stop` | SIGTERM al bot (SIGKILL si no sale en 10 s). |
| POST | `/api/tick` | Ejecuta un tick síncrono (`--once`). |
| POST | `/api/warmup` | `{"steps":300}` reentrena con historial cerrado. |
| POST | `/api/reset-pause` | Reanuda la auto-pausa (con el bot vivo deja `state/RESUME`). |
| POST | `/api/reset-qtable` | `{"confirm":true}` borra el `.bin` (bot detenido). |
| GET | `/api/qtables` | Matriz Q 100×4 y estadísticas. |
| GET | `/api/trades?limit=50` | Últimas operaciones cerradas. |
| GET | `/api/logs?lines=100` | Cola del log. |

Si `BOT55AI_TOKEN` está definido, todas las rutas `/api/*` exigen
`?token=<token>` o la cabecera `X-Bot-Token`.

## Cómo opera

1. Lee velas de `fapi.binance.com` y **descarta la vela en formación** (shift 1).
2. Clasifica el **régimen** (10 posibles) con ADX/DI, ATR percentil, RSI,
   Bollinger y EMAs; codifica el **estado 0–99** (tendencia 4 × volatilidad 5 ×
   momentum 5).
3. Decide con la **Q-Table** (ε-greedy; en entrenamiento explora).
4. Al abrir, calcula SL/TP/lote con los multiplicadores del régimen
   (`REGIME_PARAMS`: p.ej. caos volátil → SL 2 ATR y lote 0,35×; tendencia
   calmada → SL 0,8 ATR y TP 2,4 ATR).
5. Solo actúa **una vez por vela cerrada** (los ticks intermedios solo
   actualizan el estado).
6. SL/TP se comprueban con el high/low de cada vela cerrada posterior a la
   entrada (si coinciden SL y TP en la misma vela, gana el SL).
7. Al cerrar: recompensa → `learn()` → `RiskGuard.update()` → guarda `.bin` y
   `trades.jsonl`. Si salta drawdown, win rate o profit factor, marca pausa y
   crea `state/HALT`; `decide()` devuelve HOLD hasta reanudar.
8. `--warmup` y `--once` funcionan sin claves. En `mode: testnet` las órdenes
   son MARKET reales en `testnet.binancefuture.com` (claves desde el entorno /
   hPanel); la contabilidad (equity, SL/TP, Q-Table) es local.


## Integración con BOT DESK (bot57-desk)

El DESK detecta Bot55AI si esta carpeta está junto a él (`BOT-PROYECTO/Bot55AI`)
o dentro del repo del desk. Usa:

- `state/status.json` y `state/heartbeat` para el latido y la tarjeta.
- `state/trades.jsonl` para señales, marcadores `55AI L/S` y la curva de PnL.
- `state/bot.pid` para Iniciar/Parar (el DESK lanza `bot55ai.py --config config.json`).
- `state/HALT`: el botón HALT bloquea nuevas entradas (las salidas y el SL/TP
  siguen vivos) y Reanudar borra el archivo; si el bot estaba en auto-pausa,
  en el siguiente tick reanuda la Q-Table. Flatten cierra el símbolo configurado.

No hace falta desplegar el panel web de Bot55AI para usar el DESK; ambos leen
los mismos archivos de `state/`.


### Archivos de estado y señales

- `state/signals.jsonl`: una línea por **entrada** (lado, entry, SL, TP, régimen, estado, valor Q). Es lo que el DESK muestra en «Señales recientes» y pinta como marcadores `55AI L/S`.
- `state/trades.jsonl`: operaciones cerradas (PnL, motivo, R:R, recompensa).
- `state/HALT`: HALT manual del DESK (bloquea entradas nuevas; las salidas siguen) o auto-pausa.
- `state/FLATTEN`: orden del DESK para cerrar la posición en el siguiente tick.
- `.env` en la carpeta del proyecto (opcional, para testnet): `BINANCE_TESTNET_KEY` y `BINANCE_TESTNET_SECRET`. Se carga sin pisar variables del entorno.
- El warmup entrena con las alarmas de riesgo desactivadas (para que la auto-pausa no corte el aprendizaje), **siempre en paper** (aunque `mode=testnet`), termina plano, deja los contadores de riesgo a cero y archiva su historial en `state/warmup_trades.jsonl` y `state/warmup_signals.jsonl`: las operaciones y señales vivas empiezan en blanco.
- `max_fee_r` (por defecto 0,25): no abre una operación si las comisiones de ida y vuelta superan esa fracción del riesgo (mata el churn de stops demasiado ajustados).
- Tras el warmup, epsilon se limita a 0,25 para explotar lo aprendido con exploración residual.

## Tests

```bash
cd Bot55AI
python3 -m unittest discover -s tests -v    # 18/18 OK
```

## Límites conocidos

- **Solo testnet/paper**: no hay ruta a cuenta real.
- En testnet las órdenes son MARKET y los SL/TP los vigila el bot en cada
  vela cerrada (no hay órdenes STOP/TP colocadas en el exchange); la equity
  se lleva localmente.
- Requiere conexión a `fapi.binance.com` para velas y a testnet para órdenes.
- `state/` no se versiona: la Q-Table y la cuenta viven ahí.

## Revisión diaria automática (00:00 UTC)

`daily_review.py` es la automatización diaria de BOT55AI (cron de Hermes a las 00:00 UTC).
Cada día:

1. Revisa **todas** las operaciones de `state/trades.jsonl`: métricas, por régimen, lado, motivo y estado Q; separa entradas por exploración (`q_action=0`) de las aprendidas; cuenta los vetos por comisiones del log; lee la Q-Table viva.
2. Descarga 45 días de velas 5m de Binance (caché incremental en `state/btcache_btc5m.json`) y simula el bot real sobre ellas.
3. Prueba variantes de configuración en **train (65 %) y test (35 %)**: `explore_with_trend_only`, `block_countertrend`, `max_fee_r` (0.35/0.50), escalas de SL/TP (0.85/1.15) y regímenes negativos detectados **solo en train** (`skip_regimes`).
4. Solo aplica a `config.json` una variante que mejore al baseline en PF y PnL **en train y en test** (≥15 ops test). Si ninguna cumple, no toca la configuración.
5. Pasa los tests, escribe el informe en `reports/daily/AAAA-MM-DD.md` (+ `reports/latest.md`), hace commit y empuja a GitHub (`atenciaj/Bot55AI_AUT`). El push usa `GITHUB_TOKEN` (o `GH_TOKEN`) si está en el entorno; si falta, el commit queda local y el informe lo indica.
6. Si cambió la configuración y el bot está plano, lo reinicia para aplicar el cambio; si hay posición abierta crea `state/PENDING_RESTART` y se reinicia en la siguiente revisión con el bot plano.

```bash
python3 daily_review.py              # ciclo real (lo que corre el cron)
python3 daily_review.py --dry-run    # analiza y backtestea sin aplicar/commit
python3 daily_review.py --days 60    # otra ventana de datos
```

Config nueva relacionada (todas por defecto neutras): `ai.explore_with_trend_only`,
`ai.block_countertrend`, `ai.skip_regimes`, `ai.sl_scale`, `ai.tp_scale`.

> Para que la carga a GitHub funcione, añade en hPanel la variable de entorno
> `GITHUB_TOKEN` (fine-grained PAT con permiso Contents: read/write sobre
> `atenciaj/Bot55AI_AUT`) y reinicia el servicio de Hermes si hace falta. Nunca se
> guarda en el repo ni se imprime en los informes.

## Docker

```bash
docker compose up --build   # panel en http://127.0.0.1:8755, estado en ./state
```