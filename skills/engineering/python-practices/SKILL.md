---
name: python-practices
description: >-
  Applies Python rules and toolchain gates (format, lint, types, tests, coverage, dependency audit)
  when writing, fixing, reviewing or auditing Python code. Detects each Python package root and its
  own uv, Poetry or pip setup, Ruff or Flake8/Black, and mypy, Pyright or ty configuration, runs
  the gates report-only or in fix mode, and turns rule violations into located findings. Use when
  editing .py or .pyi files, reviewing a Python change, or when the sanitize pipeline detects
  Python in its target.
compatibility: >-
  Expects Python 3.10+ code bases and a POSIX shell. Uses the project's own tools first; falls back
  to uv/uvx (ruff, ty, mypy, coverage, pytest, pip-audit, vulture). The dependency audit needs
  network access.
metadata:
  language: python
  extensions: ".py .pyi"
  manifests: "pyproject.toml setup.py setup.cfg requirements.txt"
---

# Python practices

Rules and gates for CPython 3.10 through 3.15 code: typing discipline, error handling, asyncio and
threading safety, dangerous standard-library APIs, public API hygiene and pytest idioms. It does not
cover framework rules (Django, FastAPI, pandas), packaging/release policy, or generic design
(naming, duplication, complexity), which other lenses own.

## Read the project first

The project's own configuration wins. Never edit lint, format or type-checker config to get a
gate green; a stricter flag run ad hoc in audit mode produces evidence, not a mandate.

1. Find every package root: each directory holding a tracked `pyproject.toml`, `setup.py`,
   `setup.cfg` or `requirements.txt` (`git ls-files '*pyproject.toml' '*setup.py' '*setup.cfg'
   '*requirements.txt'`). Process workspace roots first (`[tool.uv.workspace]` members, Poetry or
   PDM monorepos), then the rest. A `requirements*.txt` below a directory that already holds a
   `pyproject.toml` (docs, CI pins) belongs to that root, not a new one. Skip `.venv/`, `venv/`,
   `.tox/`, `.nox/`, `site-packages/`, `build/`, `dist/`, `vendor/`, `third_party/`, generated
   code, `node_modules/` and `target/`. Loose `.py` files outside every root form one extra root at
   the repository root, gated with `uvx` tools only.
2. Per root, read:
   - Python version: `requires-python` in `[project]`, `.python-version`, `[tool.ruff] target-version`,
     `[tool.mypy] python_version`, `[tool.ty.environment] python-version`. Version-gated rules
     (`**Since**`) apply only when the lowest supported version reaches them.
   - Package manager and runner (`$RUN` below): `uv.lock` → `uv run --frozen` (never re-locks the
     tracked `uv.lock` during an audit); `poetry.lock` → `poetry run`;
     `pdm.lock` → `pdm run`; `[tool.hatch]` → `hatch run`; otherwise the project venv
     (`.venv/bin/python -m`). Do not use uv in Poetry or PDM projects.
   - Formatter: `[tool.ruff.format]` or Ruff in the dev dependencies → `ruff format`; `[tool.black]`
     → `black`; `[tool.isort]` or `.isort.cfg` → `isort`. If `ruff format --diff` rewrites most of a
     file, the project does not use Ruff's formatter: skip the format gate rather than reformat.
   - Linter: `[tool.ruff]`, `ruff.toml`, `.ruff.toml`; else `.flake8`, `setup.cfg [flake8]`,
     `tox.ini [flake8]`; `[tool.pylint]` or `.pylintrc`.
   - Type checker: `[tool.mypy]`, `mypy.ini`, `.mypy.ini`, `setup.cfg [mypy]`; `pyrightconfig.json`,
     `[tool.pyright]`; `[tool.ty]`, `ty.toml`. Several configured → run each.
   - Tests: `[tool.pytest.ini_options]`, `pytest.ini`, `conftest.py`, `tox.ini [pytest]` → pytest;
     otherwise `unittest`.
   - Project scripts: `noxfile.py`, `tox.ini`, `Makefile`, `justfile`, `[tool.hatch.envs.*.scripts]`,
     `.pre-commit-config.yaml`. Prefer them to the fallbacks below when they run the same gate.

## Gates

Run every command from inside one package root (`cd <root>`), once per root; never once at the
repository root by assumption. `$RUN` is the root's runner from step 2. A tool that is absent or
cannot install is reported as "did not run: <reason>", never as a finding. Commands marked (net)
need network access.

**Tier** is the cheapest sanitize mode that runs the gate (`quick` < `regular` < `deep`): quick
gates are static and fast, regular adds the suites, coverage and network audits, deep adds
evidence-only strictness and slow tools. Outside sanitize, run every gate up to `regular`.

| Gate | Tier | Audit (read-only) | Fix | Failure means |
|---|---|---|---|---|
| Format | quick | `$RUN ruff format --check --diff .` (or `$RUN black --check --diff .`; `$RUN isort --check --diff .`) | `$RUN ruff format <changed files>` | Formatting drift; Low, report once per root, not per line. |
| Lint | quick | `$RUN ruff check --no-fix --output-format concise .` (or `$RUN flake8`); no Ruff config → `uvx ruff check --no-fix .` | `$RUN ruff check --fix <changed files>`, then format | Each diagnostic maps to a rule by its code; codes not in the rules are Low. |
| Lint, extended | deep | `uvx ruff check --no-fix --output-format concise --extend-select S,ASYNC,B,BLE,TRY,DTZ,PGH,RUF,ERA,ARG,LOG,G,T20,PT,TC,UP .` | none: fix by hand per rule | Ad hoc evidence for rules the project has not enabled; respects its excludes and per-file ignores. |
| Types | quick | The configured checker: `$RUN mypy`, `$RUN pyright`, `$RUN ty check` (uv projects: `uv check`) | Fix code, re-run | Type error = a broken contract; report with the checker's error code. |
| Types, ad hoc | deep | None configured → `uvx ty check` (finds the root's `.venv`), or `$RUN mypy --strict <pkg>` when mypy is installed | none | Evidence only; never add checker config to the project. |
| Tests | regular | `$RUN pytest -q -p no:cacheprovider` (or `$RUN python -m unittest`) | Fix code or the wrong test, re-run | Failing test = behavioral regression; High. |
| Coverage | regular | `$RUN coverage run -m pytest -q -p no:cacheprovider && $RUN coverage lcov -o target/coverage/python/lcov.info` (coverage missing → `uv run --with coverage`) | none | Writes `<root>/target/coverage/python/lcov.info` for crapper; gaps feed other lenses, not findings here. |
| Dead code | regular | Ruff `F401,F841,F811,ARG,ERA001` (lint gates); `uvx vulture . --exclude .venv --min-confidence 80` | Delete after confirming no dynamic use | vulture is heuristic: a hit needs a grep for dynamic access before it is a finding. |
| Dependency audit (net) | regular | uv: `uv audit --frozen`; else `uvx pip-audit --locked .` or `uvx pip-audit -r requirements.txt` | Raise the bound in the manifest, re-lock (`uv lock --upgrade-package <pkg>`) | Known advisory in a resolved dependency; severity from the advisory. |
| Lock freshness | quick | `uv lock --check` or `poetry check --lock` | Re-lock with the project's tool | Manifest and lock disagree; Medium. |

## Rules

Full rules with detection signals, counter-signals and sources: [references/rules.md](references/rules.md).

| Id | Rule | Severity hint |
|---|---|---|
| PY-01 | Annotate the public API; use `object`, not `Any`, for "accepts anything" | Medium |
| PY-02 | Keep suppressions rule-specific and live; never blanket `type: ignore`/`noqa` | Medium |
| PY-03 | Narrow with `isinstance`/`TypeIs`, not `cast` | Medium |
| PY-04 | Make illegal states unrepresentable with `Enum`, `Literal`, frozen dataclasses, `NewType` | Medium |
| PY-05 | Parse untyped input into typed objects once, at the boundary | Medium |
| PY-06 | End exhaustive `match`/`if` chains with `assert_never` | Medium |
| PY-07 | Mark overrides with `@override`; prefer `Protocol` for structural interfaces | Low |
| PY-08 | Use the annotation syntax of the lowest supported version | Low |
| PY-09 | Never catch broadly and swallow | High |
| PY-10 | Raise specific exceptions and chain with `from` | Medium |
| PY-11 | Never use `assert` for runtime validation | Medium |
| PY-12 | Log exceptions with tracebacks through module loggers, lazily formatted | Low |
| PY-13 | No mutable or call-evaluated default values | High |
| PY-14 | Release resources with `with` | Medium |
| PY-15 | No blocking calls inside `async def` | High |
| PY-16 | Keep references to tasks and await every coroutine | High |
| PY-17 | Let `CancelledError` propagate; use `asyncio.timeout` | Medium |
| PY-18 | Guard shared mutable state across threads with locks | Medium |
| PY-19 | Run subprocesses with argument lists, never `shell=True` on input | High |
| PY-20 | Never `eval`/`exec` untrusted input | High |
| PY-21 | Never unpickle, unmarshal, YAML-load or extract untrusted data unsafely | High |
| PY-22 | Bind SQL parameters with placeholders | High |
| PY-23 | Use secure defaults for secrets, hashing, temp files and network calls | High |
| PY-24 | Use timezone-aware datetimes | Medium |
| PY-25 | Pass `encoding=` to text I/O on targets below 3.15 | Low |
| PY-26 | Declare the public surface with `__all__` and leading underscores | Low |
| PY-27 | Keep imports and code live: no unused, commented-out or star imports | Low |
| PY-28 | Use pytest idioms: narrow `raises`, split asserts, `tmp_path` | Low |

## Audit mode

Read only; write nothing to tracked files. Cover only files with this skill's extensions (`.py`,
`.pyi`); other languages belong to their own lens.

1. Per package root, collect the gates' audit output: from the pipeline's baseline when one was
   written (do not rerun the suites), otherwise by running them.
2. Read the changed or targeted files against the rules; the detection signals say what to grep.
3. Emit one finding per defect as `{lens, location, claim, evidence, severity, suggested_fix}`:
   - `lens`: `lang-python`.
   - `location`: `path/to/file.py:LINE symbol`, path relative to the repository root.
   - `claim`: the rule id and its one-line statement, applied to this code.
   - `evidence`: the lint or checker code with its message (`BLE001 Do not catch blind exception`,
     `mypy [arg-type]`, `ty invalid-argument-type`), or the quoted offending line.
   - `severity`: the rule's severity hint, raised or lowered only with a stated reason (reachable
     from untrusted input, test-only code).
   - `suggested_fix`: the rule's refactor direction for this site.
4. A code the project disables (`ignore`, `per-file-ignores`, checker overrides) is not a finding,
   unless the rule says the suppression itself is the defect (PY-02). Check counter-signals before
   reporting; drop the finding when one holds.
5. Group repeated hits of one rule in one file into a single finding listing the lines.

## Fix mode

- Fix the code, never the gate. No new blanket `# noqa`, `# type: ignore`, `# ty: ignore`,
  `# pyright: ignore`, `cast(...)`, `Any`, `typing.no_type_check`, `pytest.mark.skip` or config
  `ignore` entry to pass. When an escape is unavoidable (an untyped third-party API, a checker
  false positive), use the narrowest form with its code and a reason on the same line:
  `# type: ignore[attr-defined]  # lib X ships no stubs` or `# noqa: S603  # argv is constant`.
- Apply lint fixes before formatting. `ruff check --fix` applies only safe fixes; review any
  `--unsafe-fixes` diff and the rule's fix-safety note (`ruff rule <CODE>`) before keeping it.
- Scope fixes and formatting to files you change; never reformat a file the project's formatter
  does not already own.
- Keep public signatures unless the defect is the API. A breaking fix keeps the old name for one
  release, marked with `warnings.deprecated` (3.13+) or `typing_extensions.deprecated`.
- Add dependencies only through the project's manager (`uv add`, `poetry add`); never `pip
  install` into a uv or Poetry project, never hand-edit a lock file.
- Before each commit, re-run format, lint, types and the affected tests in every package root you
  touched.

## Sources

Checked 2026-12-02.

- Python Software Foundation, [Download Python](https://www.python.org/downloads/) (3.15.2, released 2026-10-25) and [Python 3.15 docs](https://docs.python.org/3/) (3.15.2) [official].
- Python Developer's Guide, [Status of Python versions](https://devguide.python.org/versions/) (2026-12-02) [official].
- Astral, [astral-sh/agent-plugins](https://github.com/astral-sh/agent-plugins) ruff, ty and uv skills (commit 855418f, 2026-11-09, MIT/Apache-2.0) [maintainer]: runner choice, format-skip heuristic, lint-before-format, rule-specific ignores.
- Astral, [Ruff docs](https://docs.astral.sh/ruff/) (0.17.6), [ty docs](https://docs.astral.sh/ty/) (1.0.0), [uv CLI reference](https://docs.astral.sh/uv/reference/cli/) (0.13.12) [official].
- mypy, [docs](https://mypy.readthedocs.io/en/stable/) (2.4.1); Microsoft, [Pyright configuration](https://microsoft.github.io/pyright/#/configuration) (1.1.414) [official].
- PyPA, [pip-audit README](https://github.com/pypa/pip-audit) (2.10.1); Ned Batchelder, [coverage.py commands](https://coverage.readthedocs.io/en/latest/cmd.html) (7.18.0); [pytest docs](https://docs.pytest.org/en/stable/) (9.2.0); Jendrik Seipp, [vulture](https://github.com/jendrikseipp/vulture) (2.16) [maintainer].
- Robert C. Martin, [unclebob/crapper README](https://github.com/unclebob/crapper) §Coverage commands (commit fdd0c01, 2026-11-26) [maintainer]: LCOV path.
- Per-rule sources are listed in [references/rules.md](references/rules.md).
