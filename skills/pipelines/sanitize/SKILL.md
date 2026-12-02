---
name: sanitize
description: >-
  Takes a codebase to a merged clean-up: runs read-only diagnostics in parallel (ub-mode with its
  crapper, dryer and mutator gates, scan-code-quality, open-code-review-delegate, and one language
  lens per language the target contains), reconciles their reports into one list of defects, has
  one assessor per ten defects keep or drop each on concrete proof only, commits the proofs and
  decisions as documentation in the repository, then fixes every kept defect under ub-mode's
  make-it-right discipline and the language's gates, pushes, opens a pull request and merges it.
  --mode=quick|regular|deep (default regular) sets which checks run. Use when the user invokes
  /sanitize, optionally followed by a mode and by paths, a branch, a commit range or a pull request
  to scope it.
compatibility: >-
  Requires git and an authenticated GitHub CLI `gh`. Uses the ub-mode skill (unclebob/ub-mode,
  with `uv` for its crapper, dryer and mutator tools), the scan-code-quality skill, the
  open-code-review-delegate skill (its `ocr` CLI) and any installed `<language>-practices` skill;
  each has a fallback described inside.
disable-model-invocation: true
---

# Sanitize

Explicit invocation only: `/sanitize [--mode=quick|regular|deep] [target]`. The target is paths, a
branch, a commit range or a pull request. Empty → the whole repository at `HEAD`; that is the usual
case, not a reason to ask. No `--mode` → `regular`; any other value is an error: stop and name the
three accepted ones. Take the target from diagnosis to a merged pull request without handing
control back between stages; the user asked for the whole pipeline.

Stages 1 to 3 only read and report: no diagnostic, reconciler or assessor edits code. Every fix
waits for stage 4, and fixes only what stage 3 kept.

## Modes

The mode trades depth for time. Every stage runs in every mode; the mode switches checks inside
them. A language skill's gates carry a **Tier**, the cheapest mode that runs them, so a mode runs
every gate whose tier is at or below it (`quick` < `regular` < `deep`).

| Check | `quick` | `regular` | `deep` |
|---|---|---|---|
| Language gates in the baseline and the `lang-` lenses | tier `quick` | tiers `quick`, `regular` | every tier |
| Language rules and ub-mode principles applied by reading | on | on | on |
| crapper | `--no-coverage`; a function at complexity 10 or more is a finding (CRAP is never below complexity) | CRAP from the baseline's coverage | same as `regular` |
| dryer | on | on | on |
| mutator in stage 1 | off | off | every target source file with covered code; each survivor is a finding |
| scan-code-quality | `--depth quick` | its defaults | its defaults |
| open-code-review-delegate | off | on | on |
| mutator as stage 3 proof | off: test-strength claims are judged by reading, or dropped as unproven | on | on |
| Stage 4 gates before each commit | tier `quick` gates and the Tests gate; no touched function at complexity 10 or more; dryer | tiers up to `regular`; CRAP; dryer; mutator on touched files | every tier; CRAP; dryer; mutator on touched files |

A lens or check a mode turns off is listed as off in `README.md`, not as fallen back.

## Track the pipeline

The todo list is how nothing gets skipped: every lens, root, defect and fix is an item, and the
run is not over while one is open. Create it with the agent's task-list tool before any other
action, including reading code. With no such tool, keep it as a Markdown checklist: in the reply
until Set up creates the run directory, then as `todo.md` there, rewritten after every item.

Start with these items, each verbatim:

```text
0. Set up: mode resolved, sanitize branch checked out, languages and roots recorded, dependencies installed, baseline written
1. Diagnose: every lens report written, no source file changed
2. Reconcile: one defect list written
3. Assess: every defect kept or dropped on proof, documentation committed
4. Fix: every kept defect fixed, checks passing, fixes committed
5. Deliver: pushed, pull request opened, checks green, merged
```

Expand the list as the work becomes known, before starting the work the new items cover:

- Once languages and roots are recorded, under 0: `Baseline <language> <root>: every gate of the
  mode run, exit code and output in baseline.md`, one per root.
- Before stage 1, under 1: `Lens <name>: native report and JSON written`, one per lens the mode
  turns on, `lang-<language>` lenses included.
- After stage 2, under 3: `Assess batch-NN (D-xxx to D-yyy): every defect kept or dropped with
  proof`, one per batch.
- After stage 3, under 4: `Fix D-NNN: gates green, committed, README.md status set`, one per kept
  defect.
- Before stage 5, under 5: `Byproducts: every path new since status-before.txt deleted`,
  `Pull request: opened, links README.md`, `Checks: green on the last push`, `Merge: merged`.

Rules:

- Mark an item done only when the outcome after its colon holds, and say what shows it (a file
  path, a commit, an exit code). A parent is done only when every child is done or blocked.
- Never delete, merge or reword an item to close it. It ends `done`, or `blocked` with the reason,
  which also goes in `README.md`. A check the mode turns off gets no item.
- Before starting a stage, re-read the list and finish any open item from an earlier one.
- Each sub-agent keeps its own list for its unit: an assessor, one item per defect id in its
  batch; a lens, one per root or check it runs. Its reply names any item it could not close, and
  that item stays open in the main list.
- Deliver only with no item open but stage 5's own; the report gives the list's final counts.

## Set up

Work in whatever checkout of the repository is at hand: the session's own directory when it belongs
to that repository, otherwise the repository's clone. Whether it is a linked worktree, the main
clone, or shared with other agents does not matter: never stop over it, and never create a
worktree. Before any work, fetch; when `HEAD` is the default branch (`git symbolic-ref --short
refs/remotes/origin/HEAD`) or detached, create the sanitize branch there (`git switch -c
sanitize/<slug>`); any other branch is already the work's branch. Changes you did not make stay as
they are: never stash, reset or commit them, and stage only your own.

**Target files.** The target's files are the tracked files under its paths, the files the branch,
range or pull request changes, or the whole repository at `HEAD`. Every finding stays inside them,
except one the target's change causes elsewhere (a broken caller).

**Languages.** The language skills are the skills in your available-skills list whose name ends in
`-practices`. That list shows only names and descriptions: read each one's `SKILL.md` frontmatter
for `metadata.language`, `metadata.extensions` and `metadata.manifests` (space-separated values;
extensions keep their leading dot), and skip one without them. A language applies when the
target's files include one of its extensions. Its package roots are the ones its skill's "Read the
project first" step finds; follow that step, which also names how that language installs its
dependencies (install them when missing, as it says). A repository often has several languages and
several roots per language, and one directory can be a root for two: record each language, its
skill, its roots and its file count in the target. Files in a language no skill covers still get
the generic lenses; list that language as uncovered. Adding a language is installing its skill:
nothing here names one.

Record the commit every stage reads: `BASE=$(git rev-parse HEAD)`. Create the run directory inside
the repository's documentation directory (`docs/`, `doc/`, or whatever the repository's
instructions name; none → `docs/`): `<docs>/sanitize/<YYYY-MM-DD>-<short BASE>/`. Everything the
pipeline writes before stage 4 goes there:

```text
<run>/
  status-before.txt                 `git status --porcelain --ignored` before the baseline
  baseline.md                       languages, roots, gate and coverage results before any lens
  diagnostics/<lens>.md             native report of each lens
  diagnostics/<lens>.json           the same findings in the shape below
  diagnostics/metrics/              crapper and dryer snapshots (.edn), one folder per root
  defects.md                        the reconciled list (stage 2)
  assessment/batch-NN.md            one file per assessor (stage 3)
  README.md                         the ledger: every defect, decision, proof link, fix status
```

Lens names: `ub-mode`, `scan-code-quality`, `open-code-review`, and `lang-<language>` per
language, `<language>` being the skill's `metadata.language`.

**Byproducts.** Gates write build caches, coverage reports and `.metrics/` snapshots inside the
roots, and may rewrite a lockfile. Save `git status --porcelain --ignored` to `status-before.txt`
before the baseline, and compare against it after the baseline and after each of stages 1 to 3.
A path that is new and untracked is a byproduct: leave it, since later stages read the coverage and
reuse the caches, and delete it at delivery. A tracked file that changed is a fault of whoever ran
in that step: restore it from `BASE` and record it in that step's report.

**Baseline.** Before any lens, for each language and each of its roots, run the language skill's
gates in audit mode whose Tier the mode includes (see [Modes](#modes)), one root at a time; in
`regular` and `deep` that includes the Tests and Coverage gates. In `quick`, run the Tests gate
once anyway and record it, so stage 4 knows the suite's starting state. Lenses and assessors read
these results and never rerun the suites side by side. Write each command, its exit code and the
tail of its output to `baseline.md`. A suite that fails or cannot run here is a fact for the
report, not a reason to stop: that root's coverage is marked failed, and crapper scores it with
`--no-coverage`, as in `quick`.

**ub-mode tools.** Stages 1, 3 and 4 run unclebob's tools through `uv`; mutator needs crapper
importable, hence `--with`:

```sh
CRAPPER="uvx --from git+https://github.com/unclebob/crapper crapper"
DRYER="uvx --from git+https://github.com/unclebob/dryer dryer"
MUTATOR="uvx --from git+https://github.com/unclebob/mutator --with git+https://github.com/unclebob/crapper mutator"

$CRAPPER --root <root> --use-existing-coverage <files>   # --no-coverage in quick, or when the root's coverage failed
$DRYER --threshold 0.8 <files>                           # from the repository root
(cd <root> && $MUTATOR --root <root> --use-existing-coverage --timeout-factor <factor> \
  --test-command "<the language skill's Tests gate, absolute paths>" <source files>)
```

`<files>` for crapper are the target's files of that root's languages, without files under a
nested root (each nested root gets its own run). Always pass `--test-command`: mutator's defaults
ignore the project's package manager and runner. Its worker copies link the rest of the tree but
not build and environment directories (`target`, `dist`, `build`, `out`, `coverage`, `.venv`,
`venv`, …), so a relative interpreter or binary path fails there, and each worker starts from a
cold build. mutator counts a timeout as a kill, with a timeout of ten times the warm baseline: a
cold compile inside it is a false kill. Set `<factor>` to at least three times the cold
build-and-test time divided by the warm test time (the language skill says how to time a cold
build; 10, the default, for an interpreted language with no build step). Never point workers at a
shared build directory. Run at most one mutator per root at a time: it runs the suite in the real
tree before its workers start.

Every diagnostic emits its findings as a JSON array in this shape, so the reconciler compares like
with like:

```json
[{ "lens": "ub-mode", "location": "src/orders.<ext>:40-58 parseOrder", "claim": "what is wrong",
   "evidence": "the metric, construct or output that shows it", "severity": "high|medium|low",
   "suggested_fix": "one non-breaking direction" }]
```

## Stages

1. **Diagnose — one agent per lens, all in parallel.** Give each the target, `BASE`, the run
   directory, `baseline.md` and its two output paths, and tell it: report only, never edit, stage
   or commit anything outside the run directory. Mutation testing stays out of this stage except
   in `deep`: mutator leaves sources alone (it mutates copies under `target/mutation-workers`) but
   reruns the suite once per mutant.
   - **ub-mode.** Load the `ub-mode` skill and audit the target against its "make it right" rules:
     root cause over guard, behaviour tested rather than implementation, one decision in one place,
     no duplication, dead code. With `uv` on the `PATH`, run crapper once per root and dryer once
     over all the target's files (duplication across packages counts), with the commands under
     **ub-mode tools** in Set up; copy each `.metrics/*.edn` into `diagnostics/metrics/<root>/`.
     Every function at CRAP 10 or more is a finding (in `quick` and for a root whose coverage
     failed, every function at complexity 10 or more), and every dryer pair. In `deep`, also run
     `$MUTATOR` on every target source file, one root at a time under the root's lock; each
     survivor is a finding with its site as evidence. Skill not installed → read its `SKILL.md`
     from `https://github.com/unclebob/ub-mode` and apply it from there. No `uv` → audit by
     reading, and say the gates did not run.
   - **scan-code-quality.** Run the `scan-code-quality` skill on the target with its defaults
     (`--depth quick` in `quick`). Its report is the native report; its confirmed and uncertain
     findings go in the JSON, its refuted ones do not.
   - **open-code-review-delegate** (off in `quick`). Run the `open-code-review-delegate` skill,
     findings only. A branch, range or pull request target passes its own refs. A
     whole-repository or path target has no diff, so scan whole files instead, still delegated
     (no OCR model provider needed):

     ```sh
     ocr scan --preview --format json [--path <dir-or-files,…>]   # files to scan, no LLM call
     ocr delegate rule --format json <path> …                      # the rules for those files
     ```

     then review each file where `will_review` is true, in full, against its rules, following
     that skill's review and output steps. `ocr scan` without `--preview` runs OCR's own model
     instead; use it only when the user asks for that and a provider is configured. No `ocr` →
     review the target directly for correctness, security and error handling, and say OCR did not
     run.
   - **lang-`<language>`, one per covered language.** Load that language's skill and follow its
     audit mode on the target's files of that language only, across all its roots. It reads the
     baseline's gate output instead of rerunning the gates, turns it into findings (keeping only
     locations in the target's files), then applies by reading the rules the gates cannot check.

   When all lenses return, compare `git status` against `status-before.txt` as described under
   Byproducts.
2. **Reconcile — one agent.** It reads every lens's JSON file and writes `defects.md`: one entry per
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
   may run tools but edit nothing outside their file, and read the baseline instead of rerunning
   the suites. A defect in a language with a skill is judged against that skill's rule and its
   counter-signals. A claim that a function's tests do not check its behaviour is settled, in
   `regular` and `deep`, by mutator on that one file, with the command under **ub-mode tools**:
   survivors or uncovered sites in that function are the proof, every mutant killed is the
   counter-proof; in `quick`, by reading the tests, and dropped as unproven when reading cannot
   settle it. Hold the root's lock while mutator runs (`mkdir <run>/locks/<root-slug>` succeeds
   only for one agent; wait while it exists, remove it after). A claim that code is dead is
   settled by a reference search over the whole repository (every call site, export,
   registration and dynamic lookup) or the language skill's dead-code gate, never by coverage or
   mutation: untested is not unused.

   Then write `README.md` in the run directory: the mode, the target, `BASE`, which lenses and
   checks ran, which the mode turned off and which fell back, counts, and one table row per defect
   (id, severity, location, decision, link to its proof section, fix status `pending`). Commit the
   whole run directory on its own (`docs(sanitize): diagnose and assess <target>`) before any fix,
   so the record shows what was decided before anything changed.
4. **Fix every kept defect, the ub-mode way.** Load the `ub-mode` skill and, for each file, the
   skill of its language; follow ub-mode's "Then Make it Right" and the language skill's fix mode:
   - a wrong behaviour gets a test that fails first for the expected reason, then the smallest
     fix at its root; a guard that only hides the failure is not a fix;
   - a structural fix pins what the code does first: a function crapper shows uncovered gets a
     behaviour test before it changes, then the change, then the proof that behaviour did not;
   - never silence a gate to pass it (lint allows, type escapes, ignores): the language skill
     names the narrowest escape when one is unavoidable, and the fix records why.

   Follow the project's conventions, and when a sub-agent per independent group of defects helps
   (disjoint files), give each its group, its language skill and ub-mode, and keep one owner for
   integration and commits. Commit in small units whose messages name the defect ids and say how
   the fix was proved. Before each commit, in each root the unit touched, run the stage 4 gates of
   the mode (see [Modes](#modes)):
   - the language skill's gates whose Tier the mode includes, and the Tests gate in every mode;
     in `regular` and `deep` the Coverage gate too, so crapper reads fresh coverage;
   - `$CRAPPER` on the touched source files: no touched function at CRAP 10 or more (in `quick`,
     complexity 10 or more);
   - `$DRYER` on the target's files: no pair absent from the baseline snapshot in
     `diagnostics/metrics/`;
   - in `regular` and `deep`, `$MUTATOR` on the touched source files, under the root's lock: no
     survivor in a touched function (a survivor is a missing test: add it).

   A gate that cannot run here is recorded in `README.md`, not skipped silently. Run the project's
   checks after the last fix. A fix that proves a kept defect wrong after all: do not force it;
   mark it `reversed` in `README.md` with the new proof. Set every other kept defect to `fixed` in
   `README.md` and commit that.
5. **Deliver.** Delete the byproducts recorded since `status-before.txt`. Push the branch and open
   one pull request to the default branch. Its description links the run directory's `README.md`,
   names the mode, lists the defects fixed by id, and states the dropped and reversed counts. Wait
   for its checks; fix what fails for a reason inside the change, push again. Merge when the
   checks are green, with the repository's usual merge method. Merging is the finish line: do not
   deploy or release anything.

## Without sub-agents

Run the same units in series, each as a separate pass that writes its file before the next starts:
the lenses one after another, then the reconciliation, then the batches of ten. Start
each assessment batch by re-reading the code, never from memory of the diagnostics: the
assessment is only worth something as an independent look.

## Stop conditions

Stop and report only on what tools cannot resolve: a credential or access you lack, a check failing
for a reason outside the change, a merge conflict whose resolution needs a product decision, a kept
defect whose fix needs a product decision (record it as `blocked` in `README.md`, fix the rest,
deliver, and name it in the report). Zero defects kept → commit the documentation, open and merge
the pull request carrying it alone.

## Report

- Mode, target, `BASE`, languages with their skills and roots (and any uncovered language), which
  lenses and checks ran, which the mode turned off, and which fell back.
- Counts: found per lens, reconciled, kept, dropped, reversed, blocked; todo items done and
  blocked, with each blocked item's reason.
- Pull request link and merge state, and the path of the run directory.
- Anything left unverified (a suite that could not run, a gate that did not).
