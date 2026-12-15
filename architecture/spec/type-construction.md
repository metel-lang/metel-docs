# Type Construction {#type-construction}

The pass that builds the typed IR from [Type Inference](type-inference.md)'s results: `typechecker::construction` (~8,050 lines across `typechecker/construction.rs` and `typechecker/construction/{declarations,expressions,calls,patterns,narrowing}.rs`), `typed_ast/` (748 lines, the typed IR itself), and the typechecker's shared support consumed by construction — `registry.rs`, `projections.rs`, `overload.rs`, `conversions.rs`, `object_safety.rs`, `handoff.rs` (~3,500 lines). ~12,300 lines total. Owning crate: `metel-frontend`. This section consumes [Type Inference](type-inference.md)'s output; it does not re-derive it.

## Model

Construction turns solved facts into the typed program consumed by move checking,
elaboration, and evaluation. It processes modules in dependency order and carries
their exported schemes forward ([module handoff](#arch.type-construction.requirement-1)).
Where earlier stages resolved an identity, construction preserves it on typed nodes
instead of replacing it with another name lookup ([identity stamping](#arch.type-construction.requirement-2)).
Locals, nested generic functions and move state are keyed by the binding's identity
([local identity](#arch.type-construction.requirement-13)); that identity is required of every
run ([required identity](#arch.type-construction.requirement-14)); and a written type name
becomes a declaration id in one place ([written names](#arch.type-construction.requirement-15)).
Module-level values and every scheme are keyed the same way, by the declaration they belong to.

It is also the last place to enforce rules whose operands must already be concrete:
ascriptions disappear after guiding construction ([ascriptions](#arch.type-construction.requirement-6)),
operator and import diagnostics retain their distinct meanings
([operators](#arch.type-construction.requirement-7), [visibility](#arch.type-construction.requirement-8)),
and defaults and generic shape recovery become explicit typed
facts ([defaults](#arch.type-construction.requirement-9),
[generic reconstruction](#arch.type-construction.requirement-12)).

<details>
<summary>Verifiable architecture claims</summary>

##### Requirement {#arch.type-construction.requirement-1}

`check_graph` typechecks a normalized module graph in topological order, running inference then construction per module, and accumulates each module's exported schemes in `GlobalExports` so later modules import them without re-inferring.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/mod.rs::check_graph`](https://github.com/metel-lang/metel-core/blob/559f9e2c2a976c1663c42a254b9911b4c93746d3/metel-frontend/src/pipeline/type_checking/mod.rs#L389) |
| `verified by` | [`metel-interpreter/tests/integration/sources/module_semantics/elaboration_polymorphic_cross_module/test.toml`](https://github.com/metel-lang/metel-core/blob/8717cc6088e4dcf55f6f5580e60ad936d9bf69cf/metel-interpreter/tests/integration/sources/module_semantics/elaboration_polymorphic_cross_module/test.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0022 |

##### Requirement {#arch.type-construction.requirement-2}

Construction stamps the typed IR with the identities the frontend already produced (`FieldId`/`VariantId` member ids, the span-to-`BindingId` bridge) through a `FrozenIdentity` bundle in `check_graph_with_report`, which every run supplies.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/mod.rs::check_graph_with_report`](https://github.com/metel-lang/metel-core/blob/559f9e2c2a976c1663c42a254b9911b4c93746d3/metel-frontend/src/pipeline/type_checking/mod.rs#L413) |
| `verified by` | [`metel-frontend/src/pipeline/type_checking/construction/tests.rs::construct_generic_body_stamps_a_real_local_id`](https://github.com/metel-lang/metel-core/blob/5f828a070636382ab2106294ee3aedc2da6259b9/metel-frontend/src/pipeline/type_checking/construction/tests.rs#L1422) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | `arch.resolution.requirement-2`, `arch.resolution.requirement-3`, ADR-0054, `#1051`, `#1052` |

##### Requirement {#arch.type-construction.requirement-3}

Opaque return variables are validated at constraint-composition time, not only against the final substitution: when an opaque-return marker resolves directly to a concrete type, inference reports `T0018`, and construction must not reintroduce the concrete identity.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::apply_constraint_with_coercion`](https://github.com/metel-lang/metel-core/blob/a2d3e364584314d4152287b3c6ee1e81a74cf619/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L2396) |
| `verified by` | [`metel-interpreter/tests/integration/sources/typechecking/generics/stage18_neg_03_return_impl_aspect_caller_cannot_name.toml`](https://github.com/metel-lang/metel-core/blob/8717cc6088e4dcf55f6f5580e60ad936d9bf69cf/metel-interpreter/tests/integration/sources/typechecking/generics/stage18_neg_03_return_impl_aspect_caller_cannot_name.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0044, RFC-0037 |

##### Requirement {#arch.type-construction.requirement-4}

The typechecker treats `[T]` as `Copy` unconditionally, as a deliberate `InferType::Array` special case that does not inspect the element type; other array-aspect eligibility stays conditional on the element through ordinary stdlib impl and bound machinery.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/type_engine/mod.rs::infer_type_satisfies_aspect`](https://github.com/metel-lang/metel-core/blob/2b1eaaf4b54ab0949fab378b57faaff6deefc073/metel-frontend/src/pipeline/type_checking/type_engine/mod.rs#L6257) |
| `verified by` | [`metel-interpreter/tests/integration/sources/typechecking/types/dynamic_array_is_copy_unconditionally.toml`](https://github.com/metel-lang/metel-core/blob/8717cc6088e4dcf55f6f5580e60ad936d9bf69cf/metel-interpreter/tests/integration/sources/typechecking/types/dynamic_array_is_copy_unconditionally.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0046, RFC-0126 |

##### Requirement {#arch.type-construction.requirement-5}

Until destructors run, a `std::core::Deinit` impl may declare only an empty `deinit` body: construction identifies the standard aspect by declaring module (a same-named user aspect is unaffected) and rejects a non-empty body with `T0001`.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/construction/declarations.rs::reject_inert_destructor`](https://github.com/metel-lang/metel-core/blob/de72649a95a5c947ac985069b692008b76a82f7e/metel-frontend/src/pipeline/type_checking/construction/declarations.rs#L521) |
| `verified by` | [`metel-interpreter/tests/integration/sources/typechecking/aspects/neg_std_drop_nonempty_body_is_rejected.toml`](https://github.com/metel-lang/metel-core/blob/8717cc6088e4dcf55f6f5580e60ad936d9bf69cf/metel-interpreter/tests/integration/sources/typechecking/aspects/neg_std_drop_nonempty_body_is_rejected.toml#L1); [`metel-interpreter/tests/integration/sources/typechecking/aspects/stage13_11_user_declared_drop_aspect_is_unaffected.toml`](https://github.com/metel-lang/metel-core/blob/8717cc6088e4dcf55f6f5580e60ad936d9bf69cf/metel-interpreter/tests/integration/sources/typechecking/aspects/stage13_11_user_declared_drop_aspect_is_unaffected.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0047, RFC-0071 §9c, `#261` |

##### Requirement {#arch.type-construction.requirement-6}

Type ascriptions constrain inference and construction but are erased from typed IR: construction builds the inner expression using the resolved annotation as context instead of emitting a runtime no-op `TypedExpr::Ascribe` node.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/construction/expressions.rs::construct_expr`](https://github.com/metel-lang/metel-core/blob/088f9b8a3fc5d1815e26ff8c6339f620839fb540/metel-frontend/src/pipeline/type_checking/construction/expressions.rs#L531) |
| `verified by` | [`metel-frontend/src/pipeline/type_checking/tests.rs::typed_ir_has_no_ascription_node`](https://github.com/metel-lang/metel-core/blob/26ffffc1aabe3e17d10726af0d719a8ab79a7869/metel-frontend/src/pipeline/type_checking/tests.rs#L17); [`metel-interpreter/tests/integration/sources/typechecking/builtins/stage8_neg_02_ascribe_type_mismatch.toml`](https://github.com/metel-lang/metel-core/blob/8b844c9117d5c6a730882aeaf521184c3055eb2f/metel-interpreter/tests/integration/sources/typechecking/builtins/stage8_neg_02_ascribe_type_mismatch.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0009 |

##### Requirement {#arch.type-construction.requirement-7}

Operand legality is checked once operand types are resolved: arithmetic and unary negation accept numeric or `Never` operands, ordering comparisons also accept `Str`, and construction reports `T0005` rather than leaving invalid operator shapes for evaluation.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/construction/mod.rs::construct_binop`](https://github.com/metel-lang/metel-core/blob/306e6c322d828799aefcc460aa2b8129fa6a8b09/metel-frontend/src/pipeline/type_checking/construction/mod.rs#L1736); [`metel-frontend/src/pipeline/type_checking/construction/mod.rs::construct_unaryop`](https://github.com/metel-lang/metel-core/blob/1c4ed7a9c5c4d3c706519da201ee98a2f8e495d7/metel-frontend/src/pipeline/type_checking/construction/mod.rs#L2297) |
| `verified by` | [`metel-interpreter/tests/integration/sources/typechecking/literals/neg_05_generic_field_literal_add_string.toml`](https://github.com/metel-lang/metel-core/blob/8b844c9117d5c6a730882aeaf521184c3055eb2f/metel-interpreter/tests/integration/sources/typechecking/literals/neg_05_generic_field_literal_add_string.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0017, `T0005` |

##### Requirement {#arch.type-construction.requirement-8}

Import visibility is diagnosed while building import schemes, where the full module graph is known: name resolution records import bindings without collapsing a private-item error into a missing-item one, so construction reports `T0009` (visibility) apart from `T0003` (absence).

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/mod.rs::build_import_schemes`](https://github.com/metel-lang/metel-core/blob/5f828a070636382ab2106294ee3aedc2da6259b9/metel-frontend/src/pipeline/type_checking/mod.rs#L681) |
| `verified by` | [`metel-interpreter/tests/integration/sources/module_semantics/importing_nonexistent_name_is_t0003/test.toml`](https://github.com/metel-lang/metel-core/blob/cd5419efa9c2516198c8ed300f091b89cc3c2eb6/metel-interpreter/tests/integration/sources/module_semantics/importing_nonexistent_name_is_t0003/test.toml#L1); [`metel-interpreter/tests/integration/sources/module_semantics/importing_private_item_is_t0009/test.toml`](https://github.com/metel-lang/metel-core/blob/cd5419efa9c2516198c8ed300f091b89cc3c2eb6/metel-interpreter/tests/integration/sources/module_semantics/importing_private_item_is_t0009/test.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0024, `T0003`, `T0009` |

##### Requirement {#arch.type-construction.requirement-9}

Aspect default methods are materialized as typed methods before evaluation: inference collects an impl's inherited defaults and construction emits a typed body for each, except that negative impls acquire none, so runtime dispatch never evaluates untyped default-method syntax.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/inference/declarations.rs::infer_decl`](https://github.com/metel-lang/metel-core/blob/5e7ce16246eb7ac2ac9e908fa125b53be44d21e3/metel-frontend/src/pipeline/type_checking/inference/declarations.rs#L26) |
| `verified by` | [`metel-interpreter/tests/integration/sources/typechecking/aspects/stage12_01_default_methods.toml`](https://github.com/metel-lang/metel-core/blob/8717cc6088e4dcf55f6f5580e60ad936d9bf69cf/metel-interpreter/tests/integration/sources/typechecking/aspects/stage12_01_default_methods.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0034 |

##### Requirement {#arch.type-construction.requirement-11}

At a generic struct literal or field access, construction instantiates the declared raw field template with the receiver's resolved type arguments; it does not cache one concrete field type under the generic declaration's surface name.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/construction/mod.rs::build_concrete_struct_env`](https://github.com/metel-lang/metel-core/blob/674701fb1f16ecdb40424bac7b7a5169867d92c3/metel-frontend/src/pipeline/type_checking/construction/mod.rs#L41) |
| `verified by` | [`metel-interpreter/tests/integration/sources/evaluator/generics/53_generic_struct.toml`](https://github.com/metel-lang/metel-core/blob/8717cc6088e4dcf55f6f5580e60ad936d9bf69cf/metel-interpreter/tests/integration/sources/evaluator/generics/53_generic_struct.toml#L1) |
| `last_reviewed` | cf5f79ec5df599d1a56643c1d1ce895f76d76544 |
| `related` | ADR-0012 |

##### Requirement {#arch.type-construction.requirement-12}

Generic runtime reconstruction recovers a struct or enum's type arguments from its typed field values against the declared field templates when the value carries no argument list; this is best-effort for values whose fields reveal no parameter, rather than storing generic metadata on every value.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend`, `metel-interpreter` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/mod.rs::infer_named_type_args`](https://github.com/metel-lang/metel-core/blob/5c06ffc625822e353b7aadfd6a4d347df5edb5e8/metel-frontend/src/pipeline/type_checking/mod.rs#L1235) |
| `verified by` | [`metel-interpreter/tests/integration/sources/evaluator/generics/51_generic_nested_types.toml`](https://github.com/metel-lang/metel-core/blob/8b844c9117d5c6a730882aeaf521184c3055eb2f/metel-interpreter/tests/integration/sources/evaluator/generics/51_generic_nested_types.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0043 |

##### Requirement {#arch.type-construction.requirement-13}

Construction resolves a value by identity: locals and move state are keyed by the binding's `LocalId`, module-level values and schemes by the `BindingId` they were declared under, and a reference reaches them through the span → `BindingId` bridge, never by spelling.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | ``metel-frontend`` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/construction/mod.rs::resolve_local`](https://github.com/metel-lang/metel-core/blob/12a724ee350125c4e9d4581dd81bb009a80eede0/metel-frontend/src/pipeline/type_checking/construction/mod.rs#L523) |
| `verified by` | [`metel-frontend/src/pipeline/type_checking/tests.rs::a_local_is_resolved_by_its_binding_not_its_spelling`](https://github.com/metel-lang/metel-core/blob/ad3261574c922502d1344d2a53dc5b58981b5721/metel-frontend/src/pipeline/type_checking/tests.rs#L137) |
| `last_reviewed` | 1c891f6d20f329b56274dc40ab6c27c879cc5e04 |
| `related` | ADR-0054, `#1570`, `#1604` |

##### Requirement {#arch.type-construction.requirement-14}

The frozen identity tables (the member table and the span → `BindingId` bridge) are required by every checking entry point and by runtime reconstruction of a generic body; there is no run without them. A caller builds them from the parsed graph before normalization.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | ``metel-frontend`, `metel-interpreter`` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/mod.rs::check_graph_with_report`](https://github.com/metel-lang/metel-core/blob/559f9e2c2a976c1663c42a254b9911b4c93746d3/metel-frontend/src/pipeline/type_checking/mod.rs#L414) |
| `verified by` | [`metel-frontend/src/pipeline/type_checking/tests.rs::block_local_types_in_two_modules_keep_distinct_ids_through_check_graph`](https://github.com/metel-lang/metel-core/blob/c6acbcd28bd81e7450bccf13f0c9a1a830a9f0ca/metel-frontend/src/pipeline/type_checking/tests.rs#L72) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0054, `#1570` |

##### Requirement {#arch.type-construction.requirement-15}

A written type name becomes a declaration id in one place, `ConstructCtx::written_type_id` (block-local declarations first). Everything else reads the id off the type; a struct's concrete fields are keyed by that `SymbolId`, and a top-level declaration's own `SymbolId` is read off its span.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | ``metel-frontend`` |
| `specified by` | `#type-construction` |
| `implements` | [`metel-frontend/src/pipeline/type_checking/construction/mod.rs::written_type_id`](https://github.com/metel-lang/metel-core/blob/674701fb1f16ecdb40424bac7b7a5169867d92c3/metel-frontend/src/pipeline/type_checking/construction/mod.rs#L378) |
| `verified by` | [`metel-frontend/src/pipeline/type_checking/tests.rs::block_local_types_in_two_modules_keep_distinct_ids_through_check_graph`](https://github.com/metel-lang/metel-core/blob/c6acbcd28bd81e7450bccf13f0c9a1a830a9f0ca/metel-frontend/src/pipeline/type_checking/tests.rs#L73) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | ADR-0054, `#1568`, `#1570` |

</details>

## Known limitations

<!-- records:limitations -->
