---
name: sanitize
description: >-
  Takes a codebase to a merged clean-up: runs three read-only diagnostics in parallel (ub-mode,
  scan-code-quality, open-code-review-delegate), reconciles their reports into one list of
  defects, has one assessor per ten defects keep or drop each on concrete proof only, commits the
  proofs and decisions as documentation in the repository, then fixes every kept defect, pushes,
  opens a pull request and merges it. Use when the user invokes /sanitize, optionally followed by
  paths, a branch, a commit range or a pull request to scope it.
compatibility: >-
  Requires git and an authenticated GitHub CLI `gh`. The diagnostics use the ub-mode skill
  (unclebob/ub-mode, with `uv` for its crapper and dryer tools), the scan-code-quality skill and
  the open-code-review-delegate skill (its `ocr` CLI); each has a fallback described inside.
disable-model-invocation: true
---

# Sanitize

Explicit invocation only. The text after `/sanitize` is the target: paths, a branch, a commit
range or a pull request. Empty → the whole repository at `HEAD`; that is the usual case, not a
reason to ask. Take the target from diagnosis to a merged pull request without handing control
back between stages; the user asked for the whole pipeline.

Stages 1 to 3 only read and report: no diagnostic, reconciler or assessor edits code. Every fix
waits for stage 4, and fixes only what stage 3 kept.

## Track the pipeline

Before any work, create this todo list, each item verbatim, and keep it current. Mark an item done
only when the outcome after its colon holds.

```text
0. Isolate: checkout checked as a dedicated worktree, dependencies installed, run directory created
1. Diagnose: three reports written, no source file changed
2. Reconcile: one defect list written
3. Assess: every defect kept or dropped on proof, documentation committed
4. Fix: every kept defect fixed, checks passing, fixes committed
5. Deliver: pushed, pull request opened, checks green, merged
```

## Check the isolation

Whoever hands you the work isolates it first: the dispatcher makes the work's own worktree on its
own branch and moves your session into it. Do not create a worktree or a branch yourself. Before any
work, check the repository: `git rev-parse --abbrev-ref HEAD` names a dedicated sanitize branch, not
the default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`) nor a detached `HEAD`, and
`git rev-parse --git-dir` differs from `--git-common-dir` (a linked worktree, not the repository's
own clone). If not, stop and report which checkout is not isolated; do not work around it. Install
dependencies before running anything; a fresh worktree has none.

Record the commit every stage reads: `BASE=$(git rev-parse HEAD)`. Create the run directory inside
the repository's documentation directory (`docs/`, `doc/`, or whatever the repository's
instructions name; none → `docs/`): `<docs>/sanitize/<YYYY-MM-DD>-<short BASE>/`. Everything the
pipeline writes before stage 4 goes there:

```text
<run>/
  diagnostics/ub-mode.md            native report of each diagnostic
  diagnostics/scan-code-quality.md
  diagnostics/open-code-review.md
  diagnostics/<lens>.json           the same findings in the shape below
  defects.md                        the reconciled list (stage 2)
  assessment/batch-NN.md            one file per assessor (stage 3)
  README.md                         the ledger: every defect, decision, proof link, fix status
```

Every diagnostic emits its findings as a JSON array in this shape, so the reconciler compares like
with like:

```json
[{ "lens": "ub-mode", "location": "src/a.ts:40-58 parseOrder", "claim": "what is wrong",
   "evidence": "the metric, construct or output that shows it", "severity": "high|medium|low",
   "suggested_fix": "one non-breaking direction" }]
```

## Stages

1. **Diagnose — three agents in parallel, one per lens.** Give each the target, `BASE`, the run
   directory and its two output paths, and tell it: report only, never edit, stage or commit
   anything outside its two files. Tools that rewrite source to measure it (mutation testing) are
   out: three agents read the same tree at once.
   - **ub-mode.** Load the `ub-mode` skill and audit the target against its "make it right" rules:
     root cause over guard, behaviour tested rather than implementation, one decision in one place,
     no duplication, dead code. With `uv` on the `PATH`, run its gates on the target: crapper
     (every function at CRAP 10 or more is a finding; it needs a coverage run, so say when the
     suite cannot run here) and `uvx --from git+https://github.com/unclebob/dryer dryer --threshold
     0.8 <files>` (every duplicate pair is a finding). Skill not installed → read its `SKILL.md`
     from `https://github.com/unclebob/ub-mode` and apply it from there. No `uv` → audit by
     reading, and say the gates did not run.
   - **scan-code-quality.** Run the `scan-code-quality` skill on the target with its defaults. Its
     report is the native report; its confirmed and uncertain findings go in the JSON, its refuted
     ones do not.
   - **open-code-review-delegate.** Run the `open-code-review-delegate` skill, findings only. A
     branch, range or pull request target passes its own refs. A whole-repository or path target
     has no diff, so scan whole files instead, still delegated (no OCR model provider needed):

     ```sh
     ocr scan --preview --format json [--path <dir-or-files,…>]   # files to scan, no LLM call
     ocr delegate rule --format json <path> …                      # the rules for those files
     ```

     then review each file where `will_review` is true, in full, against its rules, following
     that skill's review and output steps. `ocr scan` without `--preview` runs OCR's own model
     instead; use it only when the user asks for that and a provider is configured. No `ocr` →
     review the target directly for correctness, security and error handling, and say OCR did not
     run.

   When all three return, check that `git status --porcelain` shows nothing outside the run
   directory. A diagnostic that changed a file: restore it, and note that in its report.
2. **Reconcile — one agent.** It reads the three JSON files and writes `defects.md`: one entry per
   defect, with a stable id (`D-001`…), location, claim, the evidence of every lens that flagged
   it, the highest severity any lens gave, and the lenses that agree. Merge findings whose
   locations overlap and whose claims name the same mechanism; keep findings the lenses disagree
   on, with both readings. Drop only exact duplicates and items that are not defects (praise,
   neutral notes). Order by severity, then by how many lenses agree. It judges nothing else: truth
   is stage 3's job.
3. **Assess — one agent per ten defects, all in parallel.** Split `defects.md` in id order into
   batches of ten (the last may be shorter). Each assessor re-reads the code at `BASE` for each of
   its defects, without trusting the claim, and decides `keep` or `drop` on concrete proof only:
   - a proof is something another reader can check again: a quoted excerpt with `file:line` at
     `BASE`, a command with its output (a test that fails, a tool's metric, a compiler or linter
     error, a `grep` showing every call site), or a citation of the repository's own spec or
     instructions;
   - `keep` needs a proof that the defect exists and matters; `drop` needs a proof that it does
     not (the cited code differs, the case cannot happen, a caller guards it, the duplication is
     intended and documented);
   - no proof either way → `drop`, recorded as unproven. A plausible claim is not a defect.

   Each assessor writes `assessment/batch-NN.md`, one section per defect: id, decision, the proof
   verbatim, one or two sentences of rationale, and for a kept defect the fix direction. Assessors
   may run tests and tools but edit nothing outside their file.

   Then write `README.md` in the run directory: the target, `BASE`, which lenses ran and which fell
   back, counts, and one table row per defect (id, severity, location, decision, link to its proof
   section, fix status `pending`). Commit the whole run directory on its own (`docs(sanitize):
   diagnose and assess <target>`) before any fix, so the record shows what was decided before
   anything changed.
4. **Fix every kept defect.** Fix each at its root, behaviour-preserving unless the defect is a
   wrong behaviour; for those, write a test that fails first, then the fix. Follow the project's
   conventions, and when a sub-agent per independent group of defects helps (disjoint files), give
   each its group and keep one owner for integration and commits. Commit in small units whose
   messages name the defect ids. Run the project's checks after the last fix. A fix that proves a
   kept defect wrong after all: do not force it; mark it `reversed` in `README.md` with the new
   proof. Set every other kept defect to `fixed` in `README.md` and commit that.
5. **Deliver.** Push the branch and open one pull request to the default branch. Its description
   links the run directory's `README.md`, lists the defects fixed by id, and states the dropped and
   reversed counts. Wait for its checks; fix what fails for a reason inside the change, push again.
   Merge when the checks are green, with the repository's usual merge method. Merging is the finish
   line: do not deploy or release anything.

## Without sub-agents

Run the same units in series, each as a separate pass that writes its file before the next starts:
the three diagnostics one after another, then the reconciliation, then the batches of ten. Start
each assessment batch by re-reading the code, never from memory of the diagnostics: the
assessment is only worth something as an independent look.

## Stop conditions

Stop and report only on what tools cannot resolve: a credential or access you lack, a check failing
for a reason outside the change, a merge conflict whose resolution needs a product decision, a kept
defect whose fix needs a product decision (record it as `blocked` in `README.md`, fix the rest,
deliver, and name it in the report). Zero defects kept → commit the documentation, open and merge
the pull request carrying it alone.

## Report

- Target, `BASE`, which lenses ran and which fell back.
- Counts: found per lens, reconciled, kept, dropped, reversed, blocked.
- Pull request link and merge state, and the path of the run directory.
- Anything left unverified (a suite that could not run, a gate that did not).
