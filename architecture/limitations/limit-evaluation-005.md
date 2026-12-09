---
id: LIMIT-EVALUATION-005
title: "Destructor invocation is not implemented; only empty `drop` bodies are accepted"
summary: "`Deinit` bodies never run, so only an empty `deinit` body is accepted."
scope: "architecture/spec/evaluation.md#evaluation"
owner: metel-interpreter
discovered_by: "metel-core#1211 limitation analysis; skipped fixture `evaluator/closures/v0_13_0_captured_drop_order.toml`"
disposition: planned
tracked_by: metel-core#261
rfc: RFC-0071
review: null
---

## Limitation

The evaluator never runs a `Deinit` implementation. Because a `deinit` body
would then silently never execute, the typechecker rejects any `deinit` body
that is not empty. Reproduced against current `develop`:

```metel repro=T0001
struct G { n: i64 }
extend G: Deinit { fun deinit(self) { println("dropped"); } }
fun main() { let g := G { n = 1 }; }
```

```
[T0001] type error: a `deinit` body cannot run yet: destructor invocation is not implemented (metel-core#261), so this cleanup would silently never happen. Leave the body …
```

The Language Spec specifies drop order and explicit drop
(`spec.ownership.drop-order.*`, `spec.ownership.explicit-drop.*`), so this is
an implementation shortfall against the spec, not a spec gap.

## Impact

Visible to Metel programmers: no user-defined cleanup logic can run, so
resource-owning types cannot release resources through `Deinit`. The one skipped
fixture in the tree, `v0_13_0_captured_drop_order`, is skipped for this
reason and should be enabled when the limitation is lifted.

## Affects

- `arch.evaluation.requirement-1`
- `arch.type-construction.requirement-5`

<!-- limit.py:markers:start -->
- [`metel-frontend/src/pipeline/type_checking/construction/declarations.rs::reject_inert_destructor`](https://github.com/metel-lang/metel-core/blob/de72649a95a5c947ac985069b692008b76a82f7e/metel-frontend/src/pipeline/type_checking/construction/declarations.rs#L522)
<!-- limit.py:markers:end -->

## Resolution

Planned: tracked as metel-core#261 (RFC-0071 3/4: drop order and explicit
drop).
