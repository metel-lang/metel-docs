# Name & Reference Resolution {#name-resolution}

The pipeline stage after module loading ([Module Loading & Parsing](parsing.md)): every top-level declaration across the loaded `ModuleGraph` gets a stable `SymbolId`, import/glob visibility is settled per module, and every reference site is classified against that symbol space. Owning crate: `metel-frontend`. Defined in `name_resolver.rs`, `reference_resolver.rs`, and `symbols.rs`.

This is adjacent to, but distinct from, [Resolution](resolution.md) (`arch.resolution.*`, ADR-0054's identity-freeze model in `identity/`). That section covers structural `LocalId`/`RefId`/`FieldId`/`VariantId` allocation for lexical bindings and member declarations. This section covers an earlier, different concern: binding a top-level *declaration* to a `SymbolId`, and classifying which *references* point at one. A reader should not conflate the two symbol/identity systems just because both produce stable ids.

## Model

Resolution begins by giving every declaration one canonical `SymbolId`; imports and
aliases then point back to that declaration rather than minting local replacements
([declaration identity](#arch.name-resolution.requirement-1)). Import precedence is
settled before reference classification, so explicit imports and globs behave
predictably ([import scopes](#arch.name-resolution.requirement-2)).

Reference collection records the identity selected at each use site
([references](#arch.name-resolution.requirement-3)). Path normalization is a
following, separate stage; both precede the structural identity freeze described
in the Resolution section.

<details>
<summary>Verifiable architecture claims</summary>

##### Requirement {#arch.name-resolution.requirement-1}

Every top-level declaration gets a `SymbolId` from one `SymbolTable` keyed by (module, namespace, name), so a struct and a function of one name differ, and it keeps that id under any importer. Builtins are `Builtin` ids, std items `Std` ids fixed by the stdlib alone, user items `Declared`.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#name-resolution` |
| `implements` | [`metel-frontend/src/identity/symbols.rs::intern`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/identity/symbols.rs#L329); [`metel-frontend/src/identity/symbols.rs::new`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/identity/symbols.rs#L314) |
| `verified by` | [`metel-frontend/src/identity/symbols.rs::builtin_std_core_declarations_are_pre_seeded_at_their_fixed_ids`](https://github.com/metel-lang/metel-core/blob/306e6c322d828799aefcc460aa2b8129fa6a8b09/metel-frontend/src/identity/symbols.rs#L389); [`metel-frontend/src/identity/symbols.rs::declared_symbols_are_distinct_from_every_builtin_and_allocated_in_order`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/identity/symbols.rs#L407); [`metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs::aliased_import_has_same_symbol_id_as_direct_import`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs#L638); [`metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs::distinct_declarations_get_distinct_symbol_ids`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs#L683); [`metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs::same_declaration_gets_same_symbol_id_regardless_of_importer`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs#L592); [`metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs::symbol_id_is_independent_of_module_resolution_order`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs#L820); [`metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs::symbol_id_is_stable_in_symbol_table`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs#L785) |
| `last_reviewed` | 91cd3a168e82ef3c9b318f55b2e56a7dd0f88714 |
| `related` | METEL-185, ADR-0041 |

##### Requirement {#arch.name-resolution.requirement-2}

An explicit `import` beats a glob, and two explicit imports of one local name are an error (`T0011`), whichever namespace each is in: a type and a value may not share a local name (RFC-0100). A user glob silently beats the auto-inserted std glob; between globs, `T0011` fires only when two globs of the same tier export one name.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#name-resolution` |
| `implements` | [`metel-frontend/src/pipeline/name_resolution/name_resolver/mod.rs::add_explicit`](https://github.com/metel-lang/metel-core/blob/8c1ea1466ae0621184adba0d01ce4dfde1ae1604/metel-frontend/src/pipeline/name_resolution/name_resolver/mod.rs#L998); [`metel-frontend/src/pipeline/name_resolution/name_resolver/mod.rs::resolve_module`](https://github.com/metel-lang/metel-core/blob/8119c1cd82e2a8bffccdf0bbf8df39d93e20e720/metel-frontend/src/pipeline/name_resolution/name_resolver/mod.rs#L644) |
| `verified by` | [`metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs::resolves_explicit_item_import`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/pipeline/name_resolution/name_resolver/tests.rs#L76); [`metel-interpreter/tests/integration/sources/module_semantics/explicit_import_wins_over_glob_same_name/test.toml`](https://github.com/metel-lang/metel-core/blob/282f563360390f6648e81bc9d3974bcb8070c496/metel-interpreter/tests/integration/sources/module_semantics/explicit_import_wins_over_glob_same_name/test.toml#L1); [`metel-interpreter/tests/integration/sources/module_semantics/two_explicit_imports_same_local_name_is_t0011/test.toml`](https://github.com/metel-lang/metel-core/blob/282f563360390f6648e81bc9d3974bcb8070c496/metel-interpreter/tests/integration/sources/module_semantics/two_explicit_imports_same_local_name_is_t0011/test.toml#L1); [`metel-interpreter/tests/integration/sources/module_semantics/two_glob_imports_same_name_is_t0011/test.toml`](https://github.com/metel-lang/metel-core/blob/282f563360390f6648e81bc9d3974bcb8070c496/metel-interpreter/tests/integration/sources/module_semantics/two_glob_imports_same_name_is_t0011/test.toml#L1); [`metel-interpreter/tests/integration/sources/module_semantics/two_glob_imports_same_name_unused_no_t0011/test.toml`](https://github.com/metel-lang/metel-core/blob/282f563360390f6648e81bc9d3974bcb8070c496/metel-interpreter/tests/integration/sources/module_semantics/two_glob_imports_same_name_unused_no_t0011/test.toml#L1); [`metel-interpreter/tests/integration/sources/module_semantics/user_glob_wins_over_std_glob_same_name_no_t0011/test.toml`](https://github.com/metel-lang/metel-core/blob/282f563360390f6648e81bc9d3974bcb8070c496/metel-interpreter/tests/integration/sources/module_semantics/user_glob_wins_over_std_glob_same_name_no_t0011/test.toml#L1) |
| `last_reviewed` | 9121c84fc9ab00af112c9cbe77c7fa6f715c231f |
| `related` | `T0011`, ADR-0026 |

##### Requirement {#arch.name-resolution.requirement-3}

Each bare-identifier reference is `Res::Def` (a top-level declaration, with its `SymbolId`) or `Res::Local` (parameter, `let`/`mut`, `for` or match binding); a local shadows a same-named global. Only `Def` references are recorded, keyed by `Span`, before the resolution freeze.

| Field | Value |
|---|---|
| `status` | `implemented` |
| `owner` | `metel-frontend` |
| `specified by` | `#name-resolution` |
| `implements` | [`metel-frontend/src/pipeline/name_resolution/reference_resolver/mod.rs::collect_references`](https://github.com/metel-lang/metel-core/blob/97fe6c79a296273b7cafb1c21991c5f30d24f288/metel-frontend/src/pipeline/name_resolution/reference_resolver/mod.rs#L66) |
| `verified by` | [`metel-frontend/src/pipeline/name_resolution/reference_resolver/tests.rs::local_binding_shadows_top_level_declaration`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/pipeline/name_resolution/reference_resolver/tests.rs#L39); [`metel-frontend/src/pipeline/name_resolution/reference_resolver/tests.rs::resolves_top_level_call_to_its_symbol_id`](https://github.com/metel-lang/metel-core/blob/7605f111964ad23992af57dfc3f639852f73e451/metel-frontend/src/pipeline/name_resolution/reference_resolver/tests.rs#L20) |
| `last_reviewed` | ff5f034708f0d82a875011500bd1e974446b39fc |
| `related` | METEL-187, ADR-0041 |

</details>

## Known limitations

<!-- records:limitations -->
