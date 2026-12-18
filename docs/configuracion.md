# Configuración

Todo se configura en `.factory/config.json`, dentro de cada proyecto. El
instalador lo completa; puedes editarlo después. Si una clave no está, se usa
el valor por defecto.

## Proyecto y convenciones

| Clave | Por defecto | Qué controla |
|---|---|---|
| `language` | `"es"` | Idioma de todo lo que escriben los agentes |
| `base_branch` | `"main"` | Rama base. La fábrica nunca hace fetch: usa la rama local, o `origin/<base>` si no hay local |
| `branch.pattern` | `"feature/{ticket}-{slug}"` | Convención para nombrar ramas nuevas |
| `branch.regex` | `""` | Si tiene algo, la rama del job tiene que cumplirlo |
| `branch.protected` | `["main", "master", "develop", "release/*"]` | Ramas donde la fábrica nunca trabaja |
| `commit.template`, `commit.notes` | Conventional Commits | Convención del mensaje de commit que redacta el documenter |
| `pr.target` | `""` (= `base_branch`) | Rama destino del PR |
| `business_doc` | `".factory/negocio/reglas.md"` | Documento de reglas de negocio |
| `docs.mode`, `docs.dir` | `"private"`, `"docs/factory"` | `private`: documentos en `.factory/docs/`. `repo`: en `docs.dir`, dentro de tus PR |
| `worktrees_dir` | `"../{repo}-factory-worktrees"` | Dónde se crean los worktrees de los jobs |

## Ciclo y agentes

| Clave | Por defecto | Qué controla |
|---|---|---|
| `concurrency` | `1` | Jobs en curso a la vez |
| `max_rounds` | `2` | Rondas de build por job antes de preguntarte |
| `agents.<rol>.model`, `.effort` | Opus para planner, intake, spec-writer, reviewer-security y approver; Sonnet para el resto; esfuerzo `medium` | Modelo y esfuerzo de cada agente |
| `routing` | `low` y `medium`: `["code"]`; `high`: `["code", "security"]` | Revisores según el riesgo |
| `surface_reviewers` | `ui`: `["ui"]` en riesgo bajo, `["ux", "ui"]` en medio y alto; `security`: `["security"]` | Revisores según la superficie |
| `security_always` | `false` | `true` corre el revisor de seguridad en todos los jobs |
| `auto_approve.enabled`, `.max_risk` | `true`, `"low"` | Autoaprobación por script, sin el approver |
| `auto_approve.sensitive_paths` | CI, Docker, Terraform, migraciones, `.env*`, llaves | Si el cambio toca alguna, no se autoaprueba. **No pongas aquí el código principal de la app** |
| `auto_approve.dependency_files` | manifiestos y lockfiles | Cambios de dependencias: nunca se autoaprueban |

## SAST

| Clave | Por defecto | Qué controla |
|---|---|---|
| `sast.runner` | `"docker"` | `docker` (imagen local) o `native` (comando `semgrep`) |
| `sast.image`, `sast.image_name` | `""` | ID inmutable de la imagen local y nombre legible |
| `sast.scope` | `"job"` | `job`: lo que cambió el job. `branch`: todo lo que cambió la rama respecto de la base |
| `sast.languages` | `[]` | Lenguajes con reglas base; `job doctor` avisa si alguno tiene pocas |
| `sast.min_rules_per_language` | `20` | Mínimo recomendado por lenguaje |
| `sast.block_severities` | `["ERROR", "CRITICAL", "HIGH"]` | Severidades que bloquean |
| `sast.rule_timeout_s` | `30` | Tiempo máximo por regla |
| `sast.exclude` | `*.md`, lockfiles, `*.min.js` | Archivos que no se escanean |

## Grafo de código

| Clave | Por defecto | Qué controla |
|---|---|---|
| `graph.enabled` | `true` | Activa el grafo; si graphify no está, todo sigue sin grafo |
| `graph.runner` | `"native"` | `docker` (imagen local, recomendado) o `native` |
| `graph.image`, `graph.image_name`, `graph.version` | `""` | Imagen local de graphify |
| `graph.exclude` | `[]` | Patrones que no entran al grafo |

## Protección y privacidad

| Clave | Por defecto | Qué controla |
|---|---|---|
| `protect_foreign.other_authors_in_branch` | `true` | Protege archivos que tocaron otros autores en la rama |
| `protect_foreign.preexisting_uncommitted` | `true` | Protege archivos con cambios sin commitear previos al job |
| `protected_paths` | `[]` | Rutas que ningún job puede modificar |
| `private_paths` | `CLAUDE.md`, `CLAUDE.local.md`, archivos de la fábrica en `.claude/` | Archivos que nunca se versionan. Aplica con `.factory/bin/privado aplicar` |
| `local_ignore` | `[]` | Artefactos (cachés, builds) que `checks.sh` deja y no están en `.gitignore`. Se ignoran solo en tu copia |

Los patrones siguen las reglas de gitignore: `carpeta/` es una carpeta en
cualquier nivel si no tiene más `/`; `a/b/` es desde la raíz; `CLAUDE.md` es
ese nombre de archivo en cualquier nivel.

## Otros

| Clave | Qué controla |
|---|---|
| `ports.base`, `ports.step` | Puertos de los servidores de desarrollo de builder, UX y UI (5100 + 10 × número de job) |
| `prices_usd_per_mtok` | Precios por millón de tokens para estimar el costo por rol (`job costos`) |
