"""Análisis estático (SAST) con Semgrep, solo sobre lo que el job cambió.

Uso:
  sast <job-id>          escribe round-N/sast.md y sast.json; exit 0 PASS, 1 FAIL, 3 ERROR
  sast --test            valida las reglas propias (.factory/semgrep/custom/) con sus
                         archivos de prueba (semgrep --test), sin red
  sast --add-rule <job>  agrega la regla sugerida por el revisor de seguridad del job
                         (con su prueba) a custom/sugeridas/ y la valida; si falla, no la deja

- Escanea solo los archivos que el job agregó o modificó (sast.scope = "job"),
  o todo lo que la rama cambió respecto de la base (sast.scope = "branch").
- Un hallazgo es "nuevo" si cae en líneas agregadas o modificadas. Los demás
  hallazgos de esos archivos se informan como preexistentes y no bloquean.
- Bloquea (FAIL) cuando hay hallazgos nuevos con severidad en
  sast.block_severities. Las supresiones `nosemgrep` agregadas se listan para
  que el revisor de seguridad las valide.
- Con runner "docker" corre la imagen que ya existe en el equipo
  (`sast.image`), con `--pull never` (nunca descarga nada) y sin red
  (`--network none`), con el código montado en solo lectura y las reglas
  locales de .factory/semgrep. Si la imagen no está, el SAST da ERROR.
"""

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factorylib import (  # noqa: E402
    CONFIG, FACTORY, Refused, added_lines, added_text, base_ref, diff_names, die as _die,
    git, has_head, load, matches, private_patterns, round_dir, run, tree_excludes, tree_of,
)

SAST = CONFIG.get("sast", {})
RULES = FACTORY / "semgrep"


def die(msg):
    _die("sast", msg, 3)


def scope_base(job):
    if SAST.get("scope", "job") == "branch" and has_head(job["workdir"]):
        base = base_ref(job["workdir"])
        if base:
            mb = git(job["workdir"], "merge-base", base, "HEAD", check=False).stdout.strip()
            if mb:
                return git(job["workdir"], "rev-parse", f"{mb}^{{tree}}").stdout.strip()
    return job["start_tree"]


def semgrep_cmd(workdir, files):
    common = ["semgrep", "scan", "--metrics=off", "--json", "--quiet", "--no-git-ignore"]
    timeout = str(SAST.get("rule_timeout_s", 30))
    common += ["--timeout", timeout]
    if SAST.get("runner", "docker") == "docker":
        image = SAST.get("image")
        if not image:
            die("config.json sast.image está vacío; el instalador debe fijar la imagen")
        return ["docker", "run", "--rm", "--pull", "never", "--network", "none",
                "-e", "SEMGREP_ENABLE_VERSION_CHECK=0", "-e", "SEMGREP_SEND_METRICS=off",
                "-v", f"{workdir}:/src:ro", "-v", f"{RULES}:/rules:ro", "-w", "/src",
                image, *common, "--config", "/rules", "--", *files]
    return [*common, "--config", str(RULES), "--", *files]


def semgrep_test_cmd(rel):
    """semgrep --test over .factory/semgrep/<rel>, in the local image or native, offline."""
    if SAST.get("runner", "docker") == "docker":
        image = SAST.get("image") or die("config.json sast.image está vacío")
        return ["docker", "run", "--rm", "--pull", "never", "--network", "none",
                "-e", "SEMGREP_ENABLE_VERSION_CHECK=0", "-e", "SEMGREP_SEND_METRICS=off",
                "-v", f"{RULES}:/rules:ro", image, "semgrep", "--test", "--metrics=off", f"/rules/{rel}"]
    return ["semgrep", "--test", "--metrics=off", str(RULES / rel)]


def test_rules(rel="custom"):
    if not (RULES / rel).is_dir() or not any((RULES / rel).rglob("*.y*ml")):
        print(f"SAST-TEST: sin reglas en .factory/semgrep/{rel}")
        return 0
    env = {**os.environ, "SEMGREP_ENABLE_VERSION_CHECK": "0", "SEMGREP_SEND_METRICS": "off"}
    res = run(semgrep_test_cmd(rel), check=False, env=env)
    out = (res.stdout + res.stderr).strip().splitlines()
    print(f"SAST-TEST: {'PASS' if res.returncode == 0 else 'FAIL'} (.factory/semgrep/{rel})")
    if res.returncode != 0:
        print("\n".join(out[-30:]))
    return res.returncode


def add_rule(job_id):
    import re
    job = load(job_id, lock=False)
    review = None
    for n in range(job["round"], 0, -1):
        p = round_dir(job, n) / "review-security.md"
        if p.exists():
            review = p
            break
    if not review:
        die(f"{job_id} no tiene revisión de seguridad")
    text = review.read_text()
    m = re.search(r"^## Regla sugerida[ \t]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    blocks = re.findall(r"```([\w.+-]*)\n(.*?)```", m.group(1), re.S) if m else []
    if len(blocks) < 2 or blocks[0][0] not in {"yaml", "yml"}:
        die("la revisión no trae una regla sugerida válida (un bloque yaml y un bloque de prueba)")
    rule, (ext, test) = blocks[0][1], blocks[1]
    rid = re.search(r"^\s*-?\s*id:\s*([\w.-]+)", rule, re.M)
    if not rid or not ext:
        die("la regla sugerida no tiene id o el bloque de prueba no indica la extensión")
    rid = rid.group(1)
    ext = {"javascript": "js", "typescript": "ts", "python": "py", "ruby": "rb", "golang": "go"}.get(ext, ext)
    dest = RULES / "custom" / "sugeridas"
    dest.mkdir(parents=True, exist_ok=True)
    yml, tgt = dest / f"{rid}.yaml", dest / f"{rid}.{ext}"
    if yml.exists():
        die(f"ya existe la regla {yml.relative_to(FACTORY.parent)}")
    yml.write_text(rule)
    tgt.write_text(test)
    if test_rules("custom/sugeridas") != 0:
        yml.unlink()
        tgt.unlink()
        die("la regla sugerida no pasó su prueba; no la agregué")
    print(f"regla agregada: {yml.relative_to(FACTORY.parent)} (con su prueba {tgt.name})")


def norm(path):
    for prefix in ("/src/", "./"):
        if path.startswith(prefix):
            path = path[len(prefix):]
    return path


def fmt(f):
    return f"`{f['path']}:{f['line']}` **{f['rule']}** ({f['severity']}): {f['message']}"


def sast(job_id):
    job = load(job_id, lock=False)
    if job["round"] < 1 or not job.get("workdir"):
        die(f"{job_id} todavía no empezó una ronda de build")
    wd = Path(job["workdir"])
    rd = round_dir(job)
    tree = tree_of(wd, job)
    base = scope_base(job)
    exclude = list(SAST.get("exclude", [])) + private_patterns() + [p + "/" for p in tree_excludes(job)]
    files = sorted(p for s, p in diff_names(wd, base, tree)
                   if s != "D" and not matches(p, exclude) and (wd / p).is_file())
    block_set = {s.upper() for s in SAST.get("block_severities", ["ERROR"])}
    runner = SAST.get("runner", "docker")
    errors, results = [], []

    if files and runner == "docker":
        image = SAST.get("image", "")
        if run(["docker", "image", "inspect", image], check=False).returncode != 0:
            msg = (f"la imagen de Semgrep `{image}` no existe en este equipo. La fábrica nunca la descarga: "
                   "cárgala tú (por ejemplo desde el registro de tu organización) y actualiza sast.image")
            write(rd, "ERROR", tree, [], [], [], [], files, [msg], runner)
            print(f"SAST: ERROR ({job_id}: imagen local no encontrada)")
            sys.exit(3)

    if files:
        env = {**os.environ, "SEMGREP_ENABLE_VERSION_CHECK": "0", "SEMGREP_SEND_METRICS": "off"}
        try:
            res = run(semgrep_cmd(wd, files), cwd=wd, check=False, env=env)
        except FileNotFoundError as e:
            res = None
            errors.append(f"no se pudo ejecutar: {e}")
        if res is not None:
            try:
                data = json.loads(res.stdout)
                results = data.get("results", [])
                errors += [e.get("message", str(e))[:300] for e in data.get("errors", [])]
                (rd / "sast.json").write_text(json.dumps(data, indent=2))
            except ValueError:
                data = None
                (rd / "sast.log").write_text(res.stdout + res.stderr)
            if data is None or res.returncode not in (0, 1):
                verdict = "ERROR"
                msg = (res.stderr or res.stdout).strip()[-1500:]
                write(rd, "ERROR", tree, [], [], [], [], files, errors + [f"exit {res.returncode}: {msg}"], runner)
                print(f"SAST: ERROR ({job_id} ronda {job['round']}: semgrep exit {res.returncode})")
                sys.exit(3)
        else:
            write(rd, "ERROR", tree, [], [], [], [], files, errors, runner)
            print(f"SAST: ERROR ({job_id}: {errors[-1]})")
            sys.exit(3)

    changed = added_lines(wd, base, tree, files)
    new_block, new_other, old = [], [], []
    for r in results:
        path = norm(r.get("path", ""))
        start = r.get("start", {}).get("line", 0)
        end = r.get("end", {}).get("line", start)
        extra = r.get("extra", {})
        f = {"path": path, "line": start, "rule": r.get("check_id", "?"),
             "severity": str(extra.get("severity", "INFO")).upper(),
             "message": " ".join(str(extra.get("message", "")).split())[:400]}
        is_new = any(n in changed.get(path, ()) for n in range(start, end + 1))
        if not is_new:
            old.append(f)
        elif f["severity"] in block_set:
            new_block.append(f)
        else:
            new_other.append(f)
    suppressions = [(p, n, t.strip()) for p, n, t in added_text(wd, base, tree, files) if "nosemgrep" in t]
    verdict = "FAIL" if new_block else "PASS"
    write(rd, verdict, tree, new_block, new_other, old, suppressions, files, errors, runner)
    print(f"SAST: {verdict} ({job_id} ronda {job['round']}: {len(files)} archivos, "
          f"{len(new_block) + len(new_other)} nuevos, {len(new_block)} bloqueantes, {len(suppressions)} nosemgrep)")
    sys.exit(0 if verdict == "PASS" else 1)


def write(rd, verdict, tree, new_block, new_other, old, suppressions, files, errors, runner):
    def lst(items, empty="Ninguno."):
        return "\n".join(f"{i}. {fmt(f)}" for i, f in enumerate(items, 1)) if items else empty

    img = SAST.get("image", "") if runner == "docker" else "semgrep local"
    summary = [
        f"Semgrep ({runner}{', ' + img.split('@')[0] if img else ''}) sobre {len(files)} archivos, alcance `{SAST.get('scope', 'job')}`",
        f"{len(new_block) + len(new_other)} hallazgos nuevos, {len(new_block)} bloqueantes "
        f"(severidades {', '.join(SAST.get('block_severities', ['ERROR']))})",
        f"{len(old)} hallazgos preexistentes en los archivos tocados (no bloquean)",
        f"{len(suppressions)} supresiones `nosemgrep` nuevas (las valida el revisor de seguridad)",
    ]
    if verdict == "ERROR":
        summary = ["Semgrep no se pudo ejecutar; ver Errores"]
    if not files and verdict != "ERROR":
        summary = ["Nada que escanear: el job no agregó ni modificó archivos escaneables"]
    body = [
        f"SAST: {verdict}", f"TREE: {tree}", f"NEW: {len(new_block) + len(new_other)}",
        f"BLOCKING: {len(new_block)}", f"SUPPRESSIONS: {len(suppressions)}", "",
        "## Resumen", *[f"- {s}" for s in summary], "",
        "## Hallazgos nuevos bloqueantes", lst(new_block), "",
        "## Hallazgos nuevos no bloqueantes", lst(new_other), "",
        "## Preexistentes en archivos tocados", lst(old), "",
        "## Supresiones nosemgrep",
        "\n".join(f"- `{p}:{n}`: `{t[:200]}`" for p, n, t in suppressions) if suppressions else "Ninguna.", "",
        "## Archivos escaneados", "\n".join(f"- `{f}`" for f in files) or "Ninguno.", "",
        "## Errores de Semgrep", "\n".join(f"- {e}" for e in errors) or "Ninguno.", "",
    ]
    (rd / "sast.md").write_text("\n".join(body))


def main(argv):
    try:
        if argv == ["--test"]:
            sys.exit(test_rules())
        elif len(argv) == 2 and argv[0] == "--add-rule":
            add_rule(argv[1])
        elif len(argv) == 1 and not argv[0].startswith("-"):
            sast(argv[0])
        else:
            die(__doc__.strip())
    except Refused as e:
        die(str(e))


if __name__ == "__main__":
    main(sys.argv[1:])
