# Stage gate — v0.17.0, Pipelines

**Run:** 2026-12-14 · against `develop` at `cdc66109`, with the gate's fixtures (metel-core#2540).
**Result:** PASS.
**Stages in scope:** Pipelines, Row visibility and named records (gated 2026-12-10), Function types (gated
2026-12-14), Unconditional derivation (gated 2026-11-24), Move check default-on (gated).

## Exit test

- The pipeline operator is implemented (RFC-0204, #2265):
  - RFC-0204 is `4-implemented`;
  - `evaluator/functions/pipeline_calls`, `pipeline_order_and_propagation` and the `parsing/pipeline_rejects_*`
    fixtures.
- RFC-0258 is integrated (#2269): it is `3-integrated`, and its spec is `expressions/composition.md`.
- `>->` is implemented with fixtures (#2346, #2401, #2507): 17 `evaluator/composition/` and 12
  `typechecking/composition/` fixtures.
  - `?` on a stage: `v0_17_0_compose_question_returns_from_the_chain` and
    `v0_17_0_neg_compose_plain_last_stage_after_question`.
  - `once` operands: `v0_17_0_neg_compose_once_operand_makes_the_chain_once` and
    `v0_17_0_neg_compose_operand_with_a_call_once_bound_makes_the_chain_once`.
  - `var` operands: `v0_17_0_compose_var_operand_keeps_its_state` and
    `v0_17_0_compose_operand_with_a_call_mut_bound_makes_the_chain_var`.
- Every issue of the milestone is closed as completed: #1754, #2143, #2265, #2269, #2346, #2401, #2405, #2406 and
  #2507.
- Spec and fixtures current: `rfc.py check` reports no problems, and no warnings once the markers of the rules the new
  fixtures cite are bumped to `04ccbc14`.

RFC-0258 stays `3-integrated`, `impl_status: in-progress`, under the partial-implementation rule. Its remaining
part is #2409 in the Rewrite backlog:
- a chain in a generic body whose first operand's parameter types are not written is `T0002`;
- composition legality-3 carries its Pending marker;
- since #2513 settled that closures legality-26 is interim, its fix is #2528, which removes that limit.

RFC-0273 (named capture initializers, #2405, #2406) is `4-implemented`. Its rules are registered with RFC-0262,
gated in Function types.

## Features exercised

Registered in metel-core#2540 with `stage = "Pipelines"`:

- `rfc-0204`: the pipeline operator `|>`.
- `rfc-0258`: function composition with `>->`.

## Matrix

`python3 tools/feature_matrix.py v0.17.0 --stage Pipelines --stage "Row visibility and named records" --stage "Function types" --stage "Unconditional derivation" --stage "Move check default-on" --blockers`:

```
Release gate scope: 1278 new-vs-registry pairs · Tier A/B pairs: 436 · Tier A open (blocking): 0 · Tier A partial (reported): 231 · Tier A bulk-deferred: 0
Gate: PASS (0 violation(s))
```

The first run after registering the features was BLOCKED with 48 violations:
- 37 open Tier A pairs;
- 8 new-feature pairs with fewer than two joint fixtures;
- 2 features under the 50% evidence floor;
- 1 Tier B pair, with RFC-0253.

Six fixtures close them (metel-core#2540), each citing only the rules it exercises:
- `evaluator/integration/v0_17_0_pipelines_meet_callable_types_defaults_self_calls_and_generic_functions`
- `evaluator/integration/v0_17_0_composition_meets_captures_capabilities_copy_slots_and_residuals`
- `evaluator/integration/v0_17_0_pipelines_feed_composed_chains_callable_slots_and_self_calls`
- `evaluator/integration/neg_v0_17_0_a_composed_stage_with_defaults_is_called_without_them` (`T0004` at the operand)
- `evaluator/integration/neg_v0_17_0_a_pipeline_stage_without_dotdot_leaves_its_defaults_unbound` (`T0004`)
- `evaluator/integration/neg_v0_17_0_a_chain_in_a_bare_function_type_is_move_only` (`T0019`)

`n/a` cells, with reasons in `tools/feature-matrix/states.toml`:
- `rfc-0167` × `rfc-0204`, and `rfc-0167` × `rfc-0258`. RFC-0167's only rule is program-entry-point legality-1, the
  shape of `main`, in which neither operator can occur.

## Findings

- (none) No bug was found. Two behaviours the fixtures pin follow from existing rules:
  - A later stage with defaults is called without `..`, so it is `T0004` (default-parameter-values legality-3).
  - A turbofish path is not a value (`identity::<i64> >-> inc` is a parse error), since turbofish is defined on
    calls (turbofish legality-1).
- #2410 had no milestone. A `>->` first operand whose type only the chain's use decides is `T0002`; composition
  legality-3 states this. It is an open design question, moved to Backlog.

## Verification

On `develop` at `cdc66109` with metel-core#2540's commit, the tree merged as `04ccbc14`:
- `cargo test --release`: 3307 passed, 0 failed, summed over every test binary.
- `cargo clippy --release --lib -- -W clippy::pedantic`: no warnings.
- `move-check-count`: `user_move_violations=0`, `skipped_generic_bodies_user_total=5` (the baseline).
- Doc examples (README, tutorials, spec): 214 passed, 0 failed, 108 skipped.
