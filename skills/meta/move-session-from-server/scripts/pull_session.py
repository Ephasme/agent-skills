#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Bring an omp session back from the coding server to this laptop and resume it here.

  pull_session.py list   [--host H]
  pull_session.py probe  [--host H] [--session S] [--branch B ...] [--tmux NAME] [--force]
  pull_session.py pull   [same] [--extra PATH ...] [--note-file F] [--keep-tmux] [--dry-run]

Run on the laptop. S is the server tmux session name, the session id (or its tail) or the server
transcript path; omitted, the only live omp session on the server. `probe` and `list` change
nothing. `pull` stops the server's omp (only once its last turn has ended, unless --force), carries
the branches back by git bundle, the uncommitted and untracked files, extra files and the
transcript with its subagent transcripts, then prints the command that resumes the session here,
or starts it in a local tmux session with --tmux.
Exit: 0 done, 1 blocked or failed.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

# A non-interactive ssh shell on the server has no Homebrew on PATH (`tmux`, `cargo`, `uv` missing).
REMOTE_PATH = "/opt/homebrew/opt/rustup/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:$PATH"
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15"]
TAR_EXCLUDES = ["--exclude", ".*.lock*", "--exclude", "*.lock.os"]
SESSIONS = ".omp/agent/sessions"
QUIET_SECONDS = 5  # a transcript written to this recently may still be mid-write


class MoveError(Exception):
    pass


def sh(cmd: list[str], *, input: str | None = None, check: bool = True, cwd: Path | None = None) -> str:
    proc = subprocess.run(cmd, input=input, text=True, capture_output=True, cwd=cwd)
    if check and proc.returncode:
        detail = (proc.stderr.strip() or proc.stdout.strip())[-2000:]
        raise MoveError(f"{shlex.join(cmd)} exited {proc.returncode}:\n{detail}")
    return proc.stdout


def q(s: str | Path) -> str:
    return shlex.quote(str(s))


class Shell:
    """Runs bash scripts on the server (host) or on the laptop (host None)."""

    def __init__(self, host: str | None, dry: bool):
        self.host, self.dry = host, dry

    @property
    def where(self) -> str:
        return self.host or "laptop"

    def run(self, script: str, *, mutate: bool = True) -> str:
        if mutate and self.dry:
            print(f"[dry-run] on {self.where}:\n{script.strip()}\n")
            return ""
        body = f'export PATH="{REMOTE_PATH}"\nset -euo pipefail\n{script}\n'
        cmd = [*SSH, self.host, "bash -s"] if self.host else ["bash", "-s"]
        return sh(cmd, input=body)

    def fetch(self, rdir: str, members: list[str], dest: Path, *, excludes: list[str] = ()) -> None:
        """Copies server members of rdir into dest with tar over ssh (no rsync needed on either side)."""
        remote = f"cd {q(rdir)} && tar -cf - {shlex.join(excludes)} -- {shlex.join(members)}"
        if self.dry:
            print(f"[dry-run] ssh {self.host} {q(remote)} | tar -xf - -C {q(dest)}")
            return
        dest.mkdir(parents=True, exist_ok=True)
        src = subprocess.Popen([*SSH, self.host, remote], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out = subprocess.run(["tar", "-xf", "-", "-C", str(dest)], stdin=src.stdout, capture_output=True, text=True)
        src.stdout.close()
        err = src.stderr.read().decode(errors="replace")
        if src.wait() or out.returncode:
            raise MoveError(f"copying {members} from {self.host}:{rdir} failed:\n{err}{out.stderr}"[-2000:])


# ---------------------------------------------------------------- server sessions (read-only)


@dataclass
class Session:
    path: str  # absolute on the server
    age: int  # seconds since the transcript was last written
    cwd: str  # server directory the session runs in, from its header
    pid: str = ""  # omp process holding the transcript open; empty when stopped
    tmux: str = ""  # tmux session hosting that omp

    @property
    def name(self) -> str:
        return self.path.rpartition("/")[2]

    @property
    def stem(self) -> str:
        return self.name.removesuffix(".jsonl")

    @property
    def dir_name(self) -> str:
        return self.path.rsplit("/", 2)[1]


def discover(r: Shell, wanted: str) -> tuple[str, list[Session]]:
    """The server home, and every omp transcript that is open or written in the last two days."""
    extra = ""
    if wanted.startswith("~/"):
        extra = f'printf "%s\\n" "$HOME/"{q(wanted[2:])}'
    elif wanted.startswith("/"):
        extra = f"printf '%s\\n' {q(wanted)}"
    script = f"""
sdir="$HOME/{SESSIONS}"
echo "home $HOME"
open=$(lsof -c omp -F pn 2>/dev/null | awk '/^p/{{p=substr($0,2)}} /^n/{{print "open " p " " substr($0,2)}}' || true)
printf '%s\\n' "$open"
tmux list-panes -a -F 'pane #{{pane_pid}} #{{session_name}}' 2>/dev/null || true
ps -ax -o pid=,ppid= | awk '{{print "ps " $1 " " $2}}'
now=$(date +%s)
{{ find "$sdir" -mindepth 2 -maxdepth 2 -name '*.jsonl' -mtime -2 2>/dev/null || true
   printf '%s\\n' "$open" | grep '\\.jsonl$' | cut -d' ' -f3- || true
   {extra}
}} | sort -u | while IFS= read -r f; do
  [ -f "$f" ] || continue
  echo "file $(( now - $(stat -f %m "$f") )) $f"
  echo "head $(head -n 5 "$f" | grep -m1 '"type":"session"' || true)"
done
"""
    home, opened, panes, parent, sessions = "", {}, {}, {}, []
    pending: tuple[int, str] | None = None
    for line in r.run(script, mutate=False).splitlines():
        kind, _, rest = line.partition(" ")
        if kind == "home":
            home = rest
        elif kind == "open" and rest.endswith(".jsonl"):
            pid, _, path = rest.partition(" ")
            opened[path] = pid
        elif kind == "pane":
            pid, _, name = rest.partition(" ")
            panes[pid] = name
        elif kind == "ps":
            pid, _, ppid = rest.partition(" ")
            parent[pid] = ppid
        elif kind == "file":
            age, _, path = rest.partition(" ")
            pending = (int(age), path)
        elif kind == "head" and pending:
            age, path = pending
            pending = None
            if path.removeprefix(f"{home}/{SESSIONS}/").count("/") != 1:
                continue  # a subagent transcript
            cwd = json.loads(rest).get("cwd", "") if rest else ""
            pid = opened.get(path, "")
            sessions.append(Session(path, age, cwd, pid, tmux_of(pid, panes, parent)))
    return home, sessions


def tmux_of(pid: str, panes: dict[str, str], parent: dict[str, str]) -> str:
    seen = set()
    while pid and pid not in seen and pid != "1":
        if pid in panes:
            return panes[pid]
        seen.add(pid)
        pid = parent.get(pid, "")
    return ""


def pick(sessions: list[Session], wanted: str) -> Session:
    if wanted.startswith(("~/", "/")):
        hits = [s for s in sessions if s.path.endswith(wanted.removeprefix("~"))]
    elif wanted:
        hits = [s for s in sessions if wanted in (s.tmux, s.name, s.stem) or s.stem.endswith(wanted)]
    else:
        hits = [s for s in sessions if s.pid]
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise MoveError(
            f"no session matches '{wanted}'; run `list`" if wanted else "no live omp session on the server; pass --session"
        )
    listing = "\n".join(f"  {s.tmux or '-'}  {s.path}" for s in hits)
    raise MoveError(f"several sessions match; pass --session:\n{listing}")


def turn_state(r: Shell, s: Session) -> str:
    """'idle' when the last message is an assistant reply that ended the turn, else what it is."""
    tail = r.run(f"tail -n 40 {q(s.path)}", mutate=False)
    for line in reversed(tail.splitlines()):
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue  # first line cut by tail, or a line being written
        if record.get("type") != "message":
            continue
        message = record.get("message", {})
        role, stop = message.get("role"), message.get("stopReason")
        if role == "assistant" and stop and stop != "toolUse":
            return "idle" if s.age >= QUIET_SECONDS else "just written"
        return f"mid-turn (last message: {role}{f' {stop}' if stop else ''})"
    return "no messages"


# ---------------------------------------------------------------- laptop side


@dataclass
class Plan:
    session: Session
    server_home: str
    state: str
    top: Path  # laptop working tree
    main: Path  # laptop main clone
    local_session: Path

    @property
    def linked(self) -> bool:
        return self.top != self.main


def to_local(server_home: str, path: str) -> Path:
    """Same place on the laptop: home-relative when under the server home, else the same absolute path."""
    if path == server_home or path.startswith(server_home + "/"):
        return Path.home() / path[len(server_home) + 1 :]
    return Path(path)


def server_repo(r: Shell, cwd: str) -> dict[str, str]:
    script = f"""
cd {q(cwd)}
echo "top=$(git rev-parse --show-toplevel)"
echo "common=$(git rev-parse --path-format=absolute --git-common-dir)"
echo "branch=$(git symbolic-ref --short -q HEAD || true)"
echo "head=$(git rev-parse HEAD)"
echo "origin=$(git remote get-url origin 2>/dev/null || true)"
echo "changes=$(git status --porcelain | wc -l | tr -d ' ')"
"""
    out = r.run(script, mutate=False)
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def holder(path: Path) -> str:
    return sh(["lsof", "-t", "--", str(path)], check=False).strip().split("\n")[0] if path.exists() else ""


def local_facts(plan: Plan, branch: str) -> dict[str, str]:
    facts = {"omp": shutil.which("omp") or "", "holder": holder(plan.local_session)}
    if (plan.top / ".git").exists():
        facts["branch"] = sh(["git", "symbolic-ref", "--short", "-q", "HEAD"], check=False, cwd=plan.top).strip()
        facts["head"] = sh(["git", "rev-parse", "HEAD"], check=False, cwd=plan.top).strip()
    facts["branch_wanted"] = branch
    return facts


def blockers(plan: Plan, repo: dict[str, str], facts: dict[str, str], args) -> list[str]:
    found = []
    if not facts["omp"]:
        found.append("omp is not installed on this laptop")
    if not repo.get("branch"):
        found.append("the server checkout is on a detached HEAD")
    if plan.session.pid and plan.state != "idle" and not args.force:
        found.append(f"the server session is {plan.state}; wait for the turn to end, or --force to stop it anyway")
    if facts["holder"]:
        found.append(f"omp process {facts['holder']} on this laptop holds {plan.local_session}; close that session first")
    if facts.get("branch") is not None and plan.linked and facts.get("branch") != repo.get("branch"):
        found.append(f"laptop worktree {plan.top} is on '{facts.get('branch')}', not '{repo.get('branch')}'")
    if args.tmux and not shutil.which("tmux"):
        found.append("--tmux given but tmux is not installed on this laptop")
    elif args.tmux and subprocess.run(["tmux", "has-session", "-t", f"={args.tmux}"], capture_output=True).returncode == 0:
        found.append(f"local tmux session '{args.tmux}' already exists")
    return found


def print_plan(plan: Plan, repo: dict[str, str], facts: dict[str, str], branches: list[str]) -> None:
    s = plan.session
    run = f"omp {s.pid}" + (f" in tmux {s.tmux}" if s.tmux else "") if s.pid else "not running"
    local_tree = "will be created"
    if facts.get("head"):
        local_tree = f"present on {facts.get('branch')} @ {facts['head'][:9]}"
    rows = [
        ("session", f"{s.path} ({s.age}s since last write)"),
        ("server", f"{run}; turn: {plan.state}"),
        ("branches", f"{', '.join(branches)} (server HEAD {repo.get('head', '')[:9]})"),
        ("changes", f"{repo.get('changes', '0')} paths uncommitted or untracked on the server"),
        ("clone", "present" if (plan.main / ".git").exists() else f"will clone {repo.get('origin') or '(no origin!)'}"),
        ("worktree", f"{plan.top}: {local_tree}"),
        (
            "transcript",
            f"{plan.local_session}: " + ("present (backed up, then replaced)" if plan.local_session.exists() else "absent"),
        ),
    ]
    for key, value in rows:
        print(f"{key:<10} {value}")


# ---------------------------------------------------------------- steps


def stop_server(r: Shell, s: Session, keep_tmux: bool) -> None:
    close = ""
    if s.tmux and not keep_tmux:  # the session ends by itself when omp was its pane's only process
        close = f'if tmux kill-session -t ={q(s.tmux)} 2>/dev/null; then echo "tmux {s.tmux}: closed"; fi'
    script = f"""
pid={s.pid}
kill -TERM "$pid" 2>/dev/null || true
for _ in $(seq 40); do kill -0 "$pid" 2>/dev/null || break; sleep 0.5; done
if kill -0 "$pid" 2>/dev/null; then kill -KILL "$pid"; echo "omp $pid: killed after 20 s"; else echo "omp $pid: stopped"; fi
{close}
"""
    print(r.run(script).strip())


def stage_server(r: Shell, repo: dict[str, str], rstage: str, branches: list[str]) -> None:
    script = f"""
cd {q(repo["top"])}
s={q(rstage)}; rm -rf "$s"; mkdir -p "$s"
git bundle create -q "$s/branches.bundle" {shlex.join(branches)}
git diff --cached --binary > "$s/staged.patch"
git diff --binary > "$s/worktree.patch"
git ls-files --others --exclude-standard -z > "$s/untracked.list"
if [ -s "$s/untracked.list" ]; then tar -cf "$s/untracked.tar" --null -T "$s/untracked.list"; fi
echo "server: bundle, patches and $(tr -cd '\\0' < "$s/untracked.list" | wc -c | tr -d ' ') untracked files staged"
"""
    print(r.run(script).strip())


def sync_branches(local: Shell, plan: Plan, origin: str, bundle: Path, branches: list[str]) -> None:
    clone = f"git clone -q {q(origin)} {q(plan.main)}" if origin else 'echo "no clone and no origin" >&2; exit 3'
    script = f"""
main={q(plan.main)}; bundle={q(bundle)}
if [ ! -e "$main/.git" ]; then mkdir -p "$(dirname "$main")"; {clone}; fi
cd "$main"
git fetch -q origin || echo "warn: git fetch origin failed"
for b in {shlex.join(branches)}; do
  git fetch -q "$bundle" "+refs/heads/$b:refs/server/$b"
  new=$(git rev-parse "refs/server/$b")
  if ! old=$(git rev-parse -q --verify "refs/heads/$b"); then
    git branch "$b" "$new"; echo "branch $b: created at ${{new:0:9}}"; continue
  fi
  if [ "$old" = "$new" ]; then echo "branch $b: already at ${{new:0:9}}"; continue; fi
  if git merge-base --is-ancestor "$new" "$old"; then echo "branch $b: laptop is ahead (${{old:0:9}}), kept"; continue; fi
  if ! git merge-base --is-ancestor "$old" "$new"; then
    echo "branch $b: diverged (laptop ${{old:0:9}}, server ${{new:0:9}}); resolve by hand" >&2; exit 3
  fi
  wt=$(git worktree list --porcelain | awk -v r="branch refs/heads/$b" '/^worktree /{{w=substr($0,10)}} $0==r{{print w}}')
  if [ -z "$wt" ]; then git update-ref "refs/heads/$b" "$new" "$old"
  elif [ -z "$(git -C "$wt" status --porcelain --untracked-files=no)" ]; then git -C "$wt" merge -q --ff-only "$new"
  else echo "branch $b: checked out with uncommitted changes in $wt" >&2; exit 3; fi
  echo "branch $b: fast-forwarded ${{old:0:9}} -> ${{new:0:9}}"
done
"""
    print(local.run(script).strip())


def ensure_checkout(local: Shell, plan: Plan, branch: str) -> str:
    b = q(branch)
    if plan.linked:
        create = f'mkdir -p "$(dirname "$target")"; git worktree add -q "$target" {b}; echo "worktree: created $target"'
    else:
        dirty = '[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "$main has changes" >&2; exit 3; }'
        create = f"{dirty}; git switch -q {b}"
    script = f"""
main={q(plan.main)}; target={q(plan.top)}
cd "$main"
cur=$(git -C "$target" symbolic-ref --short -q HEAD 2>/dev/null || true)
if [ "$cur" != {b} ]; then
  if [ -e "$target/.git" ] && [ "$target" != "$main" ]; then echo "$target is on '$cur', not {b}" >&2; exit 3; fi
  {create}
fi
echo "head=$(git -C "$target" rev-parse HEAD)"
"""
    return local.run(script).strip().rpartition("head=")[2]


def apply_changes(local: Shell, plan: Plan, stage: Path) -> None:
    script = f"""
cd {q(plan.top)}
s={q(stage)}
if [ -z "$(git status --porcelain --untracked-files=no)" ]; then
  if [ -s "$s/staged.patch" ]; then git apply --index "$s/staged.patch"; fi
  if [ -s "$s/worktree.patch" ]; then git apply "$s/worktree.patch"; fi
  echo "uncommitted changes: applied"
elif cmp -s <(git diff --cached --binary) "$s/staged.patch" && cmp -s <(git diff --binary) "$s/worktree.patch"; then
  echo "uncommitted changes: already there"
else
  echo "the laptop tree has other uncommitted changes; not applying" >&2; exit 3
fi
"""
    print(local.run(script).strip())


def move_git(r: Shell, local: Shell, plan: Plan, repo: dict[str, str], stage: Path, rstage: str, branches: list[str]) -> str:
    stage_server(r, repo, rstage, branches)
    r.fetch(rstage, ["."], stage)
    sync_branches(local, plan, repo.get("origin", ""), stage / "branches.bundle", branches)
    head = ensure_checkout(local, plan, repo["branch"])
    has_patch = not local.dry and any((stage / p).stat().st_size for p in ("staged.patch", "worktree.patch"))
    if head and head != repo["head"]:
        if has_patch:
            raise MoveError(f"laptop HEAD {head[:9]} differs from server {repo['head'][:9]}: cannot apply uncommitted changes")
        print(f"note: laptop checkout is at {head[:9]}, server at {repo['head'][:9]} (laptop ahead)")
    if has_patch:
        apply_changes(local, plan, stage)
    tar = stage / "untracked.tar"
    if tar.exists():
        sh(["tar", "-xf", str(tar), "-C", str(plan.top)])
        print("untracked files: extracted")
    return head or repo["head"]


def rewrite_home(src: Path, dest: Path, old: str, new: str) -> None:
    """Copies src to dest with the server home replaced by the laptop home; binaries go as they are."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        dest.write_text(src.read_text().replace(old, new))
    except UnicodeDecodeError:
        shutil.copy2(src, dest)


def copy_extras(r: Shell, plan: Plan, stage: Path, extras: list[str]) -> list[str]:
    done = []
    for i, raw in enumerate(extras):
        rpath = plan.server_home + raw[1:] if raw.startswith("~/") else raw
        parent, _, base = rpath.rstrip("/").rpartition("/")
        into = stage / "extras" / str(i)
        r.fetch(parent or "/", [base], into)
        dest = to_local(plan.server_home, rpath.rstrip("/"))
        if not r.dry:
            src = into / base
            if src.is_dir():
                shutil.copytree(src, dest, dirs_exist_ok=True)
            else:
                rewrite_home(src, dest, plan.server_home, str(Path.home()))
        done.append(str(dest))
    print(f"extra files: {len(done)} copied")
    return done


def copy_session(r: Shell, plan: Plan) -> Path | None:
    """Backs up the laptop's copy of the transcript, then replaces it with the server's."""
    s, dest = plan.session, plan.local_session
    backup = None
    if dest.exists() and not r.dry:
        backup = Path(tempfile.gettempdir()) / f"omp-pull-backup-{int(time.time())}" / dest.name
        backup.parent.mkdir(parents=True)
        shutil.copy2(dest, backup)
    members = [s.name] + ([s.stem] if r.dry or has_dir(r, s) else [])
    r.fetch(s.path.rpartition("/")[0], members, dest.parent, excludes=TAR_EXCLUDES)
    print(f"session: transcript{' + subagent transcripts' if len(members) > 1 else ''} copied")
    return backup


def has_dir(r: Shell, s: Session) -> bool:
    return r.run(f"[ -d {q(s.path.removesuffix('.jsonl'))} ] && echo yes || true", mutate=False).strip() == "yes"


def resume_prompt(plan: Plan, args, head: str, branches: list[str], extras: list[str], backup: Path | None) -> str:
    lines = [
        f"This session was moved back from {args.host} to this laptop (skill move-session-from-server) and resumed here.",
        f"- Working tree: {plan.top} on branch {branches[0]} at {head[:9]}. Branches carried by git bundle: "
        f"{', '.join(branches)}; uncommitted and untracked files were copied. Nothing was pushed.",
        f"- Server home {plan.server_home} is {Path.home()} here; paths earlier in this transcript use the server home.",
        "- The server's omp was stopped: its subagents, background jobs and eval kernels ended with it. Not carried: "
        "ignored files and build outputs (target/, node_modules/, .venv, coverage), services running on the server.",
    ]
    if backup:
        lines.append(f"- The laptop's older copy of this transcript was saved to {backup}.")
    if extras:
        lines.append(f"- Extra files copied (server home rewritten in text files): {', '.join(extras)}")
    if args.note_file:
        lines += ["", Path(args.note_file).expanduser().read_text().strip()]
    lines += ["", "Carry on with the work where it stopped."]
    return "\n".join(lines) + "\n"


def clean_env() -> dict[str, str]:
    """This shell's environment without the agent's session variables: omp kills every process carrying them
    when that agent session ends, and a tmux server started from here would carry them to every pane."""
    return {k: v for k, v in os.environ.items() if not k.startswith(("OMP_", "PI_"))}


def launch(plan: Plan, tmux: str | None, prompt_file: Path) -> None:
    command = f'cd {q(plan.top)} && omp --resume {q(plan.local_session)} "$(cat {q(prompt_file)})"'
    if not tmux:
        print(f"resume here with:\n  {command}")
        return
    pane = f'{command}; exec "${{SHELL:-/bin/zsh}}" -l'
    cmd = ["tmux", "new-session", "-d", "-s", tmux, "-x", "220", "-y", "60", "-c", str(plan.top), f"bash -c {q(pane)}"]
    proc = subprocess.run(cmd, capture_output=True, text=True, env=clean_env())
    if proc.returncode:
        raise MoveError(f"tmux new-session failed: {proc.stderr.strip()}")
    print(f"started in local tmux '{tmux}'; attach: tmux attach -t {tmux}")


# ---------------------------------------------------------------- commands


def context(args) -> tuple[Shell, Shell, Plan, dict[str, str], list[str]]:
    r = Shell(args.host, getattr(args, "dry_run", False))
    local = Shell(None, r.dry)
    server_home, sessions = discover(r, args.session or "")
    s = pick(sessions, args.session or "")
    if not s.cwd:
        raise MoveError(f"{s.path}: no session header with a cwd")
    repo = server_repo(r, s.cwd)
    top = to_local(server_home, repo["top"])
    main = to_local(server_home, repo["common"]).parent
    local_session = Path.home() / SESSIONS / s.dir_name / s.name
    plan = Plan(s, server_home, turn_state(r, s) if s.pid else "stopped", top, main, local_session)
    branches = list(dict.fromkeys([repo.get("branch") or "HEAD", *args.branch]))
    return r, local, plan, repo, branches


def cmd_list(args) -> int:
    _, sessions = discover(Shell(args.host, False), "")
    for s in sorted(sessions, key=lambda s: (not s.pid, s.age)):
        state = f"live pid {s.pid}" if s.pid else "stopped"
        print(f"{state:<16} {s.tmux or '-':<28} {s.age:>7}s  {s.stem}  {s.cwd}")
    return 0


def cmd_probe(args) -> int:
    r, local, plan, repo, branches = context(args)
    facts = local_facts(plan, repo.get("branch", ""))
    print_plan(plan, repo, facts, branches)
    found = blockers(plan, repo, facts, args)
    for b in found:
        print(f"BLOCKED    {b}")
    return 1 if found else 0


def cmd_pull(args) -> int:
    r, local, plan, repo, branches = context(args)
    found = blockers(plan, repo, local_facts(plan, repo.get("branch", "")), args)
    if found:
        raise MoveError("blocked:\n- " + "\n- ".join(found))
    if plan.session.pid:
        stop_server(r, plan.session, args.keep_tmux)
        repo = server_repo(r, plan.session.cwd)  # the stopped session may have committed meanwhile
    rstage = f"/tmp/omp-pull-{plan.session.stem[-12:]}"
    keep = Path(tempfile.gettempdir()) / f"omp-pull-{plan.session.stem[-12:]}"
    keep.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="omp-pull-") as tmp:
        stage = Path(tmp)
        head = move_git(r, local, plan, repo, stage, rstage, branches)
        extras = copy_extras(r, plan, stage, args.extra)
    backup = copy_session(r, plan)
    r.run(f"rm -rf {q(rstage)}")
    prompt = keep / "prompt.txt"
    prompt.write_text(resume_prompt(plan, args, head, branches, extras, backup))
    if r.dry:
        print(f"[dry-run] resume prompt:\n{prompt.read_text()}")
        return 0
    launch(plan, args.tmux, prompt)
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("list", "probe", "pull"):
        s = sub.add_parser(name)
        s.add_argument("--host", default="coding-server")
        if name == "list":
            continue
        s.add_argument("--session", help="server tmux name, session id (or tail) or transcript path")
        s.add_argument("--branch", action="append", default=[], help="extra server branch to carry")
        s.add_argument("--tmux", help="start the resumed session in this new local tmux session")
        s.add_argument("--force", action="store_true", help="stop the server session even mid-turn")
        if name == "pull":
            s.add_argument("--extra", action="append", default=[], help="server file or dir to copy to the same place")
            s.add_argument("--note-file", help="text appended to the resume prompt")
            s.add_argument("--keep-tmux", action="store_true", help="leave the server tmux session open")
            s.add_argument("--dry-run", action="store_true")
    return p


def main() -> int:
    args = parser().parse_args()
    try:
        return {"list": cmd_list, "probe": cmd_probe, "pull": cmd_pull}[args.cmd](args)
    except MoveError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
