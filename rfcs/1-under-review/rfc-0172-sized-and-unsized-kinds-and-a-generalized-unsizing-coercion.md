---
id: rfc-0172
title: "Sized and Unsized Kinds, and a Generalized Unsizing Coercion"
date: '2026-10-01'
status: under-review
bucket: extended
updated: '2026-12-25'
tracking: 'https://github.com/metel-lang/metel-core/issues/2452'
---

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

## Summary

A type is **sized** when its size is known from the type. Three kinds of type are **unsized**: `[T]`, a run of `T`s
whose length a value carries; `str`, a text (RFC-0277); and an existential that holds its hidden value by value, such
as `Dyn<A>` (RFC-0274 section 8). An unsized type is used behind a pointer: `&[T]`, `&var [T]`, `&str`, `Box<str>`,
`Box<Dyn<Shape>>`. The pointer carries what the type leaves out, the length or the evidence.

Generic parameters are sized by default; `T: ~Sized` lets a parameter be instantiated with an unsized type. A std
pointer type that may point to an unsized value implements the marker aspect `CoerceUnsized`, and one conversion,
**unsizing**, turns `P<[T; N]>` into `P<[T]>` and `P<C>` into `P<exists<T: A> T>` for every such pointer type `P`.

Nothing here is accepted or implemented. Syntax not already in the spec is illustrative.

---

## Motivation

1. **Four RFCs rest on unsized types that are not defined.** RFC-0067 desugars `&[T]` to `Ref<[T]>` and `&str` to
   `Ref<str>` and declares `Ref<'a, T: ?Sized>`. RFC-0277 lists `str` as unsized. RFC-0274 section 8 makes `Dyn<A>`
   unsized and has packing be "RFC-0172's general unsizing coercion". RFC-0289 section 6 gives `Box<[T]>`, `Box<str>`
   and `Box<Dyn<A>>` and converts to them by the same rule. None of them says what an unsized type may do.
2. **The spec still describes `[T]` as a value.** It is a `Copy` view that carries no borrow
   (`spec.types.arrays`), the interim model RFC-0124's open question 2 adopted on 2026-09-29 until anchors existed.
   Anchors are integrated (RFC-0067, RFC-0303), so the interim can end: a slice is a reference, checked as every
   reference is.
3. **One model for three types.** Slices, texts and owned objects are the same shape: a value whose size only the
   pointer knows. One rule for them keeps one spelling for each (`&[T]`, `&str`, `&Dyn<A>`, `Box<..>` of each) and no
   rule per pointer type.

---

## 1. Sized and unsized types

**1a. Unsized types.** These types are unsized:

- `[T]`, for a sized `T`: a run of `T`s. The run's length is not part of the type.
- `str`: a text in UTF-8 (RFC-0277). Its length in bytes is not part of the type.
- `exists<T: B> Body` when `Body` holds `T` by value, directly or in a field (RFC-0274 section 8 rule 1), and so
  `Dyn<A>`.

A written function type is one of these existentials: RFC-0274 section 9 makes `fun(X): Y` a `Dyn` of a callable
aspect, unsized except as a parameter's type, where it is generic over the closure. A closure's own type is sized.

Every other type is sized when its parts are: a primitive, a reference or other pointer, a struct, enum, tuple or
record whose fields are sized, `[T; N]` for a sized `T`, and a type parameter whose effective bounds prove it sized
(section 2b).

**1b. No other unsized type.** A struct, enum, tuple, record or array that holds an unsized type by value is an error at
its declaration, so `struct Packet { id: u64, body: [u8] }` is rejected. Holding one behind a pointer is allowed:
`struct Packet { id: u64, body: Box<[u8]> }`. A user-defined unsized type, a struct whose last field is unsized, is
not part of this RFC (open question 3).

**1d. Names.** Each built-in form is shorthand for a nominal std type with a lang key (RFC-0249), as `&T` is for
`Ref<'a, T>` (RFC-0067 section 1). This answers metel-core#1123: the array types have no special form in the type
system.

| Written | Is | Key | Kind |
|---|---|---|---|
| `[T]` | `Slice<T>` | `slice` | unsized |
| `[T; N]` | `Array<T, N>` | `array` | sized |
| `str` | `str` | `str` | unsized |
| `&[T]`, `&('a) [T]` | `Ref<'a, Slice<T>>` | `ref` | sized |
| `Box<[T]>` | `Box<Slice<T>>` | `box` | sized |

`Slice<T>` has no anchor parameter of its own and keeps every anchor in `T` (`Box<Slice<&('a) i64>>` lives within
`'a`): it is the run of values, and the pointer to it carries the borrow's anchor (`Ref<'a, Slice<T>>`) or
none (`Box<Slice<T>>`). `Array` names the owned fixed array, as in Rust, so the spec's present long name `Array<T>` for
the view `[T]` is retired; `Array<T, N>` needs a compile-time `N`, which RFC-0132 provides (metel-core#726), and until
then `[T; N]` stays a form of its own. `[T]` and `[T; N]` stay the preferred spellings; an `extend<T> [T]: A` and an
`extend<T> Slice<T>: A` are one implementation.

**1c. Where an unsized type may be written.** An unsized type, or a type parameter whose effective bounds do not prove
it sized (section 2b), may be written:

- as the target of a pointer type: `&[T]`, `&var str`, `Box<Dyn<A>>`, `Ref<'a, U>` with `U` unsized;
- as the argument of a type parameter bounded `~Sized` (section 2), and as an associated type bounded `~Sized`;
- in a type alias, which is expanded where it is used (`type Dyn<A> := exists<T: A> T`);
- as the type of a place reached through a pointer (section 4);
- as the target of an `extend` and the subject of a bound (`extend str: Show`, `where S: Shape`).

It may not be the type of a local, a parameter, a result, a field, an element, a capture by value or a value
expression. Each is an error where the type is written.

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

@lang::ref pub copy struct Ref<'a, T: ~Sized> { ptr: *const T }
fun area_of<S: Shape + ~Sized>(s: &S) -> f64 { s.area() }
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
- an associated type: the bound list of its declaration, `type Target: ~Sized;`, the only place its bounds are written;
- an existential's hidden type: its binder, `exists<T: Show + ~Sized> &T`.

A row or record binder has no default aspects, and `where ..T: ~Sized` is an error. In an associated-type binding,
`Deref<Target = U>`, `U` must satisfy both the associated type's declared bounds and its own: `A<Item = [i64]>` is an
error when `A` declares `type Item;`, since `Item` is implied `Sized`. `Sized` is the only default aspect today; one added later is
suppressed the same way, with no new syntax. The bound is a new form of `Bound`:

```text
Bound → "~" TypePath | ...
```

It is written wherever a bound is: in a parameter list, a `where` clause and an associated type's bounds.

**Default aspects in general.** `Sized` is the first default aspect, and the rule is stated for any:

- **Declaration.** A default aspect is a lang item that std declares as one; no program declares one. Its declaration
  says which positions it is implied in. `Sized` is implied for type parameters, associated types and existential
  hidden types. An aspect's `Self` starts without it (section 2d): nothing is suppressed, and an aspect that needs a
  sized `Self` says so, `aspect A requires Sized`.
- **Default, not auto.** A default aspect is implied as a bound and suppressed with `~`. An *auto* aspect, implemented
  for every type whose parts implement it, as `Send` would be (RFC-0080), is not implied as a bound: generic code
  writes `T: Send`, and a type opts out with a negative implementation, `extend Type: !Send;`
  (`spec.declarations.aspects.negative-impls`). `~` applies only to default aspects.
- **Levels.** A default aspect may require a weaker one, as a split of sizedness would (open question 9). Suppressing an
  aspect keeps those it requires: `T: ~Sized` would keep a weaker level, and suppressing that is written separately.
- **Suppressing is a promise of less.** A body with `T: ~A` may use only what holds without `A`, and a caller may pass
  more. Adding a default aspect implies it for every generic declaration that does not write `~A`. That breaks no
  program when it comes with the types that lack `A`, since no such type was used before: `~Sized` arrives with the
  unsized types. A default added after types without it are in use rejects their existing uses (`identity(ticket)` for
  a linear `ticket` under a later default `Discard`), so a later default aspect must ship with the release that
  brings its types. std's types adopt `~A` one at a time, as Swift's generalized its containers over `~Copyable`.
- **Candidates.** Two other aspects may become default ones, each recorded with the RFC that owns it: `Discard`, so
  that code accepting linear values writes `T: ~Discard` (RFC-0089 open question 1), and `Move`, for values that
  must not be moved (RFC-0067 open question 7).
- **Existentials.** An existential's hidden type has the default aspects unless the existential suppresses them:
  `exists<T: Shape> T` hides a sized type, and packing a `[i64]` into it is an error (section 5a). A default aspect is a
  fact about the hidden type and is not forwarded to the existential through RFC-0274 section 8 rule 6: `Dyn<A>`
  does not implement `Sized`, or any aspect that requires it, by that rule. What an existential implements on its own
  account follows from its body as for any type: `exists<T: ~Sized> &T` is sized because its body is a pointer.
- **Hidden unsized types.** `exists<T: Show + ~Sized> &T` is a sized existential with one layout whatever is packed:
  the evidence table, the address and one metadata word. Every unsized type of section 1a has exactly one word of
  metadata, a length or a table, and a sized hidden type leaves the word unused; packing `&i64` and packing `&[i64]`
  give values of the same layout. It is packed and opened as a value (RFC-0274 section 3): opening gives a `&T` for a
  fresh `T: Show + ~Sized`, statically, and at run time the original address and metadata, so a body cannot use it as
  a `&[i64]`. The equivalence of RFC-0274 section 8 rule 2, `P<exists<T: B> Body>` is `exists<T: B> P<Body>`, holds
  only where `B` proves `T` sized, since a pointer to an unsized existential has one table, not a metadata word and a
  table.

**2c. Associated types.** An associated type is sized unless bounded `~Sized`. `Deref` declares
`type Target: ~Sized;` (RFC-0242), so `List<T>` dereferences to `[T]` and `String` to `str`, and `&*list` is a
`&[T]`.

**2d. `Self`.** In an aspect, `Self` starts without `Sized` (section 2b), so `str` and `[T]` may implement an aspect such as
`Show`, and `Dyn<A>` implements `A` (RFC-0274 section 8 rule 6).

- **Sized-only methods.** A method whose signature holds `Self` by value (`fun into(self)`, `fun make() -> Self`) is
  *sized-only*: it is declared and checked as if `Self` were sized, and a default body may hold `Self` by value. An
  implementation for an unsized type omits it, and it is not callable on an unsized `Self`, except that RFC-0274
  section 8 rule 5 calls it through an owning pointer on the sized hidden value.
- **`Copy`.** An unsized type is never `Copy`: its place cannot be read as a whole (section 4). A `Copy` bound of an
  existential is a fact about the hidden value, used by an explicit operation that copies it into new storage
  (RFC-0286 section 6, as amended).
- **`Deinit`.** `[T]` and `str` have no `Deinit` of their own; their destruction is section 4's. An existential is
  destroyed as its hidden value is, through the table. A `Deinit` implementation for an unsized type is an error.

**2e. Declared kind and inferred argument.** Whether a parameter is `~Sized` is declared, never inferred: a parameter
used only behind pointers is still sized unless it says so. Its argument is inferred as any argument is, and may be
unsized where the parameter allows it: `area_of(&*slice)` instantiates `S` with `[i64]`. The kind is checked at every
application: an explicit or inferred argument, an associated-type binding, and a type alias after its expansion, so
`type R<T> := Box<T>` makes `R<[i64]>` an error because `T` is sized. An expected type does not instantiate a sized
parameter with an unsized type: with `Box<[i64]>` expected, `Box::new([1, 2, 3])` infers `T = [i64; 3]` from its
argument, and the result then converts (section 5b).

## 3. Pointers to unsized values

**3a. `CoerceUnsized`.** std declares a marker aspect, a lang item (RFC-0249):

```metel
@lang::coerce_unsized aspect CoerceUnsized { }     // in std::lang

extend<'a, T: ~Sized> Ref<'a, T>: CoerceUnsized;
extend<'a, T: ~Sized> RefVar<'a, T>: CoerceUnsized;
extend<'a, T: ~Sized> RefOwn<'a, T>: CoerceUnsized;    // RFC-0301
extend<T: ~Sized> Box<T>: CoerceUnsized;                // RFC-0289
```

A type implementing it has exactly one type parameter bounded `~Sized`, its **target**, wherever it stands among the
parameters: `T` in `Box<T, A>`. Its value holds a pointer to the target with the target's metadata (section 3b), and
may hold other fields, such as an allocator handle that makes a box wider (RFC-0289 section 10.1). The conversion of
section 5b keeps the address and provenance, every other argument and field, and the allocation's custody; the value is
later released by the same protocol, which reads the length or the table it needs from the metadata, a length of zero
included. The compiler relies on that contract, and cannot check it from the declaration, so
**only the standard library may implement `CoerceUnsized`** (`T0045` elsewhere), as with `OwnsTarget` (RFC-0289
section 2a). `Rc`, `Arc`, arena boxes and raw pointers (RFC-0026) get the rules by implementing it, not by their names.
A user type that holds a `Box<T>` field is a struct, not a pointer, and does not convert (open question 2).

**3b. Metadata.** A pointer to a sized value is an address. A pointer to an unsized value is an address and metadata:

| Target | Metadata |
|---|---|
| sized | none |
| `[T]` | the number of elements, a `u64` |
| `str` | the number of bytes, a `u64` |
| `exists<T: B> Body` | the table of RFC-0274 section 8 rule 2: the evidence for each bound, and the hidden type's size, alignment and destructor |

The metadata is not a type a program names, and no operation reads it except those of the target: `len()` on `[T]` and
`str`, the dispatch of a method through `Dyn<A>`. A pointer's metadata never changes while the pointer lives.

## 4. Unsized places

`*p`, for a pointer `p` to an unsized target, is a place (RFC-0242). It may be:

- **borrowed or reborrowed**: `&*p`, `&var *p`, and the auto-borrow of a method call, which pass the metadata on.
  `&var str` is such a borrow; std offers no method that changes a `str`'s bytes in the first version (RFC-0277). An
  `&var Dyn<A>` is an exclusive view of one hidden value, through which its methods may change it; it is not a slot,
  and the value cannot be replaced through it. Replacing a stored object goes through `&var Box<Dyn<A>>`, which is
  invariant in its target;
- **indexed and sliced**: `(*p)[i]` is a sized element place of a `[T]`; `(*p)[a..b]` is a place of type `[T]`, borrowed
  as `&(*p)[a..b]` with a new length, and a byte range of `str` is a place of type `str`, with RFC-0277's check that
  both ends fall on character boundaries. A borrow of a range borrows the whole indexed place, as an index does
  (`spec.ownership.borrow-checking.places-and-loans.legality-2`);
- **opened**, for an existential, as RFC-0274 section 3 says;
- **dropped** by its owner: dropping a `Box<[T]>` drops its `len` elements in order, dropping a `Box<Dyn<A>>` runs the
  destructor in the table, and dropping a `Box<str>` drops nothing before the storage is released (RFC-0289 section 4).

It may not be read, copied or moved as a whole, or assigned as a whole (`*p = v`), since none of these has a size to
use. An element of a `[T]` behind `&var` may be assigned, `(*p)[i] = v`, when `T: Discard`
(`spec.ownership.ownership-classes`): the new value is written first and the old one is dropped after, so the element
is initialized throughout. A linear element is exchanged instead, `swap` or `replace`, which return the old value. Nothing may be
moved out of an element, or out of a place under one, even through an owning pointer: `let x := (*b)[i]` for
`b: Box<[String]>` is an error, as moving out of an array element is (RFC-0137), so a `Box<[T]>`'s elements are
always all initialized. A `Copy` element may be read.

**Handing over the whole target.** `&own *b` (RFC-0301) moves the target out of an owning pointer without moving it in
memory. The holder ends it exactly once, by dropping it or passing it on, and frees no storage. `b` is empty from the
handover on. Its storage is released once, when `b` is dropped, by RFC-0301's `deinit_emptied`, which reads the
length or the table from `b`'s metadata and drops nothing. An empty pointer to an unsized target cannot be refilled,
since that needs a whole assignment.

**A panicking element destructor.** When an owned `[T]` is destroyed, by its owning pointer's drop, and dropping one
element panics, the remaining elements are still dropped, as RFC-0143 section 6.4 states for buffers, and then the
storage is released. A panic in the drop of an element replaced by assignment leaves the new element in place. A size or alignment query on an unsized
type is an error; on a value through a pointer it is open question 4.

Drop checking is unchanged: dropping a `[T]` uses what dropping a `T` uses
(`spec.ownership.borrow-checking.liveness.legality-2` clause 3, applied to the elements), and an existential is a type
whose destruction is not known (clause 6).

## 5. The unsizing conversion

**5a. Unsizing.** A type `S` **unsizes to** `U` when:

- `S` is `[T; N]` and `U` is `[T]`; the metadata is `N`.
- `U` is an unsized `exists<T: B> Body`, and there is a sized witness `C` such that `S` is exactly `Body` with `C` for
  `T`, `C` satisfies `B`, and RFC-0274's packing judgment holds in full: the existential's own anchor holds the anchors
  of what it hides (RFC-0303 section 4), the opened anchors stay hidden, a quantified anchor does not escape its call,
  a linear `C` needs a linear existential when ownership moves into it, and the destruction effects of the whole
  `Body` with `C` for `T` fit the existential's (RFC-0305 section 4). The metadata is built after the judgment holds:
  the evidence for `B` comes from `C`, and the size, alignment, drop glue and destruction effects from the whole
  packed body, so packing `.{ .state: C, .guard: Guard }` keeps `Guard`'s destructor. `Dyn<Shape>` from `Circle`, and `Dyn<Show>` from `[i64; 3]`. When `Body` is not `T` and the witness
  is not determined by `S`, the packing is written explicitly (RFC-0274 section 3). A sized existential, such as
  `exists<T: A> &T`, is not a target of unsizing: it is packed as a value, as RFC-0274 section 3 says.

An unsized `S` does not unsize further: `[T]` does not become `Dyn<A>`, since its table would need a size.

**5b. The conversion.** A value of `P<.., S>` converts to `P<.., U>`, for a type `P` that implements `CoerceUnsized`, when
`S` unsizes to `U` and every other argument of `P` is the same:

```metel
let a: [i64; 3] := [1, 2, 3];
let s: &[i64] := &a;                         // Ref<[i64; 3]> to Ref<[i64]>, length 3
let b: Box<[i64]> := Box::new([1, 2, 3]);    // Box<[i64; 3]> to Box<[i64]>
let d: &Dyn<Shape> := &circle;               // packing, RFC-0274 section 8 rule 3
```

It applies implicitly at the positions where a concrete value becomes an aspect object today
(`spec.declarations.aspects.dyn-aspect.legality-6`): a binding, a `var` reassignment, an argument, a return value, a
`break` value, an ascription, a struct-literal field and an array-literal element. The target is not moved. The
anchors of `P` are kept, so `&('a) [T; N]` becomes `&('a) [T]`, and so are the anchors of the target, which an
existential keeps in its own anchor (section 5a). An exclusive reference converts as a reborrow: `&var a` converted to
`&var [i64]` holds the exclusive loan of `a` while the converted reference is live. The positions are those of that rule
with its limits: a heterogeneous array literal converts its elements only where it is bound with a declared element
type. The reverse is rejected: a `&[T]` is not a `&[T; N]`,
since no length in the type can match a length known only at run time.

**5c. One pointer deep.** Only the target of the outermost pointer changes. `&Box<[i64; 3]>` does not become
`&Box<[i64]>`, and `Option<Box<[i64; 3]>>` does not become `Option<Box<[i64]>>`: the inner pointer would have to gain
metadata in memory that the outer one does not own. A program converts the inner value where it reaches it, after a
`match` or inside a `map` whose closure states the result type.

**5d. No bare `[T; N]` to `[T]`.** `[T]` has no values, so the conversion the spec states today for bare arrays
(`spec.types.arrays`) becomes the case `P = Ref`: `let a := [1, 2, 3]; let nums: &[i64] := &a;`. How long a
temporary borrowed in a `let` initializer lives, as in `let nums: &[i64] := &[1, 2, 3];`, is open question 6. A function
that took `[i64]` takes `&[i64]`, and a caller passes `&a`.

**5e. Not a conversion of this RFC.** `&String` to `&str` and `&List<T>` to `&[T]` go through `Deref` (section 2c,
RFC-0277 open question 2), not unsizing: the target is a different value, not the same value seen with less type
information. Adding an aspect to an object's bound is RFC-0286's.

**5f. Dropping a fact from an object.** An existential converts to one with fewer facts (RFC-0274 section 6). Two kinds
of fact differ:

- **The table is kept.** Forgetting a marker or `Copy` (RFC-0286 section 8 keeps both apart from the table of
  methods), and replacing an outlives bound by a larger one, change no representation. These convert as RFC-0286
  section 7 says, inside a container too: `List<Box<Dyn<P + Send>>>` converts to `List<Box<Dyn<P>>>`.
- **A new table.** Dropping an aspect with methods, or replacing one by a super-aspect, needs a table for the smaller
  bound. It is a conversion of the pointer value, as unsizing is, and one pointer deep (section 5c):
  `Box<Dyn<A + B>>` converts to `Box<Dyn<A>>`, and `List<Box<Dyn<A + B>>>` does not convert to `List<Box<Dyn<A>>>`.

RFC-0274 section 6 is amended so. Today's objects have one aspect with methods (RFC-0286 section 2), so only the first
kind arises before RFC-0274 lifts that limit.

**5g. Obligations.** Unsizing changes what the type says, not what the value owes. A `[T]` is linear when `T` is, and an
owning pointer (`Box`, `RefOwn`) to a linear target keeps the obligation: packing a linear value into one needs a
linear existential (RFC-0274 section 4), and until a consuming operation over the elements of a `[T]` is specified, an
owning pointer to `[T; N]` with a linear `T` does not convert to one to `[T]`. A borrowing conversion (`Ref`, `RefVar`)
moves no ownership, so the lender keeps the obligation: `let view: &Dyn<Display> := &tx` is allowed for a linear `tx`
(RFC-0089).

**5h. Not through callables.** Unsizing applies to a value at the positions of section 5b, never to the parameters or
result of a callable: a `fun(&[i64])` does not become a `fun(&[i64; 3])`, since no adapter supplies the length. A
program writes the adapter, `|a| read(a)`, where the argument converts at the call. The callable conversions are RFC-0303's
instantiation of quantified anchors, which changes no representation, and RFC-0232's widening. Of the widening,
forgetting `Copy` or a marker keeps the table (section 5f), and upcasting the principal from `Call` to `CallMut` to
`CallOnce` keeps it too, since a callable's table holds an entry for each call form its principal allows, as Rust's
vtable for `Fn` holds `call_mut` and `call_once`.

## 6. What changes in programs

- **Slices.** `[T]` written as a type becomes `&[T]`, and `&var [T]` is a mutable slice (RFC-0124 open question 1). A
  tool rewrites the corpus by type: a parameter, local or field of type `[T]` becomes `&[T]`, an argument of type
  `[T; N]` becomes `&a`, and an argument from a `List<T>` keeps `.as_slice()`, migrated to return `&[T]`, unless
  RFC-0277 open question 2 makes `Deref` conversion implicit. A field of type `[T]` gains an anchor parameter on its
  struct, as a reference field does (RFC-0067). A result of type `[T]` becomes `&[T]` when its slice borrows a
  parameter, its origin then following elision (`fun same(s: &[i64]) -> &[i64] { s }`); one whose slice borrows a local
  cannot (`T0020`), and the tool reports it for an ownership decision, `List<T>` or `Box<[T]>`, and does not rewrite it.
- **Texts.** `str` follows RFC-0277.
- **Aspect objects.** `dyn A` by value becomes `Box<Dyn<A>>` (RFC-0274 section 8 rule 4, RFC-0289 section 6).
- **Generic code.** Unchanged unless it wants unsized arguments.

---

## Alternatives Considered

**Keep `[T]` as a `Copy` view (RFC-0124 option b).** No spelling change, but `[T]` would be a reference that is not
written as one, with its own borrow rules beside `&T`, `str` would need the same exception, and `Box<[T]>` would have no
target type. Three unsized shapes are already designed as targets of pointers; a fourth model for slices alone is
the local exception this rewrite removes.

**A closed list of pointer kinds** (the first version). `Box`, `RefOwn`, `Rc` and an arena box are all std types, and
each would extend the list. A marker aspect names the property instead, as `OwnsTarget` and `Reborrow` do.

**Rust's `T: ?Sized`.** It removes a bound that is not written, and Rust has no other bound of that kind, though
Rust's later work on sizedness adds more default bounds that need opting out of. The corpus used it (RFC-0067,
RFC-0274, RFC-0301); those uses read as `T: ~Sized`. `T: !Sized` would mean "never sized", which is wrong.

**A prefix word, `unsized T`.** The first spelling of this rewrite, beside `record` and `row`. It reads well for one
default, but each later default aspect would need a word of its own. `~A` is Swift's spelling for suppressing a
default conformance (`~Copyable`, `~Escapable`), chosen there for the same reason.

**Unsized by default, with a `Sized` bound.** Every generic body that holds a `T` would need the bound. Sized is the
common case.

**Inferring `~Sized` from use.** A parameter used only behind pointers could be taken as unsized. Then a body change,
holding a `T` in a local, would change which callers type-check, and the signature would stop saying it.

**User-defined unsized types now.** A struct with an unsized last field (Rust's custom DSTs) needs metadata for the
struct, layout rules and construction through unsafe code. No RFC needs it yet (open question 3).

---

## Open Questions

1. *(Answered by section 2d, review 2026-12-25: sized-only methods, which an unsized implementation omits.)* **By-value
   `Self` methods of an unsized implementation.** Rust requires the method unless `where Self: Sized` is written on it.
2. **User pointer types.** A struct whose one pointer field converts (`struct Shared<T: ~Sized> { inner: Rc<T> }`) could
   convert as its field does, as Rust's `CoerceUnsized` allows for such structs. It waits for unsafe code (RFC-0026),
   since a user pointer type over raw storage is the main case.
3. **User-defined unsized types.** A struct with an unsized last field. Not needed by any RFC yet.
4. **The size of a value through a pointer.** A query that reads the metadata (Rust's `size_of_val`) waits for the
   layout rules, which have no RFC.
5. **Exposing metadata.** Rust's unstable `Pointee::Metadata` lets a program split and rebuild a pointer. Not proposed;
   it needs raw pointers.
6. **Temporaries borrowed by a `let`.** `let nums: &[i64] := &[1, 2, 3];` borrows a temporary. The spec ends a
   temporary's loans at the end of its statement unless a rule extends it, and states no such rule. Rust extends the
   temporary to the binding's scope. Proposed: the same extension, stated in borrow checking, for a borrow that is the
   whole initializer.
7. **Consuming a linear `[T]`.** Section 5g rejects owning unsizing of linear elements until an operation that ends
   each element of a `Box<[T]>` is specified.
8. **A marker for pointer receivers.** *(Added 2026-12-25.)* Calling `fun share(self: Rc<Self>)` through an
   `Rc<Dyn<A>>` (RFC-0274 open question 10) converts the receiver the other way, from `Rc<Dyn<A>>` to `Rc<C>`, by
   dropping the table. That is sound for a pointer whose value is the address and the metadata alone; `CoerceUnsized`
   (section 3a) also admits pointers with other fields, such as a box with a wide allocator handle, for which the
   reverse direction must keep those fields. Rust separates the two as `CoerceUnsized` and `DispatchFromDyn`.
   Proposed: a second std-only marker aspect, `DispatchFromDyn` or a lang key of that meaning, for pointer types whose
   value is the target's address and metadata; `Ref`, `RefVar`, `Box<T, Global>` and `Rc` implement it. A method with
   another pointer receiver is not callable through an object, but it is not sized-only: `self: Box<Self, PoolFree>`
   is a sized receiver, and an implementation for `str` still provides the method. This waits on the receiver form
   `self: P<Self>`, which no RFC specifies yet.
9. **A split of sizedness.** Rust's later work divides sizedness into levels: a size known statically, a size known
   from the pointer's metadata (`[T]`, `dyn`), and no size at all (an opaque foreign type). Metel's C interop
   (RFC-0027) would need the third level for opaque C types. Proposed: when it is needed, `Sized` requires a weaker
   default aspect for the second level, `~Sized` keeps it, and an opaque type suppresses both (section 2b).

---

## Integration

Integration changes these spec rules, each tested by fixtures for the cases above:

- `spec.grammar`: `Bound` gains `"~" TypePath` (section 2b); `[T]` desugars to `Slice<T>` (section 1d); `[T; N]`
  stays a form of its own until the `array` key below.
- `spec.declarations.aspects.super-aspects` and `spec.declarations.aspects.negative-impls`: checking `extend S: A`
  for an `A` that requires `Sized` uses the compiler's own `Sized` (section 1a), as positive bound lookup does; a
  negative bound `T: !Sized` is decided by the same predicate; and the bodyless `extend S: !Sized;` is `T0045`, an
  exception to the negative-implementation chapter's rule that the bodyless form is always valid.
- `spec.types.arrays`: `[T]` is unsized, not a `Copy` view; the bare `[T; N]` to `[T]` conversion becomes `&[T; N]` to
  `&[T]` (section 5d); the long name `Array<T>` for the view is retired (section 1d).
- `spec.ownership.borrow-checking`: the loan for "a coercion of a place to a view `[T]`" becomes the loan of the
  borrow that section 5b converts; range borrows (section 4).
- `spec.ownership.dereference` and `spec.attributes.lang-items`: `Deref` declares `type Target: ~Sized`; the lang key
  table gains `sized`, `slice` and `coerce_unsized`, each with the declaration it requires (`Slice<T>`, `Sized`,
  `CoerceUnsized`). The `array` key and the desugaring of `[T; N]` to `Array<T, N>` are added together, when RFC-0132
  provides a compile-time `N` in a type argument: RFC-0132's first slice (metel-core#726) gives `N` only in the
  bracket form, so `type Buffer<T, comptime N: u64> := Array<T, N>` needs that RFC to allow a non-type argument in the
  nominal spelling as well.
- `spec.declarations.aspects.dyn-aspect` (`legality-1`, `legality-6`): owned objects by value end with RFC-0274
  section 8; until RFC-0274 is integrated, unsizing applies to `[T]` and `str` only.
- `spec.functions.callable-types` (`legality-6`, `legality-10`): with RFC-0274 section 9, an `&var` of a function type is
  a view, not a slot (section 4). Until RFC-0274 is integrated, `legality-10`'s slot rule and RFC-0286's invariance of
  a callable's `&var` stand.
- `spec.types.list`: `as_slice` returns `&[T]`.
- `spec.types.primitives` and `spec.types.arrays`: indices are `u64`, and a range of `u64` indexes a `[T]` or `str`
  place (section 4).
- `spec.declarations.aspects.implementing-an-aspect`: an implementation provides every method of the aspect except the
  sized-only ones, which an implementation for an unsized type omits (section 2d).

## Interactions

- **RFC-0124.** Answers its open question 2 with option (a). Its open question 7 (composing `[T]` with a pointer type)
  is answered by sections 3 and 5, with `Box` in place of the refused `@a T`; dynamic-size allocation stays with
  RFC-0143.
- **RFC-0067.** `Ref` and `RefVar` declare `T: ~Sized`; the desugaring of `&[T]` and `&str` is unchanged.
- **RFC-0242.** `Deref` and its relatives declare `type Target: ~Sized`. Places through a pointer to an unsized target
  follow section 4. Integration changes the spec's declarations of `Deref` (`spec.ownership.dereference`,
  `spec.attributes.lang-items`) and its description of `[T]` as a `Copy` view (`spec.types.arrays`).
- **RFC-0274.** Its section 8 is the third unsized type, and its packing is section 5a's second case. Its rule 6's
  `S: Shape + ?Sized` is `S: Shape + ~Sized`. Its section 6 no longer converts existentials inside containers (section
  5f), and its section 9's function types make `&var fun(..)` a view (section 4).
- **RFC-0286.** Its section 6's read of `*r` through an erased `+ Copy` borrow becomes an explicit copy into new storage
  (section 2d).
- **RFC-0277.** `str` is the second unsized type; `&str` and `Box<str>` follow sections 3 to 5.
- **RFC-0289.** `Box` declares `T: ~Sized` and implements `CoerceUnsized`; its section 6 conversion is section 5b.
- **RFC-0301.** `RefOwn` declares `T: ~Sized` and implements `CoerceUnsized`.
- **RFC-0122.** Drop checking for unsized targets is section 4's last paragraph; no rule changes.
- **RFC-0249.** The keys `sized`, `slice`, `array` and `coerce_unsized` are new; the planned `unsized` key is not
  needed.
- **metel-core#1123.** Answered by section 1d.
- **RFC-0132.** `Array<T, N>` waits for its compile-time `N` (metel-core#726).

---

## References

- RFC-0124 (Sequence types), `1-under-review`: open questions 1, 2 and 7.
- RFC-0067 (Lifetime anchors), `3-integrated`: `Ref<'a, T>` and the desugaring of `&[T]`.
- RFC-0274 (Existential types), `1-under-review`, section 8.
- RFC-0277 (Strings and string literals), `1-under-review`.
- RFC-0289 (Owning pointer `Box`), `1-under-review`, sections 2a and 6.
- RFC-0053 (Fixed-size arrays), `4-implemented`: the bare `[T; N]` to `[T]` conversion that section 5d replaces.
- RFC-0126 (`T[]` as a `Copy` borrowed view), `4-implemented`: the interim model that section 6 ends.
- RFC-0171 (Prefix array syntax `[T]` and `[T; N]`), `4-implemented`: the spelling is kept; `[T]` names the unsized type.
- Rust: `Sized`, `?Sized`, `CoerceUnsized` and `Unsize`; the Rust Reference, "Dynamically Sized Types".

---

## Decision

**Outcome:** *(pending)*
**Target:** v0.18.0, Storage contract.
