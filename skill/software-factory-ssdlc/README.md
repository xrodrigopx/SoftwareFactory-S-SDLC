# software-factory-ssdlc

Skill de Claude Code que instala una software factory con enfoque S-SDLC en
cualquier proyecto, sin importar el stack. Cada feature o issue pasa por:

```
pedido → planner (opus: intake + spec) → builder (sonnet, sin commit)
       → tests (checks.sh) → SAST (Semgrep en Docker, solo lo que cambió)
       → revisores (code, security, ux, ui) → autoaprobación o approver (opus)
       → documentación (sonnet) → comandos de commit, push y PR para ti
```

Los issues de GitHub van por intake (sin shell) y spec-writer por separado.
Si los tests o el SAST fallan, o un revisor pide cambios, vuelve al builder
(máximo 2 rondas). Todos los agentes usan esfuerzo medio.

## Cómo ahorra tokens

- Intake y spec en una sola llamada para tus pedidos (`planner`).
- Revisiones incrementales: desde la segunda ronda cada revisor lee solo lo que
  cambió desde su revisión anterior (`job diff --desde-ronda`).
- El builder corre los checks con `gate --check`: una línea si pasa, solo la
  cola del log si falla.
- Autoaprobación por script de los cambios de riesgo bajo con todo en verde.
- Solo corren los revisores que el riesgo pide; los tests y el SAST son
  scripts, y si fallan no se lanza ningún revisor.
- Instrucciones cortas, límites de largo para cada archivo y lectura por
  rangos de líneas; el grafo de graphify para orientarse.
- `/factory estado` muestra el costo por rol para ver dónde se va el gasto.

## Instalar el skill

Desde el repositorio https://github.com/xrodrigopx/SoftwareFactory-S-SDLC:

```bash
bash install.sh                                          # macOS, Linux, Git Bash
powershell -ExecutionPolicy Bypass -File .\install.ps1   # Windows
```

o copia esta carpeta a `~/.claude/skills/` (en Windows,
`%USERPROFILE%\.claude\skills\`). Funciona en macOS, Linux y Windows; la
documentación completa está en el repositorio.

## Instalar la fábrica en un proyecto

Abre Claude Code en el proyecto y pide, por ejemplo:

> Instala la software factory en este proyecto. La lógica de negocio está en docs/negocio.pdf

El instalador lee el proyecto, te pregunta lo que no encuentra (lógica de
negocio, convención de ramas y commits, dónde guardar los documentos, archivos
privados). Al inicio te muestra las herramientas que faltan (imagen de Semgrep,
reglas de Semgrep, imagen de graphify), con sus links, y te pregunta si las
descarga él o las instalas tú. Después de instalar, todo corre sin internet ni
API keys. No hace commit de nada.

El SAST queda con dos capas de reglas: las de seguridad por lenguaje de
semgrep-rules y reglas propias del proyecto que el instalador escribe a partir
de tu lógica de negocio, cada una con su prueba (`.factory/bin/sast --test`).
Cuando el revisor de seguridad encuentra un problema que podría repetirse,
puede sugerir una regla nueva; si la aceptas, se agrega con su prueba.

## Usarla

```
/factory <pedido>                 nuevo job en la rama actual (o la que indiques)
/factory archivo <ruta>           nuevo job desde un archivo
/factory github <n>               desde un issue de GitHub (solo lectura, solo si lo pides)
/factory issues                   tus issues asignados en GitHub (solo si lo pides)
/factory continuar                retoma los jobs en curso
/factory estado                   resumen, costo y lo que te espera
/factory integrado <job>          cierra el job después de tu commit
/factory bitacora                 bitácora de desarrollos por fecha
```

Tablero: `cd .factory && python3 -m http.server` (en Windows, `python` o `py -3`) y abre
http://localhost:8000/dashboard.html.

## Qué garantiza

- **Sin commit, push, merge ni PR.** Los agentes no pueden hacerlo (reglas
  deny en `.claude/settings.local.json`) y los scripts no lo hacen. Recibes
  `integracion.md` con `git add` archivo por archivo, el commit con el mensaje
  según tu convención, el push y `gh pr create`.
- **Sin red ni descargas.** Semgrep y graphify (si usas su imagen) corren con
  imágenes locales, `--pull never` y `--network none`; graphify, además, solo
  en modo `--code-only` (AST local, sin LLM ni API keys). GitHub solo se
  consulta si lo pides.
- **El trabajo ajeno no se toca.** Al empezar cada job se registran los
  archivos que tocaron otros autores en la rama y tus cambios sin commitear
  previos. Si el builder los modifica, el gate falla, salvo que des permiso
  explícito por archivo.
- **Archivos privados fuera del repo** con `git update-index --skip-worktree`
  (si están trackeados) y `.git/info/exclude` (si no), más un hook pre-commit
  local. Nunca toca `.gitignore`.
- **SAST solo sobre lo que desarrollas.** Semgrep escanea los archivos que
  cambió el job y bloquea únicamente los hallazgos nuevos en líneas cambiadas,
  con la severidad configurada. Los preexistentes se informan sin bloquear y las
  supresiones `nosemgrep` las valida el revisor de seguridad.

## Qué deja por feature

- `features/<job>/feature.md`: pedido, alcance, requerimientos, reglas de
  negocio, casos de abuso, checklist, criterios de aceptación, hallazgos por
  ronda (tests, SAST, revisiones), archivos cambiados y trabajo ajeno protegido.
  Se regenera en cada etapa.
- `features/<job>/tecnica.md`: documentación técnica breve.
- `bitacora/<fecha>-<job>.md`: cada transición con fecha y hora.

Por defecto quedan en `.factory/docs/` (privado). En la instalación puedes
elegir que vayan en el repo, dentro de tus PR.

## Estructura

```
SKILL.md                         instrucciones del instalador
scripts/vendor_semgrep_rules.py  copia reglas de Semgrep por lenguaje (desde carpetas locales)
docker/graphify/Dockerfile       imagen mínima de graphify con versión fija
template/.factory/               scripts (lib/*.py), lanzadores bash (bin/), config, checks, tablero
template/claude/agents/          los 9 agentes factory-* (van a .claude/agents/)
template/claude/skills/factory/  el orquestador /factory (va a .claude/skills/factory/)
template/claude/settings.factory.json   reglas deny/allow para fusionar en .claude/settings.local.json
```
