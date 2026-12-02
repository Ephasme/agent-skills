# Rust rules

Scope: rules an agent applies when writing, fixing or reviewing Rust on stable 1.100 with edition 2024 (older editions noted per rule): type-system discipline, error handling, `unsafe`, `Send`/`Sync` and async hazards (tokio where a runtime is named), public API design, Cargo dependency hygiene, injection-prone APIs, Rust-specific testing idioms, and allocation idioms that border on correctness. Generic design principles (naming, single responsibility, duplication, complexity) belong to other lenses. Lint ids are the current names in the Clippy lint list and the rustc lint listing; the group and default level are given because a lint in `restriction` or `pedantic` is off unless the project enables it.

## Contents

- [Version baseline](#version-baseline)
- [Rules](#rules)

## Version baseline

| Tool / language | Current stable | Verified against |
| --- | --- | --- |
| Rust (rustc, cargo, std) | 1.100.1 (1.100.0 shipped 2026-11-12; 1.100.1 on 2026-11-27) | [blog.rust-lang.org](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/), [release notes](https://doc.rust-lang.org/stable/releases.html) [official] |
| Edition | 2024 (stable since 1.85.0, 2025-02-20); no later edition published | [Edition Guide](https://doc.rust-lang.org/edition-guide/rust-2024/index.html) [official] |
| Clippy | ships with Rust 1.100 | [Clippy CHANGELOG, Rust 1.100](https://github.com/rust-lang/rust-clippy/blob/master/CHANGELOG.md), [lint list](https://rust-lang.github.io/rust-clippy/stable/index.html) [official] |
| rustfmt | ships with Rust 1.100 | [rustfmt](https://github.com/rust-lang/rustfmt) [official] |
| tokio | 1.54.1 (2026-10-21) | crates.io, [docs.rs/tokio](https://docs.rs/tokio/latest/tokio/) [maintainer] |
| cargo-llvm-cov | 0.9.2 (2026-11-20) | crates.io, [README](https://github.com/taiki-e/cargo-llvm-cov) [maintainer] |
| cargo-audit | 0.23.0 (2026-11-10) | crates.io, [rustsec/cargo-audit](https://github.com/rustsec/rustsec/tree/main/cargo-audit) [maintainer] |
| cargo-deny | 0.22.2 (2026-11-27) | crates.io, [book](https://embarkstudios.github.io/cargo-deny/) [maintainer] |
| cargo-machete | 0.10.1 (2026-11-16), stable toolchain | crates.io, [README](https://github.com/bnjbvr/cargo-machete) [maintainer] |
| cargo-udeps | 0.1.61 (2026-04-29), needs nightly to run | crates.io, [README](https://github.com/est31/cargo-udeps) [maintainer] |
| Miri | nightly component (`rustup +nightly component add miri`) | [README](https://github.com/rust-lang/miri) [official] |

Rust 1.100 changes that rules below rely on: `!` is nameable everywhere and `Infallible` is an alias of it; never-type fallback is `!` on every edition; Cargo reports unused dependencies (`cargo::unused_dependencies`, warn by default); `core::mem::DropGuard` and `std::mem::conjure_zst` are stable.

---

## Rules

### RS-01 — Make illegal states unrepresentable with enums and newtypes

**Since** all

**Detection signals**
- A struct with several `Option` fields or `bool` flags whose valid combinations are fewer than the product (e.g. `is_connected: bool` beside `socket: Option<TcpStream>`).
- Functions taking several `bool` or bare `Option` parameters: `clippy::fn_params_excessive_bools`, `clippy::struct_excessive_bools` (pedantic).
- Raw primitives standing for distinct domain units in public signatures: `fn transfer(from: u64, to: u64, amount: u64)`.
- `Option<Option<T>>`: `clippy::option_option` (pedantic).
- Runtime `assert!`/`if !self.ready { return Err(..) }` guarding a method that is only valid in one state.

**Severity hint** Medium — invalid combinations compile and surface as runtime bugs.

**Refactor direction** Replace flag clusters with an enum carrying per-state data; wrap units in newtypes; for multi-step protocols, use one type per state (type-state) so invalid calls do not compile.

```rust
// before
struct Conn { connected: bool, socket: Option<TcpStream> }
// after
enum Conn { Disconnected, Connected(TcpStream) }
```

**Counter-signals** Serde/FFI mirror structs that must match an external schema; flags that are genuinely independent; plain config structs with a builder.

**Sources** Rust API Guidelines, [C-NEWTYPE](https://rust-lang.github.io/api-guidelines/type-safety.html#c-newtype) and [C-CUSTOM-TYPE](https://rust-lang.github.io/api-guidelines/type-safety.html#c-custom-type) (accessed 2026-12-02) [official]; Apollo GraphQL, [Rust Best Practices ch. 7 Type State Pattern](https://github.com/apollographql/rust-best-practices/blob/main/book/chapter_07.md) (0727a45, 2026-10-14) [maintainer].

### RS-02 — Parse untrusted input into validated types at the boundary

**Since** all

**Detection signals**
- `String`/`&str`/`u64` fields re-validated in several functions (`if !is_valid_email(&s)` repeated).
- Public constructors `pub fn new(x) -> Self` that accept any value for a type with an invariant, or `pub` fields on such a type.
- Validation functions returning `bool` instead of a typed value.
- `serde` derive on a type with an invariant and no `#[serde(try_from = "...")]` or custom `Deserialize`: `clippy::unsafe_derive_deserialize` (pedantic) for types with `unsafe` methods.

**Severity hint** High at trust boundaries (network, files, CLI, FFI) — a missed check is a security or data-integrity bug; Medium inside the crate.

**Refactor direction** Give the type a private field and a fallible constructor via `TryFrom`/`FromStr`; downstream code takes the validated type and never re-checks.

```rust
pub struct Port(u16);
impl TryFrom<u16> for Port {
    type Error = PortError;
    fn try_from(v: u16) -> Result<Self, Self::Error> {
        if v == 0 { Err(PortError::Zero) } else { Ok(Port(v)) }
    }
}
```

**Counter-signals** Types with no invariant beyond their primitive; internal helpers whose callers already hold the validated type.

**Sources** Rust API Guidelines, [C-VALIDATE](https://rust-lang.github.io/api-guidelines/dependability.html#c-validate) and [C-STRUCT-PRIVATE](https://rust-lang.github.io/api-guidelines/future-proofing.html#c-struct-private) (accessed 2026-12-02) [official]; std, [`TryFrom`](https://doc.rust-lang.org/std/convert/trait.TryFrom.html) (1.100.1) [official].

### RS-03 — Do not panic on library or request paths

**Since** all

**Detection signals**
- `.unwrap()` / `.expect(..)` on `Result`/`Option` outside tests, examples, `build.rs` and `main` start-up: `clippy::unwrap_used`, `clippy::expect_used` (restriction).
- `panic!`, `todo!`, `unimplemented!`, `unreachable!` without an invariant comment: `clippy::panic`, `clippy::todo`, `clippy::unimplemented` (restriction).
- Indexing that can go out of bounds (`v[i]`, `&s[a..b]`) on data derived from input: `clippy::indexing_slicing`, `clippy::string_slice` (restriction).
- `unwrap` inside a function returning `Result`: `clippy::unwrap_in_result`, `clippy::panic_in_result_fn` (restriction).
- Integer division or `%` by an input-derived divisor.

**Severity hint** High — a panic in a library aborts the caller's thread or, with `panic = "abort"`, the process; in a server it is a remote crash.

**Refactor direction** Return an error with `?`, use `get()`/`checked_*`/`split_at_checked`, or restructure so the invariant is in the type (RS-01). Keep `expect` only for true invariants, with a message saying why it holds.

```rust
// before
let first = items[0];
// after
let first = items.first().ok_or(Error::Empty)?;
```

**Counter-signals** Tests and doc examples; `main` failing on bad start-up config; `expect("...")` stating an invariant the code establishes locally (e.g. a regex literal compiled once); `Mutex::lock().unwrap()` where propagating poison is the intended policy; `todo!` on a branch tracked in an issue in pre-release code.

**Sources** The Rust Programming Language, [To panic! or Not to panic!](https://doc.rust-lang.org/book/ch09-03-to-panic-or-not-to-panic.html#guidelines-for-error-handling) (1.100, accessed 2026-12-02) [official]; Clippy lint list, [unwrap_used](https://rust-lang.github.io/rust-clippy/stable/index.html#unwrap_used) (Rust 1.100) [official]; Apollo GraphQL, [ch. 4.1–4.2](https://github.com/apollographql/rust-best-practices/blob/main/book/chapter_04.md) (0727a45, 2026-10-14) [maintainer].

### RS-04 — Return typed errors that implement `std::error::Error` from libraries

**Since** all (`core::error::Error` since 1.81)

**Detection signals**
- Library `pub fn` returning `Result<_, String>`, `Result<_, &'static str>`, `Result<_, ()>` or `Box<dyn Error>`.
- `anyhow::Result`/`eyre::Result` in a library crate's public API.
- Error types missing `Debug`, `Display` or `Error`, or an error enum named `Error` that shadows std: `clippy::error_impl_error` (restriction).
- Large error types making every `Result` expensive: `clippy::result_large_err` (perf, warn).

**Severity hint** Medium — callers cannot match on failure causes or compose the error.

**Refactor direction** Define an error enum per crate or module boundary implementing `Error` (by hand or with `thiserror`), `Send + Sync + 'static`, with lowercase `Display` messages and `source()` pointing to the cause. Reserve `anyhow`-style erased errors for binaries.

**Counter-signals** Binaries and test helpers; private functions whose errors are converted before crossing the API; `Box<dyn Error + Send + Sync>` in a plugin interface that truly must erase.

**Sources** Rust API Guidelines, [C-GOOD-ERR](https://rust-lang.github.io/api-guidelines/interoperability.html#c-good-err) (accessed 2026-12-02) [official]; std, [`Error`](https://doc.rust-lang.org/std/error/trait.Error.html) (1.100.1) [official]; Apollo GraphQL, [ch. 4.3–4.4](https://github.com/apollographql/rust-best-practices/blob/main/book/chapter_04.md) (0727a45, 2026-10-14) [maintainer].

### RS-05 — Propagate errors with `?` and keep the source chain

**Since** all

**Detection signals**
- `match r { Ok(v) => v, Err(e) => return Err(e.into()) }`: `clippy::question_mark` (style, warn).
- `.map_err(|_| MyError::Io)` dropping the original error: `clippy::map_err_ignore` (restriction).
- `.map_err(|e| e.to_string())` or `format!("{e}")` flattening a typed error into a string.
- `Err(e)?` instead of `return Err(e)`: `clippy::try_err` (restriction).
- An error variant that both prints its cause in `Display` and returns it from `source()` (cause printed twice in reports).

**Severity hint** Medium — lost causes make failures undiagnosable.

**Refactor direction** Use `?` with a `From` impl or a variant that stores the source (`#[source]`/`#[from]`); add context with a variant field, not by stringifying.

**Counter-signals** Deliberately hiding an internal error at a security boundary (e.g. auth failures); converting to a stable public error code at an API edge.

**Sources** The Rust Programming Language, [the `?` operator](https://doc.rust-lang.org/book/ch09-02-recoverable-errors-with-result.html#a-shortcut-for-propagating-errors-the--operator) [official]; std, [`Error::source`](https://doc.rust-lang.org/std/error/trait.Error.html#method.source) (1.100.1) [official]; Apollo GraphQL, [ch. 4.5](https://github.com/apollographql/rust-best-practices/blob/main/book/chapter_04.md) (0727a45, 2026-10-14) [maintainer].

### RS-06 — Never silently discard a `Result`, `#[must_use]` value or future

**Since** all

**Detection signals**
- rustc `unused_must_use` (warn by default) suppressed or allowed; `let _ = fallible();` on a `Result`: `clippy::let_underscore_must_use`, `clippy::let_underscore_untyped` (restriction).
- `.ok();` used only to drop an error: `clippy::unused_result_ok` (restriction).
- `let _ = async_fn();` or a future never awaited: `clippy::let_underscore_future` (suspicious, warn).
- `let _ = guard;` on a lock or `DropGuard` (drops immediately): rustc `let_underscore_drop` (allow), `let_underscore_lock` (deny).
- Pure public functions returning a value without `#[must_use]`: `clippy::must_use_candidate` (pedantic).

**Severity hint** High — swallowed I/O or write errors lose data silently; an unawaited future never runs.

**Refactor direction** Propagate with `?`, handle explicitly, or, when ignoring is correct, write `let _: Result<_, _> = ...;` with a comment stating why. Await or spawn futures.

**Counter-signals** Best-effort cleanup in `Drop` or shutdown paths (e.g. ignoring a send to a closed channel) with a comment; `let _ = writeln!(stderr, ..)` in a last-resort error reporter.

**Sources** std, [Results must be used](https://doc.rust-lang.org/std/result/index.html#results-must-be-used) (1.100.1) [official]; Rust Reference, [`must_use`](https://doc.rust-lang.org/reference/attributes/diagnostics.html#the-must_use-attribute) [official]; rustc lints, [unused_must_use](https://doc.rust-lang.org/rustc/lints/listing/warn-by-default.html#unused-must-use) [official].

### RS-07 — Match exhaustively on your own enums; no wildcard arm that hides new variants

**Since** all

**Detection signals**
- `_ =>` arm in a `match` over an enum defined in the same crate or workspace: `clippy::wildcard_enum_match_arm` (restriction), `clippy::match_wildcard_for_single_variants` (pedantic).
- `if let`/`matches!` chains standing in for a match that should consider every variant.
- On a foreign `#[non_exhaustive]` enum, missing named variants behind the required `_`: rustc `non_exhaustive_omitted_patterns` (allow).

**Severity hint** Medium — adding a variant compiles and silently takes the wrong branch.

**Refactor direction** List every variant; group with `A | B =>`. Keep `_` only where a default is truly correct for any future variant.

**Counter-signals** `#[non_exhaustive]` foreign enums (wildcard required); enums with many variants where only one is special and the default is stable by design (comment it); matching on integers or strings.

**Sources** Rust Reference, [match expressions](https://doc.rust-lang.org/reference/expressions/match-expr.html) and [`non_exhaustive`](https://doc.rust-lang.org/reference/attributes/type_system.html#the-non_exhaustive-attribute) [official]; Clippy lint list, [wildcard_enum_match_arm](https://rust-lang.github.io/rust-clippy/stable/index.html#wildcard_enum_match_arm) (Rust 1.100) [official].

### RS-08 — Keep growable public types extensible with `#[non_exhaustive]` or private fields

**Since** 1.40 (`#[non_exhaustive]`)

**Detection signals**
- Public error enums, option structs or event enums in a published library without `#[non_exhaustive]`: `clippy::exhaustive_enums`, `clippy::exhaustive_structs` (restriction).
- A hidden `__NonExhaustive` variant or private `()` field: `clippy::manual_non_exhaustive` (style, warn).
- Public traits not meant for downstream impls without a sealing supertrait.
- Struct with some `pub` and some private fields: `clippy::partial_pub_fields` (restriction).

**Severity hint** Medium — adding a variant or field later is a semver-breaking change.

**Refactor direction** Add `#[non_exhaustive]` to enums and structs expected to grow (before 1.0 or in a major bump), or make fields private with accessors; seal traits with a private supertrait.

**Counter-signals** Binaries and private crates; enums that are closed by definition (`Ordering`, protocol versions frozen by a spec); plain data structs that callers construct with literal syntax on purpose.

**Sources** Rust API Guidelines, [C-STRUCT-PRIVATE](https://rust-lang.github.io/api-guidelines/future-proofing.html#c-struct-private) and [C-SEALED](https://rust-lang.github.io/api-guidelines/future-proofing.html#c-sealed) (accessed 2026-12-02) [official]; Rust Reference, [`non_exhaustive`](https://doc.rust-lang.org/reference/attributes/type_system.html#the-non_exhaustive-attribute) [official].

### RS-09 — Convert numbers with `From`/`TryFrom`, not lossy `as`; make overflow explicit

**Since** all

**Detection signals**
- `as` between integer types or float-to-int: `clippy::cast_possible_truncation`, `clippy::cast_sign_loss`, `clippy::cast_possible_wrap` (pedantic), `clippy::as_conversions` (restriction); lossless `as` where `From` exists: `clippy::cast_lossless` (pedantic).
- Arithmetic on input-derived values with `+ - *` and no checked/saturating/wrapping form: `clippy::arithmetic_side_effects` (restriction).
- Length/offset math in `unsafe` or allocation-size code.

**Severity hint** High in size, index, money or security-relevant math (overflow panics in debug and wraps silently in release by default); Low elsewhere.

**Refactor direction** `u32::try_from(x)?`, `u64::from(x)`, `checked_add(..).ok_or(..)?`, `saturating_sub`, or `Wrapping<T>` when wrap is intended.

```rust
// before
let len = header.len as usize * 4;
// after
let len = usize::try_from(header.len)?.checked_mul(4).ok_or(Error::TooLarge)?;
```

**Counter-signals** Wrapping hash or checksum arithmetic; `as` from a value bounded on the previous line; projects that set `overflow-checks = true` in release and accept the panic.

**Sources** Rust Reference, [overflow](https://doc.rust-lang.org/reference/expressions/operator-expr.html#overflow) and [numeric cast](https://doc.rust-lang.org/reference/expressions/operator-expr.html#numeric-cast) [official]; std, [`checked_add`](https://doc.rust-lang.org/std/primitive.i32.html#method.checked_add) (1.100.1) [official]; Clippy lint list, [cast_possible_truncation](https://rust-lang.github.io/rust-clippy/stable/index.html#cast_possible_truncation) (Rust 1.100) [official].

### RS-10 — Justify every `unsafe` block with a `// SAFETY:` comment

**Since** all

**Detection signals**
- `unsafe {` or `unsafe impl` with no `// SAFETY:` comment directly above: `clippy::undocumented_unsafe_blocks` (restriction).
- `pub unsafe fn` or `pub unsafe trait` without a `# Safety` doc section: `clippy::missing_safety_doc` (style, warn).
- `// SAFETY:` comment on code with no unsafe operation: `clippy::unnecessary_safety_comment` (restriction).
- Safe `pub fn` dereferencing a raw pointer argument: `clippy::not_unsafe_ptr_arg_deref` (correctness, deny).

**Severity hint** High — unreviewable `unsafe` is where memory-safety bugs live; a safe function wrapping unchecked UB is unsound.

**Refactor direction** State which preconditions of each unsafe operation hold and why; document the caller's obligations under `# Safety`; mark functions `unsafe` when the caller must uphold them.

```rust
// SAFETY: `idx < self.len` was checked above and `self.ptr` is valid for `self.len` reads.
let x = unsafe { *self.ptr.add(idx) };
```

**Counter-signals** Generated bindings (bindgen) excluded from review; a module-level comment covering a tight group of identical FFI calls.

**Sources** std, [keyword `unsafe`](https://doc.rust-lang.org/std/keyword.unsafe.html) (1.100.1) [official]; The Rustonomicon, [Working with Unsafe](https://doc.rust-lang.org/nomicon/working-with-unsafe.html) [official]; Rust API Guidelines, [C-FAILURE](https://rust-lang.github.io/api-guidelines/documentation.html#c-failure) [official].

### RS-11 — Keep `unsafe` blocks minimal and explicit, including inside `unsafe fn`

**Since** edition 2024 makes `unsafe_op_in_unsafe_fn` warn by default and requires `unsafe extern` blocks and `unsafe(...)` on `no_mangle`/`export_name`/`link_section`

**Detection signals**
- Unsafe operations in an `unsafe fn` body without an inner `unsafe {}`: rustc `unsafe_op_in_unsafe_fn`.
- One `unsafe` block wrapping many statements or several unsafe operations: `clippy::multiple_unsafe_ops_per_block` (restriction).
- `extern "C" {` without `unsafe`, or `#[no_mangle]`/`#[export_name]`/`#[link_section]` without `unsafe(...)`: hard errors in edition 2024; on older editions the migration lints `missing_unsafe_on_extern` and `unsafe_attr_outside_unsafe` (allow) flag them.
- `static mut` with `&`/`&mut` references taken: rustc `static_mut_refs` (warn by default; deny by default in edition 2024).

**Severity hint** Medium — wide unsafe scopes hide which operation carries the obligation.

**Refactor direction** One unsafe operation per block, each with its SAFETY comment; replace `static mut` with atomics, `Mutex`, `OnceLock` or `LazyLock`; wrap unsafe internals in a small safe abstraction.

**Counter-signals** Crates pinned to an older edition (report as migration debt, Low); tight FFI shims where splitting adds no clarity.

**Sources** Edition Guide, [unsafe_op_in_unsafe_fn warning](https://doc.rust-lang.org/edition-guide/rust-2024/unsafe-op-in-unsafe-fn.html), [unsafe extern blocks](https://doc.rust-lang.org/edition-guide/rust-2024/unsafe-extern.html), [unsafe attributes](https://doc.rust-lang.org/edition-guide/rust-2024/unsafe-attributes.html), [static mut references](https://doc.rust-lang.org/edition-guide/rust-2024/static-mut-references.html) [official].

### RS-12 — Do not use APIs that are undefined behavior by construction; run Miri

**Since** all

**Detection signals**
- `mem::uninitialized()`, `MaybeUninit::uninit().assume_init()`: `clippy::uninit_assumed_init` (correctness, deny); `Vec::with_capacity` + `set_len`: `clippy::uninit_vec` (correctness, deny).
- `transmute` between types without a defined layout, or of collections: `clippy::transmute_undefined_repr` (nursery), `clippy::unsound_collection_transmute` (correctness, deny); pointer casts with stricter alignment: `clippy::cast_ptr_alignment` (pedantic).
- `fn f(&self) -> &mut T`: `clippy::mut_from_ref` (correctness, deny).
- `&mut` aliasing through raw pointers, reading padding, or creating a ZST by `transmute(())` (use `std::mem::conjure_zst` since 1.100).
- Any `unsafe` without a Miri run in CI.

**Severity hint** High — undefined behavior invalidates the whole program, not just the line.

**Refactor direction** Use `MaybeUninit` writes then `assume_init` only after full initialization; `bytemuck`-style checked casts or `from_ne_bytes`; add `cargo +nightly miri test` to CI for crates with `unsafe`.

**Counter-signals** Lints fired inside a well-audited dependency's macro expansion; FFI code Miri cannot execute (state it as "did not run").

**Sources** Rust Reference, [Behavior considered undefined](https://doc.rust-lang.org/reference/behavior-considered-undefined.html) [official]; std, [`MaybeUninit`](https://doc.rust-lang.org/std/mem/union.MaybeUninit.html) and [`transmute`](https://doc.rust-lang.org/std/mem/fn.transmute.html) (1.100.1) [official]; [Unsafe Code Guidelines](https://rust-lang.github.io/unsafe-code-guidelines/) [official]; [Miri README](https://github.com/rust-lang/miri) [official].

### RS-13 — Justify every manual `Send`/`Sync` impl; keep public types `Send + Sync` where possible

**Since** all

**Detection signals**
- `unsafe impl Send for` / `unsafe impl Sync for` without a SAFETY argument, or on a type holding `Rc`, `RefCell`, `Cell` or raw pointers to shared data: `clippy::non_send_fields_in_send_ty` (nursery).
- `Arc<T>` where `T` is not `Send + Sync`: `clippy::arc_with_non_send_sync` (suspicious, warn); `Rc<Mutex<T>>`: `clippy::rc_mutex` (restriction).
- Public async fns whose futures are not `Send` (holding `Rc` or a `RefCell` borrow across `.await`): `clippy::future_not_send` (nursery).
- Public types that are accidentally `!Send` due to an internal `Rc` (check with a `const _: fn() = || { fn assert<T: Send + Sync>() {} assert::<MyType>(); };` test).

**Severity hint** High for a wrong `unsafe impl` (data race, UB); Low for a missing `Send` bound on a public type.

**Refactor direction** Remove the manual impl and use thread-safe members (`Arc`, `Mutex`, atomics); if the impl stays, document the synchronization that makes it sound. Add compile-time `Send + Sync` assertions for public types.

**Counter-signals** Types that are deliberately thread-local (GUI handles, `!Send` runtime tokens); single-threaded runtimes (`LocalSet`, `current_thread`) by design.

**Sources** The Rustonomicon, [Send and Sync](https://doc.rust-lang.org/nomicon/send-and-sync.html) [official]; std, [`Send`](https://doc.rust-lang.org/std/marker/trait.Send.html) (1.100.1) [official]; Rust API Guidelines, [C-SEND-SYNC](https://rust-lang.github.io/api-guidelines/interoperability.html#c-send-sync) [official].

### RS-14 — Do not hold a sync lock guard or `RefCell` borrow across `.await`

**Since** all (async/await since 1.39)

**Detection signals**
- `std::sync::MutexGuard`/`RwLock*Guard` or `parking_lot` guards alive at an `.await`: `clippy::await_holding_lock` (suspicious, warn).
- `RefCell` `Ref`/`RefMut` alive at an `.await`: `clippy::await_holding_refcell_ref` (suspicious, warn).
- A guard bound to a variable at the top of an async fn that later awaits; a temporary guard in a `match` scrutinee: `clippy::significant_drop_in_scrutinee` (nursery).
- Compiler error "future cannot be sent between threads safely" mentioning `MutexGuard`.

**Severity hint** High — deadlocks the runtime worker or panics on `BorrowMutError`.

**Refactor direction** Scope the guard in a block that ends before the `.await`, copy out what you need, or switch to `tokio::sync::Mutex` when the lock must span an await.

```rust
// before
let mut g = state.lock().unwrap();
g.count += 1;
send(g.count).await;
// after
let count = { let mut g = state.lock().unwrap(); g.count += 1; g.count };
send(count).await;
```

**Counter-signals** Guards explicitly `drop(g)`-ed before the await (known Clippy false positive); `tokio::sync` guards (designed to be held across await).

**Sources** Clippy lint list, [await_holding_lock](https://rust-lang.github.io/rust-clippy/stable/index.html#await_holding_lock) (Rust 1.100) [official]; tokio, [Which kind of mutex should you use?](https://docs.rs/tokio/latest/tokio/sync/struct.Mutex.html#which-kind-of-mutex-should-you-use) (1.54.1) [maintainer]; tokio tutorial, [Shared state](https://tokio.rs/tokio/tutorial/shared-state) [maintainer].

### RS-15 — Do not block the async runtime

**Since** all

**Detection signals**
- Inside `async fn` or `async` blocks: `std::thread::sleep`, `std::fs::*`, `std::net::*` blocking calls, `reqwest::blocking`, `Mutex::lock` on a contended std mutex, CPU-heavy loops (hashing, compression, parsing large inputs) with no yield.
- `block_on` called from inside a runtime context.
- `async fn` with no `.await`: `clippy::unused_async` (pedantic) — often a blocking body hidden behind `async`.
- Very large futures moved by value: `clippy::large_futures` (pedantic).

**Severity hint** High on servers — one blocked worker stalls every task scheduled on it.

**Refactor direction** Use the runtime's async equivalents (`tokio::time::sleep`, `tokio::fs`); move blocking or CPU-bound work to `tokio::task::spawn_blocking` (or a dedicated thread pool) and await its handle.

**Counter-signals** Short, bounded work (microseconds); `current_thread` runtimes in CLIs where nothing else is scheduled; code already inside `spawn_blocking`.

**Sources** tokio, [Blocking and yielding](https://docs.rs/tokio/latest/tokio/task/index.html#blocking-and-yielding) and [`spawn_blocking`](https://docs.rs/tokio/latest/tokio/task/fn.spawn_blocking.html) (1.54.1) [maintainer].

### RS-16 — Own every spawned task; use only cancellation-safe futures in `select!` loops

**Since** all

**Detection signals**
- `tokio::spawn(..)` whose `JoinHandle` is dropped, so panics and errors go unobserved and the task outlives its owner.
- `tokio::select!` in a loop over futures that are not cancellation safe (e.g. `read_exact`, `read_to_end`, a partially-completed custom future), losing data when another branch wins.
- Background tasks with no shutdown signal (`CancellationToken`, channel close).
- `std::process::Child` spawned and never waited: `clippy::zombie_processes` (suspicious, warn).

**Severity hint** Medium — lost errors and data, leaked tasks at shutdown.

**Refactor direction** Keep handles in a `JoinSet` (or await them) and handle their `JoinError`; pin a future outside the loop or use cancellation-safe methods named in the docs; pass a shutdown signal into each task.

**Counter-signals** Fire-and-forget tasks that log their own errors and are documented as detached; `select!` branches using methods the tokio docs list as cancellation safe (`mpsc::Receiver::recv`, `TcpListener::accept`).

**Sources** tokio, [`select!` cancellation safety](https://docs.rs/tokio/latest/tokio/macro.select.html#cancellation-safety), [`JoinHandle`](https://docs.rs/tokio/latest/tokio/task/struct.JoinHandle.html), [`JoinSet`](https://docs.rs/tokio/latest/tokio/task/struct.JoinSet.html) (1.54.1) [maintainer].

### RS-17 — Document `# Errors`, `# Panics` and `# Safety` on public items

**Since** all

**Detection signals**
- `pub fn` returning `Result` without `# Errors`: `clippy::missing_errors_doc` (pedantic).
- `pub fn` that can panic without `# Panics`: `clippy::missing_panics_doc` (pedantic).
- `pub unsafe fn` without `# Safety`: `clippy::missing_safety_doc` (style, warn).
- Undocumented public items: rustc `missing_docs` (allow); broken links: `rustdoc::broken_intra_doc_links` (warn).

**Severity hint** Medium on published library crates; Low on internal crates.

**Refactor direction** Add the sections, each naming the conditions, with intra-doc links to the error variants.

**Counter-signals** Binaries and `publish = false` internal crates; functions whose only error is a re-exported dependency error documented at the type.

**Sources** Rust API Guidelines, [C-FAILURE](https://rust-lang.github.io/api-guidelines/documentation.html#c-failure) (accessed 2026-12-02) [official]; rustdoc book, [What to include](https://doc.rust-lang.org/rustdoc/write-documentation/what-to-include.html) and [lints](https://doc.rust-lang.org/rustdoc/lints.html) [official].

### RS-18 — Implement the common traits on public types; implement `From`, not `Into`

**Since** all (since 1.41 the orphan rules accept `impl<T> From<Local> for Vec<T>`, so `Into` impls are no longer needed for such targets)

**Detection signals**
- Public types missing `Debug` (rustc `missing_debug_implementations`, allow), or missing `Clone`, `PartialEq`, `Eq`, `Hash`, `Default` where they would be valid: `clippy::derive_partial_eq_without_eq` (nursery), `clippy::new_without_default` (style, warn).
- `impl Into<X> for Y`: `clippy::from_over_into` (style, warn).
- Manual `Hash` with derived `PartialEq` or the reverse: `clippy::derived_hash_with_manual_eq` (correctness, deny).
- Manual `Debug` skipping fields silently: `clippy::missing_fields_in_debug` (pedantic).
- Inherent methods named like std traits (`fn from_str`, `fn add`): `clippy::should_implement_trait` (style, warn).

**Severity hint** Low — downstream users cannot store, compare or debug the type; High only for the `Hash`/`Eq` mismatch.

**Refactor direction** Derive the traits the type can soundly support; implement `From`/`TryFrom`/`FromStr` instead of ad-hoc constructors.

**Counter-signals** Types holding secrets (no `Debug`, or a redacting impl); types where equality is not meaningful (handles, closures); omitting `Clone`/`Copy` deliberately to enforce single ownership.

**Sources** Rust API Guidelines, [C-COMMON-TRAITS](https://rust-lang.github.io/api-guidelines/interoperability.html#c-common-traits), [C-CONV-TRAITS](https://rust-lang.github.io/api-guidelines/interoperability.html#c-conv-traits), [C-DEBUG](https://rust-lang.github.io/api-guidelines/debuggability.html#c-debug) [official]; std, [`From`](https://doc.rust-lang.org/std/convert/trait.From.html) (1.100.1) [official].

### RS-19 — Follow conversion and method naming (`as_`/`to_`/`into_`, std trait names)

**Since** all

**Detection signals**
- `fn to_x(self)` that consumes, `fn into_x(&self)`, `fn as_x(&self)` that allocates: `clippy::wrong_self_convention` (style, warn).
- Getters prefixed `get_` for plain field access (API Guidelines C-GETTER).
- Feature names with `use-`/`with-` placeholders (C-FEATURE).

**Severity hint** Low — misleads callers about cost and ownership.

**Refactor direction** `as_` = free borrow-to-borrow, `to_` = expensive or owned result from a borrow, `into_` = consumes `self`; rename getters to the field name.

**Counter-signals** Names fixed by an external spec or trait; semver-frozen public APIs (report, do not rename without a major bump).

**Sources** Rust API Guidelines, [C-CONV](https://rust-lang.github.io/api-guidelines/naming.html#c-conv), [C-GETTER](https://rust-lang.github.io/api-guidelines/naming.html#c-getter), [C-FEATURE](https://rust-lang.github.io/api-guidelines/naming.html#c-feature) (accessed 2026-12-02) [official].

### RS-20 — Take borrowed or generic inputs; let the caller decide ownership

**Since** all

**Detection signals**
- Parameters `&String`, `&Vec<T>`, `&PathBuf`, `&Box<T>`: `clippy::ptr_arg` (style, warn).
- Owned parameters only read: `clippy::needless_pass_by_value` (pedantic).
- `&Option<T>` parameters: `clippy::ref_option` (pedantic).
- Functions cloning an argument internally that the caller could have moved in.
- `Box<Vec<T>>`/`Vec<Box<T>>` for sized `T`: `clippy::box_collection` (perf, warn), `clippy::vec_box` (complexity, warn).

**Severity hint** Low — forces needless allocation or copies on callers.

**Refactor direction** Accept `&str`, `&[T]`, `&Path`, `impl AsRef<Path>`, `impl IntoIterator<Item = T>`, or take ownership when the function stores the value.

**Counter-signals** Trait method signatures fixed by a trait; FFI; generic parameters that would bloat compile time in a hot generic API.

**Sources** Rust API Guidelines, [C-CALLER-CONTROL](https://rust-lang.github.io/api-guidelines/flexibility.html#c-caller-control) and [C-GENERIC](https://rust-lang.github.io/api-guidelines/flexibility.html#c-generic) [official]; Clippy lint list, [ptr_arg](https://rust-lang.github.io/rust-clippy/stable/index.html#ptr_arg) (Rust 1.100) [official].

### RS-21 — Silence a lint only with a scoped `#[expect(lint, reason = "...")]`

**Since** 1.81 (`#[expect]` and `reason`)

**Detection signals**
- Crate-level `#![allow(clippy::...)]`, `#![allow(warnings)]`, `#![allow(dead_code)]` in `lib.rs`/`main.rs`.
- `#[allow(...)]` without `reason`: `clippy::allow_attributes_without_reason`; `#[allow]` where `#[expect]` would detect staleness: `clippy::allow_attributes` (restriction).
- Enabling the whole `restriction` group: `clippy::blanket_clippy_restriction_lints` (suspicious, warn).
- Lints lowered in `[lints]` or `RUSTFLAGS` in the same change that adds the code they would flag.

**Severity hint** Medium — blanket allows hide new defects; this is the one rule where the allow itself is the finding.

**Refactor direction** Fix the code; if the lint is wrong for this spot, put `#[expect(clippy::lint, reason = "why")]` on the smallest item.

```rust
#[expect(clippy::cast_possible_truncation, reason = "len is bounded by MAX_FRAME (u16)")]
let n = len as u16;
```

**Counter-signals** Project-wide allows set in `[lints]` with a documented policy; generated code modules; MSRV below 1.81 (then `#[allow]` with a comment).

**Sources** Rust Reference, [lint check attributes](https://doc.rust-lang.org/reference/attributes/diagnostics.html#lint-check-attributes) and [`expect`](https://doc.rust-lang.org/reference/attributes/diagnostics.html#the-expect-attribute) [official]; Rust 1.81.0 release notes, [releases](https://doc.rust-lang.org/stable/releases.html) (2024-09-05) [official]; Apollo GraphQL, [ch. 2.4 Fix warnings, don't silence them](https://github.com/apollographql/rust-best-practices/blob/main/book/chapter_02.md) (0727a45, 2026-10-14) [maintainer].

### RS-22 — Keep Cargo features additive and dependencies declared, used and pinned to a range

**Since** all; `cargo::unused_dependencies` since Cargo 1.100

**Detection signals**
- Features that remove functionality or are mutually exclusive (`compile_error!` on two features), `#[cfg(not(feature = ".."))]` changing public API: Cargo book "mutually exclusive features".
- `*` version requirements: `clippy::wildcard_dependencies` (cargo group, allow).
- Dependencies declared but unused: Cargo warning `unused_dependencies`, `cargo machete`, `cargo +nightly udeps`; rustc `unused_crate_dependencies` (allow; false positives with multiple targets).
- Several versions of one crate in `Cargo.lock`: `clippy::multiple_crate_versions` (cargo group), `cargo deny check bans`.
- Missing `rust-version` on a published library, or code using APIs newer than it.

**Severity hint** Medium — non-additive features break under feature unification in a workspace; unused deps enlarge attack surface and build time.

**Refactor direction** Make each feature add code only; remove unused dependencies; use caret requirements; declare `rust-version` and check with the MSRV toolchain in CI.

**Counter-signals** Dependencies used only by a `cfg(target_os)` or a specific binary (check every target before reporting); proc-macro or `links` crates flagged by cargo-machete heuristics (configure `ignored`); duplicate versions forced by upstream.

**Sources** Cargo book, [feature unification](https://doc.rust-lang.org/cargo/reference/features.html#feature-unification), [mutually exclusive features](https://doc.rust-lang.org/cargo/reference/features.html#mutually-exclusive-features), [lints: unused_dependencies](https://doc.rust-lang.org/cargo/reference/lints.html#unused_dependencies), [rust-version](https://doc.rust-lang.org/cargo/reference/rust-version.html) (1.100) [official]; Rust 1.100.0 announcement, [Reporting unused dependencies](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) (2026-11-12) [official].

### RS-23 — Ship no dependency with an open RustSec advisory

**Since** all

**Detection signals**
- `cargo audit` reports a vulnerability, unmaintained or yanked crate in `Cargo.lock`.
- `cargo deny check advisories` fails; `cargo deny check sources` reports a git or unknown registry source.
- `.cargo/audit.toml` or `deny.toml` `ignore` entries without a reason or expiry.

**Severity hint** High for vulnerabilities reachable from the crate's code; Medium for unmaintained or yanked.

**Refactor direction** `cargo update -p <crate> --precise <fixed>` within semver, or bump the requirement; if no fix exists, document the ignore with the advisory id and why it is not reachable. Since Cargo 1.100, consider `[registry] global-min-publish-age` to delay brand-new releases.

**Counter-signals** Advisory on a feature or platform not compiled in (verify with `cargo tree -e features -i <crate>`); dev-only dependency with no runtime exposure (lower to Low).

**Sources** [RustSec Advisory Database](https://rustsec.org/) [maintainer]; [cargo-audit](https://github.com/rustsec/rustsec/tree/main/cargo-audit) (0.23.0) [maintainer]; [cargo-deny book](https://embarkstudios.github.io/cargo-deny/) (0.22.2) [maintainer]; Rust 1.100.0 announcement, [Cargo min-publish-age](https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/) (2026-11-12) [official].

### RS-24 — Never pass untrusted input through a shell or into SQL text

**Since** all

**Detection signals**
- `Command::new("sh").arg("-c").arg(format!(..))`, `Command::new("cmd").args(["/C", ..])` with interpolated input.
- `Command::new(user_input)` or arguments containing spaces meant as several args: `clippy::suspicious_command_arg_space` (suspicious, warn).
- `format!`/`push_str` building SQL passed to `query`, `execute`, `sql_query`, `raw_sql`.
- Paths joined from input without canonicalization and prefix check before file access.

**Severity hint** High — command or SQL injection.

**Refactor direction** Call the program directly with `.arg()` per argument (no shell); use the driver's bind parameters (`query("... WHERE id = $1").bind(id)`); validate paths against an allowed root.

**Counter-signals** Fully constant command strings; SQL built only from compile-time identifiers chosen from an allowlist; build scripts operating on trusted inputs.

**Sources** std, [`Command`](https://doc.rust-lang.org/std/process/struct.Command.html) and [`Command::arg`](https://doc.rust-lang.org/std/process/struct.Command.html#method.arg) (1.100.1, notes on shell and `cmd.exe` argument handling) [official]; sqlx, [`query`: Use Query Parameters (Prevents SQL Injection)](https://docs.rs/sqlx/latest/sqlx/fn.query.html#dynamic-input-use-query-parameters-prevents-sql-injection) (0.9.1) [maintainer].

### RS-25 — Keep `dbg!`, `println!` and `eprintln!` out of library code

**Since** all

**Detection signals**
- `dbg!(` anywhere outside tests: `clippy::dbg_macro` (restriction).
- `println!`/`print!`/`eprintln!` in a library crate: `clippy::print_stdout`, `clippy::print_stderr` (restriction).

**Severity hint** Low — pollutes callers' output and bypasses their logging; `dbg!` left in is a leftover.

**Refactor direction** Use the project's logging facade (`log`/`tracing`) or return the data to the caller.

**Counter-signals** Binaries and CLI output; examples; tests.

**Sources** std, [`dbg!`](https://doc.rust-lang.org/std/macro.dbg.html) (1.100.1) [official]; Clippy lint list, [dbg_macro](https://rust-lang.github.io/rust-clippy/stable/index.html#dbg_macro), [print_stdout](https://rust-lang.github.io/rust-clippy/stable/index.html#print_stdout) (Rust 1.100) [official].

### RS-26 — Give public items compiling doc examples; test error paths

**Since** all

**Detection signals**
- Public functions and types without an `# Examples` section (API Guidelines C-EXAMPLE); crate root without `//!` docs.
- Doc examples using `.unwrap()` instead of `?` with a hidden `fn main() -> Result` (C-QUESTION-MARK).
- Doc blocks marked `ignore` or `no_run` without reason.
- Unit tests that only exercise the `Ok` path of functions returning `Result`; parsers and serializers without property tests (`proptest`, `quickcheck`) or round-trip tests.

**Severity hint** Low — doc examples are the API's executable contract; untested error paths regress silently.

**Refactor direction** Add a doc example run by `cargo test --doc`; assert on specific error variants (`assert!(matches!(r, Err(Error::Empty)))`); add a round-trip property test for parse/serialize pairs.

**Counter-signals** Internal crates; examples needing network or hardware (`no_run` with a comment).

**Sources** Rust API Guidelines, [C-EXAMPLE](https://rust-lang.github.io/api-guidelines/documentation.html#c-example) and [C-QUESTION-MARK](https://rust-lang.github.io/api-guidelines/documentation.html#c-question-mark) [official]; rustdoc book, [Documentation tests](https://doc.rust-lang.org/rustdoc/write-documentation/documentation-tests.html) [official]; Apollo GraphQL, [ch. 4.6 and ch. 5](https://github.com/apollographql/rust-best-practices/blob/main/book/chapter_05.md) (0727a45, 2026-10-14) [maintainer].

### RS-27 — Avoid needless clones and allocations on hot paths

**Since** all

**Detection signals**
- `.clone()` of a value not used afterwards: `clippy::redundant_clone` (nursery); `.to_owned()`/`.to_string()` where a borrow suffices: `clippy::unnecessary_to_owned` (perf, warn), `clippy::implicit_clone` (pedantic).
- `.collect::<Vec<_>>()` only to iterate or take `len()`: `clippy::needless_collect` (nursery).
- `format!` appended to a `String` in a loop: `clippy::format_push_string` (pedantic).
- `Arc::clone` written as `.clone()` hiding cost: `clippy::clone_on_ref_ptr` (restriction).
- Large enum variants inflating every value: `clippy::large_enum_variant` (perf, warn).

**Severity hint** Low — performance, not correctness; raise only in measured hot paths.

**Refactor direction** Borrow, move, or use `Cow<'_, str>` when ownership is conditional; iterate lazily; `write!` into the `String`; box the large variant.

**Counter-signals** Cold paths (start-up, error branches); clones that keep the borrow checker simple in non-hot code; cheap `Copy` or `Arc` handles.

**Sources** std, [`Cow`](https://doc.rust-lang.org/std/borrow/enum.Cow.html) (1.100.1) [official]; Clippy lint list, [unnecessary_to_owned](https://rust-lang.github.io/rust-clippy/stable/index.html#unnecessary_to_owned) (Rust 1.100) [official]; Apollo GraphQL, [ch. 1.1 and ch. 3.2](https://github.com/apollographql/rust-best-practices/blob/main/book/chapter_03.md) (0727a45, 2026-10-14) [maintainer].
