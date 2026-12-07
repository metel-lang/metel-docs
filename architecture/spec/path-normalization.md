# Path Normalization {#path-normalization}

Path normalization follows Name & Reference Resolution and precedes Coherence. It
rewrites resolved multi-segment paths into identity-bearing forms consumed by later
stages, producing the boundary type that proves the rewrite has run. Owning crate:
`metel-frontend`; implementation: `path_normalizer.rs`.

<details>
<summary>Verifiable architecture claims</summary>

##### Requirement {#arch.path-normalization.requirement-1}

Multi-segment qualified paths (`Expr::Path`, e.g. `math::sin`) rewrite to `Expr::ResolvedPath` carrying the resolved `SymbolId` (a path through a type, such as `lib::Counter::new` or `root::Kind::A`, instead names the type its module prefix names, where a `root`, `self` or `super` prefix is resolved against the current module), producing a `NormalizedModuleGraph` whose fields are `pub(crate)`, so only `path_normalizer::normalize` can construct one.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#path-normalization` |
| `implements` | [`metel-frontend/src/pipeline/path_normalization/mod.rs::normalize`](https://github.com/metel-lang/metel-core/blob/9bb187e16530b2ba42c35db4377c71025e38b9bf/metel-frontend/src/pipeline/path_normalization/mod.rs#L111) |
| `verified by` | [`metel-frontend/src/pipeline/path_normalization/mod.rs::normalized_graph_can_only_be_built_inside_this_crate`](https://github.com/metel-lang/metel-core/blob/de72649a95a5c947ac985069b692008b76a82f7e/metel-frontend/src/pipeline/path_normalization/mod.rs#L1041); [`metel-frontend/src/pipeline/path_normalization/tests.rs::explicitly_imported_qualified_call_carries_the_same_symbol_id`](https://github.com/metel-lang/metel-core/blob/15b0313d905b409a7c05b0bcdb1f9b5238df3057/metel-frontend/src/pipeline/path_normalization/tests.rs#L87); [`metel-frontend/src/pipeline/path_normalization/tests.rs::glob_imported_qualified_call_carries_a_symbol_id`](https://github.com/metel-lang/metel-core/blob/15b0313d905b409a7c05b0bcdb1f9b5238df3057/metel-frontend/src/pipeline/path_normalization/tests.rs#L67); [`metel-frontend/src/pipeline/path_normalization/tests.rs::self_qualified_call_carries_a_symbol_id`](https://github.com/metel-lang/metel-core/blob/006a9aafdcb4bc9c7328ad882c08d32737058a51/metel-frontend/src/pipeline/path_normalization/tests.rs#L121) |
| `last_reviewed` | 1c891f6d20f329b56274dc40ab6c27c879cc5e04 |
| `related` | ADR-0021, ADR-0031 |

</details>

## Known limitations

<!-- records:limitations -->
