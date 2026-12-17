#!/usr/bin/env python3
"""web/app.py — app web de despliegue y control de BOT55AI.

    python3 web/app.py --port 8755

- Sirve el panel (web/index.html) en 127.0.0.1.
- API REST para configurar, desplegar (arrancar el bot), detener, ejecutar un
  tick, reanudar la auto-pausa, reiniciar la Q-Table, y consultar estado,
  Q-Table, operaciones y logs.
- Solo escucha en localhost por defecto. Si se define BOT55AI_TOKEN (o
  --token), las rutas /api/* exigen ?token=<token> o cabecera X-Bot-Token
  (pensado para exponerlo con un túnel sin dejarlo abierto).
- Nunca lee ni devuelve claves: solo dice si las variables de entorno
  BINANCE_TESTNET_KEY/SECRET están presentes.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bot55ai import (  # noqa: E402
    DEFAULT_CONFIG, ROOT as BOT_ROOT, _deep_merge, load_config, validate_config,
)
from qlearn55 import N_ACTIONS, N_STATES, QAgent  # noqa: E402
from exchange55 import load_dotenv, testnet_keys_from_env  # noqa: E402

load_dotenv()  # claves testnet del .env del proyecto (si existe)

CONFIG_PATH = ROOT / "config.json"
TOKEN: str | None = None


def _cfg() -> dict:
    return validate_config(load_config(CONFIG_PATH))


def _state_dir() -> Path:
    return (ROOT / _cfg()["state_dir"]).resolve()


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        # os.kill(pid, 0) en Windows terminaría el proceso: usar OpenProcess.
        try:
            import ctypes
            h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
            if not h:
                return False
            code = ctypes.c_ulong()
            ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
            ctypes.windll.kernel32.CloseHandle(h)
            return bool(ok and code.value == 259)
        except Exception:  # noqa: BLE001
            return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    # descartar reutilización de PID: debe ser un proceso bot55ai.py
    try:
        cmd = Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="replace")
        return "bot55ai.py" in cmd
    except OSError:
        return True


def _running_pid() -> int | None:
    p = _state_dir() / "bot.pid"
    if not p.exists():
        return None
    try:
        pid = int(p.read_text().strip())
    except (ValueError, OSError):
        return None
    return pid if _pid_alive(pid) else None


def _read_json(path: Path, default=None):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def _tail_lines(path: Path, n: int) -> list[str]:
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    return lines[-n:]


def _write_config(new_cfg: dict) -> dict:
    cfg = validate_config(_deep_merge(load_config(CONFIG_PATH), new_cfg))
    # no permitir rutas fuera del proyecto
    sd = cfg.get("state_dir", "state")
    if not isinstance(sd, str) or sd.startswith("/") or ".." in Path(sd).parts:
        raise ValueError("state_dir debe ser una ruta relativa dentro del proyecto")
    tmp = CONFIG_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, CONFIG_PATH)
    return cfg


def _start_bot() -> dict:
    pid_file = _state_dir() / "bot.pid"
    if _running_pid():
        raise RuntimeError(f"el bot ya está corriendo (pid {_running_pid()})")
    log = open(_state_dir() / "bot_console.log", "ab")
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "bot55ai.py"), "--config", str(CONFIG_PATH)],
        cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    for _ in range(50):
        time.sleep(0.1)
        if pid_file.exists():
            try:
                pid = int(pid_file.read_text().strip())
                if _pid_alive(pid):
                    return {"pid": pid, "proc": proc.pid}
            except (ValueError, OSError):
                pass
        if proc.poll() is not None:
            raise RuntimeError(f"el bot terminó al arrancar (rc={proc.returncode}); mira bot_console.log")
    raise RuntimeError("el bot no escribió state/bot.pid a tiempo")


def _stop_bot() -> dict:
    pid = _running_pid()
    if not pid:
        return {"stopped": False, "note": "no estaba corriendo"}
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                       capture_output=True, timeout=15)
        time.sleep(0.5)
    else:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
        for _ in range(100):
            time.sleep(0.1)
            if not _pid_alive(pid):
                break
        else:
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
    (_state_dir() / "bot.pid").unlink(missing_ok=True)
    return {"stopped": True, "pid": pid}


def _qtable_payload() -> dict:
    cfg = _cfg()
    path = _state_dir() / f"qtable_{cfg['magic']}.bin"
    agent = QAgent(magic=cfg["magic"], state_path=path)
    loaded = False
    try:
        loaded = agent.load()
    except ValueError:
        loaded = False
    q = [[round(v, 4) for v in row] for row in agent.q]
    max_abs = max((abs(v) for row in q for v in row), default=0.0)
    return {
        "magic": cfg["magic"], "exists": loaded, "state_file": str(path),
        "q": q, "max_abs": max_abs,
        "nonzero": sum(1 for row in q for v in row if abs(v) > 1e-9),
        "epsilon": round(agent.epsilon, 4), "episodes": agent.episodes,
        "paused": agent.is_paused(), "pause_reason": agent.pause_reason(),
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "Bot55AI-Desk/1.0"

    def log_message(self, fmt, *args):  # silenciar log HTTP a stdout
        return

    # -- helpers -----------------------------------------------------------
    def _send_bytes(self, body: bytes, content_type: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, msg: str, code: int = 400) -> None:
        self._json({"error": msg}, code)

    def _authorized(self, query: dict) -> bool:
        if not TOKEN:
            return True
        got = (query.get("token", [""])[0] if isinstance(query.get("token"), list)
               else self.headers.get("X-Bot-Token", ""))
        return got == TOKEN

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > 1_000_000:
            raise ValueError("cuerpo demasiado grande")
        if n <= 0:
            return {}
        raw = self.rfile.read(n)
        try:
            data = json.loads(raw.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            raise ValueError("JSON inválido") from None
        if not isinstance(data, dict):
            raise ValueError("se esperaba un objeto JSON")
        return data

    # -- GET ---------------------------------------------------------------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if route in ("/", "/index.html"):
            html = (ROOT / "web" / "index.html").read_bytes()
            self._send_bytes(html, "text/html; charset=utf-8")
            return

        if route == "/api/health":
            self._json({"ok": True, "service": "bot55ai-web"})
            return

        if route in ("/download/Bot55AI.zip", "/Bot55AI.zip"):
            if not self._authorized(query):
                self._error("no autorizado (falta token)", 401)
                return
            zpath = ROOT.parent / "Bot55AI.zip"
            if not zpath.exists():
                self._error("zip no encontrado", 404)
                return
            data = zpath.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "application/zip")
            self.send_header("Content-Disposition", 'attachment; filename="Bot55AI.zip"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if route.startswith("/api/") and not self._authorized(query):
            self._error("no autorizado (falta token)", 401)
            return

        try:
            if route == "/api/status":
                cfg = _cfg()
                sd = _state_dir()
                status = _read_json(sd / "status.json")
                key, sec = testnet_keys_from_env()
                pid = _running_pid()
                hb = None
                hbp = sd / "heartbeat"
                if hbp.exists():
                    try:
                        hb = int(hbp.read_text().strip())
                    except ValueError:
                        hb = None
                self._json({
                    "status": status,
                    "running": pid is not None,
                    "pid": pid,
                    "heartbeat": hb,
                    "config_path": str(CONFIG_PATH),
                    "state_file": str(sd / f"qtable_{cfg['magic']}.bin"),
                    "env": {"testnet_keys": bool(key and sec)},
                })
                return

            if route == "/api/config":
                self._json({"config": _cfg()})
                return

            if route == "/api/qtables":
                self._json(_qtable_payload())
                return

            if route == "/api/trades":
                try:
                    limit = max(1, min(500, int((query.get("limit") or ["50"])[0])))
                except ValueError:
                    limit = 50
                lines = _tail_lines(_state_dir() / "trades.jsonl", limit)
                rows = []
                for ln in lines:
                    try:
                        rows.append(json.loads(ln))
                    except json.JSONDecodeError:
                        pass
                self._json({"trades": rows, "count": len(rows)})
                return

            if route == "/api/logs":
                try:
                    n = max(1, min(2000, int((query.get("lines") or ["100"])[0])))
                except ValueError:
                    n = 100
                self._json({"lines": _tail_lines(_state_dir() / "bot.log", n)})
                return

            self._error("ruta no encontrada", 404)
        except Exception as e:  # noqa: BLE001
            self._error(f"{type(e).__name__}: {e}", 500)

    # -- POST --------------------------------------------------------------
    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        route = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        if not self._authorized(query):
            self._error("no autorizado (falta token)", 401)
            return
        try:
            body = self._body()
            if route == "/api/config":
                cfg = _write_config(body.get("config", body))
                self._json({"ok": True, "config": cfg})
                return

            if route == "/api/deploy":
                if "config" in body:
                    _write_config(body["config"])
                r = _start_bot()
                self._json({"ok": True, "pid": r["pid"]})
                return

            if route == "/api/stop":
                self._json({"ok": True, **_stop_bot()})
                return

            if route == "/api/tick":
                _write_config(_cfg())  # normaliza config antes de ejecutar
                res = subprocess.run(
                    [sys.executable, str(ROOT / "bot55ai.py"), "--config",
                     str(CONFIG_PATH), "--once"],
                    cwd=str(ROOT), capture_output=True, text=True, timeout=90,
                )
                out = (res.stdout or "")[-1500:] + ("\n" + res.stderr[-500:] if res.stderr else "")
                self._json({"ok": res.returncode == 0, "output": out.strip(),
                            "status": _read_json(_state_dir() / "status.json")})
                return

            if route == "/api/warmup":
                if _running_pid():
                    self._error("detén el bot antes del warmup", 409)
                    return
                try:
                    steps = max(20, min(900, int(body.get("steps", 300))))
                except (TypeError, ValueError):
                    steps = 300
                res = subprocess.run(
                    [sys.executable, str(ROOT / "bot55ai.py"), "--config",
                     str(CONFIG_PATH), "--warmup", str(steps)],
                    cwd=str(ROOT), capture_output=True, text=True, timeout=180,
                )
                out = (res.stdout or "")[-800:] + ("\n" + res.stderr[-400:] if res.stderr else "")
                self._json({"ok": res.returncode == 0, "output": out.strip(),
                            "status": _read_json(_state_dir() / "status.json")})
                return

            if route == "/api/reset-pause":
                if _running_pid():
                    (_state_dir() / "RESUME").write_text("1", encoding="utf-8")
                    self._json({"ok": True, "note": "se reanudará en el próximo tick"})
                else:
                    res = subprocess.run(
                        [sys.executable, str(ROOT / "bot55ai.py"), "--config",
                         str(CONFIG_PATH), "--reset-pause"],
                        cwd=str(ROOT), capture_output=True, text=True, timeout=60,
                    )
                    self._json({"ok": res.returncode == 0,
                                "output": (res.stdout or res.stderr).strip()})
                return

            if route == "/api/reset-qtable":
                if not body.get("confirm"):
                    self._error("confirm=true requerido", 400)
                    return
                if _running_pid():
                    self._error("detén el bot antes de reiniciar la Q-Table", 409)
                    return
                cfg = _cfg()
                p = _state_dir() / f"qtable_{cfg['magic']}.bin"
                existed = p.exists()
                p.unlink(missing_ok=True)
                self._json({"ok": True, "deleted": existed, "path": str(p)})
                return

            self._error("ruta no encontrada", 404)
        except ValueError as e:
            self._error(str(e), 400)
        except RuntimeError as e:
            self._error(str(e), 409)
        except Exception as e:  # noqa: BLE001
            self._error(f"{type(e).__name__}: {e}", 500)


def main() -> int:
    global TOKEN, CONFIG_PATH
    ap = argparse.ArgumentParser(description="App web de despliegue de Bot55AI")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8756)
    ap.add_argument("--config", default=str(ROOT / "config.json"))
    ap.add_argument("--token", default=os.environ.get("BOT55AI_TOKEN", ""))
    args = ap.parse_args()
    CONFIG_PATH = Path(args.config).resolve()
    TOKEN = args.token or None
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    srv.daemon_threads = True
    print(f"Bot55AI panel en http://{args.host}:{args.port} "
          f"(auth={'sí' if TOKEN else 'no'}) config={CONFIG_PATH}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())