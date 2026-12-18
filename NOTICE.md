# Aviso

Este skill deriva de "Software Factory for Claude Code (v2)" de ZazenCodes
(https://github.com/zazencodes/zazencodes-season-3/tree/main/src/software-factory-claude-code-v2),
publicado bajo GPLv3. Esta versión también se distribuye bajo GPLv3 (ver LICENSE).
Usarlo internamente no te obliga a nada; si distribuyes una versión modificada
fuera de tu organización, tiene que ir bajo GPLv3.

Cambios respecto de la v2: sin GitHub por defecto, sin commits, push ni merge;
pedidos locales; trabajo en la rama existente o en un worktree; protección del
trabajo ajeno; etapa SAST con Semgrep en Docker sin red; archivos privados con
skip-worktree e info/exclude; documento por feature, documentación técnica y
bitácora; grafo de código con graphify; modelos Opus y Sonnet con esfuerzo medio;
instrucciones y salidas en español.

Componentes de terceros (no vienen en el skill):
- Semgrep: la imagen Docker o el comando tienen que existir ya en el equipo; la
  fábrica nunca los descarga. Si usas reglas de
  https://github.com/semgrep/semgrep-rules, tienen la Semgrep Rules License v1.0.
- graphify (`graphifyy` en PyPI, Apache-2.0): el instalador construye una vez
  una imagen local con `docker/graphify/Dockerfile` (versión fija); después la
  fábrica la corre sin red ni API keys.
