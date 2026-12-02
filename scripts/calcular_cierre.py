"""Calcula la nota final de cierre (Programación I a IV, TUPaD) y arma las planillas.

Uso:
  python calcular_cierre.py <calificador.json> <acta_quinttos.xlsx | -> <carpeta_salida> <etiqueta>
                            [--comision C1-05[,C1-06]] [--instancias instancias.json] [--solo-instancias]
                            [--forzar-regular lista.txt] [--ajustes ajustes.csv] [--cruces cruces.csv]

- calificador.json: lo que baja bajar_calificador.py.
- acta_quinttos.xlsx: la planilla de importación que da Quinttos (hoja "Importacion",
  alumnos desde la fila 4, nombre en la columna E, nota en la F).
  Con "-" en lugar del acta, las filas salen del padrón de Moodle (sin matrícula ni DNI)
  y no se genera la planilla de importación.
- --comision: calcula solo los alumnos de esas comisiones (vista del tutor). Con acta,
  completa solo las filas de esos alumnos y deja el resto del acta como estaba.
- --instancias: corrige la clasificación automática por cmid
  ({"<cmid>": "P1|P2|TPI|excluir", "<cmid>_ext": true|false}).
- --ajustes: notas CONFIRMADAS por el tutor o la profesora para una instancia que no
  está en el aula (típicamente un oral). Un ajuste por línea, separado por «;»:
      alumno;examen;nota;motivo
  alumno = email o «APELLIDO NOMBRE» como figura en Moodle; examen = P1, P2 o TPI;
  nota = la nota 0-100 que queda para ese examen, o REGULAR si no puede promocionar
  (equivale a --forzar-regular); motivo = de dónde sale (ej. «oral 27/11, planilla C4-05»).
  La nota ajustada reemplaza la que salió del aula y queda registrada en el detalle.
- --forzar-regular: archivo con un alumno por línea (email o «APELLIDO NOMBRE»), y
  opcionalmente «;motivo». Esos alumnos no pueden promocionar: van con 50 si no recursan.
  Sirve para lo que no está en el aula, como el oral del P2 de Prog 4.
- --cruces: cruces entre el acta y Moodle CONFIRMADOS por la profesora, para cuando el
  nombre no coincide (ej. alguien que cambió el apellido en el aula). Uno por línea:
      APELLIDO NOMBRE (acta);email o «APELLIDO NOMBRE» en Moodle;motivo
  Le gana al cruce automático y queda como «confirmado: motivo» en la columna Cruce.
- --solo-instancias: muestra cómo quedó clasificado cada ítem y sale (para revisar antes).

Las reglas están en ../reglas.md. Esta es la única implementación: si cambia una regla,
cambia acá y en reglas.md a la vez.
"""
import json, re, sys, unicodedata, shutil, pathlib
from decimal import Decimal, ROUND_HALF_UP
import openpyxl, warnings
import quinttos
from _texto import leer_texto, consola_utf8
warnings.filterwarnings("ignore", message="Data Validation extension")
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

# ---------------------------------------------------------------- instancias
EXCLUIR = re.compile(r"modelo|simulacro|borrado|pr[aá]ctica|test", re.I)
P1_RE = re.compile(r"primer (examen )?parcial|parcial[ _]1(?!\d)", re.I)
P2_RE = re.compile(r"segundo (examen )?parcial|parcial[ _]2(?!\d)", re.I)
ES_EXT = re.compile(r"extraordinari", re.I)

def clasificar(item, override):
    cm = str(item["cmid"])
    nombre = item["itemname"] or ""
    if cm in override:
        tipo = override[cm]
    elif EXCLUIR.search(nombre):
        tipo = "excluir"
    elif item["itemmodule"] == "assign" and re.search(r"trabajo (pr[aá]ctico )?integrador", nombre, re.I):
        tipo = "TPI"
    elif item["itemmodule"] in ("quiz", "assign") and P1_RE.search(nombre):
        tipo = "P1"
    elif item["itemmodule"] in ("quiz", "assign") and P2_RE.search(nombre):
        tipo = "P2"
    else:
        tipo = "excluir"
    ext = override.get(cm + "_ext", bool(ES_EXT.search(nombre)))
    return tipo, ext

# ---------------------------------------------------------------- reglas
def r6(x):
    return round(x, 6)

def nf_formula(p1, p2, tpi):
    return r6(((p1 + p2) / 2) * 0.3 + tpi * 0.7)

def parte(item):
    """Un parcial puede tener dos partes: desarrollo (tarea) y cuestionario."""
    return "desarrollo" if item["itemmodule"] == "assign" else "cuestionario"

def evaluar(p1, p2, tpi, ext, forzado=None):
    """p1, p2, tpi: mejor nota 0-100 (0 si no hay). ext: rindió alguna extraordinaria de parcial.
    Devuelve (condicion, nota_0_100, motivo)."""
    nf = nf_formula(p1, p2, tpi)
    # Regla 1: recursa
    if p1 < 40 or p2 < 40:
        cual = " y ".join(n for n, v in (("P1", p1), ("P2", p2)) if v < 40)
        return "Recursa", min(nf, 20.0), f"{cual} < 40 o ausente; nota = mín(NF {nf:g}; 20)"
    # Regla 2: promoción
    if p1 >= 60 and p2 >= 60 and tpi >= 60 and not ext and not forzado:
        return "Promociona", nf, "P1, P2 y TPI ≥ 60 sin extraordinaria"
    # Regla 3: regular
    if forzado:
        m = forzado
    elif ext:
        m = "rindió instancia extraordinaria"
    elif p1 < 60 or p2 < 60:
        m = "parcial entre 40 y 59"
    elif tpi == 0:
        m = "parciales aprobados, sin TPI"
    else:
        m = "parciales aprobados, TPI < 60"
    return "Regular", 50.0, m

def a_quinttos(nota):
    n = int(Decimal(str(r6(nota / 10))).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    return max(n, 1)

# ---------------------------------------------------------------- cruce por nombre
def norm(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", re.sub(r"[^A-Z ]", " ", s.upper())).strip()

def cruzar(acta, alumnos):
    """acta: [{fila, nombre}], alumnos: dicts de Moodle. Devuelve {fila: (alumno, tipo_cruce)}."""
    por_exacto, por_set = {}, {}
    for a in alumnos:
        k = norm(f"{a['apellido']} {a['nombre']}")
        por_exacto.setdefault(k, []).append(a)
        por_set.setdefault(frozenset(k.split()), []).append(a)
    usados, res = set(), {}
    def tomar(fila, cands, tipo):
        cands = [c for c in cands if c["id"] not in usados]
        if len(cands) == 1:
            usados.add(cands[0]["id"]); res[fila] = (cands[0], tipo); return True
        return False
    pend = []
    for r in acta:
        k = norm(r["nombre"])
        if not (tomar(r["fila"], por_exacto.get(k, []), "exacto") or
                tomar(r["fila"], por_set.get(frozenset(k.split()), []), "mismas palabras")):
            pend.append(r)
    # último intento: todas las palabras de uno contenidas en el otro, candidato único
    for r in pend:
        t = set(norm(r["nombre"]).split())
        cands = [a for a in alumnos if a["id"] not in usados and len(t) >= 2 and
                 (t <= set(norm(f"{a['apellido']} {a['nombre']}").split()) or
                  set(norm(f"{a['apellido']} {a['nombre']}").split()) <= t)]
        tomar(r["fila"], cands, "parcial (revisar)")
    return res

# ---------------------------------------------------------------- principal
def main():
    a = sys.argv[1:]
    cal_p, out_dir, etiqueta = a[0], pathlib.Path(a[2]), a[3]
    acta_p = None if a[1] == "-" else pathlib.Path(a[1])
    comis = [c.strip().upper() for c in a[a.index("--comision") + 1].split(",")] if "--comision" in a else []
    override = json.loads(leer_texto(a[a.index("--instancias") + 1])) if "--instancias" in a else {}
    cal = json.loads(leer_texto(cal_p))

    # catálogo de ítems
    items = {}
    for al in cal["alumnos"]:
        for it in al["items"]:
            items.setdefault(it["cmid"], it)
    clas = {cm: clasificar(it, override) for cm, it in items.items()}
    cant = {cm: sum(1 for al in cal["alumnos"] for it in al["items"] if it["cmid"] == cm and it["nota"] is not None)
            for cm in items}
    print("Instancias:")
    for cm, it in items.items():
        t, e = clas[cm]
        if t != "excluir" or re.search(r"parcial|integrador|extraord", it["itemname"] or "", re.I):
            print(f"  {t:8} {'EXT' if e else '   '} cmid {cm:>6}  notas {cant[cm]:>4}  {it['itemname']}")
    if "--solo-instancias" in a:
        return

    # partes obligatorias de cada parcial: las que tienen alguna instancia NO extraordinaria
    # (en Prog 1-2 solo cuestionario; en Prog 3-4 el P2 es desarrollo + cuestionario).
    req = {"P1": set(), "P2": set()}
    for cm, it in items.items():
        t, e = clas[cm]
        if t in req and not e:
            req[t].add(parte(it))
    for t in req:
        req[t] = req[t] or {parte(it) for cm, it in items.items() if clas[cm][0] == t}
        if not req[t]:
            sys.exit(f"no encontré ninguna instancia del {t}: revisá la tabla de arriba y usá --instancias")
        print(f"  {t}: nota = {'desarrollo + cuestionario + oral (ver reglas.md)' if len(req[t]) > 1 else 'mejor instancia'}")

    # notas por alumno: primero la mejor instancia de cada parte de cada parcial
    for al in cal["alumnos"]:
        mejor = {}          # (tipo, parte) -> (nota, ítem)
        extra = {"P1": (None, None), "P2": (None, None)}  # extraordinaria de una parte no obligatoria
        ext = False
        for it in al["items"]:
            t, e = clas[it["cmid"]]
            if t == "excluir" or it["nota"] is None:
                continue
            v = float(it["nota"])
            k = (t, "tpi" if t == "TPI" else parte(it))
            if e and t in ("P1", "P2"):
                ext = True
                v = min(v, 50.0)  # un parcial aprobado en extraordinaria vale 50 (reglas.md)
                if k[1] not in req[t]:
                    if extra[t][0] is None or v > extra[t][0]:
                        extra[t] = (v, it["itemname"])
                    continue
            if k not in mejor or v > mejor[k][0]:
                mejor[k] = (v, it["itemname"])
        tp = mejor.get(("TPI", "tpi"), (0.0, None))
        al["calc"] = {"ext": ext, "_mejor": mejor, "_extra": extra, "oral": {}, "override": {},
                      "TPI": (tp[0], tp[1], False), "pendiente": []}

    # ajustes confirmados (orales y todo lo que no está en el aula)
    condiciones = []
    if "--ajustes" in a:
        por_mail = {al["email"].lower(): al for al in cal["alumnos"]}
        por_nom = {norm(f"{al['apellido']} {al['nombre']}"): al for al in cal["alumnos"]}
        malos, n = [], 0
        for i, ln in enumerate(leer_texto(a[a.index("--ajustes") + 1]).splitlines(), 1):
            ln = ln.strip()
            if ln.startswith("#"):
                condiciones.append(ln.lstrip("# ").strip())
                continue
            if not ln or ln.lower().startswith("alumno;"):
                continue
            campos = [x.strip() for x in ln.split(";")] + ["", "", ""]
            quien, examen, nota, motivo = campos[0], campos[1].upper(), campos[2].upper(), campos[3] or "ajuste confirmado"
            al = por_mail.get(quien.lower()) or por_nom.get(norm(quien))
            if not al:
                malos.append(f"línea {i}: no encontré a «{quien}» en el aula"); continue
            c = al["calc"]
            if nota == "REGULAR" or examen == "REGULAR":
                c["forzado"] = motivo
            elif examen in ("ORAL-P1", "ORAL-P2"):
                if nota not in ("APROBADO", "DESAPROBADO"):
                    malos.append(f"línea {i}: el oral va APROBADO o DESAPROBADO, no «{campos[2]}»"); continue
                c["oral"][examen[-2:]] = (nota == "APROBADO", motivo)
            elif examen in ("P1", "P2", "TPI"):
                try:
                    v = float(nota.replace(",", "."))
                    assert 0 <= v <= 100
                except Exception:
                    malos.append(f"línea {i}: nota inválida «{nota}»"); continue
                c["override"][examen] = (v, f"AJUSTE: {motivo}")
            else:
                malos.append(f"línea {i}: examen inválido «{campos[1]}» (P1, P2, TPI, ORAL-P1, ORAL-P2 o REGULAR)"); continue
            c.setdefault("ajustes", []).append(f"{examen if examen != 'REGULAR' else ''} {nota}: {motivo}".strip())
            n += 1
        print(f"  ajustes aplicados: {n}")
        for cnd in condiciones:
            print(f"  # {cnd}")
        if malos:
            sys.exit("ajustes con problemas (no se calculó nada):\n  " + "\n  ".join(malos))

    # nota de cada parcial (reglas.md, «Parciales con dos partes»)
    def nota_parcial(c, t):
        mejor, extra = c["_mejor"], c["_extra"]
        if t in c["override"]:
            return c["override"][t]
        if req[t] == {"desarrollo", "cuestionario"}:
            d, q = mejor.get((t, "desarrollo"), (0.0, None)), mejor.get((t, "cuestionario"), (0.0, None))
            partes = f"desarrollo: {d[1] or 'sin nota'} ({d[0]:g}) | cuestionario: {q[1] or 'sin nota'} ({q[0]:g})"
            if d[0] < 60:
                v, desc = d[0], f"desarrollo < 60 → vale el desarrollo | {partes}"
            elif c["ext"] or q[0] < 60:
                v, desc = q[0], f"vale el cuestionario | {partes}"
            else:
                oral = c["oral"].get(t)
                if oral is None:
                    c["pendiente"].append(t)
                    v, desc = q[0], f"FALTA CONFIRMAR EL ORAL | {partes}"
                elif oral[0]:
                    v, desc = q[0], f"oral aprobado ({oral[1]}) → vale el cuestionario | {partes}"
                else:
                    c["forzado"] = f"desaprobó el oral del {t} ({oral[1]})"
                    v, desc = 50.0, f"oral desaprobado ({oral[1]}) → regular | {partes}"
            if not d[1] and not q[1]:
                desc = None
        else:
            pt = next(iter(req[t]))
            v, desc = mejor.get((t, pt), (0.0, None))
        if extra[t][0] is not None and extra[t][0] > v:
            v, desc = extra[t][0], extra[t][1]
        return v, desc

    for al in cal["alumnos"]:
        c = al["calc"]
        for t in ("P1", "P2"):
            v, desc = nota_parcial(c, t)
            c[t] = (v, desc, False)
        if "TPI" in c["override"]:
            c["TPI"] = (*c["override"]["TPI"], False)
        c["sin_notas"] = max(c["P1"][0], c["P2"][0], c["TPI"][0]) == 0

    # alumnos que no pueden promocionar por algo que no está en el aula (ej. oral de Prog 4)
    forz = {}
    if "--forzar-regular" in a:
        for ln in leer_texto(a[a.index("--forzar-regular") + 1]).splitlines():
            ln = ln.strip()
            if not ln or ln.startswith("#"):
                continue
            quien, _, motivo = ln.partition(";")
            forz[quien.strip()] = motivo.strip() or "no puede promocionar (lista de la profesora)"
        por_mail = {al["email"].lower(): al for al in cal["alumnos"]}
        por_nom = {norm(f"{al['apellido']} {al['nombre']}"): al for al in cal["alumnos"]}
        sin = []
        for quien, motivo in forz.items():
            al = por_mail.get(quien.lower()) or por_nom.get(norm(quien))
            if al:
                al["calc"]["forzado"] = motivo
            else:
                sin.append(quien)
        print(f"  forzar regular: {len(forz) - len(sin)} de {len(forz)} encontrados")
        if sin:
            sys.exit("no encontré en el aula a: " + "; ".join(sin) + " (usá el email o «APELLIDO NOMBRE» como figura en Moodle)")

    def es_mio(al):
        return not comis or any(c in (al["comision"] or "").upper() for c in comis)
    mios = [al for al in cal["alumnos"] if es_mio(al)]
    if comis:
        print(f"\nComisión {', '.join(comis)}: {len(mios)} alumnos")
        if not mios:
            sys.exit("ningún alumno del calificador está en esa comisión: revisá el nombre (ej. C1-05)")

    # acta (o padrón de Moodle si no hay acta)
    if acta_p:
        quinttos.opciones_desplegable(acta_p)  # corta acá si el acta no es la original de Quinttos
        wb = openpyxl.load_workbook(acta_p, read_only=True)
        ws = wb["Importacion"]
        acta = []
        for row in range(4, ws.max_row + 1):
            nom = ws.cell(row, 5).value
            if nom:
                acta.append({"fila": row, "nombre": str(nom), "orden": ws.cell(row, 1).value,
                             "matricula": ws.cell(row, 2).value, "documento": ws.cell(row, 3).value})
        cruce = cruzar(acta, cal["alumnos"])  # contra todo el curso, para no forzar cruces falsos
        if "--cruces" in a:
            por_mail = {al["email"].lower(): al for al in cal["alumnos"]}
            por_nom = {norm(f"{al['apellido']} {al['nombre']}"): al for al in cal["alumnos"]}
            por_acta = {norm(r["nombre"]): r for r in acta}
            malos = []
            for i, ln in enumerate(leer_texto(a[a.index("--cruces") + 1]).splitlines(), 1):
                ln = ln.strip()
                if not ln or ln.startswith("#") or ln.lower().startswith("acta;"):
                    continue
                campos = [x.strip() for x in ln.split(";")] + ["", ""]
                r = por_acta.get(norm(campos[0]))
                al = por_mail.get(campos[1].lower()) or por_nom.get(norm(campos[1]))
                if not r or not al:
                    malos.append(f"línea {i}: no encontré «{campos[0] if not r else campos[1]}»"); continue
                otra = [k for k, v in cruce.items() if v[0]["id"] == al["id"] and k != r["fila"]]
                if otra:
                    malos.append(f"línea {i}: «{campos[1]}» ya está cruzado con la fila {otra[0]} del acta"); continue
                cruce[r["fila"]] = (al, "confirmado: " + (campos[2] or "cruce confirmado"))
            if malos:
                sys.exit("cruces con problemas (no se calculó nada):\n  " + "\n  ".join(malos))
        if comis:
            acta = [r for r in acta if r["fila"] in cruce and es_mio(cruce[r["fila"]][0])]
    else:
        mios.sort(key=lambda x: norm(f"{x['apellido']} {x['nombre']}"))
        acta, cruce = [], {}
        for i, al in enumerate(mios, 1):
            acta.append({"fila": i, "nombre": f"{al['apellido']} {al['nombre']}".upper(), "orden": i,
                         "matricula": None, "documento": None})
            cruce[i] = (al, "padrón Moodle")

    filas, notas_q = [], {}
    for r in acta:
        al, tipo = cruce.get(r["fila"], (None, ""))
        f = dict(r, cruce=tipo or "no está en Moodle")
        if al:
            c = al["calc"]
            f.update(moodle=f"{al['apellido']}, {al['nombre']}", email=al["email"], comision=al["comision"],
                     P1=c["P1"][0], P1_inst=c["P1"][1] or "", P2=c["P2"][0], P2_inst=c["P2"][1] or "",
                     TPI=c["TPI"][0], TPI_inst=c["TPI"][1] or "", ext="Sí" if c["ext"] else "",
                     ajuste=" | ".join(c.get("ajustes", [])))
            if c["sin_notas"]:
                f.update(condicion="Sin notas", nota=None, quinttos=None, motivo="sin notas en parciales ni TPI: línea vacía")
            else:
                cond, nota, mot = evaluar(c["P1"][0], c["P2"][0], c["TPI"][0], c["ext"], c.get("forzado"))
                f.update(condicion=cond, nota=r6(nota), quinttos=a_quinttos(nota), motivo=mot)
                if cond == "Promociona" and c["pendiente"]:
                    f.update(condicion="Pendiente", nota=None, quinttos=None,
                             motivo=f"falta confirmar el oral del {', '.join(c['pendiente'])}: línea vacía hasta confirmarlo")
        else:
            f.update(condicion="No está en Moodle", nota=None, quinttos=None, motivo="no se encontró en el aula: línea vacía")
        filas.append(f)
        notas_q[r["fila"]] = None if f["quinttos"] is None else str(f["quinttos"])

    out_dir.mkdir(parents=True, exist_ok=True)
    imp_out = None
    if acta_p:
        imp_out = out_dir / f"{acta_p.stem}_CALCULADO{'_' + '_'.join(comis) if comis else ''}.xlsx"
        quinttos.escribir(acta_p, imp_out, notas_q)

    # detalle
    wd = openpyxl.Workbook(); d = wd.active; d.title = "Cierre"
    cols = [("#", "orden"), ("Matrícula", "matricula"), ("Documento", "documento"), ("Apellido y Nombre (acta)", "nombre"),
            ("Alumno en Moodle", "moodle"), ("Cruce", "cruce"), ("Comisión", "comision"), ("Email", "email"),
            ("P1", "P1"), ("P1 instancia", "P1_inst"), ("P2", "P2"), ("P2 instancia", "P2_inst"),
            ("TPI", "TPI"), ("TPI instancia", "TPI_inst"), ("Rindió extraord.", "ext"), ("Ajuste confirmado", "ajuste"),
            ("Condición", "condicion"), ("Nota (0-100)", "nota"), ("Calificación Quinttos", "quinttos"), ("Motivo", "motivo")]
    d.append([c[0] for c in cols])
    colores = {"Promociona": "D9EAD3", "Regular": "FFF2CC", "Recursa": "F4CCCC", "Pendiente": "D9D2E9"}
    for f in filas:
        d.append([f.get(k) for _, k in cols])
        fill = colores.get(f["condicion"])
        if fill:
            d.cell(d.max_row, 17).fill = PatternFill("solid", fgColor=fill)
        if f.get("ajuste"):
            d.cell(d.max_row, 16).fill = PatternFill("solid", fgColor="CFE2F3")
        if f["cruce"] == "parcial (revisar)":
            d.cell(d.max_row, 6).fill = PatternFill("solid", fgColor="F9CB9C")
    for i, (h, _) in enumerate(cols, 1):
        d.cell(1, i).font = Font(bold=True)
        d.column_dimensions[get_column_letter(i)].width = min(45, max(10, len(h) + 4))
    d.freeze_panes = "E2"; d.auto_filter.ref = d.dimensions

    s = wd.create_sheet("Resumen")
    from collections import Counter
    cnt = Counter(f["condicion"] for f in filas)
    s.append(["Condición", "Alumnos"]); [s.append([k, v]) for k, v in cnt.most_common()]
    s.append([]); s.append(["Calificación Quinttos", "Alumnos"])
    q = Counter(f["quinttos"] for f in filas if f["quinttos"] is not None)
    [s.append([k, q[k]]) for k in sorted(q)]
    s.append([]); s.append(["Cruces a revisar", sum(1 for f in filas if f["cruce"] == "parcial (revisar)")])
    s.append(["Calificador bajado", cal["bajado"]])
    if condiciones:
        s.append([]); s.append(["Notas del archivo de ajustes (condiciones del oral, fuentes)"])
        for cnd in condiciones:
            s.append([cnd])

    ns = wd.create_sheet("En Moodle, no en el acta")
    ns.append(["Apellido", "Nombre", "Email", "Comisión", "P1", "P2", "TPI"])
    ids = {cruce[k][0]["id"] for k in cruce}
    for al in (mios if acta_p else []):
        if al["id"] not in ids:
            c = al["calc"]; ns.append([al["apellido"], al["nombre"], al["email"], al["comision"], c["P1"][0], c["P2"][0], c["TPI"][0]])

    ins = wd.create_sheet("Instancias")
    ins.append(["cmid", "Tipo", "Extraordinaria", "Notas cargadas", "Ítem"])
    for cm, it in items.items():
        t, e = clas[cm]; ins.append([cm, t, "Sí" if e else "", cant[cm], it["itemname"]])

    det_out = out_dir / f"Detalle_cierre_{etiqueta}.xlsx"
    wd.save(det_out)
    print("\nResumen:", dict(cnt), "| cruces a revisar:", sum(1 for f in filas if f["cruce"] == "parcial (revisar)"),
          "| en Moodle sin acta:", ns.max_row - 1)
    print("Quinttos:", dict(sorted(q.items())))
    if imp_out:
        print("->", imp_out)
    print("->", det_out)

if __name__ == "__main__":
    consola_utf8()
    main()
