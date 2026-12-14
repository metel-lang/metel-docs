# Stage gate — v0.17.0, Function types

**Run:** 2026-12-14 · against `develop` at `3d9013f1`, with the gate's fixes (metel-core#2532, #2534, #2536) and its
fixtures (metel-core#2537).
**Result:** PASS.
**Stages in scope:** Function types, Row visibility and named records (gated 2026-12-10), Unconditional derivation
(gated 2026-11-24), Move check default-on (gated).

## Exit test

- RFC-0161 Phase A (the aspects, the markers, the synthesized impls for any arity): integrated, and implemented in
  #2136. The callable aspects `Call`, `CallMut` and `CallOnce` are `callable-types.legality-11`.
- A user-defined callable is stored in a function-typed slot (RFC-0232, #2287):
  - `callable-types.legality-5`;
  - `evaluator/integration/v0_17_0_callable_objects_and_self_calls_meet_the_aspect_system`;
  - `v0_17_0_derived_types_as_callables_captures_and_type_parameter_calls`, a `copy` slot.
- RFC-0232's open questions decided (#2135): `Copy` on an erased callable, the default markers of the bare form, and
  the variance of nested widening, which landed in #2372.
  - RFC-0155 and RFC-0163 are superseded.
  - RFC-0152, RFC-0166, RFC-0219, RFC-0008 and RFC-0241 section 7.4 now agree with RFC-0232 (#2133, metel-docs#918).
- RFC-0240 decided: `4-implemented` (#2134, #2272).
- The `Callable` auto-impls close #893.
- Fixtures cover `once`, `var` and `copy`: the callable-types, closures and first-class-functions fixtures, and the
  joint fixtures below.
- #2288, #2314, #2327, #2337 and #2339 fixed: all closed as completed.
- Call features:
  - Overloading of free functions is removed (#2344).
  - Default parameter values: RFC-0248 is `4-implemented` (#2352).
  - Inferred `once` and `var` (RFC-0262): implemented for closures called directly. The rest is #2389 in the Rewrite
    backlog, under the partial-implementation rule; closures legality-18 and legality-31 carry its Pending marker.
- Calls through `Self` and type parameters (RFC-0282, #2358): reviewed, integrated and implemented. RFC-0282 stays
  `3-integrated`, `impl_status: in-progress`. Its remaining part is #2498, a nested local function under a generic
  target, in the Rewrite backlog.
- RFC-0228 settled (#2001), and dispatch through an aspect object uses the instantiated identity (#2062). RFC-0228's
  remaining part is #2510 (Rewrite backlog).
- Spec and fixtures current: `rfc.py check` reports no problems.

RFC-0161 and RFC-0232 stay `3-integrated`, `impl_status: in-progress`. Their remaining part is #2442, one model
for callable types (RFC-0232 section 5), which the new pipeline replaces. No RFC of the stage moves to
`4-implemented` at this gate.

## Features exercised

Registered in metel-core#2537 with `stage = "Function types"`:

- `rfc-0232`: written function types as objects over the callable aspects (RFC-0161, RFC-0232, RFC-0240).
- `rfc-0248`: default parameter values.
- `rfc-0262`: inferred closure capabilities and named capture initializers.
- `rfc-0282`: calls through `Self` and type parameters.
- `rfc-0228`: aspects with type arguments, instantiated identities.

## Matrix

`python3 tools/feature_matrix.py v0.17.0 --stage "Function types" --stage "Row visibility and named records" --stage "Unconditional derivation" --stage "Move check default-on" --blockers`:

```
Release gate scope: 1055 new-vs-registry pairs · Tier A/B pairs: 360 · Tier A open (blocking): 0 · Tier A partial (reported): 199 · Tier A bulk-deferred: 0
Gate: PASS (0 violation(s))
```

The first run after registering the features was BLOCKED with 129 violations:
- 113 open Tier A pairs;
- 5 features under the 50% evidence floor;
- 9 new-feature pairs with fewer than two joint fixtures;
- 2 Tier B pairs, with RFC-0253.

Four joint fixtures close them (metel-core#2537), each citing only the rules it exercises:
- `evaluator/integration/v0_17_0_callable_objects_and_self_calls_meet_the_aspect_system`
- `evaluator/integration/v0_17_0_inferred_capabilities_defaults_and_callable_types_meet_closures`
- `evaluator/integration/v0_17_0_derived_types_as_callables_captures_and_type_parameter_calls`
- `evaluator/integration/neg_v0_17_0_a_closure_moving_out_a_non_copy_derived_callable_is_once` (`T0019`)

## Findings

- **#2531**: a negative impl at other aspect arguments (`!Conv<String>`) conflicted with a super-aspect entry that
  requires `Conv<i64>` (`T0015`). Fixed in metel-core#2532.
- **#2533**: a struct's bound restated on its inherent `extend` block made a method call through it ambiguous
  (`T0013`). Fixed in metel-core#2534. It was present in v0.16.0 too.
- **#2535**: `T::f` did not substitute the bound's associated-type bindings into `f`'s signature
  (self-and-type-parameter-calls legality-4). Fixed in metel-core#2536.
- **#2538**: the not-object-safe diagnostic suggests the retired `impl Aspect` spelling. Deferred to Backlog.
- A negative bound that names aspect arguments (`X: !Conv<String>`) is not specified. Recorded on the spec-holes issue
  #2520.
- Known, not new, and avoided by the fixtures:
  - #2185 (v0.17.1): a bare-parameter blanket impl's method fails at run time with `I0001`.
  - #1922 (Backlog): an impl of an aspect for a specialised generic nominal (`extend Step<i64>: Seed`) fails.

## Verification

On `develop` at `3d9013f1`, before the fixes:
- `cargo test --release`: 2822 passed, 0 failed.
- `cargo clippy --release --lib -- -W clippy::pedantic`: no warnings.
- `move-check-count`: `user_move_violations=0`, `skipped_generic_bodies_user_total=5` (the baseline).
- Doc examples (README, tutorials, spec): 214 passed, 0 failed, 108 skipped.

On the gate branch (metel-core#2537, which carries the three fixes): `cargo test --release`, 2831 passed, 0 failed.

After the merges, on `develop` at `bd77d694` (metel-core#2532, #2534, #2536 and #2537 merged):
- `cargo test --release`: 3301 passed, 0 failed, summed over every test binary.
- `cargo clippy --release --lib -- -W clippy::pedantic`: no warnings.
- The scoped feature matrix: `Gate: PASS (0 violation(s))`.
- `rfc.py check` with metel-docs#921: no problems, no warnings.
