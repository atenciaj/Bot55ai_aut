#!/usr/bin/env python3
"""exchange55.py — datos públicos de Binance Futures y cliente testnet firmado.

- `fetch_klines()` lee velas públicas de https://fapi.binance.com (sin claves).
- `BinanceFutures` firma con HMAC-SHA256 contra testnet.binancefuture.com
  usando las claves que estén en el entorno (hPanel):
      BINANCE_TESTNET_KEY / BINANCE_TESTNET_SECRET
  (se aceptan también BINANCE_TESTNET_API_KEY / _API_SECRET).
  Nunca se guardan claves en disco ni se imprimen.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MARKET_BASE = "https://fapi.binance.com"
TESTNET_BASE = "https://testnet.binancefuture.com"
DEFAULT_TIMEOUT = 15


class ExchangeError(RuntimeError):
    pass


def load_dotenv(path: str | os.PathLike | None = None) -> None:
    """Carga KEY=VALUE de .env sin pisar variables ya definidas en el entorno.

    Por defecto lee el .env de la carpeta del proyecto (junto a bot55ai.py),
    igual que hacía el BOT55 antiguo. Nunca imprime valores.
    """
    p = Path(path) if path else (Path(__file__).resolve().parent / ".env")
    try:
        lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k:
            os.environ.setdefault(k, v)


def _http_json(url: str, *, method: str = "GET", params: dict | None = None,
               headers: dict | None = None, timeout: int = DEFAULT_TIMEOUT):
    data = None
    if params:
        qs = urllib.parse.urlencode(params)
        if method == "GET":
            url = f"{url}?{qs}"
        else:
            data = qs.encode()
    req = urllib.request.Request(url, data=data, method=method,
                                 headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode()
    except urllib.error.HTTPError as e:
        detail = ""
        try:
            detail = e.read().decode()[:400]
        except Exception:
            pass
        raise ExchangeError(f"HTTP {e.code} {url.split('?')[0]} {detail}") from None
    except urllib.error.URLError as e:
        raise ExchangeError(f"red {url.split('?')[0]}: {e.reason}") from None
    try:
        return json.loads(body)
    except json.JSONDecodeError:
        raise ExchangeError(f"respuesta no JSON de {url.split('?')[0]}: {body[:200]}") from None


def fetch_klines(symbol: str, interval: str, limit: int = 200) -> list[dict]:
    """Velas públicas de futuros USDⓈ-M. La última vela puede estar en curso."""
    raw = _http_json(f"{MARKET_BASE}/fapi/v1/klines",
                     params={"symbol": symbol.upper(), "interval": interval,
                             "limit": int(limit)})
    if not isinstance(raw, list):
        raise ExchangeError(f"klines inesperado: {str(raw)[:200]}")
    out = []
    for k in raw:
        out.append({
            "open_time": int(k[0]),
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "volume": float(k[5]),
            "close_time": int(k[6]),
        })
    return out


def testnet_keys_from_env() -> tuple[str | None, str | None]:
    key = os.environ.get("BINANCE_TESTNET_KEY") or os.environ.get("BINANCE_TESTNET_API_KEY")
    sec = os.environ.get("BINANCE_TESTNET_SECRET") or os.environ.get("BINANCE_TESTNET_API_SECRET")
    return key, sec


class BinanceFutures:
    """Cliente mínimo firmado de Binance USDⓈ-M Futures (testnet por defecto)."""

    def __init__(self, key: str, secret: str, base: str = TESTNET_BASE) -> None:
        if not key or not secret:
            raise ExchangeError("faltan claves testnet en el entorno")
        self.key = key
        self.secret = secret
        self.base = base.rstrip("/")

    def _signed(self, method: str, path: str, params: dict | None = None):
        p = dict(params or {})
        p["timestamp"] = int(time.time() * 1000)
        p["recvWindow"] = 10000
        qs = urllib.parse.urlencode(p)
        sig = hmac.new(self.secret.encode(), qs.encode(), hashlib.sha256).hexdigest()
        url = f"{self.base}{path}?{qs}&signature={sig}"
        return _http_json(url, method=method,
                          headers={"X-MBX-APIKEY": self.key})

    def account(self) -> dict:
        return self._signed("GET", "/fapi/v2/account")

    def position(self, symbol: str) -> dict:
        rows = self._signed("GET", "/fapi/v2/positionRisk", {"symbol": symbol.upper()})
        if isinstance(rows, list):
            for r in rows:
                if abs(float(r.get("positionAmt", 0))) > 0:
                    return r
            return rows[0] if rows else {}
        return rows

    def set_leverage(self, symbol: str, leverage: int) -> dict:
        return self._signed("POST", "/fapi/v1/leverage",
                            {"symbol": symbol.upper(), "leverage": int(leverage)})

    def mark_price(self, symbol: str) -> float:
        j = _http_json(f"{self.base}/fapi/v1/premiumIndex",
                       params={"symbol": symbol.upper()})
        return float(j["markPrice"])

    def market_order(self, symbol: str, side: str, quantity: float,
                     reduce_only: bool = False) -> dict:
        p = {"symbol": symbol.upper(), "side": side.upper(), "type": "MARKET",
             "quantity": f"{quantity:.6f}".rstrip("0").rstrip(".")}
        if reduce_only:
            p["reduceOnly"] = "true"
        return self._signed("POST", "/fapi/v1/order", p)