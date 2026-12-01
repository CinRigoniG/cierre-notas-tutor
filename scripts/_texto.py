"""Codificación de texto en Windows.

- leer_texto: los archivos que arma la gente (ajustes, listas, .env) llegan en UTF-8,
  UTF-8 con BOM, UTF-16 (Bloc de notas, PowerShell) o ANSI/Windows-1252 (Excel, «CSV
  delimitado por comas»). Se prueban en ese orden, y se usa el primero que decodifica sin error.
- consola_utf8: la consola de Windows suele estar en cp850 o cp1252 y se cae con
  caracteres como «📤» de los nombres de las tareas. Se fuerza UTF-8 y, si la consola no
  puede mostrar algo, se reemplaza en lugar de cortar el script.
"""
import sys

def leer_texto(path):
    data = open(path, "rb").read()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    for enc in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    return data.decode("latin-1")

def consola_utf8():
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
