# Stage gate — v0.18.0, Lang items and metadata

**Run:** 2026-12-28 · against `develop` at `ca895bcc` (docs pin `9859418d`), with the gate's fix metel-core#2603
(#2602).
**Result:** PASS.
**Stages in scope:** Lang items and metadata (the first stage gated in v0.18.0).
**Kind:** spec. A design stage: its exit is the design half; the implementation is built in the new pipeline.

## Exit test

The milestone's exit test names RFC-0249 "integrated and implemented". The stage was split on 2026-12-14: in v0.18.0
its half is the RFCs accepted and integrated, and the implementation is in the Rewrite backlog. The clauses are
checked against that split.

- RFC-0249 (lang items replace aspect declaration properties): `3-integrated` (metel-docs#935, #936; #2451 closed).
  `Copy` and `Clone`, the primitive and core types as opaque native types with lang items, and the removal of
  name-based dispatch are specified; their implementation is #2553, #2463 and #2462 (Rewrite backlog).
- No spelling-keyed special case in the compiler, enforced by a check: an implementation clause, carried by #2553 and
  #2462 (Rewrite backlog).
- RFC-0095, its v0.18.0 half (the attribute form, sigil `@`, the compiler's attributes): `3-integrated`. Native
  bindings as `@native` (#2559): closed. Its implementation is #2566; library attributes continue as RFC-0298 on #934
  (Metaprogramming and derive).
- RFC-0294 (cyclic imports, acyclic evaluation) and RFC-0297 (module-level declarations): `3-integrated` (#2565
  closed). Implementation: #2567 and #2568 (Rewrite backlog).
- Every issue of the stage is closed: #2451, #2559, #2565, and the gate's #2602.

### Formal-model status

The release's rule (language owner, 2026-12-15, option B): a Core-changing RFC may be accepted with its formal-model
status sketched or deferred to the kernel sketch, metel-core#2083 (open).

- RFC-0249: deferred to #2083. Native routines are trusted code, as library primitives are in RFC-0241 section 5.4.
- RFC-0294: deferred to #2083. The aspect solver stays the spec's chapter-by-chapter rules; its single formal model is
  RFC-0241's (#2095), a known gap of the stage.
- RFC-0095 and RFC-0297: surface and module structure; nothing for the Core model beyond RFC-0249's identities.

## Features exercised

None run: a design-only stage. Its rules are routed to `pending:` fixtures and Pending markers naming the
implementation issues above.

## Matrix

`python3 tools/feature_matrix.py v0.18.0 --conformance --since v0.17.0`, with #2603:

| State | Rules |
|---|---:|
| runs | 563 |
| pending | 209 |
| limited | 1 |
| unrouted | 0 |

773 rules; 189 new since v0.17.0, 0 unrouted. Without #2603 the check exited 2 (below).

## Findings

- **#2602** — `tools/feature-matrix/registry.toml` cited `aspect-declaration-properties.legality-2`, which RFC-0249's
  integration removed, so the conformance check exited 2. Fixed on #2603.
- Note, not blocking: #2564 (whether a fall-through to a lower name-resolution tier warns), one of the stage's
  documented known gaps, has no milestone.

## Verification

On `develop` at `ca895bcc`:

- `cargo test --release` (metel-interpreter): 2864 passed, 0 failed.
- `cargo clippy --release --lib -- -W clippy::pedantic`: 0 warnings.
- `cargo build --release -p metel`: ok.
- `move-check-count`: `user_move_violations=0`, `skipped_generic_bodies_user_total=5` (baseline 5),
  `expected_move_violations=269`.
- `check_doc_examples.py` (README, tutorials, spec): 213 passed, 0 failed, 140 skipped (76 unverifiable fragments,
  64 annotated skips).
- Bugs: no open `severity:soundness` or `regression` issue.
- `rfc.py check`: no problems.
