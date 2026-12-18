# Cambios

## 1.0.0 (2026-12-18)

Primera versión pública.

- Skill instalador para cualquier proyecto y stack, en macOS, Linux y Windows.
- Pipeline: planner (o intake + spec-writer para issues de GitHub), builder,
  gate de tests, SAST con Semgrep, revisores code/security/ux/ui,
  autoaprobación o approver, documenter.
- Sin commit, push, merge ni PR: entrega `integracion.md` con los comandos.
- Protección del trabajo ajeno en la rama y de los archivos privados
  (`skip-worktree`, `info/exclude`, hook pre-commit local).
- SAST con dos capas de reglas (base por lenguaje y propias del proyecto con
  pruebas), solo sobre las líneas cambiadas, sin red.
- Grafo de código con graphify (`--code-only`, imagen propia, sin red ni API
  keys) para gastar menos tokens.
- Documentos por feature: checklist con requerimientos y hallazgos,
  documentación técnica y bitácora con fecha.
- Pregunta inicial de herramientas: descargarlas o instalarlas tú, con links.
