# Solución de problemas

Empieza siempre por:

```bash
.factory/bin/job doctor
```

## Instalación

**`factory: no encuentro Python 3.10 o superior`**
Instala Python 3.10+ o indica cuál usar: `export FACTORY_PYTHON="py -3.12"`
(Windows) o `export FACTORY_PYTHON=/opt/homebrew/bin/python3.12`.

**Windows: `$'\r': command not found` o `bad interpreter`**
Los lanzadores quedaron con finales de línea CRLF. Clona el repositorio con Git
(no el ZIP) para que se aplique el `.gitattributes`, y vuelve a instalar. Si ya
pasó en un proyecto: `git config core.autocrlf input` y actualiza la fábrica.

**Windows: Docker no encuentra rutas como `/src` o `/rules` cuando corres
comandos a mano**
Git Bash reescribe esas rutas. Antepone `MSYS_NO_PATHCONV=1` al comando
`docker`. Los scripts de la fábrica no tienen este problema.

**El instalador no puede correr `docker pull` en una actualización**
Es a propósito: las reglas `deny` prohíben a Claude Code descargar imágenes en
el proyecto. Córrelo tú con `! docker pull ...` en la sesión, o desde tu
terminal.

## SAST

**`SAST: ERROR` con "la imagen de Semgrep no existe en este equipo"**
La fábrica nunca descarga la imagen. Cárgala (`docker pull` o
`docker load -i <archivo>`) y actualiza `sast.image` con
`docker image inspect --format '{{.Id}}' <imagen>`.

**`SAST: ERROR` por Docker apagado**
Abre Docker Desktop (o inicia el servicio) y vuelve a correr
`/factory continuar`.

**0 hallazgos siempre**
Revisa cuántas reglas hay: `job doctor` avisa si un lenguaje tiene pocas.
Agrega reglas base o propias y valida las propias con `.factory/bin/sast --test`.

**Un hallazgo que es falso positivo bloquea el job**
El builder puede suprimirlo con `nosemgrep` y un comentario que diga por qué.
El revisor de seguridad tiene que validarlo. Si una regla da muchos falsos
positivos en tu proyecto, borra ese archivo de `.factory/semgrep/`.

## graphify

**graphify pide una API key**
Es una versión 0.8.x, que no tiene el modo `--code-only` y cae en extracción
con LLM. La fábrica la detecta y sigue sin grafo. Usa la imagen de
`docker/graphify/` (o `uv tool install graphifyy==0.9.130`) y pon
`graph.runner: "docker"`.

**`job doctor` dice que la imagen de graphify no existe**
Constrúyela o bájala por digest (ver [instalación](instalacion.md)). Sin grafo
la fábrica funciona igual, solo gasta algo más.

## Durante un job

**"`main` es una rama protegida"**
La fábrica no trabaja en ramas protegidas. Acepta la rama que propone (se crea
en un worktree aparte) o quita la rama de `branch.protected` si de verdad lo
necesitas.

**El gate falla por un archivo protegido**
El job tocó un archivo de otro autor o con cambios tuyos previos. Si está bien
que lo toque, dile a la fábrica que lo permites, nombrando el archivo.

**"HEAD cambió desde el inicio del job"**
Alguien hizo commit, checkout o reset en la rama mientras el job corría. La
fábrica no hace commits: revisa qué pasó antes de seguir.

**La autoaprobación nunca aplica**
Mira el motivo que imprime `job auto-approve`. Lo más común es que
`auto_approve.sensitive_paths` incluya el código principal de la app.

**`/factory estado` muestra $0.00**
El costo se estima leyendo los registros de Claude Code de los agentes. Ese
formato no está documentado y puede cambiar con una versión nueva; no afecta
al funcionamiento de la fábrica.

**Se cortó la sesión a mitad de un job**
Abre una sesión nueva y escribe `/factory continuar`: el estado está en
archivos y el job sigue desde su etapa.
