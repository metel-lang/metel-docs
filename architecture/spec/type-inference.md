# Type Inference {#type-inference}

The largest single area in the codebase (~12,700 lines): a reusable Hindley-Milner engine (`pipeline::type_checking::type_engine`, 5,688 lines — type variables, substitution, unification, type schemes) driven by an AST-walking inference pass (`pipeline::type_checking::inference`, ~6,973 lines across `type_checking/inference/mod.rs` and `type_checking/inference/{declarations,expressions,lowering,narrowing,patterns}.rs`). The engine/pass boundary is real, not incidental: `type_engine` is `pub mod` (usable by `move_check` and `type_checking::construction` too, both of which import from it directly), while `type_checking::inference` is a private submodule (`mod inference;` in `type_checking/mod.rs`) — only the driving pass is type_checking-internal, not the machinery it's built on. Owning crate: `metel-frontend`.

The pass that consumes this section's output to build the typed IR (`type_checking::construction`) is a separate section — see [Type Construction](type-construction.md).

## Model

Inference describes programs in terms of variables, constraints, and schemes, then
solves those constraints into types. Let-polymorphism is central: generalization records
which variables are abstract, and each use receives fresh variables rather than sharing
one accidental concrete choice ([instantiation](#arch.type-inference.requirement-1),
[generalization](#arch.type-inference.requirement-7)). Unification rejects infinite types
([occurs check](#arch.type-inference.requirement-6)).
The registry supplies the nominal facts that structural unification cannot infer on its
own ([type definitions](#arch.type-inference.requirement-2)).

This pass owns semantic decisions that require unsolved information, including `?`
coercion and opaque-return validation. Construction consumes the result; it does not
silently infer it again ([pass boundary](#arch.type-inference.requirement-4)). A
let-polymorphic closure remains in the scheme environment precisely so calls continue
to instantiate it ([polymorphic closures](#arch.type-inference.requirement-5)).

<details>
<summary>Verifiable architecture claims</summary>

##### Requirement {#arch.type-inference.requirement-1}

Type inference is Hindley-Milner with let-polymorphism: `instantiate` gives each use of a generalized binding fresh type variables, so one binding can be used at different types without the uses interfering.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-inference` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::instantiate`](https://github.com/metel-lang/metel-core/blob/d0ad3501ef5296dbf2fcdbc3198ec40301c4ccdc/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L3100) |
| `verified by` | [`metel-interpreter/tests/integration/sources/typechecking/functions/06_let_polymorphism.toml`](https://github.com/metel-lang/metel-core/blob/8b844c9117d5c6a730882aeaf521184c3055eb2f/metel-interpreter/tests/integration/sources/typechecking/functions/06_let_polymorphism.toml#L1); [`metel-interpreter/tests/unit/type_engine_tests.rs::test_instantiate_twice_gives_different_vars`](https://github.com/metel-lang/metel-core/blob/da49cbfbb718c340810ce3e78ae99c9777631b52/metel-interpreter/tests/unit/type_engine_tests.rs#L763) |
| `last_reviewed` | 1c891f6d20f329b56274dc40ab6c27c879cc5e04 |
| `related` | `metel-frontend/docs/typechecker.md` |

##### Requirement {#arch.type-inference.requirement-2}

`TypeDefinitionRegistry` namespaces struct and enum definitions per declaring module, so same-named types in two modules keep distinct field and variant sets, including across `merge_from`. Block-local type ids are disjoint from name-resolver `SymbolId`s.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-inference` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::merge_from`](https://github.com/metel-lang/metel-core/blob/9468bc0450df68d88073c92b2b7080fea7680ac9/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L7871) |
| `verified by` | [`metel-frontend/src/pipeline/type_checking/tests.rs::block_local_types_in_two_modules_keep_distinct_ids_through_check_graph`](https://github.com/metel-lang/metel-core/blob/c6acbcd28bd81e7450bccf13f0c9a1a830a9f0ca/metel-frontend/src/pipeline/type_checking/tests.rs#L71); [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::block_local_type_id_is_disjoint_from_name_resolver_ids`](https://github.com/metel-lang/metel-core/blob/c6acbcd28bd81e7450bccf13f0c9a1a830a9f0ca/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L11608); [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::merge_from_does_not_collapse_same_named_structs`](https://github.com/metel-lang/metel-core/blob/c6acbcd28bd81e7450bccf13f0c9a1a830a9f0ca/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L11573); [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::merge_from_keeps_block_local_ids_unique_across_a_chain_of_modules`](https://github.com/metel-lang/metel-core/blob/c6acbcd28bd81e7450bccf13f0c9a1a830a9f0ca/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L11518); [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::same_named_structs_in_two_modules_keep_distinct_field_sets`](https://github.com/metel-lang/metel-core/blob/c6acbcd28bd81e7450bccf13f0c9a1a830a9f0ca/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L11360) |
| `last_reviewed` | 1c891f6d20f329b56274dc40ab6c27c879cc5e04 |
| `related` | ADR-0025 (unified `TypeDefinitionRegistry`), ADR-0041 |

##### Requirement {#arch.type-inference.requirement-3}

`?`'s error-type compatibility is decided in inference, not construction: `infer_propagate_error` calls `ctx.has_from_impl(target, source)` when the error types differ and rejects a missing `From` impl as `T0007`.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-inference` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/inference/mod.rs::infer_propagate_error`](https://github.com/metel-lang/metel-core/blob/50875ef529fdbf39df5fd51694ec61559d603c63/metel-frontend/src/pipeline/type_checking/inference/mod.rs#L2718) |
| `verified by` | [`metel-frontend/src/pipeline/type_checking/construction/tests.rs::from_impl_lookup_runs_in_inference_not_construction`](https://github.com/metel-lang/metel-core/blob/c6932074a86151f5faa1d265d6a761d574ded021/metel-frontend/src/pipeline/type_checking/construction/tests.rs#L1391); [`metel-interpreter/tests/integration/sources/typechecking/error_handling/stage6_neg_06_error_propagation_mismatched_types.toml`](https://github.com/metel-lang/metel-core/blob/8b844c9117d5c6a730882aeaf521184c3055eb2f/metel-interpreter/tests/integration/sources/typechecking/error_handling/stage6_neg_06_error_propagation_mismatched_types.toml#L1) |
| `last_reviewed` | 91cd3a168e82ef3c9b318f55b2e56a7dd0f88714 |
| `related` | ADR-0030 (`?` desugared in `path_normalizer` pre-pass), `#13` (full coercion for arbitrary type pairs) |

##### Requirement {#arch.type-inference.requirement-4}

Inference and construction are separate passes: inference solves constraints and hands construction a substitution, frozen resolution facts and schemes; construction rebuilds typed IR from them and never runs the constraint solver, only best-effort matching when re-typing a generic body at a call.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-inference` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/construction/mod.rs::construct_program`](https://github.com/metel-lang/metel-core/blob/5f828a070636382ab2106294ee3aedc2da6259b9/metel-frontend/src/pipeline/type_checking/construction/mod.rs#L1432) |
| `verified by` | [`metel-frontend/src/pipeline/type_checking/construction/tests.rs::construction_never_runs_the_constraint_solver`](https://github.com/metel-lang/metel-core/blob/c6932074a86151f5faa1d265d6a761d574ded021/metel-frontend/src/pipeline/type_checking/construction/tests.rs#L1402); [`metel-interpreter/tests/integration/sources/typechecking/functions/stage7_01_return_type_propagation.toml`](https://github.com/metel-lang/metel-core/blob/8b844c9117d5c6a730882aeaf521184c3055eb2f/metel-interpreter/tests/integration/sources/typechecking/functions/stage7_01_return_type_propagation.toml#L1) |
| `last_reviewed` | 1c891f6d20f329b56274dc40ab6c27c879cc5e04 |
| `related` | ADR-0002, `arch.type-construction.requirement-1` |

##### Requirement {#arch.type-inference.requirement-5}

Let-bound polymorphic closures are represented in the polymorphic scheme environment rather than retained as a monomorphic fallback binding. Call sites instantiate the scheme; preserving an ordinary monomorphic environment entry would silently bypass that instantiation path.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-inference` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/inference/declarations.rs::infer_decl`](https://github.com/metel-lang/metel-core/blob/5e7ce16246eb7ac2ac9e908fa125b53be44d21e3/metel-frontend/src/pipeline/type_checking/inference/declarations.rs#L27) |
| `verified by` | [`metel-interpreter/tests/integration/sources/evaluator/generics/52_let_bound_closure_one_type.toml`](https://github.com/metel-lang/metel-core/blob/f2f770f8d63f665c48c47046ce6cecfc9842ef65/metel-interpreter/tests/integration/sources/evaluator/generics/52_let_bound_closure_one_type.toml#L1); [`metel-interpreter/tests/integration/sources/typechecking/aspects/stage21_12_aspect_impl_generic_constraint_in_where_clause.toml`](https://github.com/metel-lang/metel-core/blob/8b844c9117d5c6a730882aeaf521184c3055eb2f/metel-interpreter/tests/integration/sources/typechecking/aspects/stage21_12_aspect_impl_generic_constraint_in_where_clause.toml#L1) |
| `last_reviewed` | 1c891f6d20f329b56274dc40ab6c27c879cc5e04 |
| `related` | ADR-0011, ADR-0010 |

##### Requirement {#arch.type-inference.requirement-6}

`unify` performs structural unification over `InferType` with an occurs check: binding a variable to a type that contains it (`?t0 = ?t0[]`, `?t0 = (?t0) -> i64`) is rejected as an infinite type rather than looping or being silently accepted.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-inference` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::unify`](https://github.com/metel-lang/metel-core/blob/d9091a8c46be937cebddad835dc6ddc4c3ca1c34/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L1433) |
| `verified by` | [`metel-interpreter/tests/unit/type_engine_tests.rs::test_occurs_check_array`](https://github.com/metel-lang/metel-core/blob/e0e5da3a0862fd63b6842e0f5fffa0fa97ab4d4c/metel-interpreter/tests/unit/type_engine_tests.rs#L485); [`metel-interpreter/tests/unit/type_engine_tests.rs::test_occurs_check_function`](https://github.com/metel-lang/metel-core/blob/aeeeb62b91c0037bc42e292ed2d124389abd7c0c/metel-interpreter/tests/unit/type_engine_tests.rs#L494) |
| `last_reviewed` | 1c891f6d20f329b56274dc40ab6c27c879cc5e04 |
| `related` | `metel-frontend/docs/typechecker.md` |

##### Requirement {#arch.type-inference.requirement-7}

`generalize` quantifies a type over every free type variable that does not also appear free in the surrounding environment, so a variable still being solved elsewhere is never wrongly captured into a scheme.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-inference` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::generalize`](https://github.com/metel-lang/metel-core/blob/da49cbfbb718c340810ce3e78ae99c9777631b52/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L3057) |
| `verified by` | [`metel-interpreter/tests/unit/type_engine_tests.rs::test_generalize_env_blocks_capture`](https://github.com/metel-lang/metel-core/blob/aeeeb62b91c0037bc42e292ed2d124389abd7c0c/metel-interpreter/tests/unit/type_engine_tests.rs#L691); [`metel-interpreter/tests/unit/type_engine_tests.rs::test_generalize_partial_capture`](https://github.com/metel-lang/metel-core/blob/aeeeb62b91c0037bc42e292ed2d124389abd7c0c/metel-interpreter/tests/unit/type_engine_tests.rs#L705) |
| `last_reviewed` | 1c891f6d20f329b56274dc40ab6c27c879cc5e04 |
| `related` | `metel-frontend/docs/typechecker.md` |

##### Requirement {#arch.type-inference.requirement-8}

Array literals retain their intrinsic fixed length during inference, and
structural aspect-bound lookup may satisfy that sized type through the existing
one-way `[T; N]` → `[T]` coercion without changing the expression's type identity.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-inference` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::infer_type_satisfies_aspect`](https://github.com/metel-lang/metel-core/blob/2b1eaaf4b54ab0949fab378b57faaff6deefc073/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L6258) |
| `verified by` | [`metel-interpreter/tests/integration/sources/evaluator/aspects/76_array_display_structural_impl.toml`](https://github.com/metel-lang/metel-core/blob/2976fde037fd1e36839a9f8b09ec457577da5cac/metel-interpreter/tests/integration/sources/evaluator/aspects/76_array_display_structural_impl.toml#L1) |
| `last_reviewed` | 1c891f6d20f329b56274dc40ab6c27c879cc5e04 |
| `related` | RFC-0177; `spec.declarations.structural-aspect-bounds.legality-2` |

</details>

## Known limitations

<!-- records:limitations -->
