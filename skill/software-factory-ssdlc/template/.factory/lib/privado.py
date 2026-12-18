"""Mantiene fuera del repositorio los archivos privados, sin tocar .gitignore.

Uso:
  privado aplicar               aplica private_paths de config.json (y .factory/)
  privado agregar <ruta>...     agrega rutas a private_paths y las aplica
  privado quitar <ruta>...      deja de tratarlas como privadas
  privado estado                muestra cómo está protegida cada ruta
  privado ignorar <ruta>...     ignora localmente artefactos (local_ignore), sin hook

Cómo protege cada ruta, solo con comandos de git y archivos locales que no se
versionan:
- archivo trackeado (por ejemplo un CLAUDE.md que el equipo ya tiene):
  `git update-index --skip-worktree <archivo>`. Git deja de ver tus cambios
  locales, así que no se cuelan en un commit.
- archivo o carpeta no trackeada: una línea en `.git/info/exclude`, que es el
  ignore local de tu clon y nunca se sube.
- además instala un hook local `.git/hooks/pre-commit` que rechaza cualquier
  commit con un archivo privado en stage (si el repo usa core.hooksPath,
  imprime el bloque para que lo agregues a tu hook).
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factorylib import FACTORY, REPO, Refused, die as _die, git, git_out  # noqa: E402

MARK = "# factory-private"
HOOK = """#!/bin/sh
# factory-private: rechaza commits con archivos privados (instalado por .factory/bin/privado)
list="$(git rev-parse --git-common-dir)/factory-private"
[ -f "$list" ] || exit 0
bad=$(git diff --cached --name-only --diff-filter=ACMRD | while IFS= read -r f; do
  while IFS= read -r p; do
    [ -z "$p" ] && continue
    case "$f" in $p) printf '  %s\\n' "$f"; break;; esac
  done < "$list"
done)
if [ -n "$bad" ]; then
  printf "Commit rechazado: hay archivos privados en stage:\\n%s\\n" "$bad" >&2
  printf "Sácalos con: git restore --staged <archivo>\\n" >&2
  exit 1
fi
"""


def die(msg):
    _die("privado", msg)


def common_dir():
    p = Path(git_out(REPO, "rev-parse", "--git-common-dir"))
    return p if p.is_absolute() else (REPO / p).resolve()


def config():
    return json.loads((FACTORY / "config.json").read_text())


def save_config(cfg):
    (FACTORY / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def patterns(cfg):
    out = list(dict.fromkeys(cfg.get("private_paths", []) + [".factory/"]))
    return out


def tracked_under(pattern):
    p = pattern.strip().lstrip("/")
    seg = p.rstrip("/")
    if p.endswith("/") and "/" not in seg:
        specs = [f"{seg}/*", f"*/{seg}/*"]
    elif p.endswith("/") or "/" in p:
        specs = [seg]
    else:
        specs = [p, f"*/{p}"]
    return [f for f in git_out(REPO, "ls-files", "--", *specs).splitlines() if f]


def exclude_line(pattern):
    p = pattern.strip().lstrip("/")
    return "/" + p if "/" in p.rstrip("/") or p == ".factory/" else p


def exclude_file():
    p = common_dir() / "info" / "exclude"
    p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists():
        p.write_text("")
    return p


def set_exclude(entries):
    p = exclude_file()
    lines = p.read_text().splitlines()
    start = lines.index(MARK) if MARK in lines else None
    if start is not None:
        end = start + 1
        while end < len(lines) and lines[end].strip() and not lines[end].startswith("#"):
            end += 1
        lines = lines[:start] + lines[end:]
    while lines and not lines[-1].strip():
        lines.pop()
    if entries:
        lines += ["", MARK] + [exclude_line(e) for e in entries]
    p.write_text("\n".join(lines) + "\n")


def hook_globs(pats):
    out = []
    for p in pats:
        p = p.strip().lstrip("/")
        if p.endswith("/") and "/" not in p.rstrip("/"):
            out += [p + "*", f"*/{p}*"]
        elif p.endswith("/"):
            out.append(p + "*")
        elif "/" in p:
            out.append(p)
        else:
            out += [p, f"*/{p}"]
    return out


def install_hook(pats):
    (common_dir() / "factory-private").write_text("\n".join(hook_globs(pats)) + "\n")
    hooks_path = git(REPO, "config", "core.hooksPath", check=False).stdout.strip()
    if hooks_path:
        print(f"aviso: el repo usa core.hooksPath={hooks_path}. Agrega esto a tu pre-commit:\n")
        print(HOOK)
        return
    hook = common_dir() / "hooks" / "pre-commit"
    hook.parent.mkdir(parents=True, exist_ok=True)
    if hook.exists() and "factory-private" not in hook.read_text():
        alt = hook.with_name("pre-commit-factory-private")
        alt.write_text(HOOK)
        alt.chmod(0o755)
        print(f"aviso: ya tienes un pre-commit. Guardé el mío en {alt}; llámalo desde tu hook con:\n"
              f'  "$(git rev-parse --git-common-dir)/hooks/pre-commit-factory-private" || exit 1')
        return
    hook.write_text(HOOK)
    hook.chmod(0o755)


def aplicar(cfg):
    pats = patterns(cfg)
    for p in pats:
        files = tracked_under(p)
        if files:
            git(REPO, "update-index", "--skip-worktree", "--", *files)
            print(f"skip-worktree + info/exclude  {p}  ({len(files)} archivos trackeados)")
        else:
            print(f"info/exclude                  {p}")
    local = cfg.get("local_ignore", [])
    for p in local:
        print(f"info/exclude (local_ignore)   {p}")
    set_exclude(pats + [p for p in local if p not in pats])
    install_hook(pats)
    print("hook pre-commit local instalado/actualizado")


def quitar(cfg, paths):
    for p in paths:
        files = tracked_under(p)
        if files:
            git(REPO, "update-index", "--no-skip-worktree", "--", *files)
    cfg["private_paths"] = [p for p in cfg.get("private_paths", []) if p not in paths]
    save_config(cfg)
    aplicar(cfg)


def estado(cfg):
    flags = {l[2:]: l[0] for l in git_out(REPO, "ls-files", "-v").splitlines()}
    for p in patterns(cfg):
        files = tracked_under(p)
        excluded = exclude_line(p) in exclude_file().read_text().splitlines()
        if files:
            bad = [f for f in files if flags.get(f) != "S"]
            ok = excluded and not bad
            print(f"{'OK ' if ok else 'MAL'}  {p}: trackeado ({len(files)}), skip-worktree "
                  f"{'activo' if not bad else 'FALTA en ' + ', '.join(bad[:3])}, exclude {'sí' if excluded else 'NO'}")
        else:
            print(f"{'OK ' if excluded else 'MAL'}  {p}: no trackeado, {'excluido' if excluded else 'NO excluido'}")


def main(argv):
    try:
        cfg = config()
        if argv == ["aplicar"]:
            aplicar(cfg)
        elif argv[:1] == ["agregar"] and len(argv) > 1:
            cfg["private_paths"] = list(dict.fromkeys(cfg.get("private_paths", []) + argv[1:]))
            save_config(cfg)
            aplicar(cfg)
        elif argv[:1] == ["ignorar"] and len(argv) > 1:
            cfg["local_ignore"] = list(dict.fromkeys(cfg.get("local_ignore", []) + argv[1:]))
            save_config(cfg)
            aplicar(cfg)
        elif argv[:1] == ["quitar"] and len(argv) > 1:
            quitar(cfg, argv[1:])
        elif argv == ["estado"]:
            estado(cfg)
        else:
            die(__doc__.strip())
    except Refused as e:
        die(str(e))


if __name__ == "__main__":
    main(sys.argv[1:])
