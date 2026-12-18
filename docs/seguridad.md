# Seguridad (S-SDLC)

La fábrica aplica controles de seguridad en cada etapa del ciclo, y también
se protege a sí misma: un agente no puede hacer commit, descargar nada ni tocar
el trabajo de otra persona, aunque se lo pidan.

## Controles por etapa

| Etapa | Control |
|---|---|
| Requisitos | El plan cita las reglas de negocio (RN-xxx) que aplican. Si una regla no está definida, pregunta en vez de inventarla |
| Diseño | El spec incluye "Seguridad y casos de abuso": qué controla un atacante, qué puede salir mal y qué lo evita. Cada caso relevante se vuelve requerimiento o criterio de aceptación |
| Implementación | El builder aplica esos controles y no puede tocar archivos protegidos ni privados. No hace commits |
| Verificación: tests | El gate corre los checks del proyecto con el `checks.sh` del checkout principal, así una rama no puede cambiar los checks con los que se la juzga |
| Verificación: SAST | Semgrep escanea solo los archivos que cambió el job. Los hallazgos nuevos con severidad `ERROR`, `CRITICAL` o `HIGH` devuelven el job al builder |
| Verificación: revisión | El revisor de seguridad (Opus) valida los hallazgos de Semgrep, cada supresión `nosemgrep` y los casos de abuso, y puede proponer reglas nuevas |
| Aprobación | El approver escala todo lo que toca autenticación, permisos, pagos, despliegue, migraciones o dependencias, o que dependa de una decisión de negocio |
| Integración | La hace una persona: la fábrica solo entrega los comandos |

## SAST con Semgrep

- **Solo lo nuevo**: un hallazgo cuenta como "nuevo" si cae en líneas que
  agregó o modificó el job. Los preexistentes de esos archivos se informan sin
  bloquear, así un cambio chico no queda trabado por deuda vieja.
- **Dos capas de reglas**:
  1. **Base**: las carpetas `security/` de
     [semgrep-rules](https://github.com/semgrep/semgrep-rules) para los
     lenguajes del proyecto, más secretos genéricos y, si existen, las reglas de
     tu organización.
  2. **Propias del proyecto**: el instalador las escribe a partir de tus reglas
     de negocio, del stack y de las zonas sensibles (por ejemplo, "el nombre de
     la oficina se muestra como texto plano"). Cada una tiene un archivo de
     prueba y se valida con `.factory/bin/sast --test`.
- **Supresiones**: un `nosemgrep` agregado por el job nunca pasa en silencio:
  se lista en `sast.md` y el revisor de seguridad tiene que validarlo.
- **Reglas que crecen**: cuando el revisor de seguridad encuentra un problema
  real que podría repetirse, propone una regla con su prueba. Se agrega solo si
  la aceptas y pasa su prueba.

## Garantías de la fábrica

| Garantía | Cómo se impone |
|---|---|
| Sin commit, push, merge ni PR | Reglas `deny` en `.claude/settings.local.json` para `git commit`, `push`, `merge`, `rebase`, `reset`, `stash`, `checkout`, `switch`, `restore`, `clean`, `gh pr create`, `gh pr merge` y otros. Además, los scripts no los usan y el gate rechaza el build si `HEAD` cambió |
| Sin internet después de instalar | Semgrep y graphify corren con `docker run --pull never --network none`. `docker pull` está prohibido para Claude Code en el proyecto. graphify solo corre en modo `--code-only` (AST local) |
| Sin API keys | graphify corre sin ninguna variable `*_API_KEY` del entorno, y el wrapper bloquea los subcomandos que usan un LLM o la red (`label`, `clone`, `add`, `install`, `hook`...) |
| Descargas solo con tu permiso | El instalador te pregunta al inicio, herramienta por herramienta, si descarga él o instalas tú |
| Trabajo ajeno intacto | `foreign.md` y el gate: un archivo de otro autor en la rama, o con cambios previos tuyos, no se toca sin `job allow` explícito |
| Archivos privados fuera del repo | `git update-index --skip-worktree` (trackeados), `.git/info/exclude` (no trackeados) y un hook pre-commit local que rechaza el commit si alguno llega al stage |
| El pedido no da órdenes | El texto del pedido o del issue llega a los agentes solo como datos citados en `issue.md`. Los issues de GitHub los lee un intake sin shell |
| Código montado en solo lectura | Los contenedores montan el código con `:ro`; solo `.factory/` es escribible para graphify |

## Límites honestos

- **Las reglas `deny` dependen de Claude Code.** Si lo corres con permisos
  desactivados, o alguien ejecuta comandos fuera de Claude Code, no aplican.
  Las otras capas (scripts, gate, hook pre-commit) sí.
- **Sin Docker no hay aislamiento de red.** Con `runner: "native"`, Semgrep y
  graphify corren igual sin API keys, pero el sistema operativo no les bloquea
  la red.
- **SAST no es una auditoría.** Semgrep encuentra patrones; la cobertura depende
  de las reglas. Revisa `job doctor` para ver cuántas reglas hay por lenguaje.
- **La integración es tuya.** Lee el diff antes de hacer commit: la fábrica
  ayuda, pero no reemplaza tu revisión.
- **Las imágenes de terceros son confianza.** Si usas la imagen publicada de
  graphify en vez de construirla, confías en su autor. Bájala siempre por
  digest; el Dockerfile está en `skill/software-factory-ssdlc/docker/graphify/`
  para que la construyas tú.
