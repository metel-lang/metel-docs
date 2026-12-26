---
id: rfc-0274
title: "Existential Types"
date: '2026-12-04'
status: under-review
bucket: core
updated: '2026-12-22'
tracking: 'https://github.com/metel-lang/metel-core/issues/2453'
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)
>
> **Revised 2026-12-21 (language owner): `Dyn<A>` as an unsized existential.** An existential that holds its hidden type
> by value is unsized, and a pointer to it carries the evidence (section 8). `Dyn<A>` is the std name for
> `exists<T: A> T` and replaces the `dyn` keyword; a written function type is `Dyn` of a callable aspect, generic in
> parameter position (section 9). Answers open questions 1, 4 and 7, and the weakening finding on metel-core#2453.

## Summary

An existential type describes a value together with a type that only its creator knows. The creator chooses the hidden
type and proves some facts about it. A user opens the value, gets a fresh name for the hidden type, and can use exactly
those facts.

```metel
exists<T: Shape> T                                   // some shape
exists<T: Send> .{ .state: T, .step: fun(&var T) }   // a state, and a function that fits it
```

Aspect objects (`dyn Shape`) and written function types are special cases: one hidden type, one aspect. This RFC gives
the general rules, so that those two need none of their own. All syntax is illustrative. Nothing here is accepted or
implemented.

## Motivation

1. **Three features hide a type, each with its own rules.** `dyn Aspect` (RFC-0008), marker aspects on an object
   (RFC-0266) and written function types (RFC-0232 section 4) differ in consuming calls, in conversions and in `Copy`.
   GAP-DECLARATIONS-008 records that user aspects have none of the rules the callable aspects have.
2. **Facts about the same hidden value cannot be combined.** A callback that can be called and also traced by a
   collector needs two aspects with methods. `dyn` allows one.
3. **Several fields cannot share one hidden type.** A state and the function that updates it have to be packed as one
   object with a purpose-made aspect.
4. **The kernel needs it.** RFC-0241 describes `dyn` as an existential package. Aspect evidence, `dyn` and closures can
   then be checked by one set of rules.

---

## 1. The type

`exists<T: B1 + B2> Body` binds a type parameter `T` in `Body`. The bounds are ordinary bounds: aspects, super-aspects,
negative bounds. `Body` is any type, and `T` may occur several times in it.

Two existential types are equal when they are equal up to the names of their parameters. The order of the bounds does
not matter.

**A hidden parameter can be a brand.** `exists<'b> Arena<'b>` hides a brand: an identity that has no values, no size and
no evidence (RFC-0291, RFC-0076). Opening it gives a fresh brand by the rules of section 3, and RFC-0291 opens one at a
`let`, naming it after the binding. A brand is RFC-0067's opened anchor, written `'name`; code that is generic over one
is compiled once, since it carries nothing to compile against. Packing may hide an anchor only by RFC-0067 section 3,
rule 4: it was opened in the packing body, and no other value that mentions it is live after the pack.

## 2. Packing

Packing chooses the hidden type, checks every bound for it and stores the evidence: the implementations that were
selected at that place. A later opening uses these implementations and selects nothing again. Every anchor the hidden type
mentions and the existential's type does not is hidden by the pack, and RFC-0067 section 3, rule 4 governs it, whatever
the existential's spelling (`exists<F: ..> F`, `Dyn<A>`, a function type).

```metel
let shape: exists<T: Shape> T := pack circle;
```

The hidden type can be an existential itself, or a type parameter of the function that packs.

## 3. Opening

```metel
open shape as <T> value {
    print(value.area().to_string());    // `T: Shape` is known here, and nothing else about T
}
```

1. **`T` is fresh.** It is equal only to itself, and it is not an inference variable.
2. **`T` cannot leave the block**, neither in the result nor through an assignment. A result that mentions it can be
   packed again.
3. **Opening twice gives two types,** even for the same value. Uses that rely on the same type belong in one block. Two
   anchors opened from the same value through shared references are two names that may reach one owner, so they are not
   counted as distinct (RFC-0290 section 3, RFC-0245 rule 9); anchors opened by value or through `&var` are.
4. **Nothing more can be learned.** There is no downcast and no run-time test of the hidden type.

Opening follows the way the value is accessed:

| Access | Result |
|---|---|
| by value | `Body` with `T` in it. The existential is consumed, and the block owns the parts |
| `&` | a shared reference to `Body` |
| `&var` | an exclusive reference to `Body`. The hidden type can be changed in place, and not replaced by another type |

The last row relies on the reference being exclusive. If another path could store a value with another hidden type while
the block runs, `T` would describe the wrong value. So an existential that can be changed through shared access (RFC-0281)
must not be opened in place. It is taken out first, or replaced as a whole.

## 4. Ownership

- **Destruction.** An owning existential always knows how to destroy its parts. That needs no bound.
- **Linear values.** Packing a value of a linear type needs a linear existential, and the obligation moves with it. An
  existential may be discarded only when its bounds say `T: Discard` (RFC-0089), or when it owns nothing of type `T`.
- **`Copy` and `Clone`.** The existential has them when the retained facts give them for `Body`, except that an
  existential that hides an anchor has neither (RFC-0067 section 3, rule 4): a copy would give two owned openings, two
  distinct names, for one owner. Copying copies the
  hidden value. It never copies only the pointer to it.
- **Consuming calls.** A method that takes `self` is called on the value that opening by value gives. The rule of RFC-0232
  for `call_once` follows from this.

## 5. Two kinds of borrowed existential

These are different types:

```metel
&var Box<exists<T: Shape> T>  // a reference to a slot that can hold any shape
exists<T: Shape> &var T       // a reference to a value of one hidden type
```

Through the first, a holder may store another shape. So only a slot of that type can be lent as one. The second can be made
from a borrow of any concrete shape, without allocation, and a holder cannot put a different type there. Today
`&var dyn Shape` has to serve as both, which is the reason for rule 10 of RFC-0232 and for GAP-FUNCTIONS-013.

`&var (exists<T: Shape> T)` is the second form, not the first: `exists<T: Shape> T` is unsized (section 8), an unsized
value cannot be assigned through a reference, and so no holder can store another shape there. A slot is always a sized
container written as one, such as `Box`.

The existential keeps the origin and the access of the borrow it contains. Packing never makes a loan longer. Its
anchors, written as outlives bounds on the hidden type (`where F: '(s)`, RFC-0067 section 5), are that origin, and no
conversion removes them (section 6).

## 6. Conversions

An existential converts to one with fewer facts: it drops an aspect bound, or replaces a bound by a super-aspect. An
outlives bound is not dropped, because it carries the hidden value's origin; it may only be replaced by one whose origin
contains it, loans and opened anchors both (RFC-0067 section 8), also for an existential inside `Box` or `List`. The hidden
value does not change. Owned values and shared references convert. An exclusive reference to the slot does not, because
the holder could store a value without the dropped fact. Evidence is never added.

Behind a pointer (section 8) every access converts, `&var` included: `&var Dyn<A + B>` to `&var Dyn<A>` changes no
slot, since there is none. A container that can be written through shared access (`Cell`, RFC-0281, RFC-0290) is
invariant in its parameter, so `&Cell<Box<Dyn<A + B>>>` does not convert to `&Cell<Box<Dyn<A>>>`: through the weaker
view a value without `B` could be stored and then read through the stronger one.

*(Amended 2026-12-25, RFC-0172 review.)* Inside a container, an existential converts only where the representation is
kept: forgetting a marker or `Copy` (RFC-0286 section 8) and replacing an outlives bound by a larger one, as described
above. Dropping an aspect with methods, or replacing one by a super-aspect, builds a table for the smaller bound, so it
converts the pointer value and is one pointer deep, as RFC-0172 section 5c's unsizing is: `Box<Dyn<A + B>>` converts to
`Box<Dyn<A>>`, and `List<Box<Dyn<A + B>>>` does not convert to `List<Box<Dyn<A>>>`; a program maps the elements. `spec.functions.callable-types.legality-6`'s widening of a function type given as a type argument
changes with section 9 accordingly.

Where `dyn` coerces today, packing stays implicit. Whether packing is implicit in any other place is open.

## 7. What becomes a special case

| Today | As an existential | Written |
|---|---|---|
| `dyn A` by value | `exists<T: A> T`, unsized, so owned behind a `Box` (RFC-0289 section 6) | `Box<Dyn<A>>` |
| `&dyn A` | `&(exists<T: A> T)`, which is `exists<T: A> &T` (section 8) | `&Dyn<A>` |
| `&var dyn A` | `exists<T: A> &var T` | `&var Dyn<A>` |
| `&var dyn C`, `C` a callable aspect, as a slot (RFC-0232 rule 10) | a slot written as one | `&var Box<Dyn<C>>` |
| `dyn A + M` (RFC-0286) | one more bound | `Dyn<A + M>` |
| `fun(X): Y` (RFC-0232) | `exists<T: Call<.{ .0: X }, Y>> T`, unsized | `fun(X): Y` (section 9) |
| `copy fun(X): Y` | the same with `+ Copy` | `copy fun(X): Y` |

The written function types stay, as the short way to write the most common existential (section 9). The `dyn` keyword
does not: `Dyn<A>` is its one spelling (section 8).

## 8. Unsized existentials and `Dyn<A>`

**1. An existential that holds its hidden type by value is unsized.** `exists<T: B> Body` is unsized when `Body` holds
`T` by value, directly or in a field; it is sized when `Body` holds `T` only behind references
(`exists<T: A> &T`, `exists<T> .{ .state: &var T, .step: &fun(&var T) }`). An unsized existential has no stated size, as
`[T]` has none (RFC-0172), and it is used behind a pointer.

**2. The pointer carries the evidence.** A pointer to an unsized existential is the address of the hidden value and a
table: the evidence for each bound, taken from the hidden type, and the size, alignment, drop glue and destruction
effects of the whole packed body (section 9a, item 5). This is the metadata of
RFC-0172 section 3b, as a slice pointer's metadata is its length. For every pointer type `P` whose pointee may be unsized, a type
that implements `CoerceUnsized` (RFC-0172 section 3a for `Ref` and `RefVar`, RFC-0289 section 6 for `Box`, RFC-0301
section 4 for `RefOwn`, and `Rc` or an arena box when its RFC adds it):

```text
P<exists<T: B> Body>   is   exists<T: B> P<Body>
```

with the same representation, for a sized hidden type `T` (section 9a, item 3: an existential over `T: ~Sized` behind
a pointer is packed as a value instead). `&(exists<T: A> T)` is `exists<T: A> &T` (section 5), `Box<exists<T: A> T>` is an owned
object, and no pointer type needs a rule of its own.

**3. Packing is the unsizing coercion.** `W<S>` converts to `W<exists<T: B> Body>` when `S` is `Body` with a sized `C`
for `T` and `C` satisfies `B`, by RFC-0172 section 5b's unsizing conversion
in the case section 9a item 5 adds, at the positions where `dyn` coerces today (`spec.declarations.aspects.dyn-aspect.legality-6`):
a binding, an argument, a return value, a field, an array element. `let s: &Dyn<Shape> := &circle;` borrows `circle` in
place; nothing is moved or allocated.

**4. `Dyn<A>`.** std declares

```metel
@lang::dyn pub type Dyn<A: Aspect> := exists<T: A> T;
```

`A` is an aspect or a sum of aspects (`Dyn<Shape + Debug + Send>`), which RFC-0237 makes an argument; until then the
lang key `dyn` gives the parameter its kind. `Dyn<A>` replaces the `dyn` keyword, which is removed: `&dyn Shape` is
written `&Dyn<Shape>`, `Box<dyn Shape>` is `Box<Dyn<Shape>>`, and a tool rewrites programs. A keyword that only
abbreviated a library type would be a second spelling of it.

**5. Methods are called through the evidence.** `s.area()` on a `&Dyn<Shape>` opens the existential for the one call and
dispatches through the table, as `dyn` does today. A method is callable this way when its signature mentions the hidden
type only as its receiver (today's object safety, `spec.declarations.aspects.dyn-aspect.legality-2` to `legality-4`). A
generic method cannot be compiled for an unknown type and is not callable this way; its receiver must be opened
explicitly (section 3), or the method must be generic only over rows (open question 5). A method that takes `self` by
value is called through an owning pointer: `Box<Dyn<A>>`, or `&own Dyn<A>` (RFC-0301).

**6. `Dyn<A>` implements `A`.** `extend<A: Aspect> Dyn<A>: A` for every aspect whose methods are callable through the
evidence (rule 5) and that an unsized type can implement, so not for a default aspect such as `Sized`, nor for an
aspect that requires one (RFC-0172 section 2b), so `fun area_of<S: Shape + ~Sized>(s: &S)` accepts a `&Dyn<Shape>`. This answers open question 4:
the implementation is for the unsized existential, and it does not overlap `extend<T: Shape> T` because `Dyn<A>` is
one type, not every `T`. std writes it once RFC-0237 exists; until then the compiler provides it.

**7. Explicit opening stays.** `open s as <T> v { .. }` (section 3) is for code that needs two uses to agree on one hidden
type. A call through the evidence is the short form of an opening around one call.

A generic function cannot be compiled separately for a hidden type, so calling one on an opened value needs a version
that receives the evidence as an argument. Whether two aspects share one table is not visible to a program.

**8. Owned objects: the options (moved from RFC-0289 section 6, 2026-12-26).** Before this section, the spec lets a concrete value become an owned `dyn A` by value (`dyn-aspect` legality-6), which
means an allocation that no program text shows.

| Option | Owned aspect object | For | Against |
|---|---|---|---|
| **A. Keep it** | `dyn A` by value, as now; `Box<dyn A>` is also allowed | No change to programs | Two types for one thing; an allocation that the text does not show |
| **B. Through a box** | `dyn A` is unsized; an owned one is `Box<dyn A>` | One rule for every unsized type; allocation visible; answers RFC-0274 question 7 | Every program that holds an owned `dyn A` changes, mechanically |
| **C. `dyn A` means `Box<dyn A>`** | `dyn A` by value is written short for `Box<dyn A>` | No change to programs; one type | A type name that hides a pointer, unlike any other |
| **D. Inline when small** | `dyn A` by value is a fixed-size container: a value of up to a few words is stored in it, a larger one on the heap (Swift's `any P`) | No change to programs; small values need no allocation | The container's size becomes a language promise; whether a value allocates depends on its size, which the text does not show |

Chosen: B (this section). The change to existing programs is mechanical (wrap the value in `Box::new`), and the corpus can be migrated
by a tool. D is the strongest alternative where allocation matters more than visibility, and a library type can provide it
later (an `InlineDyn<A, N>` beside `Box<dyn A>`) without changing B.

Dropping a `Box<Dyn<A>>` runs the destructor in the table (rule 2) and then releases the box's storage by RFC-0289
section 4; the owning-pointer contract it relies on is RFC-0289 section 6.

## 9. Function types

A written function type is `Dyn` of a callable aspect: `fun(X): Y` is `Dyn<Call<.{ .0: X }, Y>>`, `var fun` and `once fun`
use `CallMut` and `CallOnce`, and `copy`, `linear` (RFC-0194) and an `effects` clause (RFC-0245) are further bounds and
the callable's row. Each closure has a type of its own (RFC-0275), which packs into it. A function type is therefore
unsized, with one exception:

**A parameter whose type is a written function type is generic over the closure.** It is an inferred type parameter `F`
with those bounds, as RFC-0245 rule 4b makes it generic over its row:

```metel
fun twice(g: fun(i64): i64) -> i64 { g(g(1)) }
// is fun twice<F: Call<.{ .0: i64 }, i64>>(g: F) -> i64, with rule 4b's row
twice(inc);                                      // compiled for `inc`'s environment, nothing packed
```

So the most common use is written as today, is compiled for the concrete closure (RFC-0275, GAP-FUNCTIONS-012), and
allocates nothing. Elsewhere the function type is the unsized existential, behind a pointer:

| Position | Written | Meaning |
|---|---|---|
| a parameter | `g: fun(A): B` | generic over the closure, as above |
| a parameter, dispatched at run time | `g: &fun(A): B` | one compiled body for every closure; a borrow |
| a parameter that takes ownership, unsized | `g: &own once fun(A): B` | a consuming handover with no allocation (RFC-0301) |
| a field, a collection element, a result | `Box<fun(A): B>` | an owned closure; the allocation is visible |
| a `let` holding one closure | `let f := inc;` | the closure's own type (RFC-0275 section 3) |

An `&var` of a function type is an exclusive view of one closure, through which it may be called, not a slot that
can be replaced; replacing a stored closure goes through `&var Box<fun(A): B>` (section 9a, item 8), and
`spec.functions.callable-types.legality-10` changes so at integration.

The rule covers a function type written directly as the parameter's type. `&fun(A): B`, `Box<fun(A): B>` and a function
type inside another type argument keep the meaning of their position.

## 9a. Sizedness of existentials

*(Moved from RFC-0172, 2026-12-26, language owner.)* RFC-0172 defines the sized kind, `T: ~Sized`, `CoerceUnsized`,
pointer metadata and the unsizing conversion, with `[T]` as its unsized type. The rules for existentials that rest on
them are this RFC's, and enter the spec with it:

1. **Unsized existentials are unsized types.** The unsized existentials of section 8 rule 1, and so `Dyn<A>` and the
   function types of section 9, are unsized in RFC-0172's sense: written only where RFC-0172 section 1c allows an
   unsized type, and used behind a pointer that implements `CoerceUnsized`. A closure's own type is sized.
2. **Default aspects of the hidden type.** A hidden type has the default aspects unless its binder suppresses them:
   `exists<T: Shape> T` hides a sized type, and packing a `[i64]` into it is an error. The binder is a third position
   for RFC-0172 section 2b's opt-outs, beside a type parameter and an associated type: `exists<T: Show + ~Sized> &T`.
   A default aspect is a fact about the hidden type and is not forwarded to the existential by section 8 rule 6:
   `Dyn<A>` does not implement `Sized`, or an aspect that requires it, by that rule. What an existential implements on
   its own account follows from its body, as for any type: `exists<T: ~Sized> &T` is sized because its body is a
   pointer.
3. **Hidden unsized types.** `exists<T: Show + ~Sized> &T` is a sized existential with one layout whatever is packed:
   the evidence table, the address and one metadata word. Every unsized type has exactly one word of metadata, a length
   or a table, and a sized hidden type leaves the word unused; packing `&i64` and packing `&[i64]` give values of the
   same layout. It is packed and opened as a value (section 3): opening gives a `&T` for a fresh `T: Show + ~Sized`,
   statically, and at run time the original address and metadata, so a body cannot use it as a `&[i64]`. Section 8
   rule 2's equivalence holds only where `B` proves `T` sized, since a pointer to an unsized existential has one table,
   not a metadata word and a table.
4. **Metadata.** The table of section 8 rule 2 is the metadata (RFC-0172 section 3b) of a pointer to an unsized
   existential: the evidence for each bound, and the hidden type's size, alignment and destructor. Dispatching a method
   and destroying the value (item 7) read it; no program names or reads it.
5. **Packing is a case of unsizing.** RFC-0172 section 5a gains a second case: `S` unsizes to an unsized
   `exists<T: B> Body` when there is a sized witness `C` such that `S` is exactly `Body` with `C` for `T`, `C` satisfies
   `B`, and the packing judgment of this RFC holds in full: the existential's own anchor holds the anchors of what it
   hides (RFC-0303 section 4), the opened anchors stay hidden, a quantified anchor does not escape its call, a linear
   `C` needs a linear existential when ownership moves into it (section 4), and the destruction effects of the whole
   `Body` with `C` for `T` fit the existential's (RFC-0305 section 4). The metadata is built after the judgment holds:
   the evidence for `B` comes from `C`, and the size, alignment, drop glue and destruction effects from the whole
   packed body, so packing `.{ .state: C, .guard: Guard }` keeps `Guard`'s destructor. `Dyn<Shape>` from `Circle`, and
   `Dyn<Show>` from `[i64; 3]`: `let d: &Dyn<Shape> := &circle;`. When `Body` is not `T` and the witness is not
   determined by `S`, the packing is written explicitly (section 2). A sized existential, such as `exists<T: A> &T`, is
   not a target of unsizing: it is packed as a value. An unsized `S` does not unsize further: `[T]` does not become
   `Dyn<A>`, since its table would need a size.
6. **`Self` and sized-only methods.** `Dyn<A>` implements `A` by section 8 rule 6 because an aspect's `Self` starts
   without `Sized` (RFC-0172 section 2d). A sized-only method is not callable on an unsized `Self`, except that section
   8 rule 5 calls it through an owning pointer on the sized hidden value.
7. **Copying and destruction.** A `Copy` bound of an existential is a fact about the hidden value, used by an explicit
   operation that copies it into new storage (RFC-0286 section 6, as amended). An existential is destroyed as its
   hidden value is, through the table, and drop checking treats it as a type whose destruction is not known
   (`spec.ownership.borrow-checking.liveness.legality-2` clause 6). Dropping a `Box<Dyn<A>>` runs the destructor in the
   table before the storage is released (RFC-0289 section 6).
8. **Places.** `*p`, for a pointer `p` to an unsized existential, may be borrowed and reborrowed, which passes the table
   on, and opened (section 3). An `&var Dyn<A>` is an exclusive view of one hidden value, through which its methods may
   change it; it is not a slot, and the value cannot be replaced through it. Replacing a stored object goes through
   `&var Box<Dyn<A>>`, which is invariant in its target. The same holds for an `&var` of a function type (section 9).
9. **Obligations.** Packing into an owning pointer moves ownership, so a linear value needs a linear existential
   (section 4). A borrowing conversion moves none, and the lender keeps the obligation: `let view: &Dyn<Display> := &tx`
   is allowed for a linear `tx` (RFC-0089).
10. **Callables.** RFC-0172 section 5d's rule that unsizing never applies to a callable's parameters or result holds for
    function types too. Of RFC-0232's widening, forgetting `Copy` or a marker keeps the table (section 6), and upcasting
    the principal from `Call` to `CallMut` to `CallOnce` keeps it as well, since a callable's table holds an entry for
    each call form its principal allows, as Rust's vtable for `Fn` holds `call_mut` and `call_once`.
11. **Programs.** `dyn A` by value becomes `Box<Dyn<A>>` (section 8 rule 4, RFC-0289 section 6).
12. **Integration.** With this RFC: `spec.declarations.aspects.dyn-aspect` (`legality-1`, `legality-6`), owned objects
    by value end with section 8; `spec.functions.callable-types` (`legality-6`, `legality-10`), an `&var` of a function
    type is a view, not a slot (item 8). Until then, RFC-0172's unsizing applies to `[T]` only, `legality-10`'s slot
    rule and RFC-0286's invariance of a callable's `&var` stand.

---

## Tests for the design

Each of these needs a clear answer before acceptance:

1. A list of shapes of different types.
2. A state and a function over it, used together after opening.
3. The function of one value applied to the state of another: rejected.
4. The hidden type in a result: rejected, and accepted when packed again.
5. A linear payload that is consumed after opening, and one that is forgotten: rejected.
6. A callback with `Call` and a tracing aspect. One that cannot be traced is rejected when packed.
7. A `&var` borrow of a user callable passed where a function type is expected.
8. An existential that contains a borrow and would outlive the owner: rejected.

## Interactions

- **RFC-0303 (integrated 2026-12-25).** `spec.types.anchors.elision.legality-3` gives the own anchor of an aspect
  object or function type in a function type's result the union of what the parameters hold. Integrating this RFC
  extends it to every existential in that position, `Dyn<T>` included, as RFC-0303 section 3 says. It also states
  that opened anchors are never quantified, since no caller chooses them, and that packing into an existential with a
  quantified bound proves the bound for every anchor and keeps it universal
  (`spec.functions.callable-types.legality-16` and `-17`, `spec.ownership.borrow-checking.outlives.legality-3`).
- **RFC-0008, RFC-0266, RFC-0232.** Section 7. Their accepted rules stay until this RFC is accepted.
- **RFC-0252** (opaque types). An opaque type has one representation for the whole program, chosen by its module. An
  existential can have a different one in each value. Both check stated facts about a hidden type.
- **RFC-0275** (closure environments). The hidden type of a function value is its environment.
- **RFC-0237** (aspects as comptime values). `Dyn<A>` (section 8) takes an aspect or a sum of aspects as its argument;
  until RFC-0237, the lang key `dyn` gives the parameter that kind.
- **RFC-0172** (Sized and Unsized). Section 8: an existential that holds its hidden type by value is unsized, and its
  evidence is pointer metadata; packing is a case of RFC-0172's unsizing conversion. Section 9a holds the rules moved
  from RFC-0172 on 2026-12-26.
- **RFC-0289** (`Box`). An owned object is `Box<Dyn<A>>` (its section 6, option B); a slot is `&var Box<Dyn<A>>`.
- **RFC-0301** (owning references). `&own Dyn<A>` hands over an unsized value with no allocation.
- **RFC-0245** (effect rows). Section 9's rule for function-typed parameters extends its rule 4b from the row to the
  closure.
- **RFC-0232, RFC-0240.** Written function types keep their spelling; section 9 gives their meaning.
- **RFC-0089, RFC-0147.** Linearity, `Discard` and destruction.
- **RFC-0067, RFC-0122, RFC-0159.** Origins and loans of section 5; brands are RFC-0067's opened anchors (its section 3), which
  hold no loans and are the only anchors an existential may hide.
- **RFC-0291, RFC-0076.** Brands are hidden parameters of existentials (section 1); RFC-0291's freshness and scope rules
  are rules 1 and 2 of section 3.
- **RFC-0265, RFC-0270.** They need a method that is generic only over rows on a hidden value (question 5).

## Non-goals

Downcasts, reflection on a hidden type, implicit opening at any generic call, and inference of existential types.

## Alternatives considered

1. **Extend `dyn` aspect by aspect.** Consuming calls, upcasts, `Copy` and several aspects could each be added to `dyn`.
   Each addition needs the rules above, and hidden types shared by several fields would still be missing.
2. **Existentials only in the kernel.** `dyn` and function types would be explained by them, with no surface syntax. This
   is a possible first step, and it answers GAP-DECLARATIONS-008 without new syntax.
3. **Hidden parameters on declarations,** `struct Job hides<T: Send> { .. }`, as in Haskell and OCaml constructors. Every
   use needs a declaration, and type inference has less to do.

## Open questions

1. ~~Is there a surface form?~~ Answered 2026-12-21: the type `exists<..>`, with `Dyn<A>` as the std name of the common
   case (section 8).
2. How is opening written? Candidates are a block as above, a pattern in `match` and `let`, and a method call that opens
   by itself.
3. Can the hidden parameter be a row, a label or an aspect? A brand can (section 1); an anchor cannot be hidden, since a
   reference that borrows from an unknown place could not be checked.
4. ~~Can an aspect be implemented for an existential type?~~ Answered 2026-12-21: `Dyn<A>` implements `A` for aspects
   callable through evidence (section 8, rule 6).
5. Which methods can be called through evidence? Keeping methods that are generic only over rows needs one compiled entry
   for all rows.
6. Does a negative bound on a hidden type mean what it means elsewhere, when a package that is compiled later can add
   implementations (RFC-0276)?
7. ~~Does `exists<T: A> T` in a field always mean a pointer?~~ Answered 2026-12-21: it is unsized, so the author writes
   the pointer (`Box<Dyn<A>>`); inline storage for small values is a library type (RFC-0274 section 8 rule 8, option D).
8. **The parameter rule of section 9.** A written function type as a parameter's type is generic; should a written
   `Dyn<A>` as a parameter's type be generic too (Rust's `impl A` in argument position), or only function types?
9. **Migration from `dyn`.** One release where `dyn A` is accepted with a fix-it, or the tool alone?
10. **Methods with a pointer receiver, called through an object.** *(Added 2026-12-25, RFC-0172 review.)* Section 8
    rule 5 calls a method through the evidence when its receiver is `&self`, `&var self` or `self`, the last through an
    owning pointer. A method whose receiver is a pointer to `Self`, `fun share(self: Rc<Self>)` or
    `fun finish(self: Box<Self>)`, needs more: called on an `Rc<Dyn<A>>`, the call passes the pointer with its table
    removed, `Rc<C>` for the hidden `C`, which is sound only for a pointer type whose value is the target's address
    and its metadata and nothing that depends on the target's type. Rust states this with a second marker trait,
    `DispatchFromDyn`, beside `CoerceUnsized`, because `CoerceUnsized` (RFC-0172 section 3a) also admits pointers with
    other fields, such as a box with a wide allocator handle, for which the reverse direction must keep those fields.
    Proposed: a second std-only marker aspect, `DispatchFromDyn` or a lang key of that meaning, for pointer types whose
    value is the target's address and metadata; `Ref`, `RefVar`, `Box<T, Global>` and `Rc` implement it, and such a
    method is callable through an object when its receiver type implements it. The marker governs only calls through an
    object: a method with another pointer receiver is not sized-only, and an implementation for an unsized type still
    provides it (`self: Box<Self, PoolFree>` for `str`). *(Moved from RFC-0172 open question 8, 2026-12-26.)* The
    receiver form
    `self: P<Self>` itself is not specified by any RFC yet; the spec allows only `self`, `&self` and `&var self`.

## Decision

**Outcome:** *(pending)*
