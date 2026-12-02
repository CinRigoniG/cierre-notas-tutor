# Condiciones de cierre: Programación I a IV (TUPaD, cursada A2026)

Versión 6, del 02/12/2026, con las decisiones de la profesora. Desde la versión 3 incluye Prog III y IV, con las mismas reglas. Esta es la única fuente de las reglas: el script `scripts/calcular_cierre.py` las implementa tal cual. Si cambia una regla, se cambia acá y en el script al mismo tiempo.

---

## 1. Datos de entrada por alumno

Todas las notas están en escala 0 a 100 y se toman del calificador de Moodle.

| Dato | Cómo se obtiene |
|---|---|
| **P1** | La **mejor** nota entre todas las instancias del 1er parcial: parcial, recuperatorio y extraordinaria. Si el parcial tiene dos partes, ver abajo. |
| **P2** | Lo mismo para el 2do parcial. |
| **TPI** | La **mejor** nota entre todas las instancias del Trabajo Integrador, **incluida la extraordinaria**. |
| **Rindió extraordinaria** | Sí, si tiene nota en **alguna** instancia extraordinaria de un parcial, sea del P1 o del P2. |

- Un parcial o un TPI sin nota en ninguna instancia vale **0**.
- **Las notas de la instancia extraordinaria de un parcial valen como máximo 50.** Moodle guarda la nota real del cuestionario, por ejemplo 100, pero quien aprueba en extraordinaria queda regular con 50, así que para el cálculo se toma `mín(nota; 50)`.
- **Parciales con dos partes y oral** (Prog III y IV: el P2 tiene una tarea de desarrollo, un cuestionario y una instancia oral). De cada parte se toma la mejor instancia, y la nota del parcial se define así:

  | Desarrollo | Cuestionario | Oral | Nota del parcial |
  |---|---|---|---|
  | menos de 60 | — | — | la del desarrollo |
  | 60 o más | menos de 60 (o sin nota) | — | la del cuestionario |
  | 60 o más | 60 o más | **aprobado** | **la del cuestionario** |
  | 60 o más | 60 o más | desaprobado | 50: queda **regular** |
  | 60 o más | 60 o más | sin confirmar | **Pendiente**: línea vacía hasta confirmar el oral |

  Las **condiciones de aprobación del oral** no son fijas: se preguntan en cada cierre, por ejemplo «las dos preguntas conceptuales bien», y quedan registradas en el archivo de ajustes. Si rindió una extraordinaria, el oral no se pide, porque ya queda regular. *Supuesto a validar:* con el cuestionario por debajo de 60, el oral no cambia la condición (como mucho, regular), así que no se exige.

  Una parte es obligatoria si tiene alguna instancia que no sea extraordinaria. Si una extraordinaria tiene una parte que en las demás instancias no existe (por ejemplo, el cuestionario de código del P1 extraordinario de Prog IV), su nota, con tope de 50, también cuenta como nota de ese parcial.
- **Lo que no está en el aula.** Si la profesora pasa una lista de alumnos que no pueden promocionar, esos alumnos van con 50, salvo que recursen.
- No cuentan: modelos de parcial, ítems «test», simulacros, ni ítems marcados «[Borrado en progreso]».
- Las copias de un turno, por ejemplo «Turno mañana (copia)», sí cuentan como esa misma instancia.

### Instancias orales (y todo lo que no está en el aula)
Una instancia oral de un examen no figura en el calificador de Moodle. **Si en algún examen hubo una instancia oral, no se cierra con la nota del aula sola**:
1. Se le pide al tutor de la comisión **su planilla o el link** donde registró el resultado del oral.
2. Se verifica la instancia: para cada alumno que tuvo oral, se pone lado a lado la nota del aula y el resultado de la planilla.
3. **Se preguntan las condiciones de aprobación del oral** y, con ellas, **el tutor confirma el resultado de cada alumno**: oral aprobado o desaprobado. Puede confirmar también una nota de 0 a 100 para el examen, o «no puede promocionar» (regular, 50).
4. Solo lo confirmado se carga como **ajuste**, con el motivo y la fuente («oral 27/11, planilla de C4-05»). En el detalle queda en la columna «Ajuste confirmado».

Nunca se deduce el resultado de un oral. Si no hay planilla ni confirmación, el alumno que dependía del oral para promocionar queda **Pendiente**, con la línea vacía, y se avisa cuántos quedaron así.

## 2. Reglas, en orden de prioridad

Se evalúan de arriba hacia abajo. La primera que se cumple define la condición. No se redondea nada antes de clasificar: un 59,67 es menos de 60 y un 39,9 es menos de 40.

Antes de aplicar las reglas se separan dos casos que van con **línea vacía** en Quinttos:
- el alumno del acta no está en el aula de Moodle;
- el alumno está en Moodle, pero no tiene ninguna nota en parciales ni en el TPI (todo 0).

### Regla 1: RECURSA
**Condición:** `P1 < 40` **o** `P2 < 40`. Incluye el parcial ausente.

**Nota:** `mín(NF; 20)`, con `NF = ((P1 + P2) / 2) × 0,3 + TPI × 0,7`.

Esta regla le gana a todo lo demás. Por ejemplo, un parcial con 95, el otro con 30 y TPI con 90 recursa con 20.

### Regla 2: PROMOCIÓN
**Condición:** se cumplen las tres cosas:
- `P1 ≥ 60` **y** `P2 ≥ 60`;
- `TPI ≥ 60`, en cualquier instancia, extraordinaria incluida;
- **no** rindió ninguna instancia extraordinaria de parciales.

**Nota:** `NF = ((P1 + P2) / 2) × 0,3 + TPI × 0,7`, que equivale a 15 % P1 + 15 % P2 + 70 % TPI. Como las tres notas son de 60 o más, nunca da menos de 60.

### Regla 3: REGULAR (nota 50)
Se aplica a quien no recursa ni promociona:
- algún parcial entre 40 y 59,99;
- desaprobó el oral de un parcial con dos partes, o figura en la lista de la profesora;
- rindió alguna instancia extraordinaria de parcial. Va con **50 siempre**, aunque ya tuviera el parcial aprobado en otra instancia: si rindió la extraordinaria es porque desaprobó el oral;
- parciales aprobados **sin TPI**;
- parciales aprobados con **TPI desaprobado**, es decir, entregado con menos de 60.

**Nota:** 50.

### Tabla resumen

| P1 / P2 | Extraordinaria | TPI | Condición | Nota | Quinttos |
|---|---|---|---|---|---|
| Alguno < 40 o ausente | — | cualquiera | Recursa | mín(NF; 20) | 1 o 2 |
| Ambos ≥ 60 | no | ≥ 60 | Promoción | NF | 6 a 10 |
| Ambos ≥ 60 | no | falta o < 60 | Regular | 50 | 5 |
| Ambos ≥ 40 | sí | cualquiera | Regular | 50 | 5 |
| Alguno entre 40 y 59 | — | cualquiera | Regular | 50 | 5 |
| Sin ninguna nota, o no está en Moodle | | | — | — | (vacío) |

## 3. Pasaje a la escala de Quinttos
`Calificación = redondeo(Nota / 10)`, con la mitad hacia arriba: 64,9 da 6 y 65,0 da 7. Si el redondeo da 0, se carga **1**, porque quien llegó a este paso rindió algo. **No se usa `Au.`**: los ausentes quedan con la línea vacía.

## 4. Cruce entre el acta y Moodle
El acta de Quinttos tiene matrícula, DNI y «APELLIDO NOMBRES». Moodle no le muestra al docente ni el DNI ni el usuario, así que el cruce es **por nombre**. Se normaliza (mayúsculas, sin tildes ni signos) y se prueba en este orden:
1. `apellido + nombre` idéntico;
2. las mismas palabras en otro orden;
3. todas las palabras de uno están dentro del otro, con un único candidato. Este caso se marca **«parcial (revisar)»** y hay que mirarlo a mano antes de cargar.

Los alumnos que quedan sin cruzar de cada lado se listan en el detalle: «no está en Moodle» y la hoja «En Moodle, no en el acta».

Si la profesora confirma que un alumno del acta y uno de Moodle son la misma persona aunque el nombre no coincida (por ejemplo, porque cambió el apellido en el aula), ese cruce se carga en un archivo de cruces confirmados (`--cruces`) y le gana al cruce automático. Nunca se cruza por parecido sin esa confirmación.

## 5. Ejemplos de control

| P1 | P2 | TPI | Extraord. | Condición | Nota | Quinttos |
|---|---|---|---|---|---|---|
| 90 | 80 | 85 | no | Promoción | 85 | 9 |
| 60 | 60 | 60 | no | Promoción | 60 | 6 |
| 100 | 99 | 100 | sí (P2) | Regular | 50 | 5 |
| 95 | 59,67 | 100 | no | Regular | 50 | 5 |
| 90 | 85 | — | no | Regular | 50 | 5 |
| 90 | 85 | 45 | no | Regular | 50 | 5 |
| 100 | 30 | 95 | no | Recursa | mín(86; 20) = 20 | 2 |
| 80 | 30 | 30 | no | Recursa | mín(37,5; 20) = 20 | 2 |
| 100 → 50 (extraord.) | — | — | sí | Recursa | mín(7,5; 20) = 7,5 | 1 |
| — | — | — | — | Sin notas | — | (vacío) |
