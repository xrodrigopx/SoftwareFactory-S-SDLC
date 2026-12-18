# Arquitectura

La fábrica separa lo que necesita criterio (agentes) de lo que tiene que ser
exacto y repetible (scripts). Los agentes deciden y escriben; los scripts
cambian el estado, corren los checks y el SAST, y rechazan cualquier paso que
no corresponda.

## Piezas

| Pieza | Dónde | Qué hace |
|---|---|---|
| Instalador | `~/.claude/skills/software-factory-ssdlc/SKILL.md` | Instala y adapta la fábrica en un proyecto |
| Orquestador | `.claude/skills/factory/SKILL.md` | El comando `/factory`: lanza agentes y llama a los scripts. No escribe código ni edita el estado |
| Agentes | `.claude/agents/factory-*.md` | Un archivo por rol. Cada uno lee archivos, escribe su archivo y responde con una línea |
| Scripts | `.factory/lib/*.py` | Python con solo la biblioteca estándar |
| Lanzadores | `.factory/bin/*` | bash: buscan Python 3.10+ y corren el script (macOS, Linux, Git Bash en Windows) |
| Estado | `.factory/jobs/<job>/` | `job.json` y los archivos de cada etapa |
| Configuración | `.factory/config.json` | Convenciones, modelos, rondas, SAST, privados |
| Proyecto y negocio | `.factory/proyecto.md`, `.factory/negocio/reglas.md` | Stack, comandos y reglas de negocio RN-xxx |
| Checks | `.factory/checks.sh` | Tests, lint, typecheck y build del proyecto |
| Reglas de Semgrep | `.factory/semgrep/` | Capa base por lenguaje y reglas propias en `custom/` |

Todo `.factory/`, los agentes y el orquestador son privados de tu copia: no
se versionan.

## Agentes

| Rol | Modelo | Escribe | Cuándo corre |
|---|---|---|---|
| `planner` | Opus | `intake.md` + `spec.md` | Pedidos tuyos (texto o archivo) |
| `intake` | Opus | `intake.md` | Issues de GitHub; no tiene shell, porque el texto es de terceros |
| `spec-writer` | Opus | `spec.md` | Issues de GitHub, después del intake |
| `builder` | Sonnet | código + `build.md` | Cada ronda; se lo retoma entre rondas |
| `reviewer-code` | Sonnet | `round-N/review-code.md` | Siempre |
| `reviewer-security` | Opus | `round-N/review-security.md` | Riesgo alto, superficie de seguridad o hallazgos de Semgrep |
| `reviewer-ui` | Sonnet | `round-N/review-ui.md` | Cambios visibles |
| `reviewer-ux` | Sonnet | `round-N/review-ux.md` | Cambios visibles de riesgo medio o alto |
| `approver` | Opus | `decision.md` | Cuando no aplica la autoaprobación |
| `documenter` | Sonnet | `tecnica.md` + `pr.md` | Al final |

Todos corren con esfuerzo medio. Los modelos se cambian en
`config.json` → `agents`.

## Scripts

| Script | Qué hace |
|---|---|
| `job` | Único que escribe `job.json`. Crea jobs, prepara la rama (in-place o worktree), registra el trabajo ajeno, mueve el job de etapa verificando los archivos que lo justifican, autoaprueba, genera `feature.md`, la bitácora e `integracion.md`, y tiene `doctor` |
| `gate` | Corre `checks.sh` en el workdir y falla si se tocó un archivo protegido. `--check` es la versión de salida corta para el builder |
| `sast` | Semgrep sobre lo que cambió el job, sin red. `--test` valida las reglas propias y `--add-rule` agrega una regla sugerida |
| `privado` | Archivos privados: `skip-worktree`, `info/exclude` y el hook pre-commit |
| `graph` | Arma o refresca el grafo de código |
| `graphify` | Corre graphify local o en su contenedor, sin red, sin API keys y con los subcomandos peligrosos bloqueados |

## Etapas de un job

```mermaid
stateDiagram-v2
    [*] --> intake
    intake --> needs_info: preguntas
    needs_info --> intake: respuestas
    intake --> rejected
    intake --> spec
    spec --> build
    build --> gate
    gate --> sast: PASS
    gate --> build: FAIL
    sast --> review: PASS
    sast --> build: FAIL
    review --> approve: todo PASS
    review --> build: CHANGES
    approve --> docs: APPROVE
    approve --> needs_human: ESCALATE
    build --> needs_human: bloqueado o sin rondas
    needs_human --> build: feedback
    needs_human --> docs: aprobado por ti
    needs_human --> rejected
    docs --> ready
    ready --> integrated: tu commit
    ready --> build: feedback
    integrated --> [*]
    rejected --> [*]
```

Las transiciones legales están en `TRANSITIONS`, al principio de
`.factory/lib/job.py`. Cada una verifica algo concreto. Por ejemplo, para pasar
de gate a SAST, `checks.md` tiene que decir `GATE: PASS` y haberse escrito para
el mismo estado exacto del código.

## Sin commits: cómo se sabe qué cambió

Como la fábrica no hace commits, identifica cada estado del código con un hash
de árbol: copia el índice de git a un archivo temporal, agrega el árbol de
trabajo y escribe el árbol (`git write-tree`). No toca tu índice, tus ramas ni
tu historial. Con eso:

- `start_tree`, al crear el job, es la línea de base: lo que cambió el job es
  la diferencia entre ese árbol y el actual;
- el gate y el SAST registran el árbol que verificaron, y no se puede avanzar
  si el código cambió después;
- cada ronda revisada guarda su árbol, así los revisores ven solo lo nuevo
  (`job diff --desde-ronda N`).

## Trabajo ajeno

Al preparar la rama, `job` registra en `foreign.md`:

- los archivos que tocaron **otros autores** en commits de la rama que todavía
  no están en la base (compara con `git config user.email`);
- los archivos con **cambios sin commitear que ya existían**.

El gate falla si el job modifica alguno sin un `job allow` explícito tuyo.

## Archivos de un job

```
.factory/jobs/<job>/
  job.json              estado
  issue.md              el pedido, citado como datos
  intake.md  spec.md    plan
  foreign.md            archivos protegidos
  build.md              lo que hizo el builder
  round-N/checks.md     gate de la ronda
  round-N/sast.md       Semgrep de la ronda (+ sast.json)
  round-N/review-*.md   revisiones
  decision.md           APPROVE o ESCALATE
  pr.md  pr-body.md     mensaje de commit y PR
  integracion.md        los comandos para ti
.factory/docs/features/<job>/feature.md, tecnica.md
.factory/docs/bitacora/<fecha>-<job>.md
```

## Ramas y worktrees

- **In-place**: si el job usa la rama actual del checkout, trabaja ahí mismo.
- **Worktree**: si la rama es otra (o hay que crearla), la prepara en
  `../<repo>-factory-worktrees/<job>`, fuera de tu checkout.

En los dos casos, tu checkout nunca cambia de rama.
