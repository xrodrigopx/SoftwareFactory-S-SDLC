---
name: software-factory-ssdlc
description: Instala o actualiza la software factory S-SDLC (intake, spec, build, tests, SAST con Semgrep, revisiones, aprobación, documentación) en el proyecto actual, sin importar el stack, a partir de su código y su lógica de negocio. Úsalo cuando el desarrollador pide instalar, configurar o actualizar la software factory en un proyecto, o le pasa la lógica de negocio de un proyecto para montarle la fábrica.
---

# Instalar la software factory S-SDLC

Instalas en el proyecto actual una fábrica que lleva cada feature o issue por
intake → spec → build → tests → SAST (Semgrep) → revisiones → aprobación →
documentación, y termina entregando al desarrollador los comandos de commit,
push y PR. Las piezas están en `template/` dentro de la carpeta de este skill
(Claude Code la muestra como "Base directory" al cargarlo). En adelante,
`<skill>` es esa carpeta y `<repo>` la raíz del proyecto
(`git rev-parse --show-toplevel`).

## Reglas de la instalación

- **No haces commit, push ni PR, ni cambias de rama.** Todo lo que instalas es
  privado del desarrollador: queda fuera del repo con `.git/info/exclude` y
  `git update-index --skip-worktree`, nunca editando `.gitignore`.
- **Nada se descarga sin que el desarrollador lo elija.** Al inicio le dices qué
  herramientas faltan, con sus links, y le preguntas si las descargas tú o las
  instala él (paso 1). Solo descargas lo que él te encargó, y solo durante la
  instalación. Después de instalar, la fábrica no usa internet ni API keys para
  nada: Semgrep y graphify corren con `--pull never` y `--network none`.
- **Pregunta lo importante, no lo que puedes averiguar.** Lee el proyecto
  primero y pregunta solo lo que no está escrito en ningún lado.
- Si `<repo>/.factory/` ya existe, es una **actualización**: ve a
  "Actualizar".
- **Funciona en macOS, Linux y Windows.** En Windows, Claude Code corre los
  comandos en Git Bash: todos los comandos de este skill son de bash y valen
  igual. Dos cuidados solo en Windows: antepone `MSYS_NO_PATHCONV=1` a los
  comandos `docker` que escribas tú (si no, Git Bash reescribe rutas como
  `/src`), y usa `$(pwd -W)` cuando necesites la ruta del repo en formato
  Windows. Los scripts de la fábrica ya resuelven esto solos.

## 1. Verifica el entorno y las herramientas

Detente y díselo al desarrollador si falla algo de esto:

- `<repo>` es un repo git y `git config user.email` está configurado (la
  fábrica lo usa para distinguir su trabajo del de sus compañeros).
- Hay Python 3.10 o superior: `python3 --version` (macOS, Linux), o en Windows
  `python --version` o `py -3 --version`. En adelante, `<python>` es el comando
  que funcionó. Los lanzadores de `.factory/bin/` lo buscan solos (y respetan
  la variable `FACTORY_PYTHON` si el desarrollador quiere forzar uno).
- En Windows: Git for Windows instalado (Claude Code lo necesita igual) y, si
  usará Docker, Docker Desktop con el backend WSL 2.
- Ningún archivo de `template/` existe ya en `<repo>` (fuera de `.factory/`;
  recuerda que `template/claude/` corresponde a `<repo>/.claude/`).
  Si alguno existe, muéstraselo y pregunta antes de pisarlo.

Luego **revisa qué herramientas ya están en el equipo**, sin descargar nada:

| Herramienta | Cómo saber si está |
|---|---|
| Docker | `docker version` responde |
| Imagen de Semgrep | `docker image ls --format '{{.Repository}}:{{.Tag}}' \| grep -i semgrep`, o el comando `semgrep --version` |
| Reglas de Semgrep (semgrep-rules) | una copia local; pregúntale si tiene una o si su organización tiene reglas propias |
| Imagen de graphify | `docker image ls factory-graphify`, o `graphify --help` mencionando `--code-only` (0.9 o superior) |

Si falta alguna, **antes de seguir** pregúntale con AskUserQuestion, en una sola
pregunta, más o menos así:

> Para instalar la fábrica necesito estas herramientas que no encontré en tu
> equipo. ¿Las descargo yo o prefieres instalarlas tú?
>
> - **Docker Desktop**: https://docs.docker.com/get-started/get-docker/ (esta
>   la instalas tú; Docker Desktop es gratis para empresas chicas y uso
>   personal y requiere suscripción en empresas grandes)
> - **Imagen de Semgrep**: https://hub.docker.com/r/semgrep/semgrep
>   (`docker pull semgrep/semgrep:<versión>`)
> - **Reglas de Semgrep**: https://github.com/semgrep/semgrep-rules
>   (`git clone --depth 1 https://github.com/semgrep/semgrep-rules.git`;
>   Semgrep Rules License v1.0, uso interno libre)
> - **graphify** (para el grafo de código, opcional), de una de dos formas:
>   - construir una imagen propia desde `<skill>/docker/graphify/Dockerfile`
>     (`docker build -t factory-graphify:0.9.130 <skill>/docker/graphify`), basada
>     en https://pypi.org/project/graphifyy/ y https://github.com/Graphify-Labs/graphify;
>   - o bajar la ya construida por el autor del skill, para amd64 y arm64:
>     https://hub.docker.com/r/rperdomo4/factory-graphify
>     (`docker pull rperdomo4/factory-graphify@sha256:277e5b834f4250d3cfd15e4a981b58adaedbb048fe5ebf40889c81b92f262fc9`;
>     uso propio del autor, sin garantía)

Lista solo lo que falta. Opciones: "Descárgalas tú", "Las instalo yo" (el
desarrollador puede escribir una mezcla, por ejemplo "descarga las reglas,
Semgrep lo instalo yo"). Docker Desktop siempre lo instala él.

- **Si elige que descargues tú**, hazlo en los pasos 6 y 7, solo con lo que te
  encargó.
- **Si elige instalarlas él**, dale los comandos exactos de la lista y espera a
  que te avise; luego vuelve a revisar la tabla.
- Si una regla deny bloquea un comando (en una actualización, `docker pull`
  ya está prohibido para Claude), pídele que lo corra él con `! <comando>` en
  esta sesión.
- Si no quiere alguna herramienta: sin graphify la fábrica funciona igual (sin
  grafo); sin Semgrep no hay SAST y la instalación queda incompleta (`job
  doctor` lo marca).

## 2. Lee el proyecto

Sin preguntar todavía, reúne:

- **Stack**: lenguajes, frameworks, gestor de paquetes y versiones (manifiestos
  como `package.json`, `pyproject.toml`, `pom.xml`, `build.gradle`, `go.mod`,
  `Cargo.toml`, `composer.json`, `Gemfile`, `*.csproj`).
- **Comandos**: setup de un checkout nuevo, tests, lint, typecheck, build y
  servidor de desarrollo con puerto configurable. Búscalos en `README`,
  `CLAUDE.md`, `AGENTS.md`, `Makefile`, scripts del manifiesto y la
  configuración de CI.
- **Convenciones**: rama base (`git symbolic-ref refs/remotes/origin/HEAD` si
  existe, si no la rama más usada), nombres de ramas (`git branch -a`) y estilo
  de commits (`git log --oneline -30`).
- **Lógica de negocio**: lo que te haya pasado el desarrollador (archivos,
  texto) más `README`, `docs/`, ADRs, specs, wikis exportadas y el propio
  código (modelos, roles, validaciones).
- **Zonas sensibles**: autenticación, permisos, pagos, datos personales,
  migraciones, despliegue.
- Archivos que parezcan privados del desarrollador: `CLAUDE.md`,
  `CLAUDE.local.md`, notas sueltas, `.env*` no ignorados.

## 3. Pregunta lo importante

Con AskUserQuestion (opciones cuando se pueda, texto libre si no), pregunta
**solo** lo que no encontraste o no quedó claro. Normalmente:

1. **Lógica de negocio**, si no está definida en ningún lado: qué hace el
   sistema y para quién, qué roles hay y qué puede hacer cada uno, las reglas
   que no se pueden romper (cálculos, estados, límites, validaciones) y qué
   datos son sensibles. Si el desarrollador tiene un documento, pídelo.
2. **Ramas**: confirma la rama base y la convención de nombres (por ejemplo
   `feature/{ticket}-{slug}`) y qué ramas son protegidas.
3. **Commits y PR**: convención del mensaje (Conventional Commits, prefijo de
   ticket, idioma) y la rama destino de los PR.
4. **Documentación**: ¿los documentos de cada feature (checklist, doc técnica y
   bitácora) son privados (en `.factory/docs`, por defecto) o van en el repo
   dentro de los PR (por ejemplo en `docs/factory/`)?
5. **Archivos privados** además de los de la fábrica y `CLAUDE.md`.
6. **Escalar siempre**: qué cambios tiene que ver el desarrollador sí o sí
   antes de dar algo por aprobado.

## 4. Copia la plantilla

Copia a `<repo>`:

```
<skill>/template/.factory/               → <repo>/.factory/
<skill>/template/claude/agents/*.md      → <repo>/.claude/agents/
<skill>/template/claude/skills/factory/  → <repo>/.claude/skills/factory/
```

y, en macOS y Linux, deja ejecutables `.factory/checks.sh` y `.factory/bin/*`
(en Windows no hace falta). Los scripts viven en `.factory/lib/*.py` y
`.factory/bin/` tiene lanzadores bash que los corren con el Python del equipo. No copies
`template/claude/settings.factory.json`: lo fusionas en el paso 8. (En la
plantilla la carpeta se llama `claude/` sin punto; en el proyecto va en `.claude/`.)

## 5. Adapta

**`.factory/config.json`**: `base_branch`; `branch.pattern`, `branch.regex`
(opcional, para validar nombres) y `branch.protected`; `commit.template` y
`commit.notes`; `pr.target`; `docs.mode` (`private` o `repo`) y `docs.dir`;
`private_paths` con lo que te dijo; `sast.exclude` con carpetas generadas o
vendorizadas que no tiene sentido escanear. `auto_approve.sensitive_paths`: agrega las zonas de la respuesta 6 (auth,
pagos, permisos, configuración de despliegue...); un cambio que las toque nunca
se aprueba solo. **Nunca pongas ahí el código principal de la app** (por
ejemplo `src/app.js`): casi toda feature lo toca y la autoaprobación no
aplicaría nunca, lo que obliga a correr el approver (Opus) en cada job. Lo
sensible es lo que da acceso, mueve dinero o cambia la infraestructura. Deja los
modelos como están: planner, intake, spec-writer, reviewer-security y approver
en `opus`; builder, el resto de revisores y documenter en `sonnet`; todos con
esfuerzo `medium`. `max_rounds` queda en 2.

**`.factory/proyecto.md`** (créalo): lo que todo agente necesita saber del
proyecto, corto y concreto:

```markdown
# Proyecto
## Qué es
## Stack
## Setup de un checkout nuevo
## Servidor de desarrollo (cómo levantarlo en un puerto dado)
## Validación (los mismos comandos que checks.sh)
## Convenciones de código
## Dónde está cada cosa (carpetas clave, tema y componentes de UI, tests)
## Tipos de usuario
## Zonas sensibles (las que el approver siempre escala)
```

**`.factory/negocio/reglas.md`**: la lógica de negocio con reglas numeradas
`RN-001`, `RN-002`... (actores, reglas, glosario y preguntas abiertas). Cada
regla tiene que ser verificable. Muéstrasela al desarrollador para que la
confirme o corrija antes de seguir.

**`.factory/checks.sh`**: reemplaza el placeholder por los comandos reales:
instalar dependencias si un worktree nuevo las necesita, lint, typecheck, tests
y build. No interactivo, sin modos watch y sin nada que reescriba archivos
(`--fix`, `--update-snapshots`). Conserva `set -euo pipefail`.

**Agentes**: ajusta sin cambiar su estructura, nombres de archivo ni formato de
la primera línea:

- `factory-reviewer-security.md`: los puntos calientes de este proyecto.
- `factory-approver.md`: las zonas que siempre escalan (respuesta 6). Las
  mismas van en `auto_approve.sensitive_paths`.
- `factory-reviewer-ux.md` / `factory-reviewer-ui.md`: tipos de usuario, y dónde
  están el tema y los componentes. Si el proyecto no tiene interfaz, déjalos:
  el intake no marcará la superficie `ui` y no correrán.

## 6. SAST con Semgrep

Después de instalar, Semgrep corre siempre con `--pull never` y `--network
none`. Las únicas descargas posibles son las que el desarrollador te encargó en
el paso 1.

1. **Imagen.** Si te encargó descargarla: `docker pull semgrep/semgrep:<versión>`
   (una versión concreta, no `latest`). Si ya la tenía, usa esa; si hay varias,
   pregunta cuál. Guarda el ID inmutable en `sast.image`
   (`docker image inspect --format '{{.Id}}' <imagen>`) y el nombre en
   `sast.image_name`. Sin Docker pero con el comando `semgrep` instalado:
   `sast.runner: "native"`.
2. **Reglas, capa 1: base de seguridad por lenguaje.** Con la copia de
   semgrep-rules (la que ya tenía o la que clonaste, en una carpeta fuera del
   repo) y las reglas propias de su organización, si las tiene:

   ```bash
   <python> <skill>/scripts/vendor_semgrep_rules.py --dest <repo>/.factory/semgrep \
     --rules-repo <copia de semgrep-rules> --lang <lenguaje> [--lang <otro>] \
     [--custom <carpeta de reglas de la organización>] \
     --origin "<clonada de GitHub con permiso del desarrollador | copia local que ya tenía>"
   ```

   Los nombres de lenguaje son las carpetas de semgrep-rules (`python`,
   `javascript`, `typescript`, `java`, `kotlin`, `go`, `ruby`, `php`,
   `csharp`, `rust`, `scala`, `swift`, `terraform`, `dockerfile`, `bash`...);
   incluye `javascript` también en proyectos TypeScript. Anota los lenguajes en
   `sast.languages`: `job doctor` avisa si alguno queda con menos de
   `sast.min_rules_per_language` reglas.
3. **Reglas, capa 2: propias del proyecto.** Escríbelas tú en
   `<repo>/.factory/semgrep/custom/proyecto/`, a partir de `reglas.md`, del
   stack y de las zonas sensibles. Las reglas genéricas no conocen el negocio:
   estas sí. Busca, por ejemplo:
   - reglas de negocio que se pueden romper en código: datos que deben
     mostrarse como texto, campos con límites, valores que solo aceptan una
     lista cerrada, operaciones que exigen un permiso o un rol;
   - restricciones del proyecto: llamadas de red prohibidas, funciones
     internas que hay que usar en vez de otras (un helper de consultas, un
     sanitizador), secretos o URLs que no pueden aparecer en el código;
   - los peligros típicos del framework que la capa 1 no cubre bien.

   Cada regla va en su archivo `<id>.yaml` (con `metadata.business_rule` si
   viene de una RN) y, al lado, un archivo de prueba con el mismo nombre y la
   extensión del lenguaje (`<id>.js`, `<id>.py`...) con al menos un caso
   `// ruleid: <id>` y uno `// ok: <id>` (con el comentario del lenguaje). No
   escribas reglas para YAML: su archivo de prueba se confundiría con una regla.
   Apunta a entre 5 y 15 reglas útiles, no a muchas. Valídalas:

   ```bash
   <repo>/.factory/bin/sast --test
   ```

   Corre `semgrep --test` en el contenedor, sin red. Corrige o borra las que
   fallen hasta que diga `SAST-TEST: PASS`, y muéstrale al desarrollador la
   lista de reglas propias, en una línea cada una.
4. **Prueba de escaneo**: escanea un archivo fuente real del proyecto y verifica
   que `errors` esté vacío en el JSON (exit code 0 o 1):

   ```bash
   # En Windows, antepone MSYS_NO_PATHCONV=1 y usa la ruta de $(pwd -W) como <repo>.
   docker run --rm --pull never --network none -v "<repo>:/src:ro" -v "<repo>/.factory/semgrep:/rules:ro" -w /src \
     <sast.image> semgrep scan --metrics=off --json --quiet --no-git-ignore --config /rules -- <archivo>
   ```

   Si alguna regla de la capa 1 da error, borra ese archivo de reglas y repite.

## 7. Grafo de código con graphify (se instala aquí, después funciona sin internet)

Ahorra tokens: los agentes consultan un grafo AST local en vez de leer
archivos completos. Se usa una imagen propia y mínima de graphify con versión
fija (la que ya existe, o la que construyes si te lo encargó en el paso 1).
Después, la fábrica la corre siempre con
`--pull never` y `--network none`, sin variables de entorno del equipo y solo en
modo `--code-only` (análisis AST local): no necesita internet ni API keys, y
aunque quisiera conectarse no podría.

1. **Si ya hay una imagen** (`docker image ls factory-graphify`,
   `docker image ls rperdomo4/factory-graphify`, u otra que el desarrollador
   te indique), úsala y salta al punto 3. Si eligió la imagen publicada,
   bájala por digest (el comando del paso 1) y salta al punto 3.
2. **Si te encargó construirla** en el paso 1 (baja la imagen base de Python y
   el paquete de PyPI, solo esta vez):

   ```bash
   docker build -t factory-graphify:0.9.130 --build-arg GRAPHIFY_VERSION=0.9.130 <skill>/docker/graphify
   ```

   El Dockerfile instala `graphifyy` con versión fija sobre `python:3.12-slim`
   y falla si esa versión no tiene el modo `--code-only`. Para otra versión,
   cambia el build-arg y el tag (tiene que ser 0.9 o superior). Nunca uses
   imágenes de graphify de terceros que el desarrollador no conozca. Si eligió
   instalarla él, dale ese mismo comando.
3. **Configura**: `graph.enabled: true`, `graph.runner: "docker"`,
   `graph.image` con el ID inmutable
   (`docker image inspect --format '{{.Id}}' factory-graphify:0.9.130`),
   `graph.image_name: "factory-graphify:0.9.130"` y `graph.version`.
4. **Verifica que funciona sin red**: `<repo>/.factory/bin/graph --repo`
   (ya corre con `--network none`) y comprueba que exista
   `.factory/graph/graphify-out/graph.json`; `job doctor` tiene que dar OK en
   graphify.

**Sin Docker**: instala graphify en el equipo con versión fija
(`uv tool install graphifyy==0.9.130`; graphify 0.9 pide Python 3.11.5 o
superior y uv lo trae) y usa `graph.runner: "native"`. En ese modo, la fábrica
lo corre igual sin API keys y solo con `--code-only`, pero el sistema operativo
no le bloquea la red como el contenedor. Si no se puede ninguna de las dos,
deja `graph.enabled: false`.

En los dos modos, todo pasa por `.factory/bin/graphify`, que además bloquea los
subcomandos que tocan configuración, red o LLM (`install`, `hook`, `claude`,
`add`, `clone`, `label`, `extract` sin `--code-only`...). No corras
`graphify install` ni `graphify hook install`.

## 8. Privacidad y permisos

1. **Artefactos**: corre `bash .factory/checks.sh` una vez y mira con
   `git status --porcelain --untracked-files=all` qué archivos sin ignorar
   dejó (cachés, builds). Si dejó alguno, `.factory/bin/privado ignorar <patrón>`
   (por ejemplo `__pycache__/` o `.pytest_cache/`), que los excluye solo en tu
   clon.
2. **Privados**: `.factory/bin/privado aplicar`. Aplica `skip-worktree` a los
   privados trackeados, agrega los no trackeados a `.git/info/exclude` e
   instala un hook pre-commit local que rechaza commits con archivos privados.
   Si el repo usa `core.hooksPath` (husky, pre-commit), el script imprime el
   bloque para agregarlo a ese hook: muéstraselo al desarrollador. Luego,
   `.factory/bin/privado estado`: todo tiene que decir OK.
3. **Permisos de Claude Code**: agrega también a `allow` las rutas absolutas
   de los scripts (`Bash(<repo>/.factory/bin/job:*)`, igual para `gate`,
   `sast`, `graph`, `graphify` y `privado`), que es como los llaman los
   agentes. Fusiona `<skill>/template/claude/settings.factory.json`
   en `<repo>/.claude/settings.local.json` (créalo si no existe). Agrega sus
   `allow` y `deny` a las listas existentes sin borrar nada. Estas reglas
   impiden que cualquier sesión de Claude Code en este repo haga commit, push,
   merge o PR, o reescriba el historial.

## 9. Verifica

1. `bash .factory/checks.sh` termina con 0 en el estado actual. Si falla,
   arregla el script (no el proyecto) o dile al desarrollador qué está roto.
2. `.factory/bin/job doctor`: ninguna línea FAIL.
3. `git status --porcelain`: no aparece nada de lo que instalaste.
4. Cada agente en `.claude/agents/factory-*.md` tiene solo frontmatter
   `name`, `description`, `tools`, `model`, `effort` y, el builder, `hooks`.

## 10. Entrega

Dile al desarrollador, en pocas líneas:

- Qué quedó configurado: stack, checks, imagen de Semgrep, cuántas reglas base
  por lenguaje y cuáles son las reglas propias del proyecto (o qué falta),
  grafo, ramas,
  convención de commits y dónde van los documentos.
- Que no se commiteó nada y que todo lo instalado es privado de su clon.
- Cómo se usa: se para en la rama de la feature (o le dice a la fábrica cuál
  usar) y escribe `/factory <pedido>` o `/factory archivo <ruta>`. Para issues
  de GitHub, `/factory issues` o `/factory github <n>`, solo cuando él lo pida.
- Que al final recibe `integracion.md` con los comandos de commit, push y PR, y
  que después escribe `/factory integrado <job>`.
- Que puede ver los jobs en el tablero: `cd .factory && <python> -m http.server`
  y abrir http://localhost:8000/dashboard.html.
- Si alguna regla de negocio quedó como pregunta abierta en `reglas.md`.

## Actualizar

Si `<repo>/.factory/` ya existe:

1. Reemplaza `.factory/bin/*`, `.factory/dashboard.html`,
   `.claude/agents/factory-*.md` y `.claude/skills/factory/SKILL.md` con las
   versiones de `template/` (`template/claude/` va a `.claude/`). Antes, guarda una copia de los agentes y vuelve a
   aplicar los ajustes del proyecto que tuvieran (paso 5, agentes).
2. Agrega a `.factory/config.json` las claves nuevas de la plantilla, sin pisar
   valores existentes.
3. No toques `.factory/jobs/`, `.factory/docs/`, `proyecto.md`,
   `negocio/reglas.md`, `checks.sh` ni `.factory/semgrep/`.
4. Revisa las herramientas del paso 1 (con la misma pregunta si falta alguna).
   Si `.factory/semgrep/` tiene pocas reglas o no tiene `custom/`, haz el
   paso 6 (capas 1 y 2).
5. Repite los pasos 8 y 9.
