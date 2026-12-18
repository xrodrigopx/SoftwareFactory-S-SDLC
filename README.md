# Software Factory S-SDLC para Claude Code

Un skill de [Claude Code](https://docs.claude.com/en/docs/claude-code) que
instala en **cualquier proyecto, con cualquier stack**, una fábrica de software
con enfoque de **ciclo de vida de desarrollo seguro (S-SDLC)**. Le pasas una
feature o un issue y la fábrica lo planifica, lo construye, lo prueba, le pasa
análisis estático con Semgrep, lo revisa desde varios ángulos y lo documenta.
**Nunca hace commit ni push**: al final te entrega los comandos para que
integres tú.

Funciona en **macOS, Linux y Windows**.

```mermaid
flowchart TD
    P[Pedido: texto, archivo o issue] --> PL[planner<br/>intake + spec · Opus]
    PL -->|preguntas| H1[Te pregunta a ti]
    PL --> B[builder<br/>código y tests, sin commit · Sonnet]
    B --> G[gate<br/>tests, lint y build · script]
    G --> S[SAST<br/>Semgrep en Docker, sin red · script]
    S --> R[revisores<br/>code · security · ux · ui]
    G -.falla.-> B
    S -.hallazgo bloqueante.-> B
    R -.cambios.-> B
    R --> A[autoaprobación o approver · Opus]
    A -->|escala| H2[Tú decides]
    A --> D[documenter<br/>doc técnica y PR · Sonnet]
    D --> I[integracion.md<br/>tú haces commit, push y PR]
```

## Qué te da

- **Un flujo completo por feature**: plan con reglas de negocio y casos de
  abuso, build, tests, SAST, revisiones, aprobación y documentación. Si algo
  falla, vuelve al builder automáticamente (hasta 2 rondas).
- **Seguridad en cada etapa (S-SDLC)**:
  - el spec incluye un modelo de amenazas breve;
  - Semgrep escanea **solo lo que cambió**, con reglas de seguridad por
    lenguaje más reglas propias del proyecto, generadas a partir de tu lógica
    de negocio y probadas;
  - un revisor de seguridad valida los hallazgos y las supresiones.
- **Control total de git**:
  - la fábrica **no hace commit, push, merge ni PR**: te da los comandos;
  - **no toca el trabajo de tus compañeros**: si un archivo lo modificó otra
    persona en la rama, necesita tu permiso explícito;
  - **tus archivos privados** (`CLAUDE.md`, la propia fábrica) quedan fuera del
    repo con `git update-index --skip-worktree` y `.git/info/exclude`, sin tocar
    `.gitignore`.
- **Sin internet después de instalar**: Semgrep y graphify corren en
  contenedores con `--pull never` y `--network none`, sin API keys.
- **Documentación automática por feature**: checklist con requerimientos y
  hallazgos, documentación técnica breve y una bitácora con fecha y hora de cada
  paso.
- **Consumo de tokens bajo**: un grafo AST del código (graphify) para no leer
  archivos enteros, revisiones incrementales, autoaprobación de cambios de
  riesgo bajo, revisores según el riesgo y scripts para todo lo determinista.

## Requisitos

| | macOS | Linux | Windows |
|---|---|---|---|
| [Claude Code](https://docs.claude.com/en/docs/claude-code) | ✓ | ✓ | ✓ (usa Git Bash) |
| Git | ✓ | ✓ | [Git for Windows](https://git-scm.com/download/win) |
| Python 3.10 o superior | `python3` | `python3` | `python` o `py -3` |
| Docker | Docker Desktop, OrbStack o Colima | Docker Engine | Docker Desktop (WSL 2) |

Docker es para Semgrep y graphify. Si no puedes usarlo, el instalador ofrece
correr Semgrep instalado localmente (sin el aislamiento de red del contenedor).

## Instalación

### macOS y Linux

```bash
git clone https://github.com/xrodrigopx/SoftwareFactory-S-SDLC.git
cd SoftwareFactory-S-SDLC
bash install.sh
```

### Windows

En PowerShell:

```powershell
git clone https://github.com/xrodrigopx/SoftwareFactory-S-SDLC.git
cd SoftwareFactory-S-SDLC
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

También puedes correr `bash install.sh` desde Git Bash.

Los dos scripts copian el skill a `~/.claude/skills/software-factory-ssdlc`
(en Windows, `%USERPROFILE%\.claude\skills\`). Si ya había una versión, la
guardan en `~/.claude/skills-backup/`. Después reinicia Claude Code.

Más detalle, instalación manual y desinstalación: [docs/instalacion.md](docs/instalacion.md).

## Primer uso

1. Abre Claude Code en tu proyecto y pide:

   > Instala la software factory en este proyecto. La lógica de negocio está en docs/negocio.md

2. El instalador:
   - revisa qué herramientas tienes y, para las que faltan (imagen de Semgrep,
     reglas, imagen de graphify), **te pregunta si las descarga él o las
     instalas tú**, con los links;
   - lee el proyecto, detecta el stack y te pregunta solo lo que no encuentra:
     lógica de negocio, convención de ramas y commits, archivos privados;
   - escribe los checks, las reglas de Semgrep propias del proyecto y la
     configuración, y verifica todo con `job doctor`.

3. Párate en la rama de tu feature (o deja que la fábrica proponga una) y
   escribe:

   ```
   /factory Mostrar los segundos cuando la URL tenga ?segundos=1
   ```

4. Al final recibes `integracion.md` con los comandos de `git add`, commit,
   push y `gh pr create`. Los corres tú y luego avisas con
   `/factory integrado <job>`.

### Comandos

| Comando | Qué hace |
|---|---|
| `/factory <pedido>` | Nuevo job desde un texto |
| `/factory archivo <ruta>` | Nuevo job desde un archivo (pedido, issue exportado, lógica de negocio) |
| `/factory github <n>` | Nuevo job desde un issue de GitHub (solo lectura, solo si lo pides) |
| `/factory issues` | Lista tus issues asignados en GitHub |
| `/factory continuar` | Retoma los jobs en curso |
| `/factory estado` | Resumen de jobs y lo que espera de ti |
| `/factory integrado <job>` | Cierra un job después de tu commit |
| `/factory bitacora` | Bitácora de desarrollos por fecha |

Guía completa: [docs/uso.md](docs/uso.md).

## Documentación

- [Instalación](docs/instalacion.md): requisitos, instalación del skill y de la fábrica, actualizar y desinstalar
- [Uso](docs/uso.md): comandos, decisiones, integración y documentos generados
- [Arquitectura](docs/arquitectura.md): agentes, scripts, etapas y archivos
- [Seguridad (S-SDLC)](docs/seguridad.md): qué controla cada etapa y qué garantías da la fábrica
- [Configuración](docs/configuracion.md): referencia de `.factory/config.json`
- [Ahorro de tokens](docs/ahorro-de-tokens.md)
- [Solución de problemas](docs/solucion-de-problemas.md)

## Estructura del repositorio

```
skill/software-factory-ssdlc/   el skill (lo que se copia a ~/.claude/skills)
  SKILL.md                      el instalador: lo que hace Claude al instalar la fábrica
  template/                     lo que se instala en cada proyecto
    .factory/                   scripts (lib/*.py), lanzadores (bin/), config, tablero
    claude/                     agentes y orquestador /factory (van a .claude/)
  scripts/                      ayuda para copiar reglas de Semgrep
  docker/graphify/              Dockerfile de la imagen de graphify
install.sh / install.ps1        instaladores del skill
docs/                           documentación
```

## Créditos y licencia

- Deriva de [Software Factory for Claude Code (v2)](https://github.com/zazencodes/zazencodes-season-3/tree/main/src/software-factory-claude-code-v2)
  de ZazenCodes, publicado bajo GPLv3. Este proyecto también es **GPLv3**: ver
  [LICENSE](LICENSE).
- Usa [Semgrep](https://semgrep.dev) y, opcionalmente, las reglas de
  [semgrep-rules](https://github.com/semgrep/semgrep-rules) (Semgrep Rules
  License v1.0). Las reglas **no** vienen en este repositorio: el instalador
  las copia de una copia local o las descarga con tu permiso.
- Usa [graphify](https://github.com/Graphify-Labs/graphify) (Apache-2.0) para
  el grafo de código.
- Se publica tal cual, sin garantía. Revisa siempre el diff antes de integrar:
  la fábrica ayuda, pero la decisión de integrar es tuya.

---

**English summary.** A Claude Code skill that installs a secure-SDLC software
factory in any project (any stack, macOS/Linux/Windows): plan with business
rules and abuse cases → build → tests → Semgrep SAST on changed lines only →
code/security/UX/UI reviews → approval → per-feature docs and a dated log. It
never commits or pushes; it hands you the git and `gh` commands instead. It
runs offline after setup (containers with `--pull never --network none`, no API
keys). Docs are in Spanish. Install with `bash install.sh` or `install.ps1`,
then ask Claude Code to "install the software factory in this project".
