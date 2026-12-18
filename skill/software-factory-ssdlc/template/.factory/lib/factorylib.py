"""Shared helpers for the factory scripts (job, gate, sast, privado).

Everything here is deterministic and local: it reads git and the job files,
never the network. Nothing here creates commits, moves refs or touches the
user's index: working-tree snapshots are built in a temporary index.
"""

import fnmatch
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

try:  # POSIX file locks; Windows uses msvcrt instead
    import fcntl
except ImportError:  # pragma: no cover - Windows
    fcntl = None
    import msvcrt

LIB = Path(__file__).resolve().parent     # <repo>/.factory/lib (the Python sources)
FACTORY = LIB.parent                      # <repo>/.factory
BIN = FACTORY / "bin"                     # bash launchers that agents and people call
WINDOWS = os.name == "nt"
REPO = FACTORY.parent                     # the main checkout
JOBS = FACTORY / "jobs"
CONFIG = json.loads((FACTORY / "config.json").read_text())
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

if hasattr(signal, "SIGPIPE"):
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)  # quiet exit when piped into head


class Refused(Exception):
    pass


def script(name):
    """[python, .factory/lib/<name>.py]: how one factory script calls another,
    on any OS (no shebangs or executable bits needed)."""
    return [sys.executable, str(LIB / f"{name}.py")]


def posix(path):
    """Path with forward slashes (C:/Users/... on Windows): valid in Git Bash,
    PowerShell and Python, so it is the form shown to agents and people."""
    return Path(path).as_posix() if path else path


def container_path(path):
    """Host path → the same location inside a Linux container.
    C:\\Users\\x → /c/Users/x on Windows; unchanged elsewhere."""
    p = str(path)
    if WINDOWS and re.match(r"^[A-Za-z]:[\\/]", p):
        return "/" + p[0].lower() + p[2:].replace("\\", "/")
    return p


def bash_exe():
    """bash to run checks.sh. On Windows, Git's bash (not WSL's System32 bash)."""
    if not WINDOWS:
        return "bash"
    env = os.environ.get("CLAUDE_CODE_GIT_BASH_PATH")
    if env and Path(env).exists():
        return env
    git = shutil.which("git")
    if git:
        root = Path(git).resolve().parent.parent  # ...\\Git\\cmd\\git.exe → ...\\Git
        for cand in (root / "bin" / "bash.exe", root / "usr" / "bin" / "bash.exe"):
            if cand.exists():
                return str(cand)
    return "bash"


def die(prog, msg, code=1):
    print(f"{prog}: {msg}", file=sys.stderr)
    sys.exit(code)


def require(cond, msg):
    if not cond:
        raise Refused(msg)


def now():
    """Local time with offset, e.g. 2026-12-17T16:50:03-03:00."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def run(cmd, cwd=REPO, check=True, env=None, input=None):
    res = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, env=env, input=input)
    if check and res.returncode != 0:
        raise Refused(f"`{' '.join(map(str, cmd))}` falló: {(res.stderr or res.stdout).strip()}")
    return res


def git(cwd, *args, check=True, env=None):
    return run(["git", *args], cwd=cwd, check=check, env=env)


def git_out(cwd, *args):
    return git(cwd, *args).stdout.strip()


# ---- Branches ----------------------------------------------------------------


def current_branch(cwd=REPO):
    return git(cwd, "branch", "--show-current", check=False).stdout.strip()


def ref_exists(cwd, ref):
    return git(cwd, "rev-parse", "--verify", "-q", ref, check=False).returncode == 0


def base_ref(cwd=REPO):
    """The base branch as a local ref, without fetching anything."""
    base = CONFIG["base_branch"]
    for ref in (f"refs/heads/{base}", f"refs/remotes/origin/{base}"):
        if ref_exists(cwd, ref):
            return ref
    return None


def has_head(cwd):
    return ref_exists(cwd, "HEAD")


# ---- Working-tree snapshots ----------------------------------------------------


def tree_excludes(job=None):
    """Paths left out of every snapshot: the factory itself and, when docs live
    in the repo, the docs the factory writes (so writing them never changes
    the tree that tests and SAST were run on)."""
    out = [".factory"]
    docs = CONFIG.get("docs", {})
    if docs.get("mode") == "repo":
        out.append(docs.get("dir", "docs/factory").strip("/"))
    return out


def tree_of(workdir, job=None):
    """Tree hash of the working tree as `git add -A` would see it.

    Built in a copy of the real index, so the user's index, branch and history
    are untouched. Respects .gitignore, .git/info/exclude and skip-worktree.
    Writes only loose blob/tree objects, never a commit.
    """
    workdir = Path(workdir)
    real = Path(git_out(workdir, "rev-parse", "--git-path", "index"))
    if not real.is_absolute():
        real = workdir / real
    with tempfile.TemporaryDirectory() as tmp:
        idx = Path(tmp) / "index"
        if real.exists():
            shutil.copyfile(real, idx)
        env = {**os.environ, "GIT_INDEX_FILE": str(idx)}
        git(workdir, "add", "-A", "--", ".", env=env)
        for path in tree_excludes(job):
            git(workdir, "rm", "-r", "-q", "--cached", "--ignore-unmatch", "--", path, env=env)
        return git(workdir, "write-tree", env=env).stdout.strip()


def head_tree(workdir):
    return git_out(workdir, "rev-parse", "HEAD^{tree}") if has_head(workdir) else EMPTY_TREE


def diff_names(workdir, a, b):
    """[(status, path)] between two trees. Status is A, M or D (no renames)."""
    out = git_out(workdir, "diff", "--name-status", "--no-renames", a, b)
    rows = []
    for line in out.splitlines():
        status, path = line.split("\t", 1)
        rows.append((status[0], path))
    return rows


def added_lines(workdir, a, b, paths):
    """{path: set(line numbers in b that are new or changed)}."""
    if not paths:
        return {}
    out = git_out(workdir, "diff", "-U0", "--no-renames", "--no-color", a, b, "--", *paths)
    lines, path = {}, None
    for line in out.splitlines():
        if line.startswith("+++ "):
            p = line[4:]
            path = None if p == "/dev/null" else p[2:] if p.startswith("b/") else p
            if path:
                lines.setdefault(path, set())
        elif line.startswith("@@") and path:
            m = re.search(r"\+(\d+)(?:,(\d+))?", line)
            start, count = int(m.group(1)), int(m.group(2) or 1)
            lines[path].update(range(start, start + count))
    return lines


def added_text(workdir, a, b, paths):
    """[(path, line_no, text)] for every added line."""
    if not paths:
        return []
    out = git_out(workdir, "diff", "-U0", "--no-renames", "--no-color", a, b, "--", *paths)
    rows, path, n = [], None, 0
    for line in out.splitlines():
        if line.startswith("+++ "):
            p = line[4:]
            path = None if p == "/dev/null" else p[2:] if p.startswith("b/") else p
        elif line.startswith("@@"):
            n = int(re.search(r"\+(\d+)", line).group(1))
        elif line.startswith("+") and path:
            rows.append((path, n, line[1:]))
            n += 1
    return rows


# ---- Paths -------------------------------------------------------------------


def matches(path, patterns):
    """gitignore-like: `a/b/` is everything under a/b (from the root); a
    single-segment `name/` is every folder called name at any depth; a pattern
    with `/` matches the full path (fnmatch, `*` crosses `/`); a bare name such
    as `CLAUDE.md` matches that file name at any depth."""
    base = path.rsplit("/", 1)[-1]
    for p in patterns:
        p = p.strip().lstrip("/")
        if not p:
            continue
        if p.endswith("/"):
            seg = p.rstrip("/")
            if "/" in seg:
                if path == seg or path.startswith(p):
                    return True
            elif any(fnmatch.fnmatch(part, seg) for part in path.split("/")[:-1]) or fnmatch.fnmatch(path, seg):
                return True
        elif "/" in p:
            if fnmatch.fnmatch(path, p):
                return True
        elif fnmatch.fnmatch(base, p):
            return True
    return False


def violations(job, changed):
    """Changes the job made to files it must not touch, unless allowed."""
    prot = job.get("protected") or {}
    allowed = job.get("allowed") or {}
    pats = CONFIG.get("protected_paths", [])
    out = []
    for status, path in changed:
        if path in allowed:
            continue
        if path in prot:
            out.append(f"{status} {path}: {prot[path]}")
        elif matches(path, pats):
            out.append(f"{status} {path}: está en protected_paths")
        elif matches(path, private_patterns()):
            out.append(f"{status} {path}: archivo privado")
    return out


def private_patterns():
    return list(CONFIG.get("private_paths", [])) + [".factory/"]


# ---- Job files ---------------------------------------------------------------

_locks = {}


def job_dir(job_id):
    return JOBS / job_id


def load(job_id, lock=True):
    path = job_dir(job_id) / "job.json"
    if not path.exists():
        raise Refused(f"no existe el job {job_id}")
    if lock and job_id not in _locks:
        f = open(job_dir(job_id) / ".lock", "a+")
        if fcntl:
            fcntl.flock(f, fcntl.LOCK_EX)
        else:  # Windows: lock the first byte (msvcrt retries for ~10 s)
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        _locks[job_id] = f
    return json.loads(path.read_text())


def save_raw(job):
    path = job_dir(job["id"]) / "job.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(job, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(path)


def first_line(path):
    path = Path(path)
    return path.read_text().split("\n", 1)[0].strip() if path.exists() else None


def header(path):
    """KEY: value lines at the top of a file, up to the first blank line."""
    fields = {}
    path = Path(path)
    if not path.exists():
        return fields
    for line in path.read_text().splitlines():
        if not line.strip():
            break
        key, _, value = line.partition(":")
        fields[key.strip().upper()] = value.strip()
    return fields


def section(path, heading):
    path = Path(path)
    if not path.exists():
        return None
    m = re.search(rf"^## {re.escape(heading)}[ \t]*\n(.*?)(?=^## |\Z)", path.read_text(), re.M | re.S)
    return m.group(1).strip() if m else None


def round_dir(job, n=None):
    return job_dir(job["id"]) / f"round-{n or job['round']}"


def job_from_prompt(text):
    m = re.search(r"Job: ([A-Za-z0-9._-]+)\.", text)
    return m.group(1) if m else None


def changed_by_job(job):
    """[(status, path)] the job changed since its workdir was set up."""
    wd = job["workdir"]
    return diff_names(wd, job["start_tree"], tree_of(wd, job))
