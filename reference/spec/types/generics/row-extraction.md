---
sidebar_position: 14.3
---

# Row Extraction

Every type has an extracted row, written `..T`: the labelled fields a value of the type makes
statically selectable through ordinary field access. Extraction is a type-level operation that
bounds and generic code match against, so it sees a type's **interface row**, its public fields,
and computes the same row in every module, including the type's own
([legality-1](#spec.types.generics.row-extraction.legality-1)).

> **Pending** metel-core#2224 the implementation extracts a row only from records and anonymous records.

| Type | Extracted row |
|---|---|
| Struct | its public fields, after generic substitution |
| Residual or named view | its present fields that are public in its brand |
| Anonymous record or tuple | its present fields; tuples use numeric labels |
| Reference `&T`, `&var T` | the referent's row, through every reference layer |
| Primitive, enclosing enum, array, slice, function type, `dyn A`, `Never` | empty |
| Type parameter or associated type not yet instantiated | symbolic, determined by its bounds |

An extracted row is a row, not a type: `..T` forgets the brand, while `T` keeps it. A field-wise
bound uses it, `where ..T: Display` ("every field of `T`'s row is `Display`"), and it says nothing
about `T` itself, which needs its own bound (`T: Display`).

<!-- doc-example: skip reason="pending -- extraction from a plain type parameter" -->
```metel
struct Account { pub id: i64, secret_key: [u8; 32] }

fun log_fields<T>(x: &T) where ..T: Display { … }
log_fields(&account);   // ..Account is .{ .id: i64 } here and in Account's own module
```

## Abstract types

For a type parameter or an associated type whose instantiation is not known, `..T` is a
symbolic row determined by the bounds ([legality-2](#spec.types.generics.row-extraction.legality-2)):

| `T`'s structural bounds | `..T` |
|---|---|
| exact, `T: .{ .id: i32 }` | equal to the stated row |
| open, `T: .{ .id: i32, .. }` | the stated fields plus an unknown remainder |
| none | fully unknown |

"No fields are known" is not "the row is empty". A bound over an abstract row holds only when the
bounds state it; it is never derived from emptiness:

<!-- doc-example: skip reason="pending -- symbolic rows; the errors are the point" -->
```metel
struct Point { pub id: i32 }
fun only_empty<T: .{}>(x: &T) -> i32 { 0 }

fun g<T>(x: &T) -> i32 { only_empty(x) }        // error: `T: .{}` is not stated
fun h<T: .{}>(x: &T) -> i32 { only_empty(x) }   // OK: the bound is stated

h(&Point(id = 1));   // error at the call: ..Point is .{ .id: i32 }, not empty
h(&5);               // OK: ..i32 is the concrete empty row
```

A type parameter that appears only under `..` can never be determined by inference, since many
types share one row; it is an error, and the fix is a row binder, `<..R>`
([Row binders](row-binders.md), [legality-3](#spec.types.generics.row-extraction.legality-3)).

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.generics.row-extraction.legality-1}

`..T` denotes the extracted row of a concrete type `T`: the maximal set of labels and field types
statically selectable through ordinary field access, including reference auto-dereference. For a
struct it is the public fields after substitution; for a residual or named view, the present
fields public in its brand; for an anonymous record or tuple, its present fields; for `&T` and
`&var T`, the row of `T`, through every reference layer. It is empty for a primitive, an enclosing
enum, an array or slice, a function type, a `dyn` object and `Never`. It is the same in every
module: a private field is never part of it, inside the declaring module or outside. Extraction
evaluates nothing, moves nothing and grants no aspect.

> **Pending** metel-core#2224 extraction is accepted only from records and anonymous records.

<!-- rfc.py:last_reviewed 9a79703fbf6d03472740179097229540220001ab -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0254](../../../../rfcs/3-integrated/rfc-0254-universal-row-extraction-and-retiring-record-parameters.md)_</span>
<!-- rfc.py:origins:end -->

##### Legality Rule {#spec.types.generics.row-extraction.legality-2}

For a type parameter or associated type `T` whose instantiation is not known, `..T` is symbolic.
Under an exact bound it equals the stated row; under an open bound it is the stated fields plus
an unknown remainder; with no structural bound it is unknown. Absence facts (`T: !{ .token }`)
and the combination of several bounds are part of what is known. An associated type is
normalized before extraction. A symbolic row equals only itself or a row that the bounds state it
equals: an exact bound, a row equation, or an associated-type binding
([Rigid type parameters](rigid-type-parameters.md#spec.types.generics.rigid-type-parameters.legality-1)).
A field-wise bound over it holds only when stated; it is vacuously true only over a concrete empty
row or an exact empty bound. At an instantiation `T := U` the caller discharges each stated bound
against `..U`; the generic body is checked once, against its declared bounds.

> **Pending** metel-core#2224 symbolic rows for abstract types.

<!-- rfc.py:last_reviewed cf6d42a6d23b389dd33ce59e522195bc321c75f7 -->

##### Legality Rule {#spec.types.generics.row-extraction.legality-3}

A type parameter that occurs only under `..`, in an `extend` target or in every value-parameter
type of a function, is an error that suggests a row binder, `<..R>`.

> **Pending** metel-core#2224 the check for a type parameter used only under `..`.

<!-- rfc.py:last_reviewed cf6d42a6d23b389dd33ce59e522195bc321c75f7 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0254](../../../../rfcs/3-integrated/rfc-0254-universal-row-extraction-and-retiring-record-parameters.md)_</span>
<!-- rfc.py:origins:end -->

</details>
