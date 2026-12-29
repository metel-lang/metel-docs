# Stage gate — v0.18.0, Storage contract

**Run:** 2026-12-29 · against `develop` at `92ad70d4` (docs pin `ef9d8a0c`).
**Result:** PASS.
**Stages in scope:** Storage contract, Memory model settlement (gated 2026-12-28), Lang items and metadata (gated
2026-12-28).
**Kind:** spec. A design stage: its exit is the design half; the implementation is built in the new pipeline.

## Exit test

- **Contract defined (#1292):** RFC-0124, the storage contract for `[T; N]`, `[T]`/`&[T]`, `List<T>` and `Box<[T]>`,
  is `3-integrated` (metel-docs#975, #976; pin #2607). Implementation: #2606.
- **The `T[]` nominal question settled (#1123):** RFC-0172 is `3-integrated` (metel-docs#960). `[T]` is the nominal
  std type `Slice<T>`, with lang key `slice`, and the name `Array<T>` is retired. Implementation: #2594.
- **The `String` and `&str` roles and the literal type decided (#2113):** RFC-0277 is `3-integrated` (metel-docs#969).
  Implementation: #2598.
- **Also planned for the stage:**
  - RFC-0289, `Box<T>` with `Box<[T]>` and `Box<str>` (#2516): `3-integrated`. Implementation: #2596.
  - The seven drafts that used `@a T`, rewritten against `Box` (#2517): metel-docs#966.
  - The comptime array-size part of RFC-0132 (#726): RFC-0312, Compile-Time Length Parameters, `3-integrated`
    (metel-docs#977, #978, #979; pin #2610). Implementation: #2608. RFC-0132 itself stays `1-under-review` for its
    other sections, and the general design is draft RFC-0311.
- **Every issue of the stage is closed:** #726, #1123, #1292, #2113, #2452, #2516, #2517.

### Formal-model status

Under option B (language owner, 2026-12-15):

- **RFC-0289:** sketched. It is λRust's `own` type, which gives the formal model heap ownership (RFC-0241 sections
  5.5 to 5.7).
- **RFC-0312:** deferred to #2083. It adds a length binder to Core's generic parameters.
- **RFC-0124, RFC-0172, RFC-0277:** deferred to #2083. They state no Core-level model of their own.

## Features exercised

None run: a design-only stage. Its rules are routed to `pending:` fixtures and Pending markers that name
implementation issues in the Rewrite backlog (#2594, #2596, #2598, #2606, #2608).

## Matrix

`feature_matrix.py v0.18.0 --conformance --since v0.17.0`: 794 rules (563 run, 230 pending, 1 limited); 210 are new
since v0.17.0, and 0 are unrouted.

## Findings

- **RFC-0172, RFC-0277 and RFC-0289 were integrated with a Decision section still reading `Outcome: (pending)`.**
  Their status notes recorded the acceptance. Fixed in this report's pull request: each Outcome now gives the
  acceptance, the integration and the implementation issue.
- **`rfc.py check`** is clean, with nine warnings that rules' citing fixtures in `lexical.md`, `runtime.md` and
  `types/list.md` were touched after their `last_reviewed` commit (by `23fab3da`). Those rules are not this stage's,
  and the check does not fail on them; they are left for the rule owners to re-review.

## Verification

On `develop` at `92ad70d4`:

- `cargo test --release`: 2864 passed, 0 failed.
- `cargo clippy --release --lib -- -W clippy::pedantic`: 0 warnings.
- `move-check-count`: `user_move_violations=0`; skipped generic bodies 5 (baseline 5); 269 expected violations,
  reported apart.
- Doc examples: 213 passed, 0 failed, 143 skipped.
- No open `severity:soundness` bug or `regression`.
