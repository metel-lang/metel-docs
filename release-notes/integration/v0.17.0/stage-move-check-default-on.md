# Stage gate — v0.17.0, Move check default-on

**Run:** 2026-12-10 · against `develop` at `26ed9394`.
**Result:** PASS.
**Stages in scope:** Move check default-on, Row visibility and named records (gated 2026-12-10), Unconditional
derivation (gated 2026-11-24).

## Exit test

The exit test was amended on 2026-12-10 (language owner). The move check is on by default as an analysis. Real moves at
run time, with the interpreter no longer deep-cloning values (#277), moved to Runtime value semantics, planned for
v0.18.0. The per-fixture option stays as an opt-out.

- No valid program stops with an internal error because the move check is on:
  - #1770, #1771, #2090, #2306, #2307 and #2310 are closed.
  - The analysis still declines 5 generic bodies (`skipped_generic_bodies_user_total`). All are in negative fixtures
    that report their own expected error first: four `v0_17_0_neg_generic_*` closure capability mismatches and
    `copy_args_struct_over_an_open_row_stays_undecided_in_a_generic_body_is_t0047`.
- The check is the default (#267, #268; metel-core#2464):
  - `RunOptions`, `AnalysisOptions` and `FixtureOptions::checked()` default to on;
  - `--move-check` is hidden and does nothing, and `--no-move-check` turns the check off;
  - `move_check = false` in a fixture is an opt-out, used by 18 fixtures that pin record and residual behaviour with
    the check off.
- std passes its own check without an exemption (#2345, closed): `embedded_std_move_violations=0` and no skipped std
  generic bodies.
- The gaps the check still has are recorded in LIMIT-MOVE-CHECK-003 (#277, #2457, #1843 and #2439).

## Features exercised

None registered: the stage switches an analysis on by default and adds no language feature. The scoped run below
covers the stages already gated.

## Matrix

`python3 tools/feature_matrix.py v0.17.0 --stage "Move check default-on" --stage "Row visibility and named records" --stage "Unconditional derivation" --blockers`:

```
Release gate scope: 515 new-vs-registry pairs · Tier A/B pairs: 177 · Tier A open (blocking): 0 · Tier A partial (reported): 78 · Tier A bulk-deferred: 0
Registry: 106 features · 0 without spec rule IDs · 0 unresolved introduction releases
Gate: PASS (0 violation(s))
```

## Findings

- **#2469** (found at the Row visibility gate the same day): a move-check result that depends on iteration order. A
  `Copy` open record over a row binder is sometimes moved (`T0019`) when the binder also occurs in a written function
  type. Deferred to v0.17.0's release milestone. The release should not ship with a nondeterministic diagnostic.

## Verification

Same tree and run as the Row visibility gate, on `26ed9394`:

- `cargo test --release` (metel-interpreter): 2607 integration tests passed, 0 failed.
- `cargo clippy --release --lib -- -W clippy::pedantic`: no warnings.
- `cargo build --release -p metel`: built.
- `move-check-count`, counting by fixture claim (metel-core#2475):
  - `user_move_violations=0`;
  - `embedded_std_move_violations=0` and `skipped_generic_bodies_embedded_std_total=0`;
  - `skipped_generic_bodies_user_total=5` (baseline 18);
  - `expected_move_violations=261` is reported apart and does not gate.
- Doc examples: 212 passed, 0 failed, 107 skipped.
