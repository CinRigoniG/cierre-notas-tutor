---
name: cierre-notas-tutor
description: >-
  Para el TUTOR de una comisión de Programación I a IV (TUPaD): calcula la nota final de
  cierre de SUS alumnos (promociona / regular 50 / recursa / sin nota) desde el
  calificador de Moodle (tup.sied), con las mismas reglas que usa la profesora, y arma
  una planilla de su comisión. Usala cuando un tutor pida "el cierre de mi comisión",
  "las notas finales de mis alumnos", "quién promociona en mi comisión", "qué condición
  le queda a cada uno", "completá mis filas del acta de Quinttos".
---

# Cierre de notas: vista del tutor (Prog I a IV)

Esta skill hace el mismo cálculo que la de la profesora (`cierre-notas-tupad`), pero
solo para la comisión del tutor. Las reglas están en `reglas.md` y son las mismas para
todo el equipo. **No las cambies acá.** Si algo no cierra, avisale a la profesora: la
condición final la define ella.

## Requisitos
- La skill **tup-campus-navigator** instalada con su `install.sh`, con el usuario del
  tutor. Esta skill usa su cliente de Moodle, su venv y sus credenciales, y no guarda
  ninguna propia.
- Un `python` con **openpyxl**: `pip install openpyxl`.

## Entradas
- **Materia**, en tup.sied (cohorte A2026): Prog I = curso 74, Prog II = 81, Prog III = 82
  y Prog IV = 57. Para otras cohortes, ver `aulas.json` de tup-campus-navigator.
- **Prog III y IV**: el P2 tiene desarrollo, cuestionario y **oral**. Con el desarrollo
  aprobado y el oral aprobado, el parcial vale **la nota del cuestionario**. Con el oral
  desaprobado, queda regular. Si el oral no está confirmado, el alumno queda **Pendiente**
  (ver la tabla en `reglas.md`). La tabla de instancias del paso 2 muestra
  `P2: nota = desarrollo + cuestionario + oral`. Si una materia no muestra lo que
  esperás, revisalo antes de calcular.
- **Comisión**: si no la dice, usá `--mis-comisiones`, que toma las comisiones en las que
  está inscripto el tutor. Si no figura en ninguna, preguntale cuál es (por ejemplo, C1-05).
- **Acta de Quinttos** (opcional): el `importacion_calificaciones_*.xlsx` original, si la
  profesora se lo pasó. Si viene, se completan **solo** las filas de sus alumnos, con el
  desplegable intacto. Si no viene, el detalle se arma con el padrón de Moodle.

## Paso 0: ¿hubo instancia oral? (no se saltea)
Antes de calcular, preguntá: **«¿En algún examen de esta materia hubo instancia oral?»**
Por ejemplo, el P2 de Prog IV. El resultado del oral no está en el aula.

Si la respuesta es sí:
1. Pedile al tutor **su planilla o el link** donde registró el resultado del oral de su
   comisión. Puede ser un .xlsx o .csv que suba, o un link de Google Sheets. Si el
   link no se puede leer (está privado), pedí que lo descarguen como .xlsx o que lo
   compartan como «cualquier persona con el link».
2. **Verificá la instancia.** Para cada alumno con oral, mostrá en una tabla la nota del
   aula de ese examen y lo que dice la planilla del oral. Marcá lo que no cierra: alumnos
   de la planilla que no están en el aula, alumnos que rindieron en el aula pero no
   figuran en la planilla, o resultados ambiguos.
3. **Preguntá las condiciones de aprobación del oral.** No las supongas: pueden cambiar
   de un examen a otro, por ejemplo «las dos preguntas conceptuales bien» o «al menos
   una». Con esas condiciones, mostrá qué alumnos quedarían con el oral aprobado y cuáles
   con el oral desaprobado según la planilla.
4. **Pedí que confirmen el resultado del oral y la nota que queda**, alumno por alumno o
   en bloque. No completes nada por tu cuenta.
5. Escribí lo confirmado en `ajustes_<materia>.csv`, en la carpeta de trabajo, y pasalo
   con `--ajustes`. Un ajuste por línea, `alumno;examen;nota;motivo`:
   - `alumno;ORAL-P2;APROBADO;oral 27/11, planilla C4-05`: con el desarrollo aprobado,
     el parcial vale el cuestionario.
   - `alumno;ORAL-P2;DESAPROBADO;oral 27/11, planilla C4-05`: queda regular (50).
   - `alumno;P2;75;motivo`: una nota confirmada para el examen, que reemplaza todo lo
     anterior. También vale `P1` o `TPI`.
   - `alumno;REGULAR;;motivo`: no puede promocionar.

   La primera línea es un comentario con las condiciones de aprobación, por ejemplo
   `# Oral P2: aprobado = las dos preguntas conceptuales bien (confirmado por X)`.
   Queda en la hoja Resumen del detalle. El archivo queda como registro de qué se
   confirmó.

Si el tutor no tiene la planilla, calculá igual: los alumnos que dependían del oral
para promocionar quedan **Pendiente**, con la línea vacía. Decile cuántos son.

## Pasos

Los scripts usan el venv de tup-campus-navigator para bajar los datos, porque ese venv
tiene httpx, y el `python` del sistema para calcular, porque ese tiene openpyxl.

```bash
S=~/.claude/skills/cierre-notas-tutor/scripts
VENV=~/.claude/skills/tup-campus-navigator/.venv/Scripts/python.exe
mkdir -p cierre && cd cierre

# 1. Bajar el calificador de la comisión
$VENV $S/bajar_calificador.py 74 calificador.json --mis-comisiones   # o --comision C1-05

# 2. Revisar cómo quedó clasificada cada instancia (no se saltea)
python $S/calcular_cierre.py calificador.json - salida C1-05 --solo-instancias

# 3. Calcular (agregá --ajustes ajustes_<materia>.csv si hubo oral; ver paso 0), sin acta:
python $S/calcular_cierre.py calificador.json - salida C1-05 --comision C1-05
#    o con el acta de Quinttos:
python $S/calcular_cierre.py calificador.json <acta.xlsx> salida C1-05 --comision C1-05
```

En el paso 2, mostrale al tutor la tabla de instancias (P1, P2, TPI y extraordinarias).
Si hay algo raro, como una instancia mal nombrada o una extraordinaria vacía cuando la
fecha ya pasó, se corrige con `--instancias override.json`; ver `calcular_cierre.py`.

## Salidas (en `salida/`)
- `Detalle_cierre_<comisión>.xlsx`: una fila por alumno con P1, P2 y TPI, la instancia
  de donde salió cada nota, si rindió extraordinaria, la condición, la nota de 0 a 100,
  la calificación para Quinttos y el motivo.
- Con acta, además: `<acta>_CALCULADO_<comisión>.xlsx`, el acta con solo sus filas
  completas y el resto sin tocar.

## Qué decirle al tutor
- Si el calificador da error de permiso (`nopermissiontoviewgrades`), es que no tiene
  acceso a esa comisión: no sigas con datos parciales.
- Revisá las filas «parcial (revisar)» de la columna Cruce: son cruces de nombre entre el
  acta y Moodle que no son idénticos.
- **La nota no se comunica al alumno ni se carga en Quinttos desde acá.** La planilla
  sirve para revisar y para pasársela a la profesora, que es quien cierra el acta.

## Mantenimiento
`reglas.md` y `scripts/` son copia idéntica de los de `cierre-notas-tupad`. Si cambia
una regla, se cambia allá y se copia acá en el mismo paso.
