"""Baja del campus el padrón de alumnos y el calificador completo de un curso.

Uso:  python bajar_calificador.py <course_id> <salida.json> [--url URL]
                                  [--comision C1-05[,C1-06] | --mis-comisiones]

Guarda: alumnos (id, nombre, apellido, email, comisión) e items de calificación por
alumno (itemname, itemmodule, cmid, nota cruda). Lee el calificador por comisión
(grupos "C<n>-<nn>") y, a los alumnos que no están en ninguna, de a uno.

--comision / --mis-comisiones (vista del tutor): baja solo esas comisiones. Con
--mis-comisiones se usan las comisiones en las que está inscripto quien corre el script.
"""
import asyncio, json, re, sys, datetime
from _cliente import cliente
from _texto import consola_utf8

COMISION = re.compile(r"C\d-\d\d")

def _items(ug):
    out = []
    for it in ug.get("gradeitems", []):
        if it.get("itemtype") != "mod":
            continue
        out.append({
            "itemid": it.get("id"), "itemname": it.get("itemname"),
            "itemmodule": it.get("itemmodule"), "cmid": it.get("cmid"),
            "nota": it.get("graderaw"), "grademax": it.get("grademax"),
        })
    return out

async def main(course_id, salida, url=None, comision=None, mias=False):
    c = cliente(url)
    sem = asyncio.Semaphore(4)
    usuarios = await c.ws("core_enrol_get_enrolled_users", {"courseid": course_id})
    alumnos = {}
    for u in usuarios:
        if not any(r["shortname"] == "student" for r in u.get("roles", [])):
            continue
        com = [g["name"] for g in u.get("groups", []) if COMISION.search(g["name"])]
        alumnos[u["id"]] = {"id": u["id"], "nombre": u.get("firstname", ""), "apellido": u.get("lastname", ""),
                            "email": u.get("email", ""), "comision": com[0] if com else "",
                            "grupos": [g["name"] for g in u.get("groups", [])], "items": None}
    grupos = [g for g in await c.ws("core_group_get_course_groups", {"courseid": course_id})
              if COMISION.search(g["name"])]
    filtrado = bool(comision or mias)
    if mias:
        mis = await c.ws("core_group_get_course_user_groups", {"courseid": course_id, "userid": await c.userid()})
        ids = {g["id"] for g in mis.get("groups", [])}
        grupos = [g for g in grupos if g["id"] in ids]
        if not grupos:
            sys.exit("no estás inscripto en ninguna comisión C<n>-<nn> de este curso: usá --comision C1-05")
    elif comision:
        pedidas = [x.strip().upper() for x in comision.split(",")]
        grupos = [g for g in grupos if any(p in g["name"].upper() for p in pedidas)]
        if not grupos:
            sys.exit(f"no encontré la comisión {comision} en el curso {course_id}")
    print("Comisiones:", ", ".join(g["name"] for g in grupos), flush=True)
    if filtrado:
        nombres = {g["name"] for g in grupos}
        alumnos = {k: v for k, v in alumnos.items() if v["comision"] in nombres}

    async def por_grupo(g):
        async with sem:
            try:
                r = await c.ws("gradereport_user_get_grade_items", {"courseid": course_id, "groupid": g["id"]})
            except Exception as e:  # sin permiso sobre esa comisión: se corta, no se sigue con datos parciales
                sys.exit(f"no pude leer el calificador de {g['name']}: {getattr(e, 'errorcode', e)}")
        for ug in r.get("usergrades", []):
            if ug["userid"] in alumnos:
                alumnos[ug["userid"]]["items"] = _items(ug)
        print(f"  {g['name']}: {len(r.get('usergrades', []))} alumnos", flush=True)

    await asyncio.gather(*(por_grupo(g) for g in grupos))

    async def por_alumno(uid):
        async with sem:
            r = await c.ws("gradereport_user_get_grade_items", {"courseid": course_id, "userid": uid})
        ugs = r.get("usergrades", [])
        alumnos[uid]["items"] = _items(ugs[0]) if ugs else []

    faltan = [uid for uid, a in alumnos.items() if a["items"] is None]
    if faltan:
        print(f"  {len(faltan)} alumnos fuera de comisión: de a uno", flush=True)
        await asyncio.gather(*(por_alumno(u) for u in faltan))

    json.dump({"course_id": course_id, "comisiones": [g["name"] for g in grupos] if filtrado else "todas", "bajado": datetime.datetime.now().isoformat(timespec="seconds"),
               "alumnos": list(alumnos.values())}, open(salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"OK {len(alumnos)} alumnos -> {salida}")

if __name__ == "__main__":
    consola_utf8()
    a = sys.argv[1:]
    url = a[a.index("--url") + 1] if "--url" in a else None
    com = a[a.index("--comision") + 1] if "--comision" in a else None
    asyncio.run(main(int(a[0]), a[1], url, com, "--mis-comisiones" in a))
