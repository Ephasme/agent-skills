# Where ub-mode belongs in `/sanitize`, and how language rules should reach it

Question, restated: in the `sanitize` pipeline (`skills/pipelines/sanitize/SKILL.md`), where does
the `ub-mode` skill do the most good; how should Rust, TypeScript and Python rules and gates reach
the agents that diagnose, assess and fix; which existing skills are worth using; and what in the
current pipeline should change. Constraints added during the work: adding a language must be easy,
and a repository mixing languages must work.

## Answer

1. **ub-mode was in the wrong half of the pipeline.** Its own text is a write-time discipline
   ("Every time you are asked to make a change follow: First Make it Work. Then Make it Right…",
   [ub-mode SKILL.md](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md),
   commit `3da62bf`, 2026-11-02). Sanitize used it only as a stage 1 reading lens. It now also
   governs **stage 4 (Fix)**: failing test first for wrong behaviour, pin-change-prove for
   structural fixes, no guard-as-fix, and its three tools as per-commit exit gates (no touched
   function at CRAP ≥ 10, no new dryer pair ≥ 0.8, no mutator survivor in a touched function).
   Stage 1 keeps the ub-mode lens for its deterministic crapper and dryer findings.
2. **Mutation testing was excluded for a reason that does not hold.** Sanitize said tools "that
   rewrite source to measure it (mutation testing) are out". mutator mutates private copies under
   `target/mutation-workers` and leaves the real tree alone ([mutator README §Workers](https://github.com/unclebob/mutator/blob/264dc965fa79b60942018143e7e323b517635a69/README.md),
   commit `264dc96`, 2026-11-26: "The file being mutated is a private copy … The original files
   stay as they are"). **Verified**: a run on a sample project left the source file's SHA-1
   unchanged (see Findings §2). Its real cost is one suite run per mutant, so it now runs where
   it settles a question: stage 3 (proof for "these tests do not check this behaviour" claims) and
   stage 4 (gate on changed files), not across the whole tree in stage 1. It does not settle
   "dead code" claims: untested is not unused, so those need a reference search.
3. **Language rules are now plug-ins, not a list.** Three new skills —
   `rust-practices`, `typescript-practices`, `python-practices` — share one shape (gates table,
   rule catalog with Since / Detection signals / Severity / Refactor / Counter-signals / Sources)
   and declare `metadata.language`, `extensions`, `manifests`. Sanitize names no language: it
   finds every `*-practices` skill in its available-skills list, reads each one's frontmatter
   (metadata is not shown at startup), matches extensions against the target, takes package roots
   from the skill's own "Read the project first" step, and runs one `lang-<language>` lens per
   language. Assessors judge a defect against its language's rule and counter-signals; fixers
   apply that skill's fix mode. `scripts/validate.mjs` enforces the shape, including
   `metadata.language` matching the directory, so a fourth language is one new directory.
4. **Recommendation**: adopt the changed pipeline below; install `ub-mode` (it is not in the
   local store today, so every run falls back to fetching it); keep the vendor skills
   (Microsoft TypeScript, Astral Python) as optional companions rather than lenses, because they
   are tool guides, not rule catalogs.

```mermaid
flowchart LR
  S[0 Set up<br/>languages, roots,<br/>baseline gates + coverage] --> D
  subgraph D[1 Diagnose, parallel]
    U[ub-mode<br/>crapper, dryer]
    Q[scan-code-quality]
    O[open-code-review]
    L[lang-&lt;language&gt;<br/>one per detected language]
  end
  D --> R[2 Reconcile] --> A[3 Assess<br/>+ language counter-signals<br/>+ mutator proof]
  A --> F[4 Fix<br/>ub-mode make-it-right<br/>+ language fix mode<br/>+ CRAP/dryer/mutator gates]
  F --> V[5 Deliver]
```

## Findings

### 1. What ub-mode is, and what that implies for placement

- ub-mode's rules split into "First Make it Work" (TDD, boundary and type discipline, subtract
  before add), "Then Make it Right" (fix root causes, test behaviour, Crapper, Dryer, Mutator,
  Refactoring: "Pin what the code does. Change the structure. Prove the behavior did not
  change.") and "Practice" (log, small commits) — [ub-mode SKILL.md](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md)
  §"Then Make it Right", commit `3da62bf`, 2026-11-02. Every rule is phrased as what to do *while
  changing code*. A diagnose-only lens uses the audit-able subset; the fix stage is where all of
  it applies.
- Its README pairs it with "deterministic quality-gate tools": crapper (CRAP < 10), dryer
  (duplication < 0.8), mutator — [ub-mode README](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/README.md),
  same commit. All three now cover Clojure, Java, Go, TypeScript, Rust, Python and Swift
  ([crapper README](https://github.com/unclebob/crapper/blob/fdd0c01387e4211c74b23c2cdd11c06d90883838/README.md),
  commit `fdd0c01`, 2026-11-26; [dryer README](https://github.com/unclebob/dryer/blob/ad371d460854b937039410d2c3889a4da94a753a/README.md),
  commit `ad371d4`, 2026-11-25; mutator README above), so the gates serve every language this
  work adds.
- **Change made**: stage 4 of sanitize now loads ub-mode and the file's language skill and lists
  the make-it-right steps and the per-commit gates; stage 1 keeps the ub-mode lens.

### 2. The ub-mode tools in practice

Run on 2026-12-02 against a throwaway Python project (two near-identical functions, one weak test),
`uv`/`uvx` 0.13.10:

| Command | Result | Status |
|---|---|---|
| `uvx --from git+https://github.com/unclebob/crapper crapper --no-coverage src` | CC 5 for both functions, CRAP N/A, wrote `.metrics/crap.edn` | verified |
| `uvx --from git+https://github.com/unclebob/dryer dryer --threshold 0.8 --min-lines 3 src` | `DUPLICATE score=1.00` for the pair, wrote `.metrics/dry.edn` | verified |
| `crapper src` (its own coverage run) | both functions **0.0%**, CRAP 30.0, although a test covers one | verified, see below |
| coverage produced by hand (`coverage run --source=src -m pytest`, `coverage lcov -o target/coverage/python/lcov.info`), then `crapper --use-existing-coverage src` | 44.4% and 11.1%, CRAP 9.3 and 22.6 | verified |
| `uvx --from git+…/mutator --with git+…/crapper mutator --use-existing-coverage --test-command "<abs>/.venv/bin/python -m pytest -q" src/demo/core.py` | 1 killed, 6 survived, 7 uncovered, exit 3; source SHA-1 unchanged | verified |
| same with `--test-command ".venv/bin/python …"` (relative) | "Worker build failed … No such file or directory", exit 2 | verified |
| `git status --porcelain` after the runs | only `.metrics/`, `target/`, `.coverage`, `__pycache__/` untracked; no tracked file changed | verified |
| `crapper --root <root> --use-existing-coverage <file>` and `dryer --threshold 0.8 <file>` (the forms sanitize now uses) | same scores as the whole-tree runs, limited to the named file | verified |
| `node scripts/validate.mjs` on a copy of `rust-practices` renamed `go-practices` | fails on `metadata.language "rust" != "go"`; passes once the language is set; mutated headings, a missing metadata key, a missing rule field and a malformed rule heading each fail with their own message | verified |

Consequences, each now in the sanitize text:

- crapper's own coverage run can silently score 0% ("A missing tool or a failed test run scores
  that language at 0% and still writes the snapshot", crapper README §Coverage commands). A 0%
  CRAP finding is therefore not evidence by itself. Sanitize now produces coverage once, in a
  **Baseline** step, through the language skill's coverage gate, and runs crapper with
  `--use-existing-coverage`; a root whose suite failed is scored by complexity only.
- mutator needs crapper importable: it imports it "from the environment or the sibling checkout"
  ([`crapper_link.py`](https://github.com/unclebob/mutator/blob/264dc965fa79b60942018143e7e323b517635a69/src/mutator/crapper_link.py)),
  and its `pyproject.toml` does not depend on crapper. Hence `--with git+…/crapper` in the
  documented `uvx` call.
- mutator's worker overlay links the rest of the tree except a fixed list of build and
  environment directories, `SKIP_LINK` in
  [`workers.py`](https://github.com/unclebob/mutator/blob/264dc965fa79b60942018143e7e323b517635a69/src/mutator/workers.py):
  `.venv`, `venv`, `target`, `dist`, `build`, `out`, `coverage`, `.metrics`, `__pycache__` and
  others. **Verified** in source; it explains the relative-interpreter failure above, so the
  documented call uses an absolute `--test-command`.
- Because `target` is not linked, every worker of a compiled language builds cold, and mutator
  counts a timeout as a kill with a timeout of ten times the warm baseline (README §Tests and
  coverage). **Verified** on a small Rust crate (regex and serde_json dependencies, cargo 1.100.1,
  six mutation sites whose correct outcome is 1 killed, 5 survived):

  | Setup | Killed (3 runs each) |
  |---|---|
  | no compiler cache, default `--timeout-factor` 10 | 1, 1, 1 |
  | sccache, default factor 10 | 1, 2, 2 — the extra kill is `>= -> >` at line 4, which the test cannot catch |
  | sccache, factor 10 again | 2, 2, 2 |
  | sccache, `--timeout-factor 200` | 1, 1, 1 |
  | shared `CARGO_TARGET_DIR` for all workers | 2; afterwards the real tree's own `cargo test` failed (`left: "B"`) until that directory was deleted |

  So the false kill comes from the timeout, and a shared build directory corrupts the real tree's
  build. Sanitize now requires a `--timeout-factor` sized from a cold build and forbids a shared
  build directory; `rust-practices` says how to time the cold build. A false kill errs lenient (a
  real defect dropped, a missing test not flagged), never harsh.
- Every run leaves untracked byproducts: `.metrics/`, `target/`, `.coverage`, `__pycache__/` here;
  per the language skills also `coverage/`, `.tsbuildinfo`, `tsc -b` outputs, and a `Cargo.lock`
  that `cargo check` creates. No fixed list can cover every language, so sanitize now saves
  `git status --porcelain --ignored` before the baseline and compares after each read-only stage:
  new untracked paths are byproducts kept until delivery (later stages read the coverage), a
  changed tracked file is a fault to restore.
- crapper and dryer accept `--root` (crapper `cli.py` `_VALUED`; dryer `cli.py` line 124). crapper
  walks every language under its root and reads coverage only from `<root>/target/coverage/**` and
  `<root>/coverage/**` (crapper `coverage.py`), so sanitize runs it once per root with that root's
  own files as arguments, excluding nested roots, and runs dryer once over all the target's files
  so duplication across packages is found. mutator gets `--root` and the language skill's Tests
  gate as `--test-command` (its defaults ignore the project's package manager and runner).

### 3. Language skills: build or adopt

Candidates surveyed (all read at the commits shown):

| Candidate | What it is | Verdict |
|---|---|---|
| [microsoft/typescript-skills](https://github.com/microsoft/typescript-skills) `2309204`, 2026-11-11, MIT | Official. Task skills: strict-mode migration, project setup, references, publishing types, upgrade | Companion. `typescript-strict`'s "fix by modeling types, forbidden escapes" list is the best primary material for TS fix mode and is cited by `typescript-practices`; not a rule catalog for review |
| [astral-sh/agent-plugins](https://github.com/astral-sh/agent-plugins) `855418f`, 2026-11-09, MIT/Apache-2.0 | Official. `ruff`, `ty`, `uv` usage guides | Companion. Its invocation advice ("Don't format unformatted code", prefer `uv run` for pinned versions) is reused in `python-practices` gates; no rules about Python code itself |
| [apollographql/rust-best-practices](https://github.com/apollographql/rust-best-practices) `0727a45`, 2026-10-14, Apache-2.0 | Company handbook + a `rust-code-review` skill with a P0–P3 matrix | Secondary source for `rust-practices`; the skill itself is a short checklist pointing at the book |
| [leonardomso/rust-skills](https://github.com/leonardomso/rust-skills) `0e94a9e`, MIT, 787 stars | Community rule catalog | Rejected as evidence (community catalog); read for coverage ideas only |
| [actionbook/rust-skills](https://github.com/actionbook/rust-skills) `5c40d3a`, no license, 1.6k stars | Community skill set | Rejected: no licence, community material |
| [alphaonedev/rust-agent-skill](https://github.com/alphaonedev/rust-agent-skill) `90019a1` | 180-rule standard, 1 star | Rejected: unvetted single-author catalog |

Why build our own: sanitize needs three things none of these give together — machine-findable
detection (`metadata`), a gates table with an audit (read-only) and a fix command per gate, and
per-rule counter-signals that assessors use to drop false positives. The catalog's
`scan-code-quality` stack packs already use that rule shape
(`skills/engineering/scan-code-quality/references/react-core.md`), so the new skills reuse it
rather than invent a second one.

Why skills and not more `scan-code-quality` packs: packs are read only by the scan's find phase.
The language rules are needed in four places — the language lens, assessors, fixers, and any
agent editing that language outside sanitize — so they must be loadable on their own.

What was written (versions checked 2026-12-02 against npm, crates.io, PyPI, python.org and the
projects' release pages; every lint code checked against the tool's current docs):

| Skill | Rules | Gates (audit → fix) | Baseline | Notable sourcing decisions |
|---|---|---|---|---|
| `rust-practices` | 27 (RS-01…27) | rustfmt, `cargo check`, Clippy `-D warnings`, tests, rustdoc `-D warnings`, cargo-llvm-cov, cargo-audit/cargo-deny, cargo-machete/udeps, Miri | Rust 1.100.1 (2026-11-27), edition 2024 | Rust API Guidelines, Reference, std, Rustonomicon, Clippy lint list, tokio 1.54 docs; Apollo handbook only as secondary; ~120 Clippy names checked |
| `typescript-practices` | 26 (TS-01…26) | package-manager scripts first, `tsc --noEmit -p` per tsconfig (or `tsc -b`), typed ESLint, Prettier/Biome, Vitest/Jest/`node --test` coverage, audit, knip | TypeScript 7.0.2 (2026-07-08), Node 26 LTS | TS 7 defaults (`strict` on) and removed options from the TS 7.0 announcement; typescript-eslint supports TS `<6.1`, so typed linting still needs the 6.0 API beside TS 7; React rules left to the scan-code-quality pack |
| `python-practices` | 28 (PY-01…28) | runner from the lockfile (`uv run`, `poetry run`, …), Ruff check/format (format only if the project uses it), configured type checker (ty or `mypy --strict` ad hoc as evidence), pytest + coverage LCOV, pip-audit / `uv audit`, vulture | CPython 3.15.2, Ruff 0.17.6, ty 1.0.0, mypy 2.4.1 | stdlib security notes (pickle, subprocess, sqlite3, tarfile filters), typing spec, PEPs; preview Ruff rules flagged; 126 URLs link-checked |

All three: every command runs per package root; audit mode covers only the skill's extensions;
coverage lands where crapper reads it with `--root <package root>`; a missing tool or no network is
"did not run", never a finding.

Gaps the agents reported, then verified or refused at source:

- **`tsc -b --noEmit` — verified unusable.** Run on 2026-12-02 against a two-project composite
  setup with TypeScript 5.9.3, 6.0.3 (`@typescript/typescript6`) and 7.0.2: each fails with
  `TS6310: Referenced project '…' may not disable emit` and still writes `.tsbuildinfo`. Plain
  `tsc -p <leaf> --noEmit` fails with TS6305 until the referenced project is built, and `tsc -b`
  writes `.js`, `.d.ts` and `.tsbuildinfo` even when a project has type errors, as the
  [TypeScript 5.6 release notes §Allow --build with Intermediate Errors](https://www.typescriptlang.org/docs/handbook/release-notes/typescript-5-6.html)
  say ("output files will be generated on a best-effort basis"). The older
  [project references page](https://www.typescriptlang.org/docs/handbook/project-references.html)
  still says `tsc -b` "acts as if noEmitOnError is enabled", which the 5.6 notes superseded. No
  read-only type check exists for a project-references build; the skill's "run `tsc -b`, delete
  new outputs" stands, now with these sources.
- **PY-05 — now has a direct source.** [PEP 589 §Rejected Alternatives](https://peps.python.org/pep-0589/#rejected-alternatives)
  (Final, 2019) says TypedDict could "validate that a JSON object conforms to the schema" but
  does not, "since the focus of this proposal is static type checking only"; with `json.loads`
  returning `Any`, nothing checks outside data unless code does so explicitly. The principle
  itself is stated in [ub-mode §Type System Discipline](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md#type-system-discipline):
  "Parse outside data once, where it comes in." Its refactor direction was corrected: a `TypedDict`
  is acceptable only after explicit checks, because it validates nothing at runtime.
- Leads that did not exist and were not cited: Ruff `ASYNC102`, `ASYNC103`, `PLR1732`, `B902`;
  Pyright `reportExplicitAny`; Jest `--coverageReporters` CLI flag; a Windows `Command` anchor.
- The `scan-code-quality` React pack's tool versions are about five weeks stale (typescript-eslint
  8.72 vs 8.74, ESLint 10.13 vs 10.16, Vitest 5.0.5 vs 5.1.2). Not changed here.

### 4. Making languages pluggable and mixed repositories work

- **Discovery by name and metadata.** Sanitize lists installed skills named `<language>-practices`
  and reads `metadata.language`, `metadata.extensions`, `metadata.manifests`. The Agent Skills
  format allows a `metadata` map of string keys to string values
  ([specification §metadata](https://agentskills.io/specification)). Nothing in sanitize names a
  language; AGENTS.md now forbids doing so.
- **Shape enforced.** `scripts/validate.mjs` gains `checkPractices`: required metadata keys; the
  six SKILL.md sections in order (Read the project first, Gates, Rules, Audit mode, Fix mode,
  Sources); the gates table header; `references/rules.md` with Contents, Version baseline, Rules;
  every rule headed `<ID>-NN — <rule>` with its six fields in order. README §Authoring says how to
  add a language.
- **Mixed repositories.** Each language's roots come from its skill (Rust workspaces, Python
  requirement files under a `pyproject.toml`, tracked `tsconfig.json` only), not from a generic
  "nearest manifest" rule. The Baseline runs each skill's gates per root, one root at a time;
  crapper runs per root on that root's files; each language gets its own lens scoped to its
  extensions and to the target's files; assessors and fixers pick the skill by the defect's file.
  A language with files but no skill is listed as uncovered and still gets the generic lenses.

### 5. Other challenges to the current setup

- **Double verification.** `scan-code-quality` runs its own check phase and drops refuted
  findings; sanitize's stage 3 then assesses again. Kept as is: stage 3's proof standard is
  stricter and documented, and the scan's checker runs on the cheap model. Cost, not correctness.
- **Concurrent test runs.** Before, any lens could run suites while others read the tree. The
  Baseline step now runs suites once, serially per root, before the lenses; the lenses and the
  practices skills' audit modes read its output instead of rerunning, and mutator runs hold a
  per-root lock (mutator runs the suite in the real tree before its workers start).
- **Auto-merge.** Sanitize merges when checks are green, with no human review. Not changed (it is
  the user's stated finish line), but it is the pipeline's largest risk: the only guard against a
  wrong-but-green refactor is the test suite, which is why the mutator gate in stage 4 matters.
  The mutator gate's cost on a large Rust suite stays **unverified**: the measured crate is tiny.
  Per worker it is one cold build plus one `cargo test` per mutant; stage 4 records a gate that
  cannot run rather than skipping it silently.
- **ub-mode not installed.** `~/.agents/skills` has no `ub-mode`; every run fetches its
  `SKILL.md`. Its repository has `SKILL.md` at the root, which the `skills` CLI installs.
  **Verified** 2026-12-02: `npx -y skills@latest add unclebob/ub-mode --list` lists the `ub-mode`
  skill; the install itself (`… add unclebob/ub-mode -g --yes --agent universal`) was not run.

### 6. Modes (`--mode=quick|regular|deep`, default `regular`)

Added after the first report, at the user's request. Every stage runs in every mode; the mode
switches checks inside them. The split follows cost, which the work above measured or documented:
static gates take seconds; suites and coverage take one suite run; mutator takes one suite run per
mutant plus, for a compiled language, one cold build per worker (Finding 2).

| Check | `quick` | `regular` | `deep` |
|---|---|---|---|
| Language gates | tier `quick` | tiers up to `regular` | every tier |
| crapper | complexity only; a function at complexity 10 or more is a finding | CRAP from coverage | same |
| dryer, rules by reading | on | on | on |
| scan-code-quality | `--depth quick` | defaults | defaults |
| open-code-review-delegate | off | on | on |
| mutator | off (test claims judged by reading) | stage 3 proof, stage 4 gate on touched files | also stage 1 over every target file |

- **The quick-mode CRAP rule is exact, not an approximation.** `CRAP = CC² × (1 − coverage)³ + CC`
  ([crapper README](https://github.com/unclebob/crapper/blob/fdd0c01387e4211c74b23c2cdd11c06d90883838/README.md)),
  so CRAP ≥ CC at any coverage: a function at complexity 10 or more breaks ub-mode's CRAP < 10
  whatever its tests. Quick misses only functions below complexity 10 whose missing coverage
  pushes CRAP past 10.
- **Tiers live in the language skills, so modes stay pluggable.** Each gate row has a `Tier`
  column (the cheapest mode that runs it); sanitize runs every gate at or below the mode and names
  none. `scripts/validate.mjs` requires the column, a value in `quick|regular|deep`, at least one
  `quick` gate, and gates named exactly `Tests` and `Coverage`, which sanitize refers to.
- **Quick still runs the tests where it changes code.** The baseline records the Tests gate once,
  and stage 4 runs it before every commit in every mode: a clean-up that cannot show behaviour
  preserved is not delivered.
- Assignment in the three skills: `quick` = format, lint, types or build (plus Python lock
  freshness); `regular` = tests, coverage, docs, dead code, dependency audits; `deep` = Clippy
  pedantic/restriction evidence, Miri, Ruff's extended rule set, an ad hoc type checker.

## Refused

- **"Deterministic gate findings make assessment cheaper than LLM findings."** Plausible and the
  design leans on it (tool output is already a stage 3 proof), but no acceptable source measuring
  it was searched for or found. Treat as design judgment.

## Assumptions

- "Add ub-mode somewhere meaningful" meant a placement where its rules are used as written, not
  only a citation; the alternative (leave it as a stage 1 lens only) is ruled out by Finding 1.
- Language skills live in this catalog under `engineering/`, are model-invocable (useful outside
  sanitize), and are not committed: the user asked to stop after this report.
- Coverage paths follow crapper's layout per package root (`target/coverage/<lang>/lcov.info`;
  TypeScript also `coverage/lcov.info`), since sanitize runs crapper with `--root <package root>`.

## Changes in the working tree (uncommitted)

| File | Change |
|---|---|
| `skills/pipelines/sanitize/SKILL.md` | languages discovery, Baseline step, `lang-<language>` lenses, corrected crapper/dryer/mutator calls, mutator in stages 3–4, ub-mode fix discipline and gates in stage 4 |
| `skills/engineering/{rust,typescript,python}-practices/` | new skills (SKILL.md + references/rules.md) |
| `scripts/validate.mjs` | `checkPractices` shape check |
| `AGENTS.md`, `README.md`, `dependencies.md` | plug-in convention, how to add a language, dependency edges |

## Sources

### Used

- unclebob/ub-mode `SKILL.md`, `README.md`, commit `3da62bf`, 2026-11-02 — ub-mode's rules and tool pairing.
- unclebob/crapper `README.md`, `src/crapper/cli.py`, commit `fdd0c01`, 2026-11-26 — languages, coverage commands, 0% on failed run, `--root`.
- unclebob/dryer `README.md`, `src/dryer/cli.py`, commit `ad371d4`, 2026-11-25 — languages, threshold, `--root`.
- unclebob/mutator `README.md`, `src/mutator/crapper_link.py`, `engine.py`, `workers.py`, commit `264dc96`, 2026-11-26 — worker overlays, crapper import, exit codes.
- Agent Skills specification, <https://agentskills.io/specification> — `metadata` field.
- microsoft/typescript-skills `2309204`, 2026-11-11; astral-sh/agent-plugins `855418f`, 2026-11-09; apollographql/rust-best-practices `0727a45`, 2026-10-14 — see Finding 3.
- Local runs, 2026-12-02 — Finding 2 table.
- Per-language sources: in each skill's `## Sources` and `references/rules.md`, summarised in Finding 3.

### Rejected

- leonardomso/rust-skills, actionbook/rust-skills, alphaonedev/rust-agent-skill — community catalogs (and one unlicensed); ideas only.
- skills.sh / skill aggregator listings (stayhydated, ulpi-io, dotstore, antigravityskills, agentnative) — directories of third-party skills, not sources.
- r/rust "Rust Best Practices" thread — forum.
