"""Escribe la columna «Calificacion Final» en el acta de importación de Quinttos SIN
pasar por openpyxl.

openpyxl, al guardar, borra la validación de datos del desplegable (es una extensión x14
que referencia la hoja oculta «instanciaNNNN») y las fotos de los alumnos. Acá se copia
el .xlsx original entrada por entrada y solo se reescribe la hoja «Importacion»,
cambiando las celdas F de las filas de alumnos. Cada nota va como texto, con el mismo
valor que una opción del desplegable (sharedStrings), igual que si se eligiera a mano.
"""
import re, zipfile
from xml.sax.saxutils import escape

_CELDA = re.compile(r'<c r="([A-Z]+)(\d+)"[^>]*?(?:/>|>.*?</c>)', re.S)

def _col_num(col):
    n = 0
    for ch in col:
        n = n * 26 + ord(ch) - 64
    return n

def _ruta_hoja(z, nombre):
    wb = z.read("xl/workbook.xml").decode("utf-8")
    rid = re.search(r'<sheet [^>]*name="%s"[^>]*r:id="([^"]+)"' % re.escape(nombre), wb).group(1)
    rels = z.read("xl/_rels/workbook.xml.rels").decode("utf-8")
    target = re.search(r'<Relationship [^>]*Id="%s"[^>]*Target="([^"]+)"' % rid, rels) or \
             re.search(r'<Relationship [^>]*Target="([^"]+)"[^>]*Id="%s"' % rid, rels)
    t = target.group(1).lstrip("/")
    return t if t.startswith("xl/") else "xl/" + t

def opciones_desplegable(path):
    """Las opciones válidas de la columna F (la lista de la hoja oculta)."""
    with zipfile.ZipFile(path) as z:
        hoja = _ruta_hoja(z, "Importacion")
        xml = z.read(hoja).decode("utf-8")
        # Quinttos lo guarda como extensión x14 (<xm:f>); si el acta pasó por otra
        # herramienta que lo conserva, puede venir como validación común (<formula1>).
        m = re.search(r"<xm:f>'?([^'!<]+)'?!\$A\$(\d+):\$A\$(\d+)</xm:f>", xml) or \
            re.search(r"<formula1>=?'?([^'!<]+)'?!\$A\$(\d+):\$A\$(\d+)</formula1>", xml)
        if not m:
            raise ValueError("el acta no tiene el desplegable de Quinttos: usá el archivo original descargado de Quinttos")
        sst = _shared(z)
        lista = z.read(_ruta_hoja(z, m.group(1))).decode("utf-8")
        return [sst[int(v)] for v in re.findall(r'<c r="A\d+"[^>]*t="s"[^>]*><v>(\d+)</v>', lista)]

def _shared(z):
    ss = z.read("xl/sharedStrings.xml").decode("utf-8")
    return [re.sub(r"<[^>]+>", "", x) for x in re.findall(r"<si>(.*?)</si>", ss, re.S)]

def escribir(origen, destino, notas, primera_fila=4, col="F"):
    """notas: {fila: "10" | "9" | ... | None}. None deja la celda vacía."""
    with zipfile.ZipFile(origen) as zin:
        hoja = _ruta_hoja(zin, "Importacion")
        sst = _shared(zin)
        idx = {}
        for i, s in enumerate(sst):
            idx.setdefault(s, i)
        validas = set(opciones_desplegable(origen))
        malas = {v for v in notas.values() if v is not None and v not in validas}
        if malas:
            raise ValueError(f"valores fuera del desplegable: {sorted(malas)}")
        xml = zin.read(hoja).decode("utf-8")
        cF = _col_num(col)

        def fila(m):
            r = int(m.group(1))
            cuerpo = m.group(3)
            if r < primera_fila or r not in notas:
                return m.group(0)
            celdas = [(c.group(0), _col_num(c.group(1))) for c in _CELDA.finditer(cuerpo)]
            celdas = [c for c in celdas if c[1] != cF]
            v = notas[r]
            if v is not None:
                nueva = f'<c r="{col}{r}" t="s"><v>{idx[v]}</v></c>'
                pos = next((i for i, c in enumerate(celdas) if c[1] > cF), len(celdas))
                celdas.insert(pos, (nueva, cF))
            return m.group(2) + "".join(c[0] for c in celdas) + "</row>"

        xml2 = re.sub(r'(?s)(?=<row r="(\d+)")((?:<row [^>]*?(?<!/)>))(.*?)</row>',
                      lambda m: fila(m), xml)
        with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as zout:
            for it in zin.infolist():
                data = xml2.encode("utf-8") if it.filename == hoja else zin.read(it.filename)
                zout.writestr(it, data)
