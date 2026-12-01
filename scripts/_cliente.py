"""Acceso al campus reutilizando el cliente de la skill tup-campus-navigator."""
import os, sys, pathlib
from _texto import leer_texto
NAV = pathlib.Path.home() / ".claude/skills/tup-campus-navigator/mcp"
sys.path.insert(0, str(NAV))
from moodle import cliente as _c  # noqa: E402
_c._HTTP_TIMEOUT_S = 240.0  # el calificador por comisión tarda; con 60 s da ReadTimeout

def _env():
    env = {}
    p = pathlib.Path.home() / ".moodle-skill/.env"
    for ln in leer_texto(p).splitlines():
        if "=" in ln and not ln.lstrip().startswith("#"):
            k, v = ln.split("=", 1); env[k.strip()] = v.strip()
    return env

def cliente(url: str | None = None):
    e = _env()
    return _c.MobileWSClient(url or e["MOODLE_URL"], e["MOODLE_USER"], e["MOODLE_PASS"])
