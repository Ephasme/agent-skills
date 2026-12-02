# Python rules

Scope: typing discipline (public annotations, escape hatches, narrowing, exhaustiveness), error handling, resource and concurrency safety (asyncio, threads, free-threaded builds), dangerous standard-library APIs, public API surface, module hygiene and pytest idioms, for CPython 3.10 to 3.15. Framework rules (Django, FastAPI, pandas) and generic design principles (naming, duplication, complexity) live in other packs. Lint codes are Ruff 0.17.6 codes; checker codes are mypy 2.4.1, Pyright 1.1.414 and ty 1.0.0 names.

## Contents

- [Version baseline](#version-baseline)
- [Rules](#rules)

## Version baseline

| Tool / language | Current stable | Verified against |
|---|---|---|
| CPython | 3.15.2 (3.15.0 on 2026-10-09; 3.14 bugfix; 3.11–3.13 security; 3.10 end-of-life 2026-10) | [python.org/downloads](https://www.python.org/downloads/), [devguide versions](https://devguide.python.org/versions/), [PEP 790](https://peps.python.org/pep-0790/) [official] |
| Ruff | 0.17.6 (2026-11-19) | [PyPI ruff](https://pypi.org/project/ruff/), [docs.astral.sh/ruff](https://docs.astral.sh/ruff/) [official] |
| ty | 1.0.0 (2026-12-01) | [PyPI ty](https://pypi.org/project/ty/), [docs.astral.sh/ty](https://docs.astral.sh/ty/) [official] |
| uv | 0.13.12 (2026-12-01) | [PyPI uv](https://pypi.org/project/uv/), [uv CLI reference](https://docs.astral.sh/uv/reference/cli/) [official] |
| mypy | 2.4.1 (2026-10-28) | [PyPI mypy](https://pypi.org/project/mypy/), [mypy docs](https://mypy.readthedocs.io/en/stable/) [official] |
| Pyright | 1.1.414 (2026-09-10) | [PyPI pyright](https://pypi.org/project/pyright/), [configuration](https://microsoft.github.io/pyright/#/configuration) [official] |
| pytest | 9.2.0 (2026-10-27) | [PyPI pytest](https://pypi.org/project/pytest/) [official] |
| coverage.py | 7.18.0 (2026-11-29) | [PyPI coverage](https://pypi.org/project/coverage/) [official] |
| pip-audit | 2.10.1 (2026-06-10) | [PyPI pip-audit](https://pypi.org/project/pip-audit/) [official] |
| vulture | 2.16 (2026-03-25) | [PyPI vulture](https://pypi.org/project/vulture/) [official] |

All versions checked 2026-12-02.

---

## Rules

### PY-01 — Annotate the public API; use `object`, not `Any`, for "accepts anything"

**Since** all (PEP 484)

**Detection signals**
- Public functions or methods (no leading underscore, exported from the package) without parameter or return annotations: Ruff `ANN001`, `ANN201`; mypy `[no-untyped-def]`; Pyright `reportMissingParameterType`, `reportUnknownParameterType`.
- `Any` in a public signature: Ruff `ANN401`; mypy `[explicit-any]` (with `disallow_any_explicit`); returning `Any` from a typed function: mypy `[no-any-return]`.
- `def f(x: Any) -> None` whose body only passes `x` to `str()`, `print()`, `repr()` or `isinstance()`.

**Severity hint** Medium — unannotated or `Any`-typed public functions switch off checking for every caller; `Any` spreads silently through everything derived from it.

**Refactor direction** Annotate every public parameter and return. When a function truly accepts any value, use `object`, which still forces narrowing before use; reserve `Any` for types the type system cannot express.

```python
# before
def log_value(v: Any) -> None: ...
# after
def log_value(v: object) -> None: ...
```

**Counter-signals** Private helpers in a project that does not enable `ANN` or strict mode. `**kwargs: Any` forwarded verbatim to a third-party callable. Test functions and fixtures. `Any` behind a documented gap in the type system (recursive JSON before type aliases, metaclass magic).

**Sources** Python typing team, [Typing best practices](https://typing.python.org/en/latest/reference/best_practices.html) §Using Any and object (2026-12-02) [official]; mypy, [Dynamically typed code](https://mypy.readthedocs.io/en/stable/dynamic_typing.html) §Any vs. object (2.4.1, 2026-12-02) [official]; Astral, [any-type (ANN401)](https://docs.astral.sh/ruff/rules/any-type/) (0.17.6, 2026-12-02) [official].

---

### PY-02 — Keep suppressions rule-specific and live; never blanket `type: ignore` or `noqa`

**Since** all

**Detection signals**
- `# type: ignore` without `[code]`: Ruff `PGH003`; mypy `[ignore-without-code]`.
- `# noqa` without a code, or `# ruff: noqa` at file top: Ruff `PGH004`.
- `# ty: ignore` without a rule: ty `blanket-ignore-comment` (off by default).
- Suppressions that no longer suppress anything: Ruff `RUF100`; mypy `[unused-ignore]` (`warn_unused_ignores`); Pyright `reportUnnecessaryTypeIgnoreComment`; ty `unused-ignore-comment`, `unused-type-ignore-comment`.
- New entries in `[tool.ruff.lint] ignore`, `per-file-ignores`, `[[tool.mypy.overrides]] ignore_errors = true` or `@typing.no_type_check` in the diff under review.

**Severity hint** Medium — a blanket suppression hides every future error on the line, including real ones introduced later. This rule's defect is the suppression itself, so it applies even where the project configures it.

**Refactor direction** Fix the underlying error. When an escape is justified, scope it to the one code and say why on the same line: `# type: ignore[attr-defined]  # stubs lack X`, `# noqa: S603  # argv is constant`. Delete dead suppressions.

**Counter-signals** Generated code. A code-specific ignore with a stated reason. Pyright with `enableTypeIgnoreComments` disabled ignores `type: ignore` anyway; flag only `pyright: ignore` there.

**Sources** Astral, [ty skill](https://github.com/astral-sh/agent-plugins/blob/main/plugins/astral/skills/ty/SKILL.md) §Don't add ignore comments (commit 855418f, 2026-11-09) [maintainer]; mypy, [Error codes for optional checks](https://mypy.readthedocs.io/en/stable/error_code_list2.html#code-ignore-without-code) (2.4.1, 2026-12-02) [official]; Astral, [blanket-type-ignore (PGH003)](https://docs.astral.sh/ruff/rules/blanket-type-ignore/) and [unused-noqa (RUF100)](https://docs.astral.sh/ruff/rules/unused-noqa/) (0.17.6, 2026-12-02) [official].

---

### PY-03 — Narrow with `isinstance`, `TypeIs` or pattern matching, not `cast`

**Since** all; `TypeIs` 3.13 (`typing_extensions` earlier)

**Detection signals**
- `typing.cast(` or `cast("T", …)` in non-test code, especially on values from I/O, `json.loads`, `dict.get` or `getattr`.
- Redundant casts: mypy `[redundant-cast]`; Pyright `reportUnnecessaryCast`; ty `redundant-cast`.
- `TypeGuard` functions where the negative branch should also narrow (use `TypeIs`).
- Ruff `TC006` flags only the cast's quoting style, not the cast itself.

**Severity hint** Medium — `cast` does nothing at runtime: a wrong cast turns a type error into a later `AttributeError` far from its cause.

**Refactor direction** Check the value and let the checker narrow; write a `TypeIs` predicate for reusable checks.

```python
# before
user = cast(dict[str, str], payload["user"])
# after
user = payload["user"]
if not isinstance(user, dict):
    raise TypeError(f"user must be an object, got {type(user).__name__}")
```

**Counter-signals** A cast immediately after a runtime check the checker cannot follow (third-party validators, `hasattr` on dynamic objects) with a comment. Casts in tests.

**Sources** Python Software Foundation, [typing.cast](https://docs.python.org/3/library/typing.html#typing.cast) and [typing.TypeIs](https://docs.python.org/3/library/typing.html#typing.TypeIs) (3.15.2, 2026-12-02) [official]; Python typing team, [Type narrowing](https://typing.python.org/en/latest/spec/narrowing.html#typeis) (2026-12-02) [official]; Jelle Zijlstra, [PEP 742 – Narrowing types with TypeIs](https://peps.python.org/pep-0742/) (2024) [official].

---

### PY-04 — Make illegal states unrepresentable with `Enum`, `Literal`, frozen dataclasses and `NewType`

**Since** all; `match` 3.10

**Detection signals**
- Parameters typed `str` or `int` compared against a fixed set of literals in the body (`if mode == "fast": … elif mode == "safe":`).
- Classes with several `Optional` fields that are only valid together, or a `status: str` plus fields meaningful for one status only.
- Bare `str`/`int` ids of different entities passed interchangeably (`user_id: int, order_id: int` swapped at call sites).
- `@dataclass` value objects mutated after construction, or used as dict keys without `frozen=True`.

**Severity hint** Medium — invalid combinations reach runtime and are caught, if at all, by scattered checks.

**Refactor direction** Use `Literal["fast", "safe"]` or an `Enum` for closed sets, a union of small frozen dataclasses for variants, and `NewType("UserId", int)` for ids that must not mix.

```python
# before
@dataclass
class Payment:
    status: str
    failure_reason: str | None = None
# after
@dataclass(frozen=True)
class Paid: ...
@dataclass(frozen=True)
class Failed:
    reason: str
type Payment = Paid | Failed  # 3.12+; TypeAlias before
```

**Counter-signals** Values whose set is open (user-defined tags). Hot paths where profiling shows dataclass overhead. Serialization schemas owned by another library (ORM models, pydantic) with their own validation.

**Sources** Python Software Foundation, [enum](https://docs.python.org/3/library/enum.html), [dataclasses](https://docs.python.org/3/library/dataclasses.html#dataclasses.dataclass), [typing.Literal](https://docs.python.org/3/library/typing.html#typing.Literal), [typing.NewType](https://docs.python.org/3/library/typing.html#typing.NewType) (3.15.2, 2026-12-02) [official]; Michael Lee et al., [PEP 586 – Literal Types](https://peps.python.org/pep-0586/) (2019) [official].

---

### PY-05 — Parse untyped input into typed objects once, at the boundary

**Since** all

**Detection signals**
- `json.loads(`, `yaml.safe_load(`, `request.json`, `os.environ[...]`, `argparse.Namespace` or `csv.DictReader` rows passed deep into the code as `dict`/`Any`.
- Repeated `data["key"]`, `data.get("key")`, `isinstance` checks on the same payload in several functions.
- Functions annotated `dict[str, Any]` that read fixed keys.

**Severity hint** Medium — `json.loads` returns `Any`, so every value derived from it is unchecked; missing keys surface as `KeyError` far from the input.

**Refactor direction** Convert once at the entry point into a dataclass or validated model, or into a `TypedDict` only after explicit checks (a `TypedDict` validates nothing at runtime); raise a domain error there; pass typed objects inward.

```python
# before
def handle(raw: str) -> None:
    data = json.loads(raw)
    send(data["email"], data["amount"])
# after
@dataclass(frozen=True)
class Order:
    email: str
    amount: int
def parse_order(raw: str) -> Order:
    data = json.loads(raw)
    if not isinstance(data, dict) or not isinstance(data.get("email"), str) or not isinstance(data.get("amount"), int):
        raise InvalidOrder(raw[:80])
    return Order(data["email"], data["amount"])
```

**Counter-signals** Pass-through code that forwards a payload without reading it. A project-wide validation library (pydantic, attrs validators, msgspec) already used at the boundary.

**Sources** Python Software Foundation, [json.loads](https://docs.python.org/3/library/json.html#json.loads) (3.15.2, 2026-12-02) [official]; mypy, [Dynamically typed code](https://mypy.readthedocs.io/en/stable/dynamic_typing.html#operations-on-any-values) (2.4.1, 2026-12-02) [official]; Python typing team, [TypedDict](https://typing.python.org/en/latest/spec/typeddict.html) (2026-12-02) [official]; Jukka Lehtosalo, [PEP 589 §Rejected Alternatives](https://peps.python.org/pep-0589/#rejected-alternatives) (Final, 2019) [official]: TypedDict could "validate that a JSON object conforms to the schema … This PEP doesn't include such functionality, since the focus of this proposal is static type checking only"; Robert C. Martin, [ub-mode §Type System Discipline](https://github.com/unclebob/ub-mode/blob/3da62bf3fcfd2034de41f30d920d2739e566171f/SKILL.md#type-system-discipline) (2026-11-02) [maintainer]: "Parse outside data once, where it comes in."

---

### PY-06 — End exhaustive `match` and `if` chains with `assert_never`

**Since** `match` 3.10; `typing.assert_never` 3.11 (`typing_extensions` earlier)

**Detection signals**
- `match` over an `Enum`, `Literal` or union with no `case _:` that fails, or a `case _: pass`/`return None`.
- `if isinstance(x, A): … elif isinstance(x, B): …` over a union with no final `else`.
- mypy `[exhaustive-match]` (optional); Pyright `reportMatchNotExhaustive`; ty `invalid-implicit-return` when a branch falls off the end of a typed function.

**Severity hint** Medium — adding a variant later silently takes the fall-through path instead of failing type checking.

**Refactor direction**

```python
match shape:
    case Circle(): ...
    case Square(): ...
    case _:
        assert_never(shape)
```

**Counter-signals** Open sets (plain `str`) with an explicit default branch that is the intended behavior. Matches on structure (`case {"type": "x", **rest}`) rather than a closed type.

**Sources** Python typing team, [Unreachable code and exhaustiveness checking](https://typing.python.org/en/latest/guides/unreachable.html#assert-never-and-exhaustiveness-checking) (2026-12-02) [official]; Python Software Foundation, [typing.assert_never](https://docs.python.org/3/library/typing.html#typing.assert_never) (3.15.2, 2026-12-02) [official]; mypy, [exhaustive-match](https://mypy.readthedocs.io/en/stable/error_code_list2.html#code-exhaustive-match) (2.4.1, 2026-12-02) [official].

---

### PY-07 — Mark overrides with `@override`; prefer `Protocol` for structural interfaces

**Since** `typing.override` 3.12 (`typing_extensions` earlier); `Protocol` 3.8

**Detection signals**
- Subclass methods overriding a base method without `@override`: mypy `[explicit-override]`; Pyright `reportImplicitOverride`; ty `missing-override-decorator` (all opt-in).
- ABCs with no shared implementation that exist only so unrelated classes can be passed to one function; `hasattr(obj, "read")` duck-typing checks.

**Severity hint** Low — renaming a base method silently leaves the override orphaned; nominal ABCs couple callers to an inheritance tree they do not need.

**Refactor direction** Add `@override` to overrides; define a `Protocol` listing the methods the consumer calls and annotate the parameter with it.

**Counter-signals** Projects targeting < 3.12 without `typing_extensions`. ABCs that do hold shared behavior or need `isinstance` registration.

**Sources** Steven Troxler et al., [PEP 698 – Override Decorator for Static Typing](https://peps.python.org/pep-0698/) (2023) [official]; Ivan Levkivskyi et al., [PEP 544 – Protocols](https://peps.python.org/pep-0544/) (2017) [official]; Python Software Foundation, [typing.override](https://docs.python.org/3/library/typing.html#typing.override) (3.15.2, 2026-12-02) [official].

---

### PY-08 — Use the annotation syntax of the lowest supported Python version

**Since** `list[int]` 3.9 (PEP 585); `X | Y` 3.10 (PEP 604); `class C[T]`, `def f[T]`, `type` alias 3.12 (PEP 695)

**Detection signals**
- `typing.List`, `Dict`, `Tuple`, `Set`, `Type`: Ruff `UP006`, `UP035`.
- `Optional[X]`, `Union[X, Y]`: Ruff `UP045`, `UP007`.
- `TypeVar` + `Generic[T]` or `TypeAlias` with `requires-python >= 3.12`: Ruff `UP046`, `UP047`, `UP040`.
- Bare `x: str = None`: Ruff `RUF013`.

**Severity hint** Low — old forms still work; implicit `Optional` is the one real bug source (`RUF013`).

**Refactor direction** Run `ruff check --select UP,RUF013 --fix` scoped to edited files; Ruff reads `target-version`/`requires-python` and only rewrites what the floor allows.

**Counter-signals** Projects whose `requires-python` floor predates the syntax. Runtime-evaluated annotations consumed by libraries that cannot parse the new form (check the library's supported versions).

**Sources** Łukasz Langa, [PEP 585](https://peps.python.org/pep-0585/) (2019); Philippe Prados, Maggie Moss, [PEP 604](https://peps.python.org/pep-0604/) (2019); Eric Traut, [PEP 695 – Type Parameter Syntax](https://peps.python.org/pep-0695/) (2022) [official]; Astral, [non-pep604-annotation-union (UP007)](https://docs.astral.sh/ruff/rules/non-pep604-annotation-union/) and [implicit-optional (RUF013)](https://docs.astral.sh/ruff/rules/implicit-optional/) (0.17.6, 2026-12-02) [official].

---

### PY-09 — Never catch broadly and swallow

**Since** all

**Detection signals**
- `except:`: Ruff `E722`. `except Exception:` / `except BaseException:` without re-raise or logging: Ruff `BLE001`.
- `except …: pass` / `continue`: Ruff `S110`, `S112`; `contextlib.suppress(Exception)`.
- `return None` / `return False` / default value inside a broad `except` in library code.
- `try` blocks spanning many statements so the handler catches errors it was not written for.

**Severity hint** High — swallowed errors turn failures into silent wrong results and hide `KeyboardInterrupt`/`SystemExit` (bare `except`).

**Refactor direction** Catch the narrowest exception raised by the one statement that can raise it, and handle it or re-raise with context; let the rest propagate to a top-level handler that logs.

```python
# before
try:
    cfg = load(path)
except Exception:
    cfg = {}
# after
try:
    cfg = load(path)
except FileNotFoundError:
    cfg = {}
```

**Counter-signals** Top-level boundaries (CLI `main`, request handler, worker loop, thread target) that log with traceback and convert to an exit code or error response. Cleanup paths that re-raise. Best-effort telemetry with a comment.

**Sources** Guido van Rossum et al., [PEP 8](https://peps.python.org/pep-0008/#programming-recommendations) §Programming Recommendations (2026-12-02) [official]; Astral, [blind-except (BLE001)](https://docs.astral.sh/ruff/rules/blind-except/), [bare-except (E722)](https://docs.astral.sh/ruff/rules/bare-except/), [try-except-pass (S110)](https://docs.astral.sh/ruff/rules/try-except-pass/) (0.17.6, 2026-12-02) [official].

---

### PY-10 — Raise specific exceptions and chain with `from`

**Since** all (3.x)

**Detection signals**
- `raise Exception(` / `raise BaseException(`: Ruff `TRY002`.
- `raise NewError(...)` inside `except` without `from err` or `from None`: Ruff `B904`.
- `raise ValueError` after an `isinstance` failure: Ruff `TRY004` (should be `TypeError`).
- Library-defined exceptions not ending in `Error`: Ruff `N818`.

**Severity hint** Medium — callers cannot catch a generic `Exception` selectively, and a missing `from` loses or confuses the original cause in tracebacks.

**Refactor direction** Define a small hierarchy rooted in one package error; raise with `from err` to keep the cause, `from None` to hide an irrelevant one.

```python
class ConfigError(Exception): ...
try:
    port = int(raw)
except ValueError as err:
    raise ConfigError(f"port must be an integer: {raw!r}") from err
```

**Counter-signals** Scripts and tests. Re-raising the same exception with bare `raise`. `raise ... from None` used deliberately to hide implementation detail.

**Sources** Python Software Foundation, [Errors and Exceptions](https://docs.python.org/3/tutorial/errors.html#exception-chaining) §Exception Chaining (3.15.2, 2026-12-02) [official]; Guido van Rossum et al., [PEP 8](https://peps.python.org/pep-0008/#exception-names) §Exception Names (2026-12-02) [official]; Astral, [raise-without-from-inside-except (B904)](https://docs.astral.sh/ruff/rules/raise-without-from-inside-except/) and [raise-vanilla-class (TRY002)](https://docs.astral.sh/ruff/rules/raise-vanilla-class/) (0.17.6, 2026-12-02) [official].

---

### PY-11 — Never use `assert` for runtime validation

**Since** all

**Detection signals**
- `assert` in non-test code checking arguments, permissions, input or invariants a caller can violate: Ruff `S101`.

**Severity hint** Medium — `python -O` strips asserts, so the check disappears in optimized runs; High when it guards authorization.

**Refactor direction** `if not cond: raise ValueError(...)` (or the domain error). Keep `assert` only for internal invariants whose failure means a bug, or for type-narrowing hints the checker needs.

**Counter-signals** Test files (`tests/`, `test_*.py`, `conftest.py`): pytest relies on `assert`. `assert_never`. Asserts documenting internal invariants that no input can break.

**Sources** Python Software Foundation, [The assert statement](https://docs.python.org/3/reference/simple_stmts.html#the-assert-statement) (3.15.2, 2026-12-02) [official]; Astral, [assert (S101)](https://docs.astral.sh/ruff/rules/assert/) (0.17.6, 2026-12-02) [official].

---

### PY-12 — Log exceptions with tracebacks through module loggers, lazily formatted

**Since** all

**Detection signals**
- `logger.error(...)` inside `except` where the traceback is wanted: Ruff `TRY400`.
- f-strings or `%`/`.format()` in logging calls: Ruff `G004`, `G001`, `G002`.
- `logging.info(...)` (root logger) in library modules: Ruff `LOG015`.
- `print(` in library code: Ruff `T201`.
- `warnings.warn(` without `stacklevel`: Ruff `B028`.

**Severity hint** Low — lost tracebacks slow diagnosis; eager formatting costs time when the level is disabled.

**Refactor direction** `logger = logging.getLogger(__name__)` per module; `logger.exception("loading %s failed", path)` in handlers; `%`-style arguments, not f-strings.

**Counter-signals** CLI entry points and scripts printing user-facing output. Structured-logging libraries whose API takes keyword fields. Projects that disable `G004` on purpose.

**Sources** Python Software Foundation, [Logging HOWTO](https://docs.python.org/3/howto/logging.html#logging-variable-data) §Logging variable data and [§Optimization](https://docs.python.org/3/howto/logging.html#optimization); [Logger.exception](https://docs.python.org/3/library/logging.html#logging.Logger.exception) (3.15.2, 2026-12-02) [official]; Astral, [error-instead-of-exception (TRY400)](https://docs.astral.sh/ruff/rules/error-instead-of-exception/), [logging-f-string (G004)](https://docs.astral.sh/ruff/rules/logging-f-string/) (0.17.6, 2026-12-02) [official].

---

### PY-13 — No mutable or call-evaluated default values

**Since** all

**Detection signals**
- `def f(x=[])`, `={}`, `=set()`: Ruff `B006`.
- `def f(now=datetime.now())`, `=SomeClass()`: Ruff `B008`.
- Mutable class attributes on regular classes: Ruff `RUF012`; call defaults in dataclass fields: Ruff `RUF009`.
- `ContextVar("x", default=[])`: Ruff `B039`.
- Closures capturing a loop variable: Ruff `B023`.

**Severity hint** High — the default is evaluated once at definition time and shared by every call, leaking state between callers and requests.

**Refactor direction**

```python
# before
def add(item, bucket=[]): bucket.append(item); return bucket
# after
def add(item, bucket: list[str] | None = None) -> list[str]:
    bucket = [] if bucket is None else bucket
    bucket.append(item)
    return bucket
```

Dataclasses: `field(default_factory=list)`.

**Counter-signals** Immutable defaults (`()`, `frozenset()`, `None`, numbers, strings). A deliberate memo cache documented as such. Constructors of immutable values listed in Ruff's `extend-immutable-calls`. FastAPI `Depends(...)` style defaults.

**Sources** Python Software Foundation, [Default Argument Values](https://docs.python.org/3/tutorial/controlflow.html#default-argument-values) ("The default value is evaluated only once") (3.15.2, 2026-12-02) [official]; Astral, [mutable-argument-default (B006)](https://docs.astral.sh/ruff/rules/mutable-argument-default/), [function-call-in-default-argument (B008)](https://docs.astral.sh/ruff/rules/function-call-in-default-argument/) (0.17.6, 2026-12-02) [official].

---

### PY-14 — Release resources with `with`

**Since** all

**Detection signals**
- `f = open(...)` without `with`: Ruff `SIM115`.
- `sqlite3.connect`, `socket.socket`, `tempfile.NamedTemporaryFile`, `zipfile.ZipFile`, `subprocess.Popen`, `ThreadPoolExecutor` assigned and closed manually or never.
- `.close()` called outside `finally`.
- `ResourceWarning: unclosed` in test output under `-W error::ResourceWarning`.

**Severity hint** Medium — leaked descriptors and connections exhaust limits under load; files may not flush on error paths.

**Refactor direction** `with open(path, encoding="utf-8") as f:`; several resources in one `with`; `contextlib.ExitStack` for a dynamic number.

**Counter-signals** Objects whose lifetime is owned by a class that closes them in its own `close`/`__exit__`. Long-lived module-level handles (logging handlers) closed at shutdown. Note: `with sqlite3.connect(...)` commits or rolls back but does not close the connection; it still needs `contextlib.closing` or `close()`.

**Sources** Python Software Foundation, [contextlib.ExitStack](https://docs.python.org/3/library/contextlib.html#contextlib.ExitStack), [sqlite3 — How to use the connection context manager](https://docs.python.org/3/library/sqlite3.html#sqlite3-connection-context-manager) (3.15.2, 2026-12-02) [official]; Astral, [open-file-with-context-handler (SIM115)](https://docs.astral.sh/ruff/rules/open-file-with-context-handler/) (0.17.6, 2026-12-02) [official].

---

### PY-15 — No blocking calls inside `async def`

**Since** 3.5 (`async def`); `asyncio.to_thread` 3.9

**Detection signals**
- `time.sleep(`: Ruff `ASYNC251`. `requests.*`, `urllib.request.urlopen`, sync `httpx` clients: Ruff `ASYNC210`, `ASYNC212`.
- `open(`, `pathlib.Path.read_text` and friends: Ruff `ASYNC230`, `ASYNC240`. `input(`: `ASYNC250`.
- `subprocess.run`, `os.system`, `os.wait*`: Ruff `ASYNC220`, `ASYNC221`, `ASYNC222`.
- Sync DB drivers (`psycopg2`, `sqlite3`), CPU-heavy loops or `hashlib` over large data inside coroutines.
- Symptom: asyncio debug mode logs "Executing <Task …> took N seconds".

**Severity hint** High — one blocking call stalls every task on the event loop.

**Refactor direction** Use the async library equivalent (`asyncio.sleep`, `httpx.AsyncClient`, `asyncio.create_subprocess_exec`); otherwise offload with `await asyncio.to_thread(fn, *args)` or `loop.run_in_executor` (process pool for CPU-bound work).

**Counter-signals** Tiny local file reads at startup before serving. Code that already runs in `to_thread`/an executor. Sync functions defined inside an `async def` but only called from threads.

**Sources** Python Software Foundation, [Developing with asyncio](https://docs.python.org/3/library/asyncio-dev.html#running-blocking-code) §Running Blocking Code; [asyncio.to_thread](https://docs.python.org/3/library/asyncio-task.html#asyncio.to_thread) (3.15.2, 2026-12-02) [official]; Astral, [blocking-sleep-in-async-function (ASYNC251)](https://docs.astral.sh/ruff/rules/blocking-sleep-in-async-function/), [blocking-http-call-in-async-function (ASYNC210)](https://docs.astral.sh/ruff/rules/blocking-http-call-in-async-function/) (0.17.6, 2026-12-02) [official].

---

### PY-16 — Keep references to tasks and await every coroutine

**Since** 3.7 (`create_task`); `TaskGroup` 3.11

**Detection signals**
- `asyncio.create_task(...)` / `asyncio.ensure_future(...)` as a bare expression statement: Ruff `RUF006`.
- Coroutine call without `await`: mypy `[unused-coroutine]`, `[unused-awaitable]`; Pyright `reportUnusedCoroutine`; ty `unused-awaitable`; runtime `RuntimeWarning: coroutine ... was never awaited`.
- Fire-and-forget tasks whose exceptions are never retrieved ("Task exception was never retrieved").

**Severity hint** High — the loop keeps only weak references, so an unreferenced task can be garbage-collected mid-run; unawaited coroutines never execute.

**Refactor direction** Use `async with asyncio.TaskGroup() as tg: tg.create_task(...)` so failures propagate; for background tasks, hold them in a set and discard on completion.

```python
background: set[asyncio.Task[None]] = set()
task = asyncio.create_task(job())
background.add(task)
task.add_done_callback(background.discard)
```

**Counter-signals** Tasks stored in an attribute or collection, or awaited later. Framework APIs that own the task (`loop.call_soon`, server `start_serving`).

**Sources** Python Software Foundation, [asyncio.create_task](https://docs.python.org/3/library/asyncio-task.html#asyncio.create_task) ("Save a reference to the result of this function") and [asyncio.TaskGroup](https://docs.python.org/3/library/asyncio-task.html#asyncio.TaskGroup) (3.15.2, 2026-12-02) [official]; Astral, [asyncio-dangling-task (RUF006)](https://docs.astral.sh/ruff/rules/asyncio-dangling-task/) (0.17.6, 2026-12-02) [official].

---

### PY-17 — Let `CancelledError` propagate; bound waits with `asyncio.timeout`

**Since** 3.8 (`CancelledError` is a `BaseException`); `asyncio.timeout` 3.11

**Detection signals**
- `except asyncio.CancelledError:` (or `except BaseException:`) in a coroutine without `raise`.
- `async def f(..., timeout=...)` implementing its own timeout: Ruff `ASYNC109`.
- `while not done: await asyncio.sleep(...)` polling: Ruff `ASYNC110`.
- Network awaits with no deadline anywhere up the call chain.

**Severity hint** Medium — swallowing cancellation breaks `TaskGroup`, `timeout` and shutdown; unbounded waits hang workers.

**Refactor direction** Clean up and re-raise; wrap the caller's work in `async with asyncio.timeout(5):`; replace polling with `asyncio.Event`.

**Counter-signals** The top-level task that intentionally converts cancellation into a clean exit. Code calling `uncancel()` with a documented reason.

**Sources** Python Software Foundation, [Task Cancellation](https://docs.python.org/3/library/asyncio-task.html#task-cancellation) ("it should generally be propagated when clean-up is complete") and [asyncio.timeout](https://docs.python.org/3/library/asyncio-task.html#asyncio.timeout) (3.15.2, 2026-12-02) [official]; Astral, [async-function-with-timeout (ASYNC109)](https://docs.astral.sh/ruff/rules/async-function-with-timeout/) (0.17.6, 2026-12-02) [official].

---

### PY-18 — Guard shared mutable state across threads with locks; do not rely on the GIL

**Since** all; free-threaded builds 3.13+ (PEP 703; official macOS installers ship free-threading support by default from 3.15)

**Detection signals**
- Module-level or class-level dicts, lists, counters mutated from `threading.Thread` targets, `ThreadPoolExecutor` workers or request handlers without a `Lock`.
- Read-modify-write on shared values (`counter += 1`, `if k not in d: d[k] = …`, `lst.sort()` on shared lists).
- `global` writes: Ruff `PLW0603`.
- Iterating a shared iterator or generator from several threads.

**Severity hint** Medium — compound operations were never atomic even with the GIL; free-threaded builds make races easier to hit. High when the state is money, auth or counters used for limits.

**Refactor direction** Hold a `threading.Lock` around each read-modify-write; prefer `queue.Queue` for hand-off and per-thread state (`threading.local`, `contextvars`) over shared globals.

**Counter-signals** Single-threaded programs. State written once before threads start and only read after. Single built-in operations documented as atomic in the thread-safety guarantees page.

**Sources** Python Software Foundation, [Python support for free threading](https://docs.python.org/3/howto/free-threading-python.html#thread-safety) §Thread safety and [Thread safety guarantees](https://docs.python.org/3/library/threadsafety.html) ("The sort() method is not atomic") (3.15.2, 2026-12-02) [official]; Sam Gross, [PEP 703](https://peps.python.org/pep-0703/) (2023) [official]; Python Software Foundation, [Python 3.15.0 release notes](https://www.python.org/downloads/release/python-3150/) (2026-10-09) [official].

---

### PY-19 — Run subprocesses with argument lists, never `shell=True` on input

**Since** all

**Detection signals**
- `subprocess.*(..., shell=True)`: Ruff `S602`, `S604`. `os.system(`, `os.popen(`: Ruff `S605`.
- Command strings built with f-strings, `+` or `%` from variables.
- Partial executable paths (`["git", ...]`): Ruff `S607` (Low, environment-dependent). `preexec_fn=`: Ruff `PLW1509` (unsafe with threads).
- Wildcards in shell commands: Ruff `S609`.

**Severity hint** High — shell metacharacters in any interpolated value become command injection.

**Refactor direction** Pass a list and keep `shell=False`; use `shlex.quote` only when a shell is unavoidable; add `check=True` and a `timeout`.

```python
# before
subprocess.run(f"tar xf {name}", shell=True)
# after
subprocess.run(["tar", "xf", name], check=True, timeout=60)
```

**Counter-signals** Constant command strings with no interpolation in developer scripts. `S603` alone (list argv, no shell) is informational: it fires on every `subprocess` call and is not a finding without an untrusted argument.

**Sources** Python Software Foundation, [subprocess — Security Considerations](https://docs.python.org/3/library/subprocess.html#security-considerations) (3.15.2, 2026-12-02) [official]; Astral, [subprocess-popen-with-shell-equals-true (S602)](https://docs.astral.sh/ruff/rules/subprocess-popen-with-shell-equals-true/), [start-process-with-a-shell (S605)](https://docs.astral.sh/ruff/rules/start-process-with-a-shell/) (0.17.6, 2026-12-02) [official].

---

### PY-20 — Never `eval` or `exec` untrusted input

**Since** all

**Detection signals**
- `eval(`: Ruff `S307`. `exec(`: Ruff `S102`. `compile(` on external strings; `__import__(` / `importlib.import_module(` on user-supplied names.
- Jinja2 `Environment(autoescape=False)`: Ruff `S701`.

**Severity hint** High — arbitrary code execution.

**Refactor direction** Parse literals with `ast.literal_eval` or `json.loads`; dispatch through an explicit dict of allowed callables.

**Counter-signals** Trusted, constant inputs in build tooling or REPL helpers. Sandboxed evaluation with an audited allow-list (rare: document it).

**Sources** Python Software Foundation, [Built-in Functions — eval](https://docs.python.org/3/library/functions.html#eval) ("This function executes arbitrary code. Calling it with untrusted user-supplied input will lead to security vulnerabilities.") (3.15.2, 2026-12-02) [official]; Astral, [suspicious-eval-usage (S307)](https://docs.astral.sh/ruff/rules/suspicious-eval-usage/), [exec-builtin (S102)](https://docs.astral.sh/ruff/rules/exec-builtin/) (0.17.6, 2026-12-02) [official].

---

### PY-21 — Never unpickle, unmarshal, YAML-load or extract untrusted data unsafely

**Since** all; `tarfile` defaults to the `data` filter from 3.14

**Detection signals**
- `pickle.load(s)`, `dill`, `shelve`, `joblib.load` on network, upload or cache data from other users: Ruff `S301`. `marshal.load(s)`: Ruff `S302`.
- `yaml.load(` without `SafeLoader`: Ruff `S506`.
- `tarfile.extractall()` without `filter=` on targets below 3.14: Ruff `S202`; `zipfile.extractall` on uploads.
- `xml.etree.ElementTree.parse`/`fromstring` on untrusted XML: Ruff `S314`, `S320`.

**Severity hint** High — unpickling executes arbitrary code; archive extraction can write outside the target directory; XML parsers can be abused for denial of service.

**Refactor direction** Use JSON or another data-only format for untrusted data; `yaml.safe_load`; `tar.extractall(dest, filter="data")`; `defusedxml` for untrusted XML.

**Counter-signals** Pickle files the same process wrote to a private location (local caches with exclusive permissions). Archives from trusted build artifacts. Python ≥ 3.14 tarfile calls already get the `data` filter by default.

**Sources** Python Software Foundation, [pickle](https://docs.python.org/3/library/pickle.html) ("The pickle module is not secure. Only unpickle data you trust."), [tarfile — Extraction filters](https://docs.python.org/3/library/tarfile.html#tarfile-extraction-filter), [XML security](https://docs.python.org/3/library/xml.html#xml-security) (3.15.2, 2026-12-02) [official]; Astral, [suspicious-pickle-usage (S301)](https://docs.astral.sh/ruff/rules/suspicious-pickle-usage/), [unsafe-yaml-load (S506)](https://docs.astral.sh/ruff/rules/unsafe-yaml-load/) (0.17.6, 2026-12-02) [official].

---

### PY-22 — Bind SQL parameters with placeholders

**Since** all

**Detection signals**
- `cursor.execute(f"... {x} ...")`, `"... %s ..." % x`, `.format(` or `+` building SQL: Ruff `S608`.
- ORM `text(...)`/`raw(...)` or `extra(where=...)` with interpolated strings.

**Severity hint** High — SQL injection.

**Refactor direction**

```python
# before
cur.execute(f"SELECT * FROM users WHERE name = '{name}'")
# after
cur.execute("SELECT * FROM users WHERE name = ?", (name,))
```

Identifiers (table/column names) cannot be bound: validate them against an allow-list.

**Counter-signals** Constant SQL with no interpolation. Interpolated identifiers checked against a fixed allow-list. Query builders (SQLAlchemy Core) that bind values.

**Sources** Python Software Foundation, [sqlite3 — How to use placeholders to bind values in SQL queries](https://docs.python.org/3/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries) (3.15.2, 2026-12-02) [official]; Astral, [hardcoded-sql-expression (S608)](https://docs.astral.sh/ruff/rules/hardcoded-sql-expression/) (0.17.6, 2026-12-02) [official].

---

### PY-23 — Use secure defaults for secrets, hashing, temp files and network calls

**Since** all; `usedforsecurity=` 3.9

**Detection signals**
- `random.*` generating tokens, passwords, nonces: Ruff `S311`.
- `hashlib.md5`/`sha1` for passwords or signatures: Ruff `S324`.
- `tempfile.mktemp(`: Ruff `S306`; hard-coded `/tmp/...` paths: Ruff `S108`.
- `requests.*(verify=False)`: Ruff `S501`; HTTP calls without `timeout=`: Ruff `S113`.
- Hard-coded credentials: Ruff `S105`, `S106`, `S107`. Binding to `0.0.0.0`: Ruff `S104`.
- `urllib.request.urlopen` on user-controlled URLs (allows `file://`): Ruff `S310`.

**Severity hint** High — predictable tokens, broken hashes, temp-file races, MITM and hung workers.

**Refactor direction** `secrets.token_urlsafe()`; `hashlib.sha256` or a password KDF (`hashlib.scrypt`); `tempfile.mkstemp`/`NamedTemporaryFile`/`TemporaryDirectory`; keep TLS verification on; always pass `timeout`; read secrets from the environment or a secret store.

**Counter-signals** `random` for simulations, sampling, jitter. MD5/SHA-1 for non-security checksums with `usedforsecurity=False`. Test fixtures with dummy credentials. `0.0.0.0` inside containers by design.

**Sources** Python Software Foundation, [random](https://docs.python.org/3/library/random.html) ("should not be used for security purposes"), [secrets](https://docs.python.org/3/library/secrets.html), [hashlib — usedforsecurity](https://docs.python.org/3/library/hashlib.html#hashlib-usedforsecurity), [tempfile.mktemp](https://docs.python.org/3/library/tempfile.html#tempfile.mktemp) (deprecated since 2.3) (3.15.2, 2026-12-02) [official]; Astral, [suspicious-non-cryptographic-random-usage (S311)](https://docs.astral.sh/ruff/rules/suspicious-non-cryptographic-random-usage/), [request-without-timeout (S113)](https://docs.astral.sh/ruff/rules/request-without-timeout/) (0.17.6, 2026-12-02) [official].

---

### PY-24 — Use timezone-aware datetimes

**Since** all; `datetime.utcnow()` deprecated 3.12

**Detection signals**
- `datetime.utcnow()`, `utcfromtimestamp()`: Ruff `DTZ003`, `DTZ004`.
- `datetime.now()` without `tz`: Ruff `DTZ005`; `datetime(...)` without `tzinfo`: Ruff `DTZ001`; `strptime` without `%z`: Ruff `DTZ007`.
- Comparing or subtracting naive and aware values (`TypeError: can't compare offset-naive and offset-aware datetimes`).

**Severity hint** Medium — naive values are interpreted in local time by many methods, producing off-by-hours bugs across hosts and DST.

**Refactor direction** `datetime.now(tz=UTC)` (`from datetime import UTC`, 3.11+; `timezone.utc` earlier); store and compare in UTC; convert at display time with `zoneinfo`.

**Counter-signals** Wall-clock values that are intentionally local (calendar UI, alarms) with a comment. `time.monotonic()` for durations is better than either.

**Sources** Python Software Foundation, [datetime — Aware and naive objects](https://docs.python.org/3/library/datetime.html#aware-and-naive-objects) and [datetime.utcnow](https://docs.python.org/3/library/datetime.html#datetime.datetime.utcnow) (3.15.2, 2026-12-02) [official]; Astral, [call-datetime-utcnow (DTZ003)](https://docs.astral.sh/ruff/rules/call-datetime-utcnow/), [call-datetime-now-without-tzinfo (DTZ005)](https://docs.astral.sh/ruff/rules/call-datetime-now-without-tzinfo/) (0.17.6, 2026-12-02) [official].

---

### PY-25 — Pass `encoding=` to text I/O on targets below 3.15

**Since** applies while `requires-python` < 3.15; 3.15 makes UTF-8 mode the default (PEP 686)

**Detection signals**
- `open(path)`, `Path.read_text()`, `Path.write_text()`, `io.TextIOWrapper(...)`, `subprocess.run(..., text=True)` without `encoding=`: Ruff `PLW1514` (preview).
- `EncodingWarning` under `python -X warn_default_encoding`.

**Severity hint** Low — the locale encoding differs across hosts (notably Windows), corrupting non-ASCII text.

**Refactor direction** `open(path, encoding="utf-8")`; `encoding="locale"` only when the locale is really intended.

**Counter-signals** Projects whose floor is 3.15 or later. Binary mode (`"rb"`, `"wb"`).

**Sources** Python Software Foundation, [io — Text encoding](https://docs.python.org/3/library/io.html#text-encoding) and [Opt-in EncodingWarning](https://docs.python.org/3/library/io.html#io-encoding-warning) (3.15.2, 2026-12-02) [official]; Inada Naoki, [PEP 686 – Make UTF-8 mode default](https://peps.python.org/pep-0686/) (2022) [official]; Python Software Foundation, [What's new in Python 3.15](https://docs.python.org/3/whatsnew/3.15.html) (2026-12-02) [official].

---

### PY-26 — Declare the public surface with `__all__` and leading underscores

**Since** all

**Detection signals**
- Packages whose `__init__.py` re-exports names without `__all__` or `import x as x` (type checkers then treat them as private in `py.typed` packages).
- `__all__` naming missing names: Ruff `F822`; non-string entries: Ruff `PLE0604`; unsorted: Ruff `RUF022` (style).
- Imports of `_private` names from another package: Ruff `SLF001` (attribute access); Pyright `reportPrivateUsage`.
- Library code without a `py.typed` marker while shipping annotations.

**Severity hint** Low — an implicit surface makes every helper public API and breaks re-exports for typed consumers.

**Refactor direction** List exported names in `__all__`; prefix internals with `_`; add `py.typed` to typed libraries.

**Counter-signals** Applications and scripts with no importers. Test modules. Internal packages consumed only inside the same repository.

**Sources** Guido van Rossum et al., [PEP 8](https://peps.python.org/pep-0008/#public-and-internal-interfaces) §Public and Internal Interfaces (2026-12-02) [official]; Python Software Foundation, [Modules — Importing * From a Package](https://docs.python.org/3/tutorial/modules.html#importing-from-a-package) (3.15.2, 2026-12-02) [official]; Astral, [undefined-export (F822)](https://docs.astral.sh/ruff/rules/undefined-export/) (0.17.6, 2026-12-02) [official].

---

### PY-27 — Keep imports and code live: no unused, commented-out or star imports

**Since** all

**Detection signals**
- Unused imports, variables, redefinitions: Ruff `F401`, `F841`, `F811`. Unused arguments: Ruff `ARG001`–`ARG005`.
- Commented-out code: Ruff `ERA001`.
- `from x import *`: Ruff `F403`, `F405`.
- Functions and classes never referenced: `vulture` at confidence ≥ 80.
- Typing-only imports evaluated at runtime in import-heavy modules: Ruff `TC001`–`TC003` (Low).

**Severity hint** Low — dead code misleads readers and widens the import graph; star imports hide where names come from.

**Refactor direction** Delete. Re-exports in `__init__.py` belong in `__all__` (PY-26), which also silences `F401` correctly.

**Counter-signals** Names used dynamically (entry points, plugin registries, `getattr`, framework hooks such as Django `apps.py`, pytest fixtures and `conftest.py`): grep for the name as a string before reporting a vulture hit. Side-effect imports with a comment. Arguments required by a callback signature.

**Sources** Astral, [unused-import (F401)](https://docs.astral.sh/ruff/rules/unused-import/), [commented-out-code (ERA001)](https://docs.astral.sh/ruff/rules/commented-out-code/), [undefined-local-with-import-star (F403)](https://docs.astral.sh/ruff/rules/undefined-local-with-import-star/) (0.17.6, 2026-12-02) [official]; Jendrik Seipp, [vulture README](https://github.com/jendrikseipp/vulture) (2.16, 2026-12-02) [maintainer].

---

### PY-28 — Use pytest idioms: narrow `raises`, split asserts, `tmp_path`

**Since** pytest 3.9+ (`tmp_path`); applies to projects using pytest

**Detection signals**
- `pytest.raises(Exception)` or `ValueError` with no `match=`: Ruff `PT011`; `pytest.raises` block with several statements: Ruff `PT012`; `self.assertRaises(Exception)`: Ruff `B017`.
- `assert a and b`: Ruff `PT018`. `self.assertEqual` in pytest-style tests: Ruff `PT009`.
- Tests writing to fixed paths, `/tmp`, or the working tree instead of `tmp_path`.
- Wrong parametrize shapes: Ruff `PT006`, `PT007`.

**Severity hint** Low — broad `raises` pass on the wrong error; composite asserts hide which condition failed; shared paths make tests order-dependent.

**Refactor direction** `with pytest.raises(ConfigError, match="port"):` around the one raising call; one condition per `assert`; use the `tmp_path` fixture.

**Counter-signals** `unittest`-based suites (follow `unittest` idioms there). Tests asserting a broad error on purpose, documented.

**Sources** pytest, [How to write and report assertions in tests](https://docs.pytest.org/en/stable/how-to/assert.html) and [How to use temporary directories and files in tests](https://docs.pytest.org/en/stable/how-to/tmp_path.html) (9.2.0, 2026-12-02) [official]; Astral, [pytest-raises-too-broad (PT011)](https://docs.astral.sh/ruff/rules/pytest-raises-too-broad/), [pytest-composite-assertion (PT018)](https://docs.astral.sh/ruff/rules/pytest-composite-assertion/) (0.17.6, 2026-12-02) [official].
