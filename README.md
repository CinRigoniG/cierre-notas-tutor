# cierre-notas-tutor

Skill de Claude Code para **tutores** de **Programación I a IV (TUPaD)**. Calcula la **nota final de cierre** de los alumnos de **tu comisión** con las notas del aula (tup.sied), y arma una planilla con la condición de cada uno: **promociona, regular (50), recursa, pendiente o sin notas**, y el motivo.

Usa **exactamente las mismas reglas** que la versión de la profesora, [cierre-notas-tupad](https://github.com/CinRigoniG/cierre-notas-tupad). La condición final la define la profesora: esta planilla te sirve para **revisar tu comisión** y para **pasársela a ella**.

> **Importante:** desde acá no se comunica ninguna nota al alumno ni se carga nada en Quinttos o en Moodle.

---

## Índice
1. [Qué necesitás](#1-qué-necesitás)
2. [Instalación](#2-instalación)
3. [Cómo se usa](#3-cómo-se-usa)
4. [Qué te va a preguntar](#4-qué-te-va-a-preguntar)
5. [Qué archivos genera](#5-qué-archivos-genera)
6. [Las reglas, en corto](#6-las-reglas-en-corto)
7. [Si hubo oral: tu planilla](#7-si-hubo-oral-tu-planilla)
8. [Problemas frecuentes](#8-problemas-frecuentes)
9. [Actualizar](#9-actualizar)
10. [Uso manual (sin Claude)](#10-uso-manual-sin-claude)

---

## 1. Qué necesitás

| Requisito | Para qué |
|---|---|
| **Claude Code** | Es quien usa la skill. |
| **La skill [tup-campus-navigator](https://github.com/Group-Active-IA/Skill-Moodle)**, instalada con su `install.sh` y con **tu** usuario del campus | Esta skill se conecta a Moodle con tus credenciales de tup-campus-navigator. No guarda ninguna propia. |
| **Python con openpyxl** | `pip install openpyxl` |
| **Git** (en Windows, con **Git Bash**) | Para instalar y actualizar. |

## 2. Instalación

Abrí **Git Bash** y ejecutá:

```bash
git clone https://github.com/CinRigoniG/cierre-notas-tutor ~/.claude/skills/cierre-notas-tutor
pip install openpyxl
```

Después **cerrá y volvé a abrir Claude Code**. Para comprobarlo, preguntale a Claude «¿qué skills tenés?»: tiene que aparecer `cierre-notas-tutor`.

## 3. Cómo se usa

Abrí Claude Code en una carpeta cualquiera y pedile:

> Armá el cierre de mi comisión de Programación 1.

> ¿Qué condición le queda a cada alumno de mi comisión en Prog 4?

> Completá mis filas del acta de Quinttos: `D:\Descargas\importacion_calificaciones_C1_-_A26_Programacion_I_2026.xlsx`

Claude:
1. **detecta tu comisión**, es decir, las comisiones del aula en las que estás inscripto. Si no la encuentra, te pregunta cuál es (por ejemplo, `C1-05`);
2. **pregunta si hubo una instancia oral** (ver la [sección 7](#7-si-hubo-oral-tu-planilla));
3. **baja las notas de tu comisión** del aula en ese momento;
4. **te muestra cómo clasificó cada actividad** (P1, P2, TPI o extraordinaria). Si algo está mal, decíselo;
5. **calcula** y te muestra el resumen y lo que hay que revisar.

## 4. Qué te va a preguntar

| Pregunta | Por qué |
|---|---|
| **¿Cuál es tu comisión?** | Solo si no la puede detectar sola. |
| **¿Hubo instancia oral en algún examen?** | El oral no está en el aula. Si lo hubo, te pide tu planilla o el link (ver la [sección 7](#7-si-hubo-oral-tu-planilla)). |
| **¿Cuáles son las condiciones para aprobar el oral?** | No están fijas: las define la profesora para cada examen. Si no las sabés, preguntáselas a ella. |
| **¿Tenés el acta de Quinttos?** | Es opcional. Si la profesora te la pasó, completa **solo las filas de tus alumnos** y deja el resto como está. |

## 5. Qué archivos genera

Todo queda en la carpeta `salida/`:

- **`Detalle_cierre_<comisión>.xlsx`**: una fila por alumno con **P1, P2 y TPI**, la **actividad de donde salió cada nota**, si rindió extraordinaria, el ajuste del oral (si hubo), la **condición**, la nota de 0 a 100, la **calificación de Quinttos** y el **motivo**. Los colores marcan la condición: verde promociona, amarillo regular, rojo recursa y violeta pendiente. La hoja «Resumen» muestra cuántos alumnos hay en cada condición y la fecha en que se bajaron las notas.
- **Si pasaste el acta:** `<acta>_CALCULADO_<comisión>.xlsx`, el acta de Quinttos con tus filas completas, con el desplegable intacto.

## 6. Las reglas, en corto

El detalle completo está en **[`reglas.md`](reglas.md)**. Este es el resumen:

**De dónde sale cada nota**
- **P1, P2 y TPI**: la **mejor** nota entre todas las instancias. Sin nota en ninguna, vale 0.
- **Extraordinaria de un parcial**: vale como máximo 50, y el alumno queda **regular siempre**.
- **Prog III y IV, P2 con desarrollo, cuestionario y oral**:

  | Desarrollo | Cuestionario | Oral | Nota del parcial |
  |---|---|---|---|
  | menos de 60 | — | — | la del desarrollo |
  | 60 o más | menos de 60 | — | la del cuestionario |
  | 60 o más | 60 o más | aprobado | **la del cuestionario** |
  | 60 o más | 60 o más | desaprobado | regular (50) |
  | 60 o más | 60 o más | sin confirmar | **Pendiente** |

**Condición final**

| Condición | Cuándo | Quinttos |
|---|---|---|
| **Recursa** | algún parcial con menos de 40, o ausente | 1 o 2 |
| **Promociona** | P1, P2 y TPI con 60 o más, sin extraordinaria y sin oral desaprobado. Nota: `((P1 + P2) / 2) × 0,3 + TPI × 0,7` | 6 a 10 |
| **Regular** | todo lo demás: un parcial entre 40 y 59, extraordinaria, oral desaprobado, sin TPI o TPI con menos de 60 | 5 |
| **Pendiente** | promocionaría, pero falta confirmar el oral | (vacío) |
| **Sin notas** | todo en 0 | (vacío) |

## 7. Si hubo oral: tu planilla

El resultado del oral **no está en el aula**, y la skill **nunca lo inventa**. Cuando hubo oral:

1. Claude te pide **tu planilla del oral**: un .xlsx o .csv que subas, o el link de Google Sheets. Si el link es privado, descargalo como .xlsx o compartilo como «cualquier persona con el link».
2. Te pregunta las **condiciones de aprobación** del oral.
3. Te muestra, alumno por alumno, la nota del aula al lado del resultado del oral, y marca lo que no cierra: alumnos que están en tu planilla pero no en el aula, o al revés.
4. **Vos confirmás** el resultado de cada alumno, uno por uno o en bloque, por ejemplo «los que tienen las dos preguntas bien aprobaron».
5. Guarda lo confirmado en `ajustes_<materia>.csv`, que queda como registro de qué se confirmó y de dónde salió.

Si no tenés la planilla, igual calcula, pero los alumnos que dependían del oral para promocionar quedan **Pendientes**. Pasale la planilla a la profesora o volvé a correrlo cuando la tengas.

<details>
<summary>Formato del archivo de ajustes (por si lo querés armar o revisar a mano)</summary>

Un ajuste por línea, separado por `;`. El alumno se identifica con el email o con «APELLIDO NOMBRE» como figura en Moodle. Las líneas que empiezan con `#` son notas.

```text
# Oral P2: aprobado = las dos preguntas conceptuales bien
alumno;examen;nota;motivo
alumno1@mail.com;ORAL-P2;APROBADO;oral 27/11, planilla C4-05
alumno2@mail.com;ORAL-P2;DESAPROBADO;oral 27/11, planilla C4-05
PEREZ JUAN;P2;75;nota confirmada
GOMEZ ANA;REGULAR;;no puede promocionar
```

Se puede guardar desde Excel o el Bloc de notas: la skill lee cualquier codificación. Si una línea tiene un error, no calcula nada y te dice cuál revisar.
</details>

## 8. Problemas frecuentes

| Problema | Qué hacer |
|---|---|
| «no estás inscripto en ninguna comisión» | Decile a Claude cuál es tu comisión, por ejemplo «soy tutor de C1-05». |
| «no pude leer el calificador de …: nopermissiontoviewgrades» | Tu usuario no tiene acceso a las notas de esa comisión. Avisale a la profesora: no sigas con datos parciales. |
| «el acta no tiene el desplegable de Quinttos» | El acta pasó por otra herramienta que borró la validación de datos. Pedile a la profesora el archivo original descargado de Quinttos. |
| Error de codificación (UTF-8) | Actualizá la skill (ver la [sección 9](#9-actualizar)). |
| Un alumno con «parcial (revisar)» en la columna Cruce | Su nombre en el acta y en Moodle no coincide del todo. Fijate que sea la misma persona. |
| Muchos «Pendiente» en Prog III o IV | Falta tu planilla del oral (ver la [sección 7](#7-si-hubo-oral-tu-planilla)). |
| Una nota no coincide con lo que esperabas | Mirá la columna de instancia: dice de qué actividad salió cada nota. Si en el aula falta cargar algo, cargalo y volvé a correr la skill. |

## 9. Actualizar

```bash
git -C ~/.claude/skills/cierre-notas-tutor pull
```

Las reglas las mantiene la profesora y se actualizan desde acá. **No las cambies en tu copia:** si notás algo raro, avisá, para que todo el equipo calcule igual. La versión de las reglas figura arriba de todo en [`reglas.md`](reglas.md).

## 10. Uso manual (sin Claude)

```bash
S=~/.claude/skills/cierre-notas-tutor/scripts
VENV=~/.claude/skills/tup-campus-navigator/.venv/Scripts/python.exe

# Bajar las notas de tu comisión (74 = Prog I, 81 = Prog II, 82 = Prog III, 57 = Prog IV)
$VENV $S/bajar_calificador.py 74 calificador.json --mis-comisiones      # o --comision C1-05

# Ver la clasificación de las actividades
python $S/calcular_cierre.py calificador.json - salida C1-05 --solo-instancias

# Calcular (sin acta: "-"; con acta: la ruta del .xlsx de Quinttos)
python $S/calcular_cierre.py calificador.json - salida C1-05 --comision C1-05 [--ajustes ajustes.csv]
```
