#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Move the running omp session from this laptop to a coding server and resume it there.

  move_session.py probe  [--host H] [--session-file F] [--tmux NAME] [--branch B ...]
  move_session.py move   [same] [--extra PATH ...] [--note-file F] [--brew F ...] [--env K=V ...]
                         [--no-install] [--no-launch] [--force] [--dry-run]
  move_session.py status [--host H] [--tmux NAME]

`probe` changes nothing. `move` installs missing tools, carries the branches (git bundle), the
worktree's uncommitted and untracked files, skills, extra files and the session transcript with
its subagent transcripts, then resumes the session in a detached tmux session on the server.
Run `move` as the last action of the turn: transcript lines written after it stay on the laptop.
Exit: 0 done, 1 blocked or failed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

# A non-interactive ssh shell on the server has no Homebrew on PATH (`tmux`, `cargo`, `uv` missing).
REMOTE_PATH = "/opt/homebrew/opt/rustup/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:$PATH"
SSH = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=15"]
CARGO_TOOLS = ("llvm-cov", "machete", "nextest", "deny", "audit")
LOCK_EXCLUDES = ["--exclude", ".*.lock*", "--exclude", "*.lock.os"]


class MoveError(Exception):
    pass


def sh(cmd: list[str], *, input: str | None = None, check: bool = True, cwd: Path | None = None) -> str:
    proc = subprocess.run(cmd, input=input, text=True, capture_output=True, cwd=cwd)
    if check and proc.returncode:
        detail = (proc.stderr.strip() or proc.stdout.strip())[-2000:]
        raise MoveError(f"{shlex.join(cmd)} exited {proc.returncode}:\n{detail}")
    return proc.stdout


def ok(cmd: list[str]) -> bool:
    return subprocess.run(cmd, capture_output=True).returncode == 0


def git(*args: str, cwd: Path | None = None) -> str:
    return sh(["git", *args], cwd=cwd).strip()


class Remote:
    def __init__(self, host: str, dry: bool):
        self.host, self.dry = host, dry

    def run(self, script: str, *, mutate: bool = True) -> str:
        if mutate and self.dry:
            print(f"[dry-run] on {self.host}:\n{script.strip()}\n")
            return ""
        body = f'export PATH="{REMOTE_PATH}"\nset -euo pipefail\n{script}\n'
        return sh([*SSH, self.host, "bash -s"], input=body)

    def rsync(self, *args: str) -> None:
        cmd = ["rsync", "-a", "-e", shlex.join(SSH), *args]
        if self.dry:
            print(f"[dry-run] {shlex.join(cmd)}")
            return
        sh(cmd)

    def dest(self, path: str) -> str:
        """rsync destination; a relative path is relative to the server home."""
        return f"{self.host}:{path}"


@dataclass
class Local:
    home: Path
    session_file: Path
    toplevel: Path
    main: Path
    branch: str
    origin: str

    @property
    def linked(self) -> bool:
        return self.toplevel != self.main

    @property
    def artifacts(self) -> Path:
        return self.session_file.with_suffix("")

    @property
    def session_dir(self) -> str:
        return self.session_file.parent.name

    def rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.home))
        except ValueError:
            raise MoveError(f"{path} is outside {self.home}: cannot map it onto the server home") from None


def session_cwd(session: Path) -> Path:
    """The directory the session runs in, from its header record."""
    with session.open() as f:
        for _, line in zip(range(20), f, strict=False):
            record = json.loads(line)
            if record.get("type") == "session":
                return Path(record["cwd"])
    raise MoveError(f"{session}: no session header with a cwd")


def gather_local(args: argparse.Namespace) -> Local:
    session = Path(args.session_file or os.environ.get("PI_SESSION_FILE", "")).expanduser()
    if not session.is_file():
        raise MoveError("no session file: run inside omp (PI_SESSION_FILE) or pass --session-file")
    cwd = session_cwd(session)
    if not cwd.is_dir():
        raise MoveError(f"the session's directory {cwd} no longer exists")
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=cwd))
    branch = sh(["git", "symbolic-ref", "--short", "-q", "HEAD"], check=False, cwd=cwd).strip()
    if not branch:
        raise MoveError("HEAD is detached: switch to a branch first")
    return Local(
        home=Path.home(),
        session_file=session.resolve(),
        toplevel=Path(git("rev-parse", "--show-toplevel", cwd=cwd)).resolve(),
        main=common.parent.resolve(),
        branch=branch,
        origin=sh(["git", "remote", "get-url", "origin"], check=False, cwd=cwd).strip(),
    )


def default_tmux(loc: Local) -> str:
    return "omp-" + re.sub(r"[^A-Za-z0-9_-]", "-", loc.toplevel.name)


# ---------------------------------------------------------------- server facts (read-only)


def remote_facts(r: Remote, loc: Local, tmux: str) -> dict[str, str]:
    fname = loc.session_file.name
    script = f"""
flag() {{ if "$@" >/dev/null 2>&1; then echo 1; fi; }}
main="$HOME/{loc.rel(loc.main)}"; target="$HOME/{loc.rel(loc.toplevel)}"
sdir="$HOME/.omp/agent/sessions/{loc.session_dir}"
echo "home=$HOME"
for t in omp git tmux uv brew rsync; do echo "has_$t=$(command -v $t || true)"; done
echo "omp_version=$(omp --version 2>/dev/null || true)"
echo "main_exists=$(flag test -e "$main/.git")"
echo "target_exists=$(flag test -e "$target/.git")"
if [ -e "$target/.git" ]; then
  echo "target_branch=$(git -C "$target" symbolic-ref --short -q HEAD || true)"
  echo "target_head=$(git -C "$target" rev-parse HEAD)"
fi
if [ -e "$main/.git" ]; then echo "branch_head=$(git -C "$main" rev-parse -q --verify refs/heads/{loc.branch} || true)"; fi
echo "session_exists=$(flag test -e "$sdir/{fname}")"
echo "session_proc=$(lsof -t -- "$sdir/{fname}" 2>/dev/null | head -1 || true)"
echo "tmux_live=$(flag tmux has-session -t ={tmux})"
echo "skills=$(ls "$HOME/.agents/skills" 2>/dev/null | wc -l | tr -d ' ')"
"""
    out = r.run(script, mutate=False)
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def session_live(facts: dict[str, str]) -> bool:
    """omp keeps its transcript open for writing; its lock files outlive it, so they prove nothing."""
    return bool(facts.get("session_proc"))


# ---------------------------------------------------------------- toolchain plan


def tracked_names(loc: Local) -> set[str]:
    return {Path(p).name for p in git("ls-files", cwd=loc.toplevel).splitlines()}


def uses_bun(loc: Local, names: set[str]) -> bool:
    if any(n.startswith("bun.lock") or n == "bunfig.toml" for n in names):
        return True
    workflows = loc.toplevel / ".github" / "workflows"
    return any("setup-bun" in f.read_text(errors="ignore") for f in workflows.glob("*.y*ml"))


def rust_steps() -> list[str]:
    version = sh(["rustc", "--version"]).split()[1]
    components = ["clippy", "rustfmt"]
    if ok(["cargo", "llvm-cov", "--version"]):
        components.append("llvm-tools-preview")
    comps = " ".join(f"-c {c}" for c in components)
    steps = [f"rustup toolchain install {version} --profile minimal {comps}", f"rustup default {version}"]
    for tool in CARGO_TOOLS:
        if ok(["cargo", tool, "--version"]):
            steps.append(
                f"command -v cargo-{tool} >/dev/null || HOMEBREW_NO_AUTO_UPDATE=1 brew install cargo-{tool}"
                f" || cargo install --locked cargo-{tool}"
            )
    return steps


def tool_plan(loc: Local, extra_brew: list[str]) -> tuple[list[str], list[str]]:
    """Homebrew formulas to have, and shell steps to run after they are installed."""
    names = tracked_names(loc)
    formulas, steps = ["tmux", "uv"], []
    if "Cargo.toml" in names:
        formulas.append("rustup")
        steps += rust_steps()
    if uses_bun(loc, names):
        formulas.append("bun")
    if "package-lock.json" in names:
        formulas.append("node")
    if "pnpm-lock.yaml" in names:
        formulas.append("pnpm")
    return formulas + extra_brew, steps


def install_tools(r: Remote, formulas: list[str], steps: list[str]) -> None:
    script = f"""
missing=()
for f in {" ".join(map(shlex.quote, formulas))}; do brew list --formula "$f" >/dev/null 2>&1 || missing+=("$f"); done
if [ ${{#missing[@]}} -gt 0 ]; then HOMEBREW_NO_AUTO_UPDATE=1 brew install "${{missing[@]}}"; fi
echo "brew installed: ${{missing[*]:-nothing}}"
""" + "\n".join(steps)
    print(r.run(script).strip())


# ---------------------------------------------------------------- git


def sync_branches(r: Remote, loc: Local, stage: str, branches: list[str]) -> None:
    quoted = " ".join(map(shlex.quote, branches))
    clone = f'git clone -q {shlex.quote(loc.origin)} "$main"' if loc.origin else 'echo "no clone and no origin" >&2; exit 3'
    script = f"""
main="$HOME/{loc.rel(loc.main)}"; bundle={stage}/branches.bundle
if [ ! -e "$main/.git" ]; then mkdir -p "$(dirname "$main")"; {clone}; fi
cd "$main"
git fetch -q origin || echo "warn: git fetch origin failed"
for b in {quoted}; do
  git fetch -q "$bundle" "+refs/heads/$b:refs/laptop/$b"
  new=$(git rev-parse "refs/laptop/$b")
  if ! old=$(git rev-parse -q --verify "refs/heads/$b"); then
    git branch "$b" "$new"; echo "branch $b: created at ${{new:0:9}}"; continue
  fi
  if [ "$old" = "$new" ]; then echo "branch $b: already at ${{new:0:9}}"; continue; fi
  if git merge-base --is-ancestor "$new" "$old"; then echo "branch $b: server is ahead (${{old:0:9}}), kept"; continue; fi
  if ! git merge-base --is-ancestor "$old" "$new"; then
    echo "branch $b: diverged (server ${{old:0:9}}, laptop ${{new:0:9}}); resolve by hand" >&2; exit 3
  fi
  wt=$(git worktree list --porcelain | awk -v r="branch refs/heads/$b" '/^worktree /{{w=substr($0,10)}} $0==r{{print w}}')
  if [ -z "$wt" ]; then git update-ref "refs/heads/$b" "$new" "$old"
  elif [ -z "$(git -C "$wt" status --porcelain --untracked-files=no)" ]; then git -C "$wt" merge -q --ff-only "$new"
  else echo "branch $b: checked out with uncommitted changes in $wt" >&2; exit 3; fi
  echo "branch $b: fast-forwarded ${{old:0:9}} -> ${{new:0:9}}"
done
"""
    print(r.run(script).strip())


def ensure_checkout(r: Remote, loc: Local) -> str:
    """Puts the server's copy of the working tree on the branch; returns its HEAD."""
    b = shlex.quote(loc.branch)
    if loc.linked:
        create = f'mkdir -p "$(dirname "$target")"; git worktree add -q "$target" {b}; echo "worktree: created $target"'
    else:
        dirty = '[ -z "$(git status --porcelain --untracked-files=no)" ] || { echo "$main has changes" >&2; exit 3; }'
        create = f"{dirty}; git switch -q {b}"
    script = f"""
main="$HOME/{loc.rel(loc.main)}"; target="$HOME/{loc.rel(loc.toplevel)}"
cd "$main"
cur=$(git -C "$target" symbolic-ref --short -q HEAD 2>/dev/null || true)
if [ "$cur" != {b} ]; then
  if [ -e "$target/.git" ] && [ "$target" != "$main" ]; then echo "$target is on '$cur', not {b}" >&2; exit 3; fi
  {create}
fi
echo "head=$(git -C "$target" rev-parse HEAD)"
"""
    out = r.run(script)
    return out.strip().rpartition("head=")[2]


def stage_changes(loc: Local, stage: Path) -> tuple[bool, list[str]]:
    """Writes staged/unstaged patches into stage; returns (has_patch, untracked paths)."""
    git("diff", "--cached", "--binary", f"--output={stage / 'staged.patch'}", cwd=loc.toplevel)
    git("diff", "--binary", f"--output={stage / 'worktree.patch'}", cwd=loc.toplevel)
    has_patch = any((stage / p).stat().st_size for p in ("staged.patch", "worktree.patch"))
    untracked = sh(["git", "ls-files", "-o", "--exclude-standard", "-z"], cwd=loc.toplevel).split("\0")
    return has_patch, [u for u in untracked if u]


def apply_changes(r: Remote, loc: Local, stage: str) -> None:
    script = f"""
cd "$HOME/{loc.rel(loc.toplevel)}"
s={stage}
if [ -z "$(git status --porcelain --untracked-files=no)" ]; then
  if [ -s "$s/staged.patch" ]; then git apply --index "$s/staged.patch"; fi
  if [ -s "$s/worktree.patch" ]; then git apply "$s/worktree.patch"; fi
  echo "uncommitted changes: applied"
elif cmp -s <(git diff --cached --binary) "$s/staged.patch" && cmp -s <(git diff --binary) "$s/worktree.patch"; then
  echo "uncommitted changes: already there"
else
  echo "the server tree has other uncommitted changes; not applying" >&2; exit 3
fi
"""
    print(r.run(script).strip())


def copy_untracked(r: Remote, loc: Local, stage: Path, untracked: list[str]) -> None:
    listing = stage / "untracked.list"
    listing.write_text("\0".join(untracked))
    r.rsync("--from0", f"--files-from={listing}", f"{loc.toplevel}/", r.dest(f"{loc.rel(loc.toplevel)}/"))
    print(f"untracked files: {len(untracked)} copied")


def move_git(r: Remote, loc: Local, stage: Path, rstage: str, branches: list[str]) -> str:
    sh(["git", "bundle", "create", str(stage / "branches.bundle"), *branches], cwd=loc.toplevel)
    has_patch, untracked = stage_changes(loc, stage)
    r.rsync(f"{stage}/", r.dest(f"{rstage}/"))
    sync_branches(r, loc, rstage, branches)
    head = ensure_checkout(r, loc)
    local_head = git("rev-parse", "HEAD", cwd=loc.toplevel)
    if head and head != local_head:
        if has_patch:
            raise MoveError(f"server HEAD {head[:9]} differs from laptop {local_head[:9]}: cannot apply uncommitted changes")
        print(f"note: server checkout is at {head[:9]}, laptop at {local_head[:9]} (server ahead)")
    if has_patch:
        apply_changes(r, loc, rstage)
    if untracked:
        copy_untracked(r, loc, stage, untracked)
    return head or local_head


# ---------------------------------------------------------------- files and session


def copy_agent_files(r: Remote, loc: Local) -> None:
    r.run('mkdir -p "$HOME/.agents" "$HOME/.omp/agent"')
    skills = loc.home / ".agents" / "skills"
    if skills.is_dir():
        r.rsync(f"{skills}/", r.dest(".agents/skills/"))
    agent = loc.home / ".omp" / "agent"
    for name in ("AGENTS.md", "rules"):
        if (agent / name).exists():
            r.rsync("--ignore-existing", str(agent / name), r.dest(".omp/agent/"))
    print("skills, global AGENTS.md and rules: synced (existing server files kept)")


def remote_path(loc: Local, path: Path) -> str:
    """Same place on the server: home-relative when under home, else the same absolute path."""
    try:
        return str(path.relative_to(loc.home))
    except ValueError:
        return str(path)


def copy_extras(r: Remote, loc: Local, stage: Path, extras: list[str], remote_home: str) -> list[str]:
    done = []
    for i, raw in enumerate(extras):
        path = Path(raw).expanduser().resolve()
        dest = remote_path(loc, path)
        parent = dest.rpartition("/")[0] or "."
        r.run(f'cd "$HOME" && mkdir -p {shlex.quote(parent)}')
        if path.is_dir():
            r.rsync(f"{path}/", r.dest(f"{dest}/"))
        else:
            r.rsync(str(rewrite_home(path, stage / "extras" / str(i), str(loc.home), remote_home)), r.dest(dest))
        done.append(dest)
    return done


def rewrite_home(path: Path, into: Path, old: str, new: str) -> Path:
    """Copy of a text file with the laptop home replaced by the server home; binaries go as they are."""
    try:
        text = path.read_text()
    except UnicodeDecodeError:
        return path
    copy = into / path.name
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy.write_text(text.replace(old, new))
    return copy


def copy_session(r: Remote, loc: Local) -> str:
    rdir = f".omp/agent/sessions/{loc.session_dir}"
    r.run(f'mkdir -p "$HOME/{rdir}"')
    sources = [str(loc.session_file)] + ([str(loc.artifacts)] if loc.artifacts.is_dir() else [])
    r.rsync(*LOCK_EXCLUDES, *sources, r.dest(f"{rdir}/"))
    subagents = len(list(loc.artifacts.glob("*.jsonl"))) if loc.artifacts.is_dir() else 0
    print(f"session: transcript + {subagents} subagent transcripts copied")
    return f"{rdir}/{loc.session_file.name}"


# ---------------------------------------------------------------- launch


def resume_prompt(loc: Local, args, head: str, branches: list[str], extras: list[str], remote_home: str) -> str:
    lines = [
        f"This session was moved from {socket.gethostname()} to {args.host} (skill move-session-to-server) and resumed here.",
        f"- Working tree: ~/{loc.rel(loc.toplevel)} on branch {loc.branch} at {head[:9]}. Branches carried by git bundle: "
        f"{', '.join(branches)}; uncommitted and untracked files were copied. Nothing was pushed.",
        f"- Laptop home {loc.home} is {remote_home} here.",
        "- Not carried: ignored files and build outputs (target/, node_modules/, .venv, coverage), eval kernels and their "
        "variables, background jobs, subagents still running, local services. Rebuild or redo them as needed.",
        "- Transcript lines written on the laptop after the copy (the move itself) are missing.",
    ]
    if extras:
        lines.append(f"- Extra files copied (laptop home rewritten in text files): {', '.join(extras)}")
    if args.note_file:
        lines += ["", Path(args.note_file).expanduser().read_text().strip()]
    lines += ["", "Carry on with the work where it stopped."]
    return "\n".join(lines) + "\n"


def launcher(loc: Local, rsession: str, rstage: str, envs: list[str]) -> str:
    exports = "\n".join(f"export {shlex.quote(e)}" for e in envs)
    return f"""#!/bin/bash
export PATH="{REMOTE_PATH}"
{exports}
cd "$HOME/{loc.rel(loc.toplevel)}"
omp --resume "$HOME/{rsession}" "$(cat {rstage}/prompt.txt)"
exec "${{SHELL:-/bin/zsh}}" -l
"""


def launch(r: Remote, loc: Local, tmux: str, rstage: str) -> None:
    r.run(f'tmux new-session -d -s {shlex.quote(tmux)} -x 220 -y 60 -c "$HOME/{loc.rel(loc.toplevel)}" "bash {rstage}/resume.sh"')
    if not r.dry:
        time.sleep(20)
        status(r, tmux)


def status(r: Remote, tmux: str) -> None:
    out = r.run(
        f"if tmux has-session -t ={tmux} 2>/dev/null; then echo 'tmux {tmux}: running'; "
        f"tmux capture-pane -p -t {tmux} | grep -v '^[[:space:]]*$' | tail -12; else echo 'tmux {tmux}: not running'; fi",
        mutate=False,
    )
    print(out.rstrip())
    print(f"attach: ssh {r.host} -t /opt/homebrew/bin/tmux attach -t {tmux}")


# ---------------------------------------------------------------- commands


def blockers(loc: Local, facts: dict[str, str], tmux: str, force: bool) -> list[str]:
    found = []
    if not facts.get("has_omp"):
        found.append("omp is not installed on the server")
    if not facts.get("has_brew"):
        found.append("Homebrew is not installed on the server")
    if facts.get("target_exists") and facts.get("target_branch") != loc.branch and loc.linked:
        found.append(f"server worktree is on '{facts.get('target_branch')}', not '{loc.branch}'")
    if session_live(facts) and not force:
        found.append("this session is already running on the server (lock file + process); --force to overwrite")
    if facts.get("tmux_live"):
        found.append(f"tmux session '{tmux}' already exists on the server; pass --tmux")
    return found


def print_plan(loc: Local, facts: dict[str, str], formulas: list[str], tmux: str, branches: list[str]) -> None:
    lomp = sh(["omp", "--version"], check=False).strip()
    subagents = len(list(loc.artifacts.glob("*.jsonl"))) if loc.artifacts.is_dir() else 0
    changed = git("status", "--porcelain", cwd=loc.toplevel).splitlines()
    head = git("rev-parse", "--short", "HEAD", cwd=loc.toplevel)
    worktree = "will be created"
    if facts.get("target_exists"):
        worktree = f"present on {facts.get('target_branch')} @ {facts.get('target_head', '')[:9]}"
    session = "absent"
    if session_live(facts):
        session = "LIVE on server"
    elif facts.get("session_exists"):
        session = "present (will be overwritten)"
    rows = [
        ("session", f"{loc.session_file} ({loc.session_file.stat().st_size // 1024} KiB, {subagents} subagent transcripts)"),
        ("repo", f"~/{loc.rel(loc.main)}" + (f", worktree ~/{loc.rel(loc.toplevel)}" if loc.linked else "")),
        ("branches", f"{', '.join(branches)} (HEAD {head})"),
        ("changes", f"{len(changed)} paths uncommitted or untracked" if changed else "clean"),
        ("server", f"{facts.get('home')}, omp {facts.get('omp_version') or 'MISSING'} (laptop {lomp})"),
        ("clone", "present" if facts.get("main_exists") else f"will clone {loc.origin or '(no origin!)'}"),
        ("worktree", worktree),
        ("tools", "brew formulas wanted: " + " ".join(formulas)),
        ("skills", f"{facts.get('skills', '0')} on server, will be synced"),
        ("session", session),
        ("tmux", f"{tmux}: {'in use' if facts.get('tmux_live') else 'free'}"),
    ]
    for key, value in rows:
        print(f"{key:<9} {value}")


def context(args) -> tuple[Remote, Local, str, list[str], dict[str, str]]:
    r = Remote(args.host, getattr(args, "dry_run", False))
    loc = gather_local(args)
    tmux = args.tmux or default_tmux(loc)
    branches = list(dict.fromkeys([loc.branch, *args.branch]))
    return r, loc, tmux, branches, remote_facts(r, loc, tmux)


def cmd_probe(args) -> int:
    r, loc, tmux, branches, facts = context(args)
    formulas, _ = tool_plan(loc, args.brew)
    print_plan(loc, facts, formulas, tmux, branches)
    found = blockers(loc, facts, tmux, args.force)
    for b in found:
        print(f"BLOCKED   {b}")
    return 1 if found else 0


def cmd_move(args) -> int:
    r, loc, tmux, branches, facts = context(args)
    found = blockers(loc, facts, tmux, args.force)
    if found:
        raise MoveError("blocked:\n- " + "\n- ".join(found))
    rstage = f"/tmp/omp-move-{loc.session_file.stem[-12:]}"
    if not args.no_install:
        install_tools(r, *tool_plan(loc, args.brew))
    with tempfile.TemporaryDirectory(prefix="omp-move-") as tmp:
        stage = Path(tmp)
        head = move_git(r, loc, stage, rstage, branches)
        copy_agent_files(r, loc)
        extras = copy_extras(r, loc, stage, args.extra, facts["home"])
        (stage / "prompt.txt").write_text(resume_prompt(loc, args, head, branches, extras, facts["home"]))
        rsession = copy_session(r, loc)
        (stage / "resume.sh").write_text(launcher(loc, rsession, rstage, args.env))
        r.rsync(str(stage / "prompt.txt"), str(stage / "resume.sh"), r.dest(f"{rstage}/"))
    if args.no_launch:
        print(f"not launched; to start: ssh {args.host} -t 'bash {rstage}/resume.sh'")
    else:
        launch(r, loc, tmux, rstage)
    return 0


def cmd_status(args) -> int:
    tmux = args.tmux or default_tmux(gather_local(args))
    status(Remote(args.host, False), tmux)
    return 0


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("probe", "move", "status"):
        s = sub.add_parser(name)
        s.add_argument("--host", default="coding-server")
        s.add_argument("--tmux", help="tmux session name on the server (default omp-<worktree dir>)")
        s.add_argument("--session-file", help="default: $PI_SESSION_FILE")
        if name == "status":
            continue
        s.add_argument("--branch", action="append", default=[], help="extra local branch to carry")
        s.add_argument("--brew", action="append", default=[], help="extra Homebrew formula")
        s.add_argument("--force", action="store_true", help="overwrite a session already live on the server")
        if name == "move":
            s.add_argument("--extra", action="append", default=[], help="file or dir to copy to the same place")
            s.add_argument("--note-file", help="text appended to the resume prompt")
            s.add_argument("--env", action="append", default=[], help="K=V exported before omp starts")
            s.add_argument("--no-install", action="store_true")
            s.add_argument("--no-launch", action="store_true")
            s.add_argument("--dry-run", action="store_true")
    return p


def main() -> int:
    args = parser().parse_args()
    try:
        return {"probe": cmd_probe, "move": cmd_move, "status": cmd_status}[args.cmd](args)
    except MoveError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
