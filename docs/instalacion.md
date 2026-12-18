# Instalación

Hay dos instalaciones distintas:

1. **El skill**, una vez por computadora: copia `software-factory-ssdlc` a la
   carpeta de skills de Claude Code.
2. **La fábrica**, una vez por proyecto: se la pides a Claude Code dentro del
   proyecto y el skill la instala y la adapta.

## Requisitos

| | macOS | Linux | Windows |
|---|---|---|---|
| Claude Code | ✓ | ✓ | ✓ |
| Git | incluido o con Homebrew | paquete de la distro | [Git for Windows](https://git-scm.com/download/win) (Claude Code lo necesita en Windows) |
| Python 3.10 o superior | `python3` | `python3` | `python` o `py -3` ([python.org](https://www.python.org/downloads/)) |
| Docker | Docker Desktop, OrbStack o Colima | Docker Engine | [Docker Desktop](https://docs.docker.com/get-started/get-docker/) con WSL 2 |

- **Python**: los lanzadores de la fábrica (`.factory/bin/*`) prueban `python3`,
  `python` y `py -3`, en ese orden, y usan el primero que sea 3.10 o superior.
  Para forzar uno, define `FACTORY_PYTHON`, por ejemplo
  `export FACTORY_PYTHON="py -3.12"`.
- **Docker**: es para Semgrep y graphify. Docker Desktop es gratis para uso
  personal y empresas chicas, y pide suscripción en empresas grandes; revisa su
  licencia. Sin Docker, el instalador puede usar Semgrep instalado en el equipo
  (`sast.runner: "native"`), pero sin el aislamiento de red del contenedor.
- **`gh`** (GitHub CLI) es opcional: solo para crear el PR con el comando que te
  da la fábrica y para `/factory github` o `/factory issues`.

## 1. Instalar el skill

### Con el script

macOS y Linux:

```bash
git clone https://github.com/xrodrigopx/SoftwareFactory-S-SDLC.git
cd SoftwareFactory-S-SDLC
bash install.sh
```

Windows, en PowerShell:

```powershell
git clone https://github.com/xrodrigopx/SoftwareFactory-S-SDLC.git
cd SoftwareFactory-S-SDLC
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

El script copia `skill/software-factory-ssdlc` a
`~/.claude/skills/software-factory-ssdlc` (en Windows,
`%USERPROFILE%\.claude\skills\software-factory-ssdlc`). Si defines
`CLAUDE_CONFIG_DIR`, usa esa carpeta en vez de `~/.claude`. Si ya había una
versión, la mueve a `~/.claude/skills-backup/` (fuera de `skills/`, para que
Claude Code no la cargue dos veces).

### A mano

Copia la carpeta `skill/software-factory-ssdlc` dentro de `~/.claude/skills/`
(créala si no existe). Copia, no muevas: si la mueves, el repositorio clonado
queda incompleto para la próxima actualización.

> **Windows:** clona con Git, no descargues el ZIP. El repositorio tiene un
> `.gitattributes` que mantiene los finales de línea LF de los lanzadores bash;
> con CRLF fallan con `$'\r': command not found`.

Reinicia Claude Code para que cargue el skill.

## 2. Instalar la fábrica en un proyecto

Abre Claude Code en la raíz del proyecto (un repositorio git) y pide, por
ejemplo:

> Instala la software factory en este proyecto. La lógica de negocio está en docs/negocio.pdf

El instalador hace esto, en orden:

1. **Verifica el entorno**: repo git, `git config user.email` (sirve para
   distinguir tu trabajo del de tus compañeros) y Python.
2. **Revisa las herramientas** y, para las que faltan, te pregunta si las
   descarga él o las instalas tú, con los links:
   - imagen Docker de Semgrep ([semgrep/semgrep](https://hub.docker.com/r/semgrep/semgrep));
   - reglas de Semgrep ([semgrep-rules](https://github.com/semgrep/semgrep-rules));
   - imagen de graphify: construirla con `docker/graphify/Dockerfile` o bajar
     la ya construida [rperdomo4/factory-graphify](https://hub.docker.com/r/rperdomo4/factory-graphify)
     (por digest).
3. **Lee el proyecto**: stack, comandos de test/lint/build, convenciones de
   ramas y commits, lógica de negocio y zonas sensibles.
4. **Te pregunta lo importante** que no encontró: la lógica de negocio si no
   está escrita, la convención de ramas y commits, dónde guardar los documentos,
   archivos privados y qué cambios tienes que ver siempre.
5. **Copia y adapta**: `.factory/`, los agentes en `.claude/agents/` y el
   orquestador en `.claude/skills/factory/`. Escribe `.factory/checks.sh` con los
   comandos reales, `.factory/proyecto.md` y `.factory/negocio/reglas.md` (reglas
   numeradas RN-001, RN-002...).
6. **Arma el SAST**: imagen de Semgrep fijada por ID, reglas base de seguridad
   por lenguaje y entre 5 y 15 reglas propias del proyecto, cada una con su
   archivo de prueba, validadas con `.factory/bin/sast --test` sin red.
7. **Arma el grafo de código** con graphify (opcional).
8. **Privacidad y permisos**: aplica `skip-worktree` e `info/exclude` a los
   archivos privados, instala un hook pre-commit local que los bloquea y agrega
   reglas `deny` a `.claude/settings.local.json` para que Claude Code no pueda
   hacer commit, push, merge, PR ni `docker pull` en ese proyecto.
9. **Verifica** con `.factory/bin/job doctor` y te muestra un resumen.

**No commitea nada.** Todo lo que instala es privado de tu copia del repo.

## Verificar

```bash
.factory/bin/job doctor
```

Cada línea dice `OK`, `WARN` o `FAIL`. Con algún `FAIL`, la fábrica no puede
trabajar; los `WARN` son recomendaciones (por ejemplo, pocas reglas de Semgrep
para un lenguaje o graphify no disponible).

## Actualizar

1. Actualiza el skill: `git pull` en el repositorio clonado y vuelve a correr
   `install.sh` o `install.ps1`.
2. En cada proyecto, pide a Claude Code: «Actualiza la software factory». El
   instalador reemplaza scripts, agentes y orquestador, agrega las claves nuevas
   de configuración sin pisar las tuyas, y no toca tus jobs, documentos, reglas
   de negocio, checks ni reglas de Semgrep.

## Desinstalar

En el proyecto:

```bash
# 1. Quita la protección de archivos privados (skip-worktree, exclude y hook)
.factory/bin/privado estado          # para ver qué hay
.factory/bin/privado quitar CLAUDE.md # repite por cada archivo trackeado
# 2. Borra la fábrica
rm -rf .factory .claude/skills/factory .claude/agents/factory-*.md
# 3. Quita las reglas "deny" de la fábrica en .claude/settings.local.json
# 4. Si quedaron worktrees de jobs: git worktree list / git worktree remove <ruta>
```

Luego quita el bloque `# factory-private` de `.git/info/exclude` y, si existe,
`.git/hooks/pre-commit` (si lo instaló la fábrica, empieza con
`# factory-private`).

Para quitar el skill: borra `~/.claude/skills/software-factory-ssdlc`.
