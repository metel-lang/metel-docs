---
id: rfc-0172
title: "Sized and Unsized Kinds, and a Generalized Unsizing Coercion"
date: '2026-10-01'
coverage:
  "1": { spec: "spec.types.sized.unsized-types.legality-1" }
  "2": { spec: "spec.types.sized.the-sized-aspect.legality-2" }
  "3": { spec: "spec.types.sized.pointers-to-unsized-values.legality-1" }
  "4": { spec: "spec.types.sized.unsized-places.legality-2" }
  "5": { spec: "spec.types.sized.unsizing.legality-1" }
  "6": { kind: untestable, reason: "Section 6 describes the corpus migration a tool performs, not a language rule." }
status: integrated
bucket: extended
updated: '2026-12-26'
tracking: 'https://github.com/metel-lang/metel-core/issues/2452'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2594'
impl_status: not-started
---

> **Amendment proposed by RFC-0274 (2026-12-30, language owner; takes effect once RFC-0274 enters the spec).** Rule 1b gains
> one exception: an **unsized initializer**, the result of a method returning `Self` called through an aspect object
> (RFC-0274 section 8 rule 5a), is an unsized value that an expression may produce. It may only be the argument of a
> **placing constructor**, a function of an owning pointer that a std aspect marks as able to allocate for an unsized
> value from its metadata (`Box::new`, `Rc::new`, `Arc::new`), in the way decision 4 makes the pointers that may point
> to an unsized value a std aspect. It is never bound, returned or stored.

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)

> **Rewritten 2026-12-25 (language owner).** The first version (2026-10-01) made `[T]` the only unsized type, allowed it
> only behind a closed list of pointer kinds (`&`, `&var`, the refused `@a T`), left generic parameters always sized and
> waited for RFC-0124's open question 2. Since then `Box<T>` (RFC-0289) replaced `@a T`, RFC-0277 made `str` unsized,
> RFC-0274 section 8 made existentials that hold their value unsized, and RFC-0067 desugars `&[T]` to `Ref<[T]>`. Each
> needs more than the first version gave. The language owner decided on 2026-12-25:
>
> 1. RFC-0124's open question 2 takes option (a): `[T]` is unsized, and a slice is `&[T]` or `&var [T]`.
> 2. The unsized types are a closed built-in list, `[T]`, `str` and the existentials of RFC-0274 section 8, stated as
>    one kind so that the list can grow.
> 3. Generic parameters are sized by default and opt out with a bound, `T: ~Sized` (the spelling was revised the same
>    day from a prefix word, `unsized T`). `~` suppresses a default aspect, so later default aspects opt out the same
>    way.
> 4. Which pointer types may point to an unsized value, and convert to one, is a std aspect, not a list of types.
>
> On the same day, metel-core#1123's question was answered with option (a): `[T]` is shorthand for the lang item
> `Slice<T>`, and `[T; N]` for `Array<T, N>` (section 1d).
>
> The rest follows from these: one unsizing conversion with two cases, the rules for unsized places, and pointer
> metadata kept internal. The implementation analysis of the first version (`unify()` and the guard that rejects a
> dynamic array where a sized one is expected) is dropped: the rewrite pipeline replaces that code.

> **Review, 2026-12-25.** A bounded review found five highs and eight mediums, all fixed here:
> - packing names its witness and runs RFC-0274's full judgment (section 5a);
> - dropping a fact from an object is one pointer deep (section 5f, with RFC-0274 section 6 amended);
> - unsizing keeps obligations (section 5g);
> - `&var` of an object or function type is a view, not a slot (section 4);
> - written function types are unsized (section 1a);
> - sized-only methods answer open question 1;
> - `CoerceUnsized`'s contract covers wide pointers (section 3a);
> - section 4 adds the moves, handovers and range borrows of owned places;
> - kinds are checked at each application (section 2e);
> - `&var str` exists (RFC-0277 amended);
> - the migration is type-directed;
> - the Integration list is added.

> Section and question numbers in the notes above refer to the revision of their date.

> **Split, 2026-12-26 (language owner).** Before acceptance, every part that relied on or mentioned a feature not yet
> integrated moved to the RFC that owns that feature, so that this RFC rests on the integrated spec alone:
>
> - existentials as unsized types, default aspects of a hidden type and their layout, packing as unsizing, places and
>   destruction of objects, `&var` of an object or function type, obligations of packing, and the receiver marker of
>   former open question 8: RFC-0274 section 9a and its open question 10;
> - `str`, its metadata, byte-range places and `&String` to `&str`: RFC-0277 section 1;
> - `Box`'s `CoerceUnsized` contract (other fields, custody, release), construction, dropping an owned `[T]`, a
>   panicking element destructor, owning obligations and former open question 7: RFC-0289 section 6 and its open
>   question 9;
> - `RefOwn`'s implementation and the `&own *b` handover with `deinit_emptied`: RFC-0301 section 4;
> - `[T; N]` as `Array<T, N>` and the `array` key: RFC-0132 section 3.4;
> - user pointer types and exposing metadata (former open questions 2 and 5): RFC-0026 open questions 6 and 7;
> - the split of sizedness (former open question 9): RFC-0027 open question 7;
> - the candidates for later default aspects, `Discard` and `Move`: RFC-0089 open question 1 and RFC-0308.
>
> Sections 1c and 1d were reordered. The other open questions were renumbered.

> **Status — accepted (2026-12-26).** Accepted by the language owner, 2026-12-26, after the rewrite (metel-docs#956), three bounded review rounds, and the split that moved every part resting on a non-integrated RFC to its owner (metel-docs#959)

> **Status — integrated (2026-12-26).** Spec text landed in a new chapter, Sized and unsized types, and in arrays, List, borrow checking, dereference, lang items, super-aspects, negative implementations, implementing an aspect and the grammar; the implementation is metel-core#2594

## Summary

A type is **sized** when its size is known from the type. `[T]`, a run of `T`s whose length a value carries, is
**unsized**: it is used behind a pointer, `&[T]` or `&var [T]`, and the pointer carries the length. `[T]` is shorthand
for the lang item `Slice<T>`.

`Sized` is a **default aspect**: every type parameter and associated type has it as an implied bound, and `T: ~Sized`
suppresses it, so that a parameter may be instantiated with an unsized type. A std pointer type that may point to an
unsized value implements the marker aspect `CoerceUnsized`, and one conversion, **unsizing**, turns `P<[T; N]>` into
`P<[T]>` for every such pointer type `P`.

The kind is general: other RFCs add their unsized types to it and their pointer types to `CoerceUnsized`, each when it
is integrated (Interactions).

Nothing here is accepted or implemented. Syntax not already in the spec is illustrative.

---

## Motivation

1. **The spec still describes `[T]` as a value.** It is a `Copy` view that carries no borrow (`spec.types.arrays`),
   the interim model RFC-0124's open question 2 adopted on 2026-09-29 until anchors existed. Anchors are integrated
   (RFC-0067, RFC-0303), so the interim can end: a slice is a reference, checked as every reference is.
2. **The references already assume it.** RFC-0067 desugars `&[T]` to `Ref<'a, [T]>` and declares the target of `Ref`
   unsized-capable, but no rule says what an unsized type may do.
3. **One kind for every type whose size only the pointer knows.** Text, owned objects and owned slices have the same
   shape as `[T]`. A kind with one set of rules, and one marker for the pointers, lets each later type join it without
   a rule per pointer type.

---

## 1. Sized and unsized types

**1a. Unsized types.** `[T]`, for a sized `T`, is unsized: a run of `T`s whose length is not part of the type. It is
the only unsized type this RFC defines; another RFC adds one by stating that it is unsized, its metadata (section 3b)
and its places (section 4).

Every other type is sized when its parts are: a primitive, a reference or other pointer, a struct, enum, tuple or
record whose fields are sized, `[T; N]` for a sized `T`, and a type parameter whose effective bounds prove it sized
(section 2b).

**1b. No other unsized type.** A struct, enum, tuple, record or array that holds an unsized type by value is an error at
its declaration, so `struct Packet { id: u64, body: [u8] }` is rejected. Holding one behind a pointer is allowed:
`struct Packet<'a> { id: u64, body: &('a) [u8] }`. A user-defined unsized type, a struct whose last field is unsized, is
not part of this RFC (open question 2).

**1c. Where an unsized type may be written.** An unsized type, or a type parameter whose effective bounds do not prove
it sized (section 2b), may be written:

- as the target of a pointer type: `&[T]`, `&var [T]`, `Ref<'a, U>` with `U` unsized;
- as the argument of a type parameter bounded `~Sized` (section 2), and as an associated type bounded `~Sized`;
- in a type alias, which is expanded where it is used;
- as the type of a place reached through a pointer (section 4);
- as the target of an `extend` and the subject of a bound (`extend<T: Show> [T]: Show`, `where S: Shape`).

It may not be the type of a local, a parameter, a result, a field, an element, a capture by value or a value
expression. Each is an error where the type is written.

**1d. Names.** `[T]` is shorthand for the nominal std type `Slice<T>`, with the lang key `slice` (RFC-0249), as `&T` is
for `Ref<'a, T>` (RFC-0067 section 1). This answers metel-core#1123 for the slice: it has no special form in the type
system.

| Written | Is | Key | Kind |
|---|---|---|---|
| `[T]` | `Slice<T>` | `slice` | unsized |
| `&[T]`, `&('a) [T]` | `Ref<'a, Slice<T>>` | `ref` | sized |
| `&var [T]` | `RefVar<'a, Slice<T>>` | `ref_var` | sized |

`Slice<T>` has no anchor parameter of its own and keeps every anchor in `T` (`&('b) Slice<&('a) i64>` lives within `'a`
and `'b`): it is the run of values, and the pointer to it carries the borrow's anchor. The spec's present long name
`Array<T>` for the view `[T]` is retired; the name `Array` is left for the fixed array (RFC-0132 section 3.4).
`[T]` stays the preferred spelling; an `extend<T> [T]: A` and an `extend<T> Slice<T>: A` are one implementation.

## 2. Generic parameters

**2a. Sized by default.** A type parameter is sized: it can be instantiated only with a sized type, and in its body a
value of that type may be held, passed, returned and moved. This is every parameter written today, so no program
changes.

**2b. `T: ~Sized`.** `Sized` is a **default aspect**: std declares it with a lang key, the compiler implements it for
every sized type, no program implements it (`T0045`), and every type parameter and associated type has it as an
implied bound. A bound `~A` suppresses the implied bound of a default aspect `A`, so a parameter bounded `~Sized` may
also be instantiated with an unsized type:

```metel
@lang::sized aspect Sized { }                  // in std::lang

@lang::ref pub copy struct Ref<'a, T: ~Sized> { .. }
fun total<S: Sum + ~Sized>(s: &S) -> i64 { s.sum() }
```

In the body, `T` may be held by value only when its bounds prove it sized: the implied bound, or an aspect among its
bounds that requires `Sized`. So `fun f<T: ~Sized>(x: T)` is an error at `x`, and `fun id<T: A + ~Sized>(x: T) -> T`
is not when `A` requires `Sized`. `~` applies only to a default aspect; `T: ~Shape` is an error, and so is
`T: Sized + ~Sized`. Writing `T: Sized` is allowed and changes nothing.

`~Sized` and `!Sized` differ: `~Sized` removes the implied bound, so `T` may be sized or not, while `!Sized` is a
negative bound (`spec.declarations.aspects.negative-bounds`) that requires `T` not to be sized. `!Sized` alone leaves
the implied `Sized` in force and so cannot be satisfied; it is written with `~Sized`, `T: ~Sized + !Sized`, when a body
accepts only unsized types. No program writes an implementation of `Sized`, positive or negative:
`extend S: !Sized;` is `T0045` as `extend S: Sized;` is.

**Where an opt-out applies.** `~A` modifies the implied bound of one binder, written where that binder's bounds are:

- a type parameter: its parameter list or a `where` clause of its declaration; the opt-outs are collected from both
  before any bound is checked, so `<T: Sized> .. where T: ~Sized` is the error `T: Sized + ~Sized`;
- an associated type: the bound list of its declaration, `type Target: ~Sized;`, the only place its bounds are written.

Another RFC may add a binder with default aspects, stating where its opt-outs are written. A row or record binder has
no default aspects, and `where ..T: ~Sized` is an error. In an associated-type binding, `Deref<Target = U>`, `U` must
satisfy both the associated type's declared bounds and its own: `A<Item = [i64]>` is an error when `A` declares
`type Item;`, since `Item` is implied `Sized`. `Sized` is the only default aspect today; one added later is suppressed
the same way, with no new syntax. The bound is a new form of `Bound`:

```text
Bound → "~" TypePath | ...
```

It is written wherever a bound is: in a parameter list, a `where` clause and an associated type's bounds.

**Default aspects in general.** `Sized` is the first default aspect, and the rule is stated for any:

- **Declaration.** A default aspect is a lang item that std declares as one; no program declares one. Its declaration
  says which positions it is implied in. `Sized` is implied for type parameters and associated types. An aspect's
  `Self` starts without it (section 2d): nothing is suppressed, and an aspect that needs a sized `Self` says so,
  `aspect A requires Sized`.
- **Default, not auto.** A default aspect is implied as a bound and suppressed with `~`. An aspect implemented for every
  type whose parts implement it, from which a type opts out with a negative implementation
  (`spec.declarations.aspects.negative-impls`), is not implied as a bound: generic code writes it. `~` applies only to
  default aspects.
- **Levels.** A default aspect may require a weaker one. Suppressing an aspect keeps those it requires, and suppressing
  a weaker level is written separately.
- **Suppressing is a promise of less.** A body with `T: ~A` may use only what holds without `A`, and a caller may pass
  more. Adding a default aspect implies it for every generic declaration that does not write `~A`. That breaks no
  program when it comes with the types that lack `A`, since no such type was used before: `~Sized` arrives with the
  unsized types. A default added after types without it are in use rejects their existing uses, so a later default
  aspect must ship with the release that brings its types. std's types adopt `~A` one at a time, as Swift's
  generalized its containers over `~Copyable`.

**2c. Associated types.** An associated type is sized unless bounded `~Sized`. `Deref` declares
`type Target: ~Sized;` (RFC-0242), so std's `List<T>` implements `Deref<Target = [T]>`, and the explicit `&*list` is a
`&[T]`, as is a method call's receiver access through it (`spec.ownership.dereference`).

**2d. `Self`.** In an aspect, `Self` starts without `Sized` (section 2b), so `[T]` may implement an aspect such as
`Show`.

- **Sized-only methods.** A method whose signature holds `Self` by value (`fun into(self)`, `fun make() -> Self`) is
  *sized-only*: it is declared and checked as if `Self` were sized, and a default body may hold `Self` by value. An
  implementation for an unsized type omits it, and it is not callable on an unsized `Self`.
- **`Copy`.** An unsized type is never `Copy`: its place cannot be read as a whole (section 4).
- **`Deinit`.** `[T]` has no `Deinit` of its own: its elements are dropped by whatever owns them. A `Deinit`
  implementation for an unsized type is an error.

**2e. Declared kind and inferred argument.** Whether a parameter is `~Sized` is declared, never inferred: a parameter
used only behind pointers is still sized unless it says so. Its argument is inferred as any argument is, and may be
unsized where the parameter allows it: `total(&*list)` instantiates `S` with `[i64]`. The kind is checked at every
application: an explicit or inferred argument, an associated-type binding, and a type alias after its expansion, so
with `struct Wrap<T> { v: &T }`, `type W<T> := Wrap<T>` makes `W<[i64]>` an error because `T` is sized. An expected
type does not instantiate a sized parameter with an unsized type: the argument's own type is inferred, and the result
then converts (section 5b).

## 3. Pointers to unsized values

**3a. `CoerceUnsized`.** std declares a marker aspect, a lang item (RFC-0249):

```metel
@lang::coerce_unsized aspect CoerceUnsized { }     // in std::lang

extend<'a, T: ~Sized> Ref<'a, T>: CoerceUnsized;
extend<'a, T: ~Sized> RefVar<'a, T>: CoerceUnsized;
```

A type implementing it has exactly one type parameter bounded `~Sized`, its **target**, wherever it stands among the
parameters. Its value holds a pointer to the target with the target's metadata (section 3b). The conversion of section
5b keeps the address and provenance and every other argument. The compiler relies on that contract, and cannot check it
from the declaration, so **only the standard library may implement `CoerceUnsized`** (`T0045` elsewhere). Another std
pointer type gets the rules by implementing it, in the RFC that defines it, which states what its conversion keeps
beside the address. A user type that holds a reference field is a struct, not a pointer, and does not convert.

**3b. Metadata.** A pointer to a sized value is an address. A pointer to an unsized value is an address and metadata:

| Target | Metadata |
|---|---|
| sized | none |
| `[T]` | the number of elements, a `u64` |

An RFC that adds an unsized type adds its row. The metadata is not a type a program names, and no operation reads it
except those of the target: `len()` on `[T]`. A pointer's metadata never changes while the pointer lives.

## 4. Unsized places

`*p`, for a pointer `p` to an unsized target, is a place (RFC-0242). For a `[T]` it may be:

- **borrowed or reborrowed**: `&*p`, `&var *p`, and the auto-borrow of a method call, which pass the metadata on;
- **indexed and sliced**: `(*p)[i]` is a sized element place; `(*p)[a..b]` is a place of type `[T]`, borrowed as
  `&(*p)[a..b]` with a new length. A borrow of a range borrows the whole indexed place, as an index does
  (`spec.ownership.borrow-checking.places-and-loans.legality-2`).

It may not be read, copied or moved as a whole, or assigned as a whole (`*p = v`), since none of these has a size to
use. An element of a `[T]` behind `&var` may be assigned, `(*p)[i] = v`, when `T: Discard`
(`spec.ownership.ownership-classes`): the new value is written first and the old one is dropped after, so the element
is initialized throughout. A linear element cannot be assigned; exchanging it needs an operation that returns the old value, which this RFC does
not add (open question 5).
Nothing may be moved out of an element, or out of a place under one, through any pointer, as moving out of an array
element is not allowed (RFC-0137). A `Copy` element may be read. A panic in the drop of an element replaced by
assignment leaves the new element in place. A size or alignment query on an unsized type is an error; on a value
through a pointer it is open question 3.

Drop checking is unchanged: dropping a `[T]` uses what dropping a `T` uses
(`spec.ownership.borrow-checking.liveness.legality-2` clause 3, applied to the elements).

## 5. The unsizing conversion

**5a. Unsizing.** A type `S` **unsizes to** `U` when `S` is `[T; N]` and `U` is `[T]`; the metadata is `N`. An RFC that
adds an unsized type may add a case. An unsized `S` does not unsize further.

**5b. The conversion.** A value of `P<.., S>` converts to `P<.., U>`, for a type `P` that implements `CoerceUnsized`, when
`S` unsizes to `U` and every other argument of `P` is the same:

```metel
let a: [i64; 3] := [1, 2, 3];
let s: &[i64] := &a;                         // Ref<[i64; 3]> to Ref<[i64]>, length 3
```

It applies implicitly at the positions where a concrete value becomes an aspect object today
(`spec.declarations.aspects.dyn-aspect.legality-6`): a binding, a `var` reassignment, an argument, a return value, a
`break` value, an ascription, a struct-literal field and an array-literal element. The target is not moved. The
anchors of `P` are kept, so `&('a) [T; N]` becomes `&('a) [T]`. An exclusive reference converts as a reborrow:
`&var a` converted to `&var [i64]` holds the exclusive loan of `a` while the converted reference is live. The positions
are those of that rule with its limits: a heterogeneous array literal converts its elements only where it is bound
with a declared element type. The reverse is rejected: a `&[T]` is not a `&[T; N]`, since no length in the type can
match a length known only at run time.

**5c. One pointer deep.** Only the target of the outermost pointer changes. `&&[i64; 3]` does not become `&&[i64]`,
and `Option<&[i64; 3]>` does not become `Option<&[i64]>`: the inner pointer would have to gain metadata in memory that
the outer one does not own. A program converts the inner value where it reaches it, after a `match` or inside a `map`
whose closure states the result type.

**5d. Not through callables.** Unsizing applies to a value at the positions of section 5b, never to the parameters or
result of a callable: a `fun(&[i64])` does not become a `fun(&[i64; 3])`, since no adapter supplies the length. A
program writes the adapter, `|a| read(a)`, where the argument converts at the call. The callable conversions are
RFC-0303's instantiation of quantified anchors and RFC-0232's widening; neither is unsizing.

**5e. No bare `[T; N]` to `[T]`.** `[T]` has no values, so the conversion the spec states today for bare arrays
(`spec.types.arrays`) becomes the case `P = Ref`: `let a := [1, 2, 3]; let nums: &[i64] := &a;`. How long a temporary
borrowed in a `let` initializer lives, as in `let nums: &[i64] := &[1, 2, 3];`, is open question 4. A function that
took `[i64]` takes `&[i64]`, and a caller passes `&a`.

**5f. `Deref` is not unsizing.** `&*list` reaches a `[T]` through `Deref` (section 2c), not unsizing: the target is a
different value, not the same value seen with less type information. This RFC adds no implicit conversion from
`&List<T>` to `&[T]`; a program writes `&*list` or `list.as_slice()`.

**5g. Obligations.** Unsizing changes what the type says, not what the value owes. A `[T]` is linear when `T` is. A
borrowing conversion moves no ownership, so the lender keeps the obligation: `let view: &[Ticket] := &tickets` is
allowed for `tickets: [Ticket; 2]` of a linear `Ticket`.

## 6. What changes in programs

- **Slices.** `[T]` written as a type becomes `&[T]`, and `&var [T]` is a mutable slice. A tool rewrites the corpus by
  type: a parameter, local or field of type `[T]` becomes `&[T]`, an argument of type `[T; N]` becomes `&a`, and an
  argument from a `List<T>` keeps `.as_slice()`, migrated to return `&[T]`. A field of type `[T]` gains an anchor
  parameter on its struct, as a reference field does (RFC-0067). A result of type `[T]` becomes `&[T]` when its slice
  borrows a parameter, its origin then following elision (`fun same(s: &[i64]) -> &[i64] { s }`); one whose slice
  borrows a local cannot (`T0020`), and the tool reports it for an ownership decision, such as a `List<T>`, and does
  not rewrite it.
- **Generic code.** Unchanged unless it wants unsized arguments.

---

## Alternatives Considered

**Keep `[T]` as a `Copy` view (RFC-0124 option b).** No spelling change, but `[T]` would be a reference that is not
written as one, with its own borrow rules beside `&T`, and every later type whose size only the pointer knows would need
the same exception. A model for slices alone is the local exception this rewrite removes.

**A closed list of pointer kinds** (the first version). Each new std pointer type would extend the list. A marker aspect
names the property instead, as `Reborrow` does.

**Rust's `T: ?Sized`.** It removes a bound that is not written, and Rust has no other bound of that kind, though
Rust's later work on sizedness adds more default bounds that need opting out of. RFC-0067 used it; that use reads as
`T: ~Sized`. `T: !Sized` would mean "never sized", which is wrong.

**A prefix word, `unsized T`.** The first spelling of this rewrite, beside `record` and `row`. It reads well for one
default, but each later default aspect would need a word of its own. `~A` is Swift's spelling for suppressing a
default conformance (`~Copyable`, `~Escapable`), chosen there for the same reason.

**Unsized by default, with a `Sized` bound.** Every generic body that holds a `T` would need the bound. Sized is the
common case.

**Inferring `~Sized` from use.** A parameter used only behind pointers could be taken as unsized. Then a body change,
holding a `T` in a local, would change which callers type-check, and the signature would stop saying it.

**User-defined unsized types now.** A struct with an unsized last field (Rust's custom DSTs) needs metadata for the
struct, layout rules and construction through unsafe code. No RFC needs it yet (open question 2).

---

## Open Questions

1. *(Answered by section 2d, review 2026-12-25: sized-only methods, which an unsized implementation omits.)* **By-value
   `Self` methods of an unsized implementation.** Rust requires the method unless `where Self: Sized` is written on it.
2. **User-defined unsized types.** A struct with an unsized last field. Not needed by any RFC yet.
3. **The size of a value through a pointer.** A query that reads the metadata (Rust's `size_of_val`) waits for the
   layout rules (metel-core#2515).
4. **Temporaries borrowed by a `let`.** `let nums: &[i64] := &[1, 2, 3];` borrows a temporary. The spec ends a
   temporary's loans at the end of its statement unless a rule extends it, and states no such rule. Rust extends the
   temporary to the binding's scope. Proposed: the same extension, stated in borrow checking, for a borrow that is the
   whole initializer.
5. **Exchanging a linear element.** `(*p)[i] = v` needs `T: Discard` (section 4). A linear element can be exchanged only
   by an operation that returns the old value, such as Rust's `mem::swap` and `mem::replace`; the spec has none for
   element places yet.

---

## Integration

Integration changes these spec rules, each tested by fixtures for the cases above:

- `spec.grammar`: `Bound` gains `"~" TypePath` (section 2b); `[T]` desugars to `Slice<T>` (section 1d).
- `spec.declarations.aspects.super-aspects` and `spec.declarations.aspects.negative-impls`: checking `extend S: A`
  for an `A` that requires `Sized` uses the compiler's own `Sized` (section 1a), as positive bound lookup does; a
  negative bound `T: !Sized` is decided by the same predicate; and the bodyless `extend S: !Sized;` is `T0045`, an
  exception to the negative-implementation chapter's rule that the bodyless form is always valid.
- `spec.types.arrays`: `[T]` is unsized, not a `Copy` view; the bare `[T; N]` to `[T]` conversion becomes `&[T; N]` to
  `&[T]` (section 5e); the long name `Array<T>` for the view is retired (section 1d).
- `spec.ownership.borrow-checking`: the loan for "a coercion of a place to a view `[T]`" becomes the loan of the
  borrow that section 5b converts; range borrows (section 4).
- `spec.ownership.dereference` and `spec.attributes.lang-items`: `Deref` declares `type Target: ~Sized`; the lang key
  table gains `sized`, `slice` and `coerce_unsized`, each with the declaration it requires (`Sized`, `Slice<T>`,
  `CoerceUnsized`), and `Ref` and `RefVar` declare `T: ~Sized` and implement `CoerceUnsized`.
- `spec.declarations.aspects.dyn-aspect`: unchanged; `dyn A` keeps its present meaning until RFC-0274, and a
  `[dyn A]` becomes a `&[dyn A]` like any slice.
- `spec.types.list`: `as_slice` returns `&[T]`, `List::from` takes a `&[T]` and copies its elements, and `List<T>`
  implements `Deref<Target = [T]>` (section 2c).
- `spec.types.primitives` and `spec.types.arrays`: indices are `u64`, and a range of `u64` indexes a `[T]` place
  (section 4).
- `spec.declarations.aspects.implementing-an-aspect`: an implementation provides every method of the aspect except the
  sized-only ones, which an implementation for an unsized type omits (section 2d).

## Interactions

- **RFC-0124.** Answers its open question 2 with option (a); `&var [T]` is its open question 1's mutable slice. Its
  open question 7 (composing `[T]` with a pointer type) is answered by sections 3 and 5 for references, and by
  RFC-0289 section 6 for `Box`; dynamic-size allocation stays with RFC-0143.
- **RFC-0067.** `Ref` and `RefVar` declare `T: ~Sized`; the desugaring of `&[T]` is unchanged.
- **RFC-0242.** `Deref` and its relatives declare `type Target: ~Sized`. Places through a pointer to an unsized target
  follow section 4.
- **RFC-0249.** The keys `sized`, `slice` and `coerce_unsized` are new; the planned `unsized` key is not needed.
- **RFC-0122.** Drop checking for unsized targets is section 4's last paragraph; no rule changes.
- **metel-core#1123.** Answered for `[T]` by section 1d, and for `[T; N]` by RFC-0132 section 3.4.
- **Rules that other RFCs add to this one** (moved there on 2026-12-26): RFC-0274 section 9a (existentials and
  function types), RFC-0277 section 1 (`str`), RFC-0289 section 6 (`Box`), RFC-0301 section 4 (`RefOwn`), RFC-0132
  section 3.4 (`Array<T, N>`), RFC-0026 open questions 6 and 7, RFC-0027 open question 7, RFC-0089 open question 1
  and RFC-0308 (later default aspects).

---

## References

- RFC-0124 (Sequence types), `1-under-review`: open questions 1, 2 and 7.
- RFC-0067 (Lifetime anchors), `3-integrated`: `Ref<'a, T>` and the desugaring of `&[T]`.
- RFC-0053 (Fixed-size arrays), `4-implemented`: the bare `[T; N]` to `[T]` conversion that section 5e replaces.
- RFC-0126 (`T[]` as a `Copy` borrowed view), `4-implemented`: the interim model that section 6 ends.
- RFC-0171 (Prefix array syntax `[T]` and `[T; N]`), `4-implemented`: the spelling is kept; `[T]` names the unsized type.
- Rust: `Sized`, `?Sized`, `CoerceUnsized` and `Unsize`; the Rust Reference, "Dynamically Sized Types".
- Swift: `~Copyable` and `~Escapable` (SE-0390, SE-0446).

---

## Decision

**Outcome:** accepted (2026-12-26, language owner) after the rewrite (metel-docs#956), three bounded review rounds
and the split (metel-docs#959); integrated 2026-12-26. Implementation: metel-core#2594.
**Target:** v0.18.0, Storage contract.
