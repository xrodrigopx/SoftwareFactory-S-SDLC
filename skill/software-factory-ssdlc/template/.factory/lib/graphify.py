"""Corre graphify instalado en el equipo o desde una imagen Docker local.

Uso: igual que graphify, por ejemplo
  .factory/bin/graphify outline src/app.js --graph <ruta>/graph.json

Con `graph.runner = "docker"` usa la imagen `graph.image`, que tiene que existir
ya en el equipo (por ejemplo construida con el Dockerfile oficial de graphify o
traída del registro de tu organización). La corre con `--pull never` (nunca la
descarga) y `--network none`, con el directorio actual montado en solo lectura
y `.factory/` con escritura, en las mismas rutas que en el equipo, así que las
rutas de graph.json valen igual dentro y fuera del contenedor.

En los dos modos, graphify corre sin ninguna variable *_API_KEY en el entorno y
con los subcomandos que tocan configuración, red o LLM bloqueados: no puede
llamar a un LLM ni gastar.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factorylib import CONFIG, FACTORY, WINDOWS, container_path  # noqa: E402

GRAPH = CONFIG.get("graph", {})


def safe_env():
    return {k: v for k, v in os.environ.items()
            if not re.search(r"(_API_KEY|_API_TOKEN|_AUTH_TOKEN)$", k) and not k.startswith("GRAPHIFY_BACKEND")}


# Subcommands that change Claude Code or git config, reach the network or call an LLM.
BLOCKED = {"install", "uninstall", "hook", "claude", "codex", "opencode", "kilo", "aider", "copilot",
           "claw", "droid", "trae", "hermes", "kiro", "pi", "gemini", "cursor", "agents", "add",
           "clone", "label", "provider", "global", "prs", "check-update"}


def main(argv):
    cmd0 = argv[0] if argv else ""
    if cmd0 in BLOCKED:
        sys.exit(f"graphify: `{cmd0}` está bloqueado en la fábrica (cambia configuración, usa la red o un LLM)")
    if cmd0 == "extract" and "--code-only" not in argv:
        sys.exit("graphify: en la fábrica `extract` solo corre con --code-only (sin LLM)")
    if cmd0 == "cluster-only" and "--no-label" not in argv:
        argv = argv + ["--no-label"]
    if GRAPH.get("runner", "native") == "docker":
        image = GRAPH.get("image")
        if not image:
            sys.exit("graphify: graph.image está vacío en .factory/config.json")
        if not shutil.which("docker"):
            sys.exit("graphify: graph.runner es docker pero Docker no está disponible")
        cwd = os.getcwd()
        cp = container_path
        cmd = ["docker", "run", "--rm", "-i", "--pull", "never", "--network", "none",
               "-e", "HOME=/tmp", "--entrypoint", "graphify",
               "-v", f"{cwd}:{cp(cwd)}:ro", "-v", f"{FACTORY}:{cp(FACTORY)}", "-w", cp(cwd)]
        if hasattr(os, "getuid"):
            cmd[3:3] = ["--user", f"{os.getuid()}:{os.getgid()}"]
        # Windows: host paths in the arguments (C:\\... or C:/...) become container paths.
        args = [cp(a) for a in argv] if WINDOWS else argv
        sys.exit(subprocess.call(cmd + [image] + args))
    exe = shutil.which("graphify")
    if not exe:
        sys.exit("graphify: no está instalado (ni graph.runner = docker con una imagen local)")
    sys.exit(subprocess.call([exe] + argv, env=safe_env()))


if __name__ == "__main__":
    main(sys.argv[1:])
