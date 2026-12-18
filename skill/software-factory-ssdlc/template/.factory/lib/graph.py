"""Grafo de conocimiento del código con graphify, para gastar menos tokens.

Uso:
  graph --repo      arma o refresca el grafo del checkout principal en .factory/graph/
  graph <job-id>    arma o refresca el grafo del workdir del job en <job folder>/graph/

Usa `graphify extract --code-only`: análisis AST local con tree-sitter, sin API,
sin LLM y sin red. Respeta .gitignore y .git/info/exclude. Usa la caché de
graphify, así que los refrescos solo reprocesan archivos cambiados.

Nunca bloquea el pipeline: si graphify no está instalado, es una versión sin
modo `--code-only` (las 0.8.x, que caen en extracción con LLM y piden una API
key) o falla, avisa y sale con 0. Los agentes trabajan igual, leyendo archivos.

graphify corre a través de .factory/bin/graphify: instalado en el equipo o desde
una imagen Docker local (graph.runner), siempre sin descargas ni variables
*_API_KEY, así que no puede llamar a un LLM ni gastar.
"""

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factorylib import CONFIG, FACTORY, REPO, Refused, job_dir, load, run, script  # noqa: E402

GRAPH = CONFIG.get("graph", {})


def graphify(args, cwd):
    """graphify through the wrapper: native or the local Docker image, never with API keys."""
    return run(script("graphify") + list(args), cwd=cwd, check=False)


def available():
    if GRAPH.get("runner", "native") == "docker":
        image = GRAPH.get("image", "")
        return bool(image) and shutil.which("docker") and \
            run(["docker", "image", "inspect", image], check=False).returncode == 0
    return bool(shutil.which("graphify"))


def build(src, out):
    if not GRAPH.get("enabled"):
        print("graph: desactivado en config.json")
        return
    if not available():
        where = (f"la imagen local `{GRAPH.get('image_name') or GRAPH.get('image') or '?'}` no existe en este equipo "
                 "(la fábrica nunca la descarga)" if GRAPH.get("runner") == "docker"
                 else "graphify no está instalado")
        print(f"graph: aviso: {where}; sigo sin grafo")
        return
    helptext = graphify(["--help"], src)
    if "--code-only" not in helptext.stdout + helptext.stderr:
        ver = graphify(["--version"], src).stdout.strip()
        print(f"graph: aviso: {ver or 'graphify'} no tiene modo --code-only (hace falta 0.9 o superior). "
              "Sigo sin grafo para no llamar a un LLM")
        return
    out.mkdir(parents=True, exist_ok=True)
    args = ["extract", str(src), "--code-only", "--out", str(out)]
    for pattern in GRAPH.get("exclude", []):
        args += ["--exclude", pattern]
    res = graphify(args, src)
    if res.returncode != 0:
        print(f"graph: aviso: graphify extract falló: {(res.stderr or res.stdout).strip()[-300:]}")
        return
    res = graphify(["cluster-only", str(out), "--no-label", "--no-viz"], src)
    if res.returncode != 0:
        print(f"graph: aviso: graphify cluster-only falló: {(res.stderr or res.stdout).strip()[-300:]}")
    g = out / "graphify-out" / "graph.json"
    print(f"graph: {g}" if g.exists() else "graph: aviso: no se generó graph.json")


def main(argv):
    try:
        if argv == ["--repo"]:
            build(REPO, FACTORY / "graph")
        elif len(argv) == 1 and not argv[0].startswith("-"):
            job = load(argv[0], lock=False)
            if not job.get("workdir"):
                print("graph: el job todavía no tiene workdir")
                return
            build(Path(job["workdir"]), job_dir(job["id"]) / "graph")
        else:
            print(__doc__.strip(), file=sys.stderr)
            sys.exit(2)
    except Refused as e:
        print(f"graph: aviso: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
