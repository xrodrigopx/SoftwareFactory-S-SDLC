# Uso

Todo se hace desde Claude Code, dentro del proyecto donde instalaste la
fábrica, con el comando `/factory`. Conviene abrir **una sesión nueva por
feature** y usar **Sonnet** como modelo de la sesión: el orquestador solo
coordina, y los agentes usan su propio modelo (Opus para planificar, aprobar y
revisar seguridad; Sonnet para el resto).

## Comandos

| Comando | Qué hace |
|---|---|
| `/factory <pedido>` | Nuevo job desde un texto |
| `/factory archivo <ruta>` | Nuevo job desde un archivo |
| `/factory github <n>` | Nuevo job desde un issue de GitHub, en solo lectura |
| `/factory issues` | Lista los issues abiertos asignados a ti en GitHub |
| `/factory continuar` | Retoma los jobs en curso (por ejemplo, tras cerrar la sesión) |
| `/factory estado` | Resumen de jobs y qué espera cada uno de ti |
| `/factory integrado <job>` | Cierra un job después de que hiciste el commit |
| `/factory bitacora [desde AAAA-MM-DD]` | Bitácora de todos los desarrollos por fecha |
| `/factory <cualquier otra cosa>` | Responder preguntas, dar feedback, aprobar, rechazar, permitir un archivo |

GitHub solo se consulta con `/factory github` y `/factory issues`. La fábrica
nunca comenta, etiqueta ni modifica issues o PRs.

## La rama

- Por defecto, el job trabaja en **la rama en la que estás**, directamente en
  tu checkout.
- Si estás en una rama protegida (la base, `main`, `develop`...), la fábrica
  propone un nombre según la convención del proyecto y, cuando confirmas, crea
  la rama en un **worktree aparte**, fuera de tu checkout. Tu checkout no
  cambia de rama.
- La fábrica no trabaja nunca sobre una rama protegida. Si de verdad lo
  quieres, tienes que quitarla de `branch.protected` en `.factory/config.json`.

## Qué pasa con un pedido

1. **Plan** (`planner`, Opus): decide si el pedido es claro y entra en un solo
   cambio, califica el riesgo y escribe el spec con requerimientos, reglas de
   negocio, criterios de aceptación y casos de abuso. Si el pedido depende de
   una regla de negocio que no está definida, **te pregunta** en vez de
   inventarla.
2. **Build** (`builder`, Sonnet): escribe el código y los tests en la rama,
   **sin commit**.
3. **Gate** (script): corre `.factory/checks.sh` (tests, lint, build) y verifica
   que no se tocaron archivos protegidos.
4. **SAST** (script): Semgrep sobre las líneas que cambió el job. Los
   hallazgos nuevos graves devuelven el job al builder.
5. **Revisión**: en paralelo, los revisores que pide el riesgo: `code` siempre,
   `security` si hay superficie de seguridad o hallazgos de Semgrep, y `ui`
   (más `ux` en riesgo medio o alto) si hay cambios visibles.
6. **Aprobación**: los cambios de riesgo bajo, con todo en verde y sin tocar
   rutas sensibles, se aprueban solos. El resto lo decide el `approver` (Opus),
   que aprueba o **te escala** una pregunta concreta.
7. **Documentación** (`documenter`): documentación técnica, mensaje de commit y
   descripción del PR.
8. **Listo para integrar**: recibes `integracion.md`.

Si el gate, el SAST o un revisor piden cambios, el job vuelve al builder. Hay
como máximo 2 rondas; después, te pregunta a ti.

## Cuando la fábrica te necesita

- **Preguntas del plan**: respóndelas en el chat. Si definen reglas de negocio,
  se agregan a `.factory/negocio/reglas.md`.
- **Escalamiento del approver**: puedes
  - **aprobar** («apruebo»): pasa a documentación;
  - **dar feedback** («cambia X»): otra ronda de build. Tus respuestas a lo que
    escaló cuentan como decisión, así que no vuelve a frenar por lo mismo;
  - **rechazar** («descártalo porque…»).
- **Archivos protegidos**: si la feature necesita tocar un archivo que modificó
  otra persona en la rama, o que tenías con cambios sin commitear, la fábrica
  te pregunta. Solo lo toca si autorizas **ese archivo** explícitamente.
- **Herramientas faltantes**: si Semgrep no puede correr (por ejemplo, Docker
  apagado), el job se detiene y te dice qué falta.

## Integrar

`integracion.md` (en `.factory/jobs/<job>/`) trae, listos para copiar:

```bash
cd <workdir>
git status --short
git diff -- <archivos de la feature>
git add -- <solo los archivos de la feature>
git diff --cached --name-only
git commit -m '<mensaje según tu convención>'
git push -u origin <rama>
gh pr create --base <destino> --head <rama> --title '<título>' --body-file <pr-body.md>
```

La fábrica no ejecuta ninguno. Agrega solo los archivos que cambió el job:
tus otros cambios sin commitear y los archivos privados quedan afuera, y el
hook pre-commit local rechaza cualquier archivo privado que llegue al stage.

Después del commit, avisa con `/factory integrado <job>`.

## Documentos de cada feature

Por defecto quedan en `.factory/docs/` (privados). En la instalación puedes
elegir que vayan al repo, por ejemplo en `docs/factory/`, y viajen en tus PR.

| Archivo | Contenido |
|---|---|
| `features/<job>/feature.md` | Pedido, alcance, requerimientos, reglas de negocio, casos de abuso, **checklist**, criterios de aceptación, **hallazgos** por ronda (tests, SAST, revisiones), archivos cambiados y trabajo ajeno protegido. Se regenera en cada etapa. |
| `features/<job>/tecnica.md` | Documentación técnica breve: diseño, reglas implementadas, interfaces, datos, seguridad y cómo probarlo. |
| `bitacora/<fecha>-<job>.md` | Cada transición del job con fecha y hora. |

`/factory bitacora` muestra la bitácora de todos los jobs ordenada por fecha.

## Tablero

```bash
cd .factory
python3 -m http.server   # en Windows: python -m http.server o py -3 -m http.server
```

Abre http://localhost:8000/dashboard.html: cada job es una tarjeta que avanza
por las etapas, con los resultados de tests, SAST y revisiones de cada ronda.
Al hacer clic se ven todos sus archivos.

## Reglas de Semgrep sugeridas

Cuando el revisor de seguridad encuentra un problema real que podría
repetirse, propone una regla de Semgrep con su prueba. Al terminar el job, la
fábrica te pregunta si la agregas; si dices que sí, se guarda en
`.factory/semgrep/custom/sugeridas/` solo si pasa su prueba.
