# Stage gate — v0.18.0, Existential types

**Run:** 2027-01-02 · against `develop` at `191832bc` (docs pin `efd8e58d`, with this report's fixes).
**Result:** PASS.
**Stages in scope:** Existential types, Storage contract (gated 2026-12-29), Memory model settlement (gated
2026-12-28), Lang items and metadata (gated 2026-12-28).
**Kind:** spec. A design stage: its exit is the design half; the implementation is built in the new pipeline.

## Exit test

- **RFC-0274 and RFC-0275 accepted and integrated:** both `3-integrated`, accepted 2026-12-30 in the batch
  confirmation (metel-docs#987) and integrated the same day (metel-docs#988, #989; pin metel-core#2639). RFC-0274 went
  through a stage review on 2027-01-02: packing is a conversion (metel-docs#996), existentials with no evidence and the
  cost model of passing evidence (metel-docs#999).
- **RFC-0274 with brand existentials, and so with RFC-0067 section 3:** `types/anchors.md`, Opened anchors, and
  `spec.types.existentials.the-type.legality-3`. RFC-0067 is `3-integrated`.
- **Owned `Dyn<A>` is `Box<Dyn<A>>`:** `spec.declarations.aspects.dyn-aspect.legality-8`, with #2551 closed.
- **Every new rule routed to a `pending:` fixture and a Pending marker naming #2554, #2638 or #2641:** the chapters
  carry Pending markers for #2554 (`types/existentials.md`, `declarations/aspects/dyn-aspect.md`, `types/anchors.md`),
  #2638 (`functions/closures/environments.md`, `functions/callable-types.md`) and #2641 (`types/type-inference.md`), and
  the matrix below has no unrouted rule once finding 1 is fixed.
- **Every issue of the stage is closed:** #2385, #2453, #2551 (completed); #2441, RFC-0286, not planned, since one
  aspect per object withdrew `+ Copy` (its design continues in #2634).
- **Moved out of the stage:** RFC-0318 (#2640) to Function representation review, v0.19.0; the work RFC-0274 deferred
  (#2633, #2634, #2636) to the new stage Aspect objects (metel-core#2644).

### Formal-model status

Under option B (language owner, 2026-12-15):

- **RFC-0274:** deferred to #2083. Core gains existential types with pack and open, the escape judgment and opened
  anchors (with RFC-0067 section 3); System F's existentials and λRust's lifetimes are the models it would follow.
- **RFC-0275:** deferred to #2083. Closure environments are nominal types with a call aspect; it adds no Core form
  beyond RFC-0274's existentials.

## Features exercised

None run: a design-only stage. Its rules are routed to Pending markers and `blocked` exemptions naming implementation
issues in the Rewrite backlog (#2554, #2638, #2641).

## Matrix

`feature_matrix.py v0.18.0 --conformance --since v0.17.0`: 829 rules (554 run, 274 pending, 1 limited); 245 are new
since v0.17.0, and 0 are unrouted.

## Findings

1. **`spec.types.existentials.packing.legality-4` was unrouted.** metel-docs#996 placed it after the `</details>` that
   closes the packing rules, so the tools did not read it as a formal rule and the matrix failed with one unrouted rule.
   Fixed in this report's pull request: it is inside the block, with its rendered exemption.
2. **RFC-0274 and RFC-0275 were integrated with a Decision section still reading `Outcome: (pending)`,** the same
   finding as the Storage contract gate. Fixed in this report's pull request: each Outcome gives the acceptance, the
   integration and the implementation issue.
3. **Three deferrals still waited on RFC-0274** after it was integrated, so `rfc.py check` warned: RFC-0289 section 6
   (owned `dyn A` in a box), RFC-0122 section 5 (opened anchors in origins and their escape check) and RFC-0242 section
   4 (opened anchors as identity without a loan). The spec already states each: `dyn-aspect.legality-8`,
   `borrow-checking.outlives.legality-1` (which names opened anchors) and `anchors.opened-anchors.legality-2`. Fixed in
   this report's pull request: the deferral is dropped from RFC-0289 and RFC-0122, and RFC-0242 section 4 maps to its
   rule.
4. **`rfc.py check`** is then clean, with the nine `last_reviewed` warnings of the Storage contract gate (`lexical.md`,
   `runtime.md`, `types/list.md`, touched by `23fab3da`). Those rules are not this stage's, and are left for their owners
   to re-review.

## Verification

On `develop` at `191832bc`:

- `cargo test --release`: 2864 passed, 0 failed.
- `cargo clippy --release --lib -- -W clippy::pedantic`: 0 warnings.
- `cargo build --release -p metel`: built.
- `move-check-count`: `user_move_violations=0`; skipped generic bodies 5 (baseline 5); 269 expected violations,
  reported apart.
- Doc examples: 213 passed, 0 failed, 148 skipped.
- No open `severity:soundness` bug or `regression`.
