---
name: rust-practices
description: >-
  Applies sourced Rust rules and toolchain gates (rustfmt, Clippy, cargo check/test/doc,
  cargo-llvm-cov, cargo-audit/cargo-deny, unused-dependency checks, Miri) when writing,
  fixing, reviewing or auditing Rust code. Covers type-system discipline, panic-free
  error handling, unsafe code, Send/Sync and async (tokio) hazards, public API design and
  Cargo dependency hygiene, each rule with detection signals, counter-signals and primary
  sources. Use whenever an agent edits or reviews .rs files or Cargo.toml, and when the
  sanitize pipeline detects Rust packages in its target.
compatibility: >-
  Expects a Rust toolchain with cargo, rustfmt and clippy (stable 1.100 or the project's
  pinned toolchain). Optional: cargo-llvm-cov, cargo-audit, cargo-deny, cargo-machete,
  and a nightly toolchain for cargo-udeps and Miri. Advisory checks need network access.
metadata:
  language: rust
  extensions: ".rs"
  manifests: "Cargo.toml"
---

# Rust practices

Rules and gates for Rust code on stable Rust 1.100 and edition 2024, with notes where a rule
depends on an older edition. Framework-specific rules (web frameworks, ORMs, embedded HALs) and
generic design principles (naming, duplication, complexity) live elsewhere.

## Read the project first

The project's own configuration wins over this skill. Before auditing or fixing:

1. **Find every package root.** List each directory holding a `Cargo.toml`, skipping `target/`,
   `vendor/`, `third_party/`, `node_modules/`, `.venv/`, other languages' build outputs and
   generated code. A `Cargo.toml` with a `[workspace]` table is a workspace root: process it first
   and treat its members (`cargo metadata --no-deps --format-version 1 --manifest-path
   <root>/Cargo.toml`) as covered by it; members also stay package roots for coverage. A
   `Cargo.toml` outside any workspace is its own root. Repositories mixing languages or holding
   several workspaces get one pass per root; never assume the repository root is a crate.
2. **Toolchain and edition.** `rust-toolchain.toml` or `rust-toolchain` pins the toolchain;
   `package.edition` / `workspace.package.edition` and `rust-version` (MSRV) in `Cargo.toml` bound
   which rules and APIs apply. Do not suggest an API newer than `rust-version`.
3. **Lint configuration.** `[lints.rust]`, `[lints.clippy]`, `[lints.rustdoc]`, `[lints.cargo]`
   in `Cargo.toml` (or `[workspace.lints]` with `lints.workspace = true`), crate-level
   `#![deny]`/`#![warn]`/`#![allow]` in `lib.rs`/`main.rs`, `clippy.toml`/`.clippy.toml` (for
   example `allow-unwrap-in-tests`, `msrv`), `.cargo/config.toml` (`rustflags`, aliases).
4. **Formatting.** `rustfmt.toml` / `.rustfmt.toml`.
5. **Tests and CI.** `[dev-dependencies]` (proptest, insta, rstest), `.config/nextest.toml`,
   `Makefile`/`justfile`/`xtask`, and CI workflows: prefer the commands CI runs.
6. **Supply chain.** `deny.toml`, `.cargo/audit.toml`, `Cargo.lock` (committed or not).

Never edit lint, rustfmt, deny or toolchain configuration to get a gate green. A stricter flag
(for example `-W clippy::pedantic`) may be run ad hoc in audit mode; its output is evidence for a
rule below, not a mandate to fix every hit.

## Gates

Run each command per package root: `cd <root>` or pass `--manifest-path <root>/Cargo.toml`. Use
the project's script or CI command when one exists; the commands below are the canonical
fallback. A tool that is not installed, or a command that needs network when there is none, is
reported as "did not run", never as a finding. Audit commands write only to `target/`.

**Tier** is the cheapest sanitize mode that runs the gate (`quick` < `regular` < `deep`): quick
gates are static and fast, regular adds the suites, coverage and network audits, deep adds
evidence-only strictness and slow tools. Outside sanitize, run every gate up to `regular`.

| Gate | Tier | Audit (read-only) | Fix | Failure means |
|---|---|---|---|---|
| Format | quick | `cargo fmt --all --check` | `cargo fmt --all` | Diff against `rustfmt.toml` style. |
| Build | quick | `cargo check --workspace --all-targets --all-features` | edit code | Compile error, or rustc and `cargo::unused_dependencies` warnings (Cargo 1.100+). |
| Lint | quick | `cargo clippy --workspace --all-targets --all-features -- -D warnings` | `cargo clippy --fix --workspace --all-targets --all-features`, then review the diff | A configured or default lint fires. |
| Lint (evidence only) | deep | add `-W clippy::pedantic` or a single restriction lint, e.g. `-W clippy::unwrap_used` | none | Evidence for a rule; not a gate failure. |
| Tests | regular | `cargo test --workspace --all-features` (or `cargo nextest run` + `cargo test --doc`) | edit code | Failing unit, integration or doc test. |
| Docs | regular | `RUSTDOCFLAGS="-D warnings" cargo doc --workspace --no-deps --all-features` | edit doc comments | Broken intra-doc link or other rustdoc lint. |
| Coverage | regular | `cargo llvm-cov --all-features --lcov --output-path target/coverage/rust/lcov.info`, run inside each package root | add tests | Report for CRAP scoring; low coverage is evidence, not a failure by itself. |
| Advisories (network) | regular | `cargo audit` in the directory holding `Cargo.lock`; offline: `cargo audit --no-fetch` | `cargo update -p <crate>` within semver, or bump the requirement | RustSec advisory or yanked crate in the lock file. |
| Policy (network) | regular | `cargo deny --manifest-path <root>/Cargo.toml check` when `deny.toml` exists; `--offline` skips fetching | follow the diagnostic | Advisory, license, banned/duplicate crate or untrusted source. |
| Unused deps | regular | `cargo machete <root>` (stable, heuristic); `cargo +nightly udeps --workspace --all-targets` (nightly, compiler-accurate) | remove the dependency | Declared dependency never used. |
| Unsafe UB | deep | `cargo +nightly miri test` when the crate has `unsafe` | fix the unsafe code | Undefined behavior observed by Miri. |

Notes:
- Coverage writes LCOV inside each package root at `target/coverage/rust/lcov.info`, where
  crapper reads it when run with that package root as its root. For a workspace member, run the
  command in the member directory.
- `cargo audit` and `cargo check` create a missing `Cargo.lock`; on a library without a committed
  lock file report the generated resolution as such, and delete the generated file after the
  gates.
- Miri runs only tests it can interpret (no FFI, limited I/O); skipped tests are not findings.
- `cargo test` without `--all-features` on a crate with mutually exclusive features: use the
  feature sets CI uses.
- Mutation testing (sanitize's mutator gate): workers do not share `target/`, so each one compiles
  the crate and its dependencies cold, and a timeout counts as a kill. Time a cold build once with
  `CARGO_TARGET_DIR="$(mktemp -d)" cargo test --no-run` in the root, time a warm `cargo test`, and
  pass a `--timeout-factor` of at least three times their ratio. Never give the workers a shared
  `CARGO_TARGET_DIR`: a shared one kept a mutated build that failed the real tree's tests until it
  was deleted (observed with cargo 1.100.1, 2026-12-02).

## Rules

Full rules with detection signals, counter-signals and sources:
[references/rules.md](references/rules.md).

| Id | Rule | Severity hint |
| --- | --- | --- |
| RS-01 | Make illegal states unrepresentable with enums and newtypes | Medium |
| RS-02 | Parse untrusted input into validated types at the boundary | High |
| RS-03 | Do not panic on library or request paths | High |
| RS-04 | Return typed errors that implement `std::error::Error` from libraries | Medium |
| RS-05 | Propagate errors with `?` and keep the source chain | Medium |
| RS-06 | Never silently discard a `Result`, `#[must_use]` value or future | High |
| RS-07 | Match exhaustively on your own enums; no wildcard arm that hides new variants | Medium |
| RS-08 | Keep growable public types extensible with `#[non_exhaustive]` or private fields | Medium |
| RS-09 | Convert numbers with `From`/`TryFrom`, not lossy `as`; make overflow explicit | High |
| RS-10 | Justify every `unsafe` block with a `// SAFETY:` comment | High |
| RS-11 | Keep `unsafe` blocks minimal and explicit, including inside `unsafe fn` | Medium |
| RS-12 | Do not use APIs that are undefined behavior by construction; run Miri | High |
| RS-13 | Justify every manual `Send`/`Sync` impl; keep public types `Send + Sync` where possible | High |
| RS-14 | Do not hold a sync lock guard or `RefCell` borrow across `.await` | High |
| RS-15 | Do not block the async runtime | High |
| RS-16 | Own every spawned task; use only cancellation-safe futures in `select!` loops | Medium |
| RS-17 | Document `# Errors`, `# Panics` and `# Safety` on public items | Medium |
| RS-18 | Implement the common traits on public types; implement `From`, not `Into` | Low |
| RS-19 | Follow conversion and method naming (`as_`/`to_`/`into_`, std trait names) | Low |
| RS-20 | Take borrowed or generic inputs; let the caller decide ownership | Low |
| RS-21 | Silence a lint only with a scoped `#[expect(lint, reason = "...")]` | Medium |
| RS-22 | Keep Cargo features additive and dependencies declared, used and pinned to a range | Medium |
| RS-23 | Ship no dependency with an open RustSec advisory | High |
| RS-24 | Never pass untrusted input through a shell or into SQL text | High |
| RS-25 | Keep `dbg!`, `println!` and `eprintln!` out of library code | Low |
| RS-26 | Give public items compiling doc examples; test error paths | Low |
| RS-27 | Avoid needless clones and allocations on hot paths | Low |

## Audit mode

1. Scope: only `.rs` files and `Cargo.toml` manifests under the package roots found above. Other
   languages' files belong to their own lens.
2. Collect the gates' audit results per package root: from the pipeline's baseline when one was
   written (do not rerun the suites), otherwise by running the audit column. Record each gate as
   passed, failed (with output) or did not run (with the reason: missing tool, no network,
   nightly unavailable). Findings use the lens name `lang-rust`.
3. Walk the rules. For each hit, emit one finding:
   - `location`: `path/to/file.rs:LINE symbol`, workspace-relative; a range `:40-58` for a block.
   - `claim`: the rule id and what is wrong at that spot, e.g. `RS-14: std MutexGuard held across
     .await in handle_request`.
   - `evidence`: the lint id with its message (`clippy::await_holding_lock`), the compiler or
     tool output line, or the quoted code.
   - `severity`: the rule's hint, raised one step when the code is on a public API or a
     request/IO path, lowered one step for test, example or build-script code.
   - `suggested_fix`: the rule's refactor direction, specific to the code.
4. A lint the project allows (in `[lints]`, `clippy.toml` or a scoped `#[allow]`/`#[expect]`
   with a reason) is not a finding, unless the rule says the allow is itself the defect (RS-21).
5. Check each candidate against the rule's counter-signals before emitting it. Gate output from
   an ad hoc stricter flag is evidence for a rule, never a finding by itself.

## Fix mode

- Never silence to pass a gate: no new `#[allow]`, no `.unwrap()`/`.expect()` added to make
  types line up, no `let _ =` on a `Result`, no `unsafe` to dodge the borrow checker, no edits
  to lint, rustfmt, deny or toolchain config.
- When an escape is unavoidable, use the narrowest one: item-level `#[expect(clippy::lint,
  reason = "...")]`, an `.expect("invariant: ...")` whose message states why it cannot fail, an
  `unsafe` block around the single operation with a `// SAFETY:` comment.
- Keep the public API unless the defect is the API. A signature change on a published crate is
  semver-breaking: name it in the commit message and update every caller in the workspace.
- Respect `rust-version`: no API or syntax newer than the declared MSRV.
- Prefer the fix Clippy suggests when it matches the rule; review every `cargo clippy --fix` hunk.
- Before each commit, on every package root touched: `cargo fmt --check`, `cargo clippy
  --all-targets --all-features -- -D warnings`, `cargo test` for the changed crates, and
  `cargo +nightly miri test` when the change touches `unsafe`.

## Sources

- Rust 1.100.0 and 1.100.1 release announcements, <https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/>
  and <https://blog.rust-lang.org/2026/11/27/Rust-1.100.1/> (2026-11-12, 2026-11-27) [official].
- Rust Edition Guide, Rust 2024, <https://doc.rust-lang.org/edition-guide/rust-2024/index.html>
  (accessed 2026-12-02) [official].
- Rust API Guidelines checklist, <https://rust-lang.github.io/api-guidelines/checklist.html>
  (accessed 2026-12-02) [official].
- The Rust Reference, <https://doc.rust-lang.org/reference/>; std docs,
  <https://doc.rust-lang.org/std/> (1.100.1, accessed 2026-12-02) [official].
- The Rustonomicon, <https://doc.rust-lang.org/nomicon/> (accessed 2026-12-02) [official].
- Clippy lint list, <https://rust-lang.github.io/rust-clippy/stable/index.html> (Rust 1.100,
  accessed 2026-12-02) [official].
- rustc lint listing, <https://doc.rust-lang.org/rustc/lints/listing/index.html>; Cargo book
  lints and features, <https://doc.rust-lang.org/cargo/reference/lints.html> (1.100, accessed
  2026-12-02) [official].
- tokio docs, <https://docs.rs/tokio/latest/tokio/> (1.54.1, accessed 2026-12-02) [maintainer].
- cargo-llvm-cov <https://github.com/taiki-e/cargo-llvm-cov> (0.9.2), cargo-audit
  <https://github.com/rustsec/rustsec/tree/main/cargo-audit> (0.23.0), cargo-deny
  <https://embarkstudios.github.io/cargo-deny/> (0.22.2), cargo-machete
  <https://github.com/bnjbvr/cargo-machete> (0.10.1), cargo-udeps
  <https://github.com/est31/cargo-udeps> (0.1.61), Miri <https://github.com/rust-lang/miri>
  (accessed 2026-12-02) [maintainer].
- crapper coverage paths, <https://github.com/unclebob/crapper> README (accessed 2026-12-02)
  [maintainer].
- Apollo GraphQL, Rust Best Practices handbook,
  <https://github.com/apollographql/rust-best-practices> (commit 0727a45, 2026-10-14,
  Apache-2.0) [maintainer, secondary].
