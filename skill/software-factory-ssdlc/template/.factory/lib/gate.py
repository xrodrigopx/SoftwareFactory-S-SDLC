"""El gate determinista: ¿el código del job pasa los checks del repo?

Uso:
  gate <job-id>          escribe round-N/checks.md y checks.log; exit 0 PASS, 1 FAIL
  gate --check <job-id>  para el builder: corre los checks y archivos protegidos sin
                         escribir la ronda. Si pasa, imprime una línea; si falla, solo
                         las últimas líneas. El log completo queda en checks-builder.log
  gate --hook            hook Stop del builder: corre los checks una vez, exit 2 si fallan

Corre el .factory/checks.sh del checkout principal dentro del workdir del job,
así una rama no puede cambiar los checks con los que se la juzga. También falla
si el job modificó o borró archivos protegidos: trabajo ajeno (foreign.md),
`protected_paths` o archivos privados, salvo permiso explícito del desarrollador.
"""

import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from factorylib import (  # noqa: E402
    CONFIG, FACTORY, Refused, bash_exe, changed_by_job, die as _die, job_from_prompt, load, script,
    diff_names, job_dir, round_dir, run, tree_of, violations,
)

CHECKS = FACTORY / "checks.sh"
TAIL = 80


def die(msg):
    _die("gate", msg, 2)


def run_checks(workdir):
    start = time.monotonic()
    res = run([bash_exe(), str(CHECKS)], cwd=workdir, check=False)
    return res.returncode, res.stdout + res.stderr, int(time.monotonic() - start)


def gate(job_id):
    job = load(job_id, lock=False)
    if job["round"] < 1 or not job.get("workdir"):
        die(f"{job_id} todavía no empezó una ronda de build")
    rd = round_dir(job)
    wd = job["workdir"]
    before = tree_of(wd, job)
    code, log, seconds = run_checks(wd)
    tree = tree_of(wd, job)  # after the checks, so build/test artefacts are part of it
    artefacts = [p for s, p in diff_names(wd, before, tree)]
    changed = changed_by_job(job)
    bad = violations(job, changed)
    if CONFIG.get("graph", {}).get("enabled"):  # refresh the code graph for the next agents
        run(script("graph") + [job_id], check=False)
    verdict = "PASS" if code == 0 and not bad else "FAIL"
    (rd / "checks.log").write_text(log)
    tail = "\n".join(log.rstrip().splitlines()[-TAIL:])
    summary = [
        f"checks.sh {'pasó' if code == 0 else f'falló con exit {code}'} en {seconds}s",
        f"Archivos protegidos: {'tocados: ' + '; '.join(bad) if bad else 'ninguno tocado'}",
        f"{len(changed)} archivos cambiados por el job",
    ]
    if artefacts:
        summary.append(f"Aviso: checks.sh dejó {len(artefacts)} archivos sin ignorar (agrégalos a local_ignore)")
    (rd / "checks.md").write_text(
        f"GATE: {verdict}\nTREE: {tree}\n\n"
        "## Resumen\n" + "\n".join(f"- {s}" for s in summary) + "\n\n"
        "## Archivos protegidos tocados\n" + ("\n".join(f"- {b}" for b in bad) if bad else "Ninguno.") + "\n\n"
        "## Artefactos sin ignorar\n" + ("\n".join(f"- `{a}`" for a in artefacts[:50]) if artefacts else "Ninguno.") + "\n\n"
        f"## checks.sh\nExit {code} en {seconds}s. Últimas {TAIL} líneas de checks.log:\n\n```\n{tail}\n```\n"
    )
    print(f"GATE: {verdict} ({job_id} ronda {job['round']}, checks.sh exit {code} en {seconds}s"
          + (f", protegidos tocados: {len(bad)}" if bad else "") + ")")
    sys.exit(0 if verdict == "PASS" else 1)


def check(job_id, tail=40):
    """Builder-side check with minimal output, to keep its context small."""
    job = load(job_id, lock=False)
    if not job.get("workdir"):
        die(f"{job_id} todavía no tiene workdir")
    code, log, seconds = run_checks(job["workdir"])
    (job_dir(job_id) / "checks-builder.log").write_text(log)
    bad = violations(job, changed_by_job(job))
    if code == 0 and not bad:
        print(f"CHECKS: PASS ({seconds}s)")
        return
    print(f"CHECKS: FAIL (checks.sh exit {code} en {seconds}s)")
    for b in bad:
        print(f"PROTEGIDO: {b}")
    if code != 0:
        lines = log.rstrip().splitlines()
        print(f"--- últimas {min(tail, len(lines))} de {len(lines)} líneas (completo en checks-builder.log) ---")
        print("\n".join(lines[-tail:]))
    sys.exit(1)


def hook():
    event = json.load(sys.stdin)
    if event.get("stop_hook_active"):
        sys.exit(0)
    try:
        with open(Path(event["agent_transcript_path"]).expanduser()) as f:
            content = json.loads(f.readline())["message"]["content"]
    except (KeyError, OSError, ValueError):
        sys.exit(0)
    prompt = content if isinstance(content, str) else " ".join(b.get("text", "") for b in content if isinstance(b, dict))
    job_id = job_from_prompt(prompt)
    if not job_id:
        sys.exit(0)
    try:
        job = load(job_id, lock=False)
    except Refused:
        sys.exit(0)
    if not job.get("workdir"):
        sys.exit(0)
    bad = violations(job, changed_by_job(job))
    code, log, _ = run_checks(job["workdir"])
    if code != 0 or bad:
        tail = "\n".join(log.rstrip().splitlines()[-40:])
        msg = []
        if bad:
            msg.append("Tocaste archivos protegidos (trabajo ajeno, privados o protected_paths). "
                       "Deshaz solo TUS cambios en ellos editando el archivo, sin git checkout/restore:\n"
                       + "\n".join(bad))
        if code != 0:
            msg.append(f".factory/checks.sh falla en tu workdir (exit {code}). El gate va a rechazar este "
                       f"build. Arréglalo, o escribe STATUS: BLOCKED en build.md si no puedes.\n\n{tail}")
        print("\n\n".join(msg), file=sys.stderr)
        sys.exit(2)


def main(argv):
    try:
        if argv == ["--hook"]:
            hook()
        elif len(argv) == 2 and argv[0] == "--check":
            check(argv[1])
        elif len(argv) == 1 and not argv[0].startswith("-"):
            gate(argv[0])
        else:
            die(__doc__.strip())
    except Refused as e:
        die(str(e))


if __name__ == "__main__":
    main(sys.argv[1:])
