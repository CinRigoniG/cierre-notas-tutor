# cierre-notas-tutor

Skill de Claude Code para **tutores** de Programación I a IV (TUPaD). Calcula la nota final de cierre de los alumnos de **tu comisión** desde el calificador de Moodle (tup.sied) y arma una planilla con la condición de cada uno: promociona, regular (50), recursa o sin nota.

Usa las mismas reglas que la versión de la profesora, [cierre-notas-tupad](https://github.com/CinRigoniG/cierre-notas-tupad). Están en [`reglas.md`](reglas.md).

## Requisitos
1. **La skill [tup-campus-navigator](https://github.com/Group-Active-IA/Skill-Moodle)**, instalada con su `install.sh` y con tu usuario del campus.
2. **La librería openpyxl de Python:** `pip install openpyxl`.

## Instalación
Desde Git Bash:
```bash
git clone https://github.com/CinRigoniG/cierre-notas-tutor ~/.claude/skills/cierre-notas-tutor
```
Después reiniciá Claude Code.

Para actualizar a la última versión de las reglas:
```bash
git -C ~/.claude/skills/cierre-notas-tutor pull
```

## Uso
En Claude Code, escribí «armá el cierre de mi comisión de Prog 1». Si la profesora te pasó el acta de Quinttos, pasásela también y completa solo las filas de tus alumnos.

La planilla es para revisar y para pasársela a la profesora. La condición final y la carga en Quinttos las hace ella. No cambies las reglas en tu copia: si notás algo, avisá.
