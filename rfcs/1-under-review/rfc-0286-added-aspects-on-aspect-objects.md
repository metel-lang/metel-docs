---
id: rfc-0286
title: "Added Aspects on Aspect Objects"
date: '2026-12-10'
status: under-review
bucket: core
updated: '2026-12-21'
tracking: 'https://github.com/metel-lang/metel-core/issues/2441'
---

> **`Copy` withdrawn as an addition (2026-12-29, language owner).** An object is unsized and a `Box` is never `Copy`,
> so `+ Copy` on an object bought only a dedicated copy entry in its table and `Box::copy_of`. Both are withdrawn, and
> `Dyn<P + Copy>` is an error (`T0025`). Cloning a boxed object is the general rule of RFC-0274 section 8 rules 5a and
> 6a: a method returning `Self` is callable through an object and returns a box, so `Box<Dyn<A>>` is `Clone` when `A`
> requires `Clone`. Additions are markers only. Design resolution 2 is withdrawn; sections 2, 3, 6 and 8 are amended.
> `copy` on a written function type stays a bound of a parameter's type (RFC-0275, which joins v0.18.0); its meaning
> elsewhere is RFC-0275's open question 7.
>
> **Revised 2026-12-29 (language owner, gap analysis and review round with RFC-0274, metel-core#2441).** Design
> resolution 5 is amended: an `&var` of any object, a callable one included, is an exclusive view of one value, not a
> slot that can be replaced, and forgetting an addition through it is allowed. Replacing a stored object goes through
> `&var Box<Dyn<..>>`, which is invariant. Widening under a type constructor follows RFC-0274 section 6a's variance,
> replacing section 7's test. One principal per object stays the rule for v0.18.0 (RFC-0274 section 1). The provided
> `Dyn<P>: P` counts for coherence (section 5). A pack that hides an opened brand cannot target an object whose
> principal requires `Clone` (section 6).
> Written function types keep their current rules until RFC-0275 (RFC-0274 section 9).
>
> **Revised 2026-12-21.** RFC-0274 section 8 makes `Dyn<A>` an unsized existential and removes the `dyn` keyword, so
> `dyn P + A…` is written `Dyn<P + A…>` and `&Dyn<B>` is the borrow of one value, not of a slot (section 9). The rules
> of sections 1 to 8 are unchanged; only the spelling moves.
>
> **Status — under review (2026-12-10).** Open questions decided with the language owner

## Summary

An aspect object may add aspects after its principal aspect with `+`:

```metel
fun audit(job: &dyn Run + Audited) { job.run(); }                 // a marker aspect
fun copies(shapes: &List<Box<Dyn<Shape>>>) -> List<Box<Dyn<Shape>>> {
    shapes.clone()                   // `aspect Shape requires Clone`: RFC-0274 section 8 rule 6a, no addition
}
```

This RFC states what such a type is: which aspects may be added, its identity, which values are erased to it, which
bounds it satisfies, how it is owned, and how it widens. Each form of `dyn` is given the meaning of an existential
type (RFC-0274), and its rules are the ones that existential has. A future library type `Dyn<B>` (RFC-0274,
RFC-0237) can therefore stand for every form without changing what any program means (section 9).

RFC-0008 section 9 decided the shape on 2026-08-25 and it was never specified. RFC-0232 rule 9 admitted `+ Copy` on a
callable object and left identity, borrowing and ownership unstated. This RFC replaces RFC-0266, which specified
markers alone and was set aside.

---

## Motivation

1. **`+` has no rules.** The grammar accepts `dyn A + B` (`DynType → "dyn" NamedType ("+" NamedType)*`), and
   `spec.declarations.aspects.dyn-aspect` has no rule for it. The compiler accepts `+ Copy` only on a callable object
   over a written row, as the `copy` form of its function type, and rejects every other addition (`T0025`).
2. **The spec contradicts RFC-0232 over a row parameter.** `spec.functions.callable-types.legality-3` says a callable
   object over a row parameter is never `Copy` and cannot add `+ Copy`. Rule 9 says any callable object may.
3. **Identity is unstated.** `spec.declarations.aspects.dyn-aspect.legality-1` identifies an object by its aspect and
   type arguments, which does not distinguish `dyn Call<A, R> + Copy` from `dyn Call<A, R>`. Widening (rule 6) needs
   them to be two types.
4. **`&` is ambiguous.** Rule 9 says only a `Copy` value coerces to the object. The compiler requires `Copy` of a closure
   stored as `&copy fun(T): U`, and not of a user callable stored the same way.
5. **Ownership in generic bodies.** Nothing says that an object is `Copy` exactly when it adds `Copy`, so a checker
   cannot decide the ownership of an object type from its spelling alone.
6. **Erasure loses user guarantees.** A zero-method aspect works as a generic bound and is lost when its value is
   erased.
7. **A general existential is coming.** RFC-0274 gives one set of rules for hidden types, and RFC-0237 would let a library
   declare `Dyn<B> := exists<T: B> T`. If `dyn` objects get their own rules now, those rules must already agree, or
   introducing `Dyn` would change what existing programs mean.

---

## Proposal

### 1. Syntax

`dyn P + A1 + … + An` is one aspect object type. A `+` after a `dyn` type always continues that type:
`&dyn P + A` is a shared reference to `dyn P + A`, the same type as `&(dyn P + A)`.

This holds wherever a type is written, including after `as` and after `:` in an expression: `x as &dyn P + b` reads
`b` as an addition. To add to the result of a cast or an ascription, parenthesize it: `(x as &dyn P) + b`.

### 2. What may be added

The aspects of an object type are its **principal** and its **additions**.

- A **marker aspect** is an object-safe aspect that declares no method and no associated type, and whose required
  super-aspects, transitively, are all markers. The property is read from the declaration; there is no keyword and no
  fixed list.
- The **principal** is the one named aspect that is not a marker. An object type has at most one. An object without
  one, such as `dyn Mark`, dispatches nothing; it is accepted today.
- Any number of markers may be added, at most one per aspect declaration: `dyn P + M<i64> + M<bool>` is an error.
- **`Copy` is not an addition** *(2026-12-29; before, it could be added to any object as the one addition carrying
  evidence)*. It is not a marker, since `Copy` requires `Clone`, and an object is never copied (section 6).
- Naming the same addition twice adds nothing.

Any other addition is an error (`T0025`): an aspect with methods beside the principal (RFC-0008 section 9), an aspect
that is not object-safe, `Copy` or `Clone`, a marker-like aspect that requires `Copy`, or a type that is not an
aspect. The first and the last two are restrictions that a later RFC may lift. To clone boxed objects, the principal
requires `Clone` (section 6).

### 3. Identity

An aspect object type is identified by its principal, with its type arguments, and by the **set** of its additions, each
by declaration and type arguments (RFC-0228). Order and repetition do not matter: `dyn Run + A + B` and
`dyn Run + B + A + A` are one type. An import alias does not change the identity, and which aspect is the principal is
decided by section 2, never by position. Two object types unify when their principals unify and their additions match
one to one by declaration, with the type arguments of each pair unified.

A callable object over a written row without additions is the written function type of that row (RFC-0232 rule 1).
The `copy` form of a written function type is a bound where RFC-0275 makes the type generic over the closure, a
parameter's type, and names no object (2026-12-29; before, it was the object with `+ Copy`). A callable object over a written row that adds a marker has no
function-type spelling. It stays an object type, displayed as written (`dyn Call<.{ .0: i64 }, i64> + Audited`), and
forgetting its markers (section 7) gives the function type.

### 4. Coercion

A value of type `T` is erased to `dyn P + A…` only when `T` implements `P` and satisfies every addition under the
ordinary rules, including conditional and negative implementations. The same holds behind a borrow: `&T` coerces to
`&dyn P + A…`, and `&var T` to `&var dyn P + A…`, only when `T` does. An addition states a fact about the hidden value,
not about the pointer to it. For a callable object this holds too: `&var C` coerces to `&var Dyn<CallMut<..>>`, an
exclusive view (RFC-0274 section 9a item 8); a written function type keeps RFC-0232 rule 10 until RFC-0275. A missing
addition is `T0012`, and the error names it.

Evidence is selected where the value is erased and never again (RFC-0274 section 2).

### 5. Bounds

An object of type `dyn P + A…` satisfies a bound on `P`, on each addition, and on their super-aspects, subject to the
rules for erased interfaces, which are RFC-0274 section 8 rules 5 and 6: it satisfies a bound on `P` only when every
method of `P` is callable through the evidence. It satisfies no bound on an aspect it does not name, even when the
hidden type implements it. A blanket implementation reaches it as it reaches any type that is not sized: one written
for `T: ~Sized` does, one that requires `Sized` does not. The provided implementation `Dyn<P>: P` counts for coherence,
so a blanket implementation of `P` itself for every `T: ~Sized` overlaps it and is an error. An aspect object type is
never the target of a written `extend`.

### 6. `Copy`, `Clone` and ownership

*(Amended 2026-12-29: the rule is now this paragraph, and the text after it is kept as it read before.)* An object is
neither `Copy` nor `Clone` (RFC-0008): `Dyn<A>` is unsized, and a `Box` owns its allocation. A boxed object is `Clone`
exactly when its principal requires `Clone`, by RFC-0274 section 8 rules 5a and 6a: `clone` is called through the
table and its result boxed, as `Box::new(C::clone(..))`. A pack that hides an opened anchor is rejected when the
target's principal requires `Clone` (RFC-0274 section 4). The answer is decided wherever the object appears, in a
generic body and as an argument of a type whose ownership is derived, so the ownership of an object type is never
undecided (RFC-0224).

**Before 2026-12-29.** An object that adds `Copy` is `Copy` and `Clone`. An object that does not add `Copy` is neither (RFC-0008).

Copying an owned object copies its hidden value, through the evidence retained at erasure, into new storage; it never
copies only the pointer (RFC-0274 section 4). No user code runs, as for every copy, but the copy of an owned object is
not a copy of its pointer-sized representation: it may allocate, and the compiler may elide it like any other copy.
For a callable, copies of owned mutable captures hold independent state (RFC-0232 design resolution 1).

Through `&dyn P + Copy` or `&var dyn P + Copy`, the hidden value can be copied into new owned storage, as an owned
object. This is what an addition behind a borrow guarantees; without `Copy` there is no such copy. *(Amended
2026-12-25, RFC-0172 review: before, reading `*r` copied the value out. With RFC-0274 section 8 an object is unsized,
`*r` cannot be read as a whole (RFC-0172 section 4, RFC-0274 section 9a), and the copy is an explicit operation into a sized owner such as
`Box<Dyn<P + Copy>>`, allowed as packing is, so not for a value that hides an opened anchor (RFC-0274 section 4).)*
*(Amended 2026-12-29: the operation is `Box::copy_of(r)` (RFC-0274 section 9a item 7), and a pack that hides an opened
anchor is rejected when its target adds `Copy`, even when the hidden handle is `Copy`, since a holder of the target type
could copy it (RFC-0274 section 4).)*

Both answers are decided wherever the object appears, in a generic body and as an argument of a type whose ownership
is derived (`derives Copy(T)`), so the ownership of an object type is never undecided (RFC-0224).

### 7. Widening

An object widens by forgetting additions. The principal and its type arguments do not change, nor does the value.

| From | To | |
|---|---|---|
| `dyn P + A + B` | `dyn P + A`, `dyn P` | allowed |
| `&dyn P + A` | `&dyn P` | allowed |
| `&var Dyn<P + A>`, any principal, callables included | `&var Dyn<P>` | allowed (an exclusive reborrow) |
| `&var Box<Dyn<P + A>>` | `&var Box<Dyn<P>>` | rejected (a slot) |
| `List<Box<Dyn<P + A>>>` | `List<Box<Dyn<P>>>` | allowed (covariant, representation kept) |
| `&var List<Box<Dyn<P + A>>>` | `&var List<Box<Dyn<P>>>` | rejected |
| `Dyn<P>` | `Dyn<P + A>` | rejected |

*(Amended 2026-12-29: the paragraph below is replaced. An `&var` of any object, callable or not, refers to one value of
a hidden type; replacing the whole value through it is rejected, so forgetting an addition through it is allowed. The
slot is `&var Box<Dyn<..>>`, and it is invariant. An `&var` of a written function type keeps RFC-0232 rule 10 until
RFC-0275.)*

**Exclusive borrows (before 2026-12-29).** An `&var dyn P` of an object that is not a callable refers to one value of a hidden type, and
replacing that whole value through the borrow is rejected (`spec.declarations.aspects.dyn-aspect`). Forgetting an
addition through it therefore cannot let a value without the addition reach its owner. An `&var` of a callable object
refers to a slot, and assigning through it replaces the callable (RFC-0232 rule 10), so its additions are invariant.
This narrows RFC-0008 section 9, which called forgetting a marker always safe, for callable objects alone.
*(Amended 2026-12-25, RFC-0172 review: this slot rule and section 4's rejection hold until RFC-0274 is integrated.
With RFC-0274 section 9, `&var Dyn<C>` is an exclusive view of one closure, like any other `&var` of an object, and
the slot is `&var Box<Dyn<C>>`, to which the invariance then applies. Widening under a type constructor keeps this
section's table: forgetting additions keeps the representation (section 8), so it is allowed inside containers, while
dropping an aspect with methods, which today's objects do not have twice, is one pointer deep (RFC-0274 section 6).)*

*(Amended 2026-12-29: the paragraph below is replaced by RFC-0274 section 6a. A type argument widens only through
parameters inferred covariant, so a wrapper whose field is shared-writable does not widen, and the widening keeps the
representation.)*

**Under a type constructor (before 2026-12-29).** An object type given as a type argument widens wherever a callable type argument does
(`spec.functions.callable-types.legality-6`): where the generic type holds that parameter by value, and not where it
also uses the parameter as a function parameter. As for any widening, an owned value and a shared reference widen, and
an exclusive reference does not, because the holder could store an object without the addition. This is the same rule
for every object, not one for callables and another for the rest.

Callable objects also upcast their principal (RFC-0232 rule 6), together with forgetting additions, over a row
parameter exactly as over a written row. Upcasting the principal of any other object is not proposed here. Nothing
adds an addition implicitly, and there is no downcast.

### 8. Representation

A marker contributes nothing at run time: `dyn P + M` is represented as `dyn P`, so forgetting a marker never changes
the representation, under a type constructor too. The boxing entries of RFC-0274 section 8 rule 5a belong to the
principal's table. *(Amended 2026-12-29: before, `Copy` contributed its own entry, kept apart from the principal's
methods.)*

### 9. `Dyn<B>`

Each form of `dyn` has the meaning of an existential (RFC-0274 section 7). The forms do not compose, so `dyn` is not an
alias of one type:

| Written | Meaning |
|---|---|
| `dyn B` | `exists<T: B> T`, stored behind a pointer |
| `&dyn B` | `exists<T: B> &T`: a borrow of one value of a hidden type |
| `&var dyn B`, `B` not a callable aspect | `exists<T: B> &var T` |
| `&var dyn C`, `C` a callable aspect | `exists<T: C> &var T`, a view of one value, from 2026-12-29; the slot is `&var Box<Dyn<C>>` |

RFC-0274 section 8 composes them: `Dyn<B>`, std's `exists<T: B> T`, is unsized, and a pointer to it carries the
evidence, so `&Dyn<B>` is `exists<T: B> &T` and `&var Dyn<B>` is `exists<T: B> &var T` by one rule, not by a rule per
form. The last row is a slot written as one, `&var Box<Dyn<C>>`. `dyn P + A…` is written `Dyn<P + A…>` everywhere, and
the `dyn` keyword is removed.

Every rule here is the rule of that existential:

| `dyn` rule here | RFC-0274 |
|---|---|
| Identity by principal and the set of additions (section 3) | equality up to the order of bounds (section 1) |
| Coercion checks every aspect, evidence chosen once (section 4) | packing (section 2) |
| Bounds named and their super-aspects only (section 5) | opening gives exactly the retained facts |
| A boxed object is `Clone` when its principal requires `Clone` (section 6) | section 4, and section 8 rules 5a and 6a |
| Forgetting additions owned, shared and through an `&var` of one value; never through a slot (section 7) | dropping a bound (section 6) |
| Widening under a type constructor (section 7) | sections 6 and 6a, through covariant parameters |

Two further points keep the correspondence when `Dyn` arrives:

1. **Restrictions are only lifted.** A later RFC may let `Dyn<B>` allow what this RFC does not (RFC-0274 section 1 keeps
   one principal in v0.18.0): two aspects with methods, more than one
   instance of an aspect, `Copy` or `Clone` as additions, or any other addition. Every type this RFC admits keeps its meaning under that
   extension, and no rule here depends on the spelling `dyn` or on the position of an aspect.
2. **Evidence is per aspect.** Coercion selects evidence for each aspect separately (section 4), and markers carry
   none (section 8), so a later object with several aspects with methods needs no change to the objects
   that exist now.

What `Dyn` is (RFC-0274 section 8), how a sum of aspects is passed as an argument, and how a value is opened, stay with RFC-0274
and RFC-0237.

---

## Specification changes

- `declarations/aspects/dyn-aspect.md`: a new section, *Added aspects*, with sections 1 to 8. Legality-1 gains the
  identity of section 3. The paragraph on erasing a borrow states the coercion of section 4 for `&var` and the
  widening of section 7 for an exclusive borrow.
- `functions/callable-types.md`:
  - legality-3 drops its last sentence;
  - legality-6 states the widening of section 7 for objects over a row parameter as well as over a written row, and
    the rule for type arguments for every object;
  - legality-7 drops "no other aspect may be added", refers to the new section for markers, and keeps what is specific
    to callables; `+ Copy` on a callable object goes (section 2), and `copy` is a bound of a parameter's type
    (RFC-0275);
  - legality-10 is unchanged.
- `ownership/copy.md`: an aspect object is never `Copy` (section 6).
- `ownership/clone.md`: a boxed object is `Clone` when its principal requires `Clone` (section 6, RFC-0274 section 8
  rule 6a).
- `grammar.md`: none; a note on `+` after `as` and `:` (section 1).

---

## Interactions

- **RFC-0008** (implemented). Section 9's resolution is specified here, with forgetting through a slot excluded.
  Section 2's "an object is never `Copy`" holds for every object.
- **RFC-0232** (integrated). Rule 9's `+ Copy` on a callable object is withdrawn, and `copy fun` becomes a bound
  of a parameter's type (RFC-0275); its marker case is the callable case of sections 2 and 4; rule 6 is the callable case of
  section 7 with upcasting kept. Rule 10 is unchanged, and is why a callable's `&var` is invariant.
- **RFC-0266** (superseded). Replaced by this RFC, which adds borrowing and the `Dyn` constraints.
- **RFC-0274** (draft). Section 9. Its section 6 gains widening of an existential given as a type argument held by
  value, which section 7 here requires.
- **RFC-0237** (draft). Aspect sums as type arguments, for `Dyn`.
- **RFC-0104.** Composition of aspects with methods stays there.
- **RFC-0080.** `Send` and `Sync` are markers under section 2 when they exist.
- **RFC-0206, RFC-0213, RFC-0224.** Section 6.
- **RFC-0228.** Additions with type arguments are identified by instantiation.

---

## Non-goals

- Two aspects with methods in one object.
- Upcasting the principal of an object other than a callable.
- `Copy` or `Clone` as additions, and markers that require `Copy`; a boxed object is cloned through its principal
  (section 6).
- Deriving markers automatically (RFC-0096).
- Defining `Dyn`, aspect sums as arguments, or opening.

---

## Alternatives considered

1. **`Copy` on callable objects only**, as RFC-0232 rule 9 says today *(2026-12-29: superseded by alternative 8's
   outcome, `Copy` on no object)*. Smaller, but leaves `dyn Shape + Copy`
   inexpressible while `exists<T: Shape + Copy> T` is, so `Dyn` would admit types `dyn` refuses for no reason of
   representation.
2. **Exempt values behind `&` from additions.** Copying `&dyn P + Copy` copies only the reference. Rejected: the type
   would state a false fact about the hidden value, `*r` could not copy it out, and it would differ from
   `exists<T: P + Copy> &T`.
3. **Additions invariant everywhere.** Simpler, but contradicts RFC-0232 rule 6 and RFC-0274 section 6.
4. **Additions invariant behind every `&var`.** Rejected: only a slot needs it, and an `&var` of an ordinary object is
   not a slot.
5. **Widening under a type constructor for callables only**, as `spec.functions.callable-types.legality-6` reads today.
   Rejected: one `Dyn<B>` cannot widen for some aspects and not for others.
6. **A `marker` keyword on aspects.** Explicit, and stops a later method from silently changing which objects are well
   formed. RFC-0008 section 9 chose the mechanical rule, and adding a method already breaks every implementor.
7. **Wait for `Dyn`.** Leaves `+` unspecified, and `+ Copy` contradictory, until RFC-0274 and RFC-0237 land.
8. **`+ Copy` on every object, with `Box::copy_of`** (design resolution 2, 2026-12-10 to 2026-12-29). Withdrawn: an
   unsized object is never copied, so the addition only gave a dedicated table entry and a copy function, both built
   by the compiler for `Copy` alone, and it covered only payloads that are `Copy`. RFC-0274 section 8 rule 5a's
   general rule clones any boxed object whose principal requires `Clone`, as Swift's SE-0309 erases `Self` results.

| Language | Composition | Restriction |
|---|---|---|
| Rust | `dyn Trait + Send` | one trait with methods; the rest are auto traits; no `Copy` |
| Swift | `any P & Q` | any protocols, one witness table each |
| Go | interface embedding | declares a new interface |

---

## Compatibility

One accepted program changes. A user type that implements `Call` and is not `Copy` could be stored as
`&copy fun(T): U`; under section 4 it is an error (`T0012`), as a closure that is not `Copy` already is. The fix is to
drop `copy` from the type, or to make the type `Copy`. *(2026-12-29: with `+ Copy` withdrawn from objects, what
`&copy fun(T): U` means is RFC-0275's open question 7.)* No other accepted program changes meaning: objects without
additions, and callable objects over a written row, keep their types and conversions.

Programs rejected today become accepted:
- markers after a principal, on any object and over a row parameter;
- forgetting an addition: owned, shared, through an `&var` of an ordinary object, and under a type constructor;
- upcasting over a row parameter (metel-core#2440).

---

## Design resolutions

1. **Additions behind a borrow. Decided.** A value behind `&` or `&var` satisfies every addition (section 4). The type
   states a fact about the hidden value, as `exists<T: P + A> &T` does. Alternative 2 is rejected.
2. **`Copy` on every object. Withdrawn 2026-12-29** (language owner): see alternative 8. *(Before: `Copy` may be added
   to any object type, not only a callable (section 2). Every erased value retains how to copy it when its object adds
   `Copy`, and copying an owned object may allocate. Alternative 1 is rejected.)*
3. **Objects without a principal. Decided.** Kept: `dyn Mark` is accepted today, and it is `exists<T: Mark> T`.
4. **Upcasting over a row parameter. Decided.** RFC-0232 rule 6 already allows it; the compiler's rejection is an
   implementation gap (metel-core#2440), not a design question. Section 7 states it.
5. **Exclusive borrows. Decided, amended 2026-12-29.** An `&var` of any object, a callable one included, is an
   exclusive view of one value and forgets additions; the slot is `&var Box<Dyn<..>>`, which does not (section 7).
   Before 2026-12-29 an `&var` of a callable object was a slot; that reading contradicted RFC-0274 section 9a item 8.
   Alternative 4 is rejected.
6. **Type constructors. Decided.** Every object type argument widens where a callable type argument does, and RFC-0274
   section 6 gives the same to every existential (section 7). Alternative 5 is rejected.

---

## Decision

**Outcome:** *(pending)*
