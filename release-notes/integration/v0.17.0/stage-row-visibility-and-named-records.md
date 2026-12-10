# Stage gate — v0.17.0, Row visibility and named records

**Run:** 2026-12-10 · against `develop` at `26ed9394`.
**Result:** PASS.
**Stages in scope:** Row visibility and named records, Unconditional derivation (gated 2026-11-24).

## Exit test

- RFC-0243 (#2099) accepted and integrated: `4-implemented`. The `record` declaration is an error that suggests a
  struct with public fields and `<..R>` (`spec.declarations.records.legality-1`), and a row bound sees the interface
  row (`spec.types.generics.row-bounds.legality-4`).
- RFC-0253 (#2194) and RFC-0254 (#2195) accepted, integrated and implemented: both `4-implemented`.
- RFC-0208's shared row-binder slice (#1789) integrated and implemented (#2167): RFC-0208 is `4-implemented`. Binding
  and inferring `<..R>`, forming `.{ R }` and field-wise bounds are covered by the `row-binders` fixtures, and by
  `evaluator/integration/v0_17_0_row_binders_with_open_rows_bounds_spreads_and_labels`.
- The chosen option implemented, with RFC-0120, RFC-0137 and RFC-0109 amended where it changes them:
  - RFC-0120 and RFC-0137 carry "Amended by RFC-0243" callouts.
  - RFC-0109 is still a draft, and its text already reads under RFC-0243's public-row option.
- Spec and fixtures current: `rfc.py check` reports no problems.
- #2238 and #2239 fixed, and #2237 gives a "not implemented yet" error: all three are closed, by metel-core#2465.

## Features exercised

Registered in metel-core#2468 with `stage = "Row visibility and named records"`:

- `rfc-0243`: row visibility follows field visibility, and the named record kind is retired.
- `rfc-0253`: generic targets in residual type projections.
- `rfc-0254`: universal row extraction, and record parameters retired.
- `rfc-0208`: the row binder `<..R>`, RFC-0208's shared slice.

## Matrix

`python3 tools/feature_matrix.py v0.17.0 --stage "Row visibility and named records" --stage "Unconditional derivation" --blockers`:

```
Release gate scope: 515 new-vs-registry pairs · Tier A/B pairs: 177 · Tier A open (blocking): 0 · Tier A partial (reported): 78 · Tier A bulk-deferred: 0
Registry: 106 features · 0 without spec rule IDs · 0 unresolved introduction releases
Gate: PASS (0 violation(s))
```

The first run, after registering the features, was BLOCKED with 54 violations:
- 47 open Tier A pairs;
- 3 features under the 50% evidence floor;
- 3 new-feature pairs with fewer than two joint fixtures;
- 1 Tier B pair.

Nine joint fixtures close them (metel-core#2474), each citing only rules it exercises.

Positive, in `evaluator/integration/`:
- `v0_17_0_row_binders_with_open_rows_bounds_spreads_and_labels`
- `v0_17_0_row_visibility_with_flow_spreads_tuples_and_copy_functions`
- `v0_17_0_residuals_of_generic_types_with_aspects_flow_and_closures`
- `v0_17_0_row_extraction_with_binders_open_rows_and_local_functions`
- `v0_17_0_retired_record_as_a_struct_with_a_row_binder`

Negative:
- `parsing/neg_a_retired_record_declaration_suggests_a_row_binder_p0001`
- `parsing/neg_a_parameter_used_only_under_extraction_suggests_a_row_binder_p0001`
- `typechecking/generics/neg_a_flow_cannot_name_a_row_binder_t0046`
- `typechecking/generics/neg_a_block_local_copy_type_over_a_row_binder_t0046`

Row binders against derivation flow is an interaction where the program is rejected: a flow lists type parameters only, so
a `Copy` declaration cannot depend on a row binder (RFC-0224 rule 7). The two `t0046` fixtures pin that.

There are no `n/a` or deferred cells.

## Findings

- **#2469**: a `Copy` open record over a row binder is sometimes treated as moved (`T0019`) when the binder also
  occurs in a written function type in the signature. With a shape bound and `where R: Copy`, the result is
  nondeterministic. Deferred to v0.17.0's release milestone; the fixtures avoid the shape.
- **#2470**: moving a type-parameter field out of an instantiated generic struct did not narrow it. Fixed in
  metel-core#2471.
- **#2472**: `Packet<..Point>`, a concrete type's extracted row as a row argument, is not accepted, though
  row-binders legality-5 suggests that form. Deferred to v0.17.0's release milestone.
- **#2473**: spreading `.{ .x: i64, R }` loses `.x`. Deferred to v0.17.0's release milestone.

## Verification

On `26ed9394`:

- `cargo test --release` (metel-interpreter): 2607 integration tests passed, 0 failed.
- `cargo clippy --release --lib -- -W clippy::pedantic`: no warnings.
- `cargo build --release -p metel`: built.
- `move-check-count`, counting by fixture claim (metel-core#2475):
  - `user_move_violations=0`;
  - `embedded_std_move_violations=0`;
  - `skipped_generic_bodies_user_total=5`, under the baseline of 18 (8 at the previous gate). It is the new baseline.
  - `expected_move_violations=261`, in 247 fixtures, is reported apart. These fixtures expect the error (230 expect
    `T0019`), opt out with `move_check = false`, or are parse-only.
  - The gate's earlier rule, "`user_move_violations` 0 or every one `skip`-tagged", predates the default switch.
    Under it, the same tree reported 261. metel-core#2475 restates the rule, and this gate is run under the new one.
- Doc examples (README, tutorials, spec): 212 passed, 0 failed, 107 skipped (77 unverifiable fragments, 30
  annotated skips).
