---
id: LIMIT-TYPE-INFERENCE-015
title: "Aspect arguments of a bound are not compared in generic definitions and struct constructions"
summary: "A generic function bounded by `Op<i64>` may pass its value where `Op<String>` is needed, and a struct with such a bound may be constructed."
scope: "architecture/spec/type-inference.md#type-inference"
owner: metel-frontend
discovered_by: "metel-core#2315"
disposition: resolved
review: null
---

## Limitation

The arguments of a bound are checked at a call with concrete types. They are not checked where one bound has to follow from
another inside a generic function, or where a struct with a bounded parameter is constructed. A function over `F: Op<i64>`
may therefore pass its value to a function over `F: Op<String>`.

## Impact

An invalid definition is accepted. Its first call stops with `I0010`. An invalid construction gives no error by itself.

## Affects

- `spec.declarations.aspects.aspect-bounds-on-function-type-parameters.legality-7`

## Resolution

Resolved by metel-core#2509 (`74a5ab39`, 2026-12-14), which fixed metel-core#2315 rather than leaving it to the new
pipeline: where one bound has to follow from another, the bound's aspect arguments are now compared, in a generic
definition and in a struct or enum construction. Evidence: `evaluator/aspects/neg_bound_with_other_arguments_in_a_generic_definition`,
`evaluator/aspects/neg_struct_bound_with_other_arguments_at_construction` and
`evaluator/aspects/neg_enum_bound_with_other_arguments_at_construction` (rejected, no longer skipped), and
`evaluator/aspects/bound_with_the_same_arguments_is_forwarded_and_constructed` (accepted).
