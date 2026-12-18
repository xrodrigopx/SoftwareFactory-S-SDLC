#!/usr/bin/env python3
"""Copy Semgrep security rules for the project's languages into .factory/semgrep.

Usage:
  vendor_semgrep_rules.py --dest <repo>/.factory/semgrep
      [--rules-repo <local copy of semgrep/semgrep-rules> --lang python [--lang ...] [--no-secrets]]
      [--custom <local folder of your own rules> ...]

Everything is copied from folders that already exist on this machine; the
script itself never downloads anything (--origin records where the copy came from).

For every language it copies each `security/` folder under `<lang>/` (the
language's own rules and its frameworks': django, flask, express, spring, ...),
plus `generic/secrets/` unless --no-secrets. Test targets (`*.test.*`),
autofix fixtures (`*.fixed.*`) and anything that isn't a rule YAML are left
out. Writes SOURCE.md with the commit and the rules license.

The rules come from https://github.com/semgrep/semgrep-rules under the Semgrep
Rules License v1.0 (free for internal use; see the repo's LICENSE).
"""

import argparse
import shutil
import subprocess
from datetime import date
import sys
from pathlib import Path


def is_rule_file(p: Path) -> bool:
    name = p.name
    if not name.endswith((".yaml", ".yml")):
        return False
    if ".test." in name or ".fixed." in name:
        return False
    try:
        head = p.read_text(errors="ignore")[:4000]
    except OSError:
        return False
    return "rules:" in head


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rules-repo")
    ap.add_argument("--custom", action="append", default=[])
    ap.add_argument("--dest", required=True)
    ap.add_argument("--lang", action="append", default=[])
    ap.add_argument("--no-secrets", action="store_true")
    ap.add_argument("--origin", default="", help="de dónde salió la copia, p. ej. 'clonada de GitHub con permiso del desarrollador'")
    a = ap.parse_args()
    dest = Path(a.dest)
    dest.mkdir(parents=True, exist_ok=True)
    if not a.rules_repo and not a.custom:
        sys.exit("indica --rules-repo y/o --custom con carpetas locales de reglas")
    count = 0
    for c in a.custom:
        cdir = Path(c).expanduser()
        if not cdir.is_dir():
            sys.exit(f"no existe la carpeta de reglas {cdir}")
        for f in cdir.rglob("*"):
            if f.is_file() and is_rule_file(f):
                out = dest / "custom" / cdir.name / f.relative_to(cdir)
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, out)
                count += 1
    src = Path(a.rules_repo).expanduser() if a.rules_repo else None
    if src and not (src / "LICENSE").exists():
        sys.exit(f"{src} no parece una copia de semgrep/semgrep-rules")
    dirs = []
    for lang in (a.lang if src else []):
        root = src / lang
        if not root.is_dir():
            print(f"aviso: semgrep-rules no tiene carpeta {lang!r}; disponibles: "
                  + ", ".join(sorted(p.name for p in src.iterdir() if p.is_dir() and not p.name.startswith("."))))
            continue
        dirs += [d for d in root.rglob("security") if d.is_dir()]
    if src and not a.no_secrets and (src / "generic" / "secrets").is_dir():
        dirs.append(src / "generic" / "secrets")
    for d in dirs:
        for f in d.rglob("*"):
            if f.is_file() and is_rule_file(f):
                out = dest / f.relative_to(src)
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(f, out)
                count += 1
    commit = (subprocess.run(["git", "-C", str(src), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
              if src else "")
    lines = ["# Reglas de Semgrep", "", f"Copiadas el {date.today().isoformat()}. La fábrica las usa desde aquí, sin red.", ""]
    if src:
        lines.append(f"- semgrep-rules (commit `{commit or 'desconocido'}`)"
                     + (f", {a.origin}" if a.origin else "") + ". Semgrep Rules "
                     f"License v1.0. Lenguajes: {', '.join(a.lang) or 'ninguno'}; secretos genéricos: "
                     f"{'no' if a.no_secrets else 'sí'}.")
    for c in a.custom:
        lines.append(f"- Reglas propias desde `{Path(c).expanduser()}` (en `custom/`).")
    lines += ["", f"Archivos de reglas: {count}.", ""]
    (dest / "SOURCE.md").write_text("\n".join(lines))
    print(f"{count} archivos de reglas en {dest}")


if __name__ == "__main__":
    main()
