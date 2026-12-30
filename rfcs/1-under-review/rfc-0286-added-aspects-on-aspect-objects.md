---
id: rfc-0286
title: "Added Aspects on Aspect Objects"
date: '2026-12-10'
status: under-review
bucket: core
updated: '2026-12-29'
tracking: 'https://github.com/metel-lang/metel-core/issues/2634'
---

> **Out of v0.18.0 (2026-12-30, language owner, RFC-0274 batch confirmation, option N1).** v0.18.0 admits one aspect
> per object (RFC-0274 section 1), and a combination is named as an aspect with super-aspects. This RFC is the starting
> point of metel-core#2634, which also takes several aspects with methods and upcasting. Its rules below are not part of
> v0.18.0. One finding for that work: an aspect's marker status is inferred from its declaration, so a library that adds
> a method to an aspect others use as a marker breaks their objects; a lint for `pub` aspects was proposed.
>
> **Rewritten 2026-12-29 (language owner).** The text states the current rules once, in the `Dyn<..>` spelling of
> RFC-0274 section 8. The decisions and amendments that led here (2026-12-10, 2026-12-21, 2026-12-25 and 2026-12-29),
> including `+ Copy` on objects and its withdrawal, are in appendix A. Section numbers are unchanged.
>
> **Status — under review (2026-12-10).** Reviewed with RFC-0274 (metel-core#2441, metel-core#2453).

## Summary

An aspect object names one **principal** aspect and any number of **markers**, aspects that declare no method:

```metel
fun audit(job: &Dyn<Run + Audited>) { job.run(); }      // `Audited` is a marker
fun log_all(jobs: &List<Box<Dyn<Run + Audited>>>) { .. }
let plain: &Dyn<Run> := job;                             // forgetting the marker
```

This RFC states what such a type is: which aspects it may name, its identity, which values are erased to it, which
bounds it satisfies, how it is owned, and how it widens by forgetting markers. Each rule is the rule of the
existential `exists<T: P + M…> T` that `Dyn<P + M…>` is (RFC-0274 section 8), so this RFC adds no rule of its own to
existentials.

---

## Motivation

1. **`+` has no rules.** The spec accepts an object of one aspect and rejects any added aspect except `Copy` on a
   callable over a written row. Nothing states identity, coercion, bounds or widening for added aspects.
2. **The spec contradicts RFC-0232.** `spec.functions.callable-types.legality-3` says a callable object over a row
   parameter cannot add `Copy`; RFC-0232 rule 9 says any may.
3. **Erasure loses guarantees.** A marker such as `Audited` or, later, `Send` works as a generic bound and is lost when
   its value is erased. A program that needs "some `Run` that is audited" has no type for it.
4. **One set of rules.** RFC-0274 gives one set of rules for hidden types. Added aspects must follow them, not rules
   of their own.

---

## Proposal

### 1. Syntax

`Dyn<P + M1 + … + Mn>` is one object type: the argument of `Dyn` is a sum of aspects, an aspect value of RFC-0237
section 1, identified by the set of its members. The brackets delimit the sum, so `&Dyn<P + M>` needs no precedence
rule.

### 2. What may be named

The rules of this section are the definition of the compiler-provided meta-aspects `Marker` and `Object` (RFC-0237
section 3a), and `Dyn`'s parameter is bounded by `Object` (RFC-0274 section 8 rule 4). They are checked as that bound:
wherever `Dyn<X>` is written, and at the definition of code generic over the aspect.

- A **marker** is an object-safe aspect that declares no method and no associated type, and whose required
  super-aspects, transitively, are all markers. The property is read from the declaration; there is no keyword and no
  fixed list.
- The **principal** is the one aspect in the sum that is not a marker. An object type has at most one (RFC-0274
  section 1). Its super-aspects' methods are callable through the object (RFC-0274 section 8 rule 5). An object
  without a principal, such as `Dyn<Mark>`, dispatches nothing.
- Any number of markers may be named, at most one per aspect declaration: `Dyn<P + M<i64> + M<bool>>` is an error.
  Naming the same marker twice adds nothing.

Anything else in the sum is an error (`T0025`): a second aspect with methods, an aspect that is not object-safe, a
marker-like aspect that requires a non-marker, or a type that is not an aspect. `Copy` and `Clone` are not markers,
since `Clone` declares `clone`, so `Dyn<P + Copy>` and `Dyn<P + Clone>` are errors as a second principal is. A
boxed object is cloned through its principal instead (section 6).

### 3. Identity

An object type is identified by its principal, with its type arguments, and by the **set** of its markers, each by
declaration and type arguments (RFC-0228). Order and repetition do not matter: `Dyn<Run + A + B>` and
`Dyn<Run + B + A + A>` are one type. An import alias does not change the identity, and which aspect is the principal is
decided by section 2, never by position. Two object types unify when their principals unify and their markers match
one to one by declaration, with the type arguments of each pair unified.

A callable object without markers, `Dyn<Call<.{ .0: i64 }, i64>>`, is what the written function type `fun(i64): i64`
names behind a pointer (RFC-0275). With a marker it has no function-type spelling: it is displayed as written, and
forgetting its markers (section 7) gives the function type.

### 4. Coercion

A value of type `T` is erased to `Dyn<P + M…>` only when `T` implements `P` and every marker under the ordinary rules,
including conditional and negative implementations. The same holds behind a pointer: `&T` coerces to
`&Dyn<P + M…>`, `&var T` to `&var Dyn<P + M…>` and `Box<T>` to `Box<Dyn<P + M…>>`, only when `T` does. A marker states a
fact about the hidden value, not about the pointer to it. A missing marker is `T0012`, and the error names it.

Evidence is selected where the value is erased and never again (RFC-0274 section 2).

### 5. Bounds

`Dyn<P + M…>` satisfies a bound on `P`, on each marker, and on their super-aspects, subject to RFC-0274 section 8
rules 5 and 6: it satisfies a bound on `P` only when every method of `P` is callable through the evidence. It
satisfies no bound on an aspect it does not name, even when the hidden type implements it. A blanket implementation
reaches it as it reaches any type that is not sized: one written for `T: ~Sized` does, one that requires `Sized` does
not. The provided implementation `Dyn<P>: P` counts for coherence, so a blanket implementation of `P` itself for every
`T: ~Sized` overlaps it and is an error. `Dyn<..>` is never the target of a written `extend`.

### 6. Ownership: `Copy` and `Clone`

An object is neither `Copy` nor `Clone` (RFC-0008): `Dyn<A>` is unsized, and a `Box` owns its allocation. A shared
reference `&Dyn<A>` is `Copy`, as every shared reference is.

A boxed object is `Clone` exactly when its principal requires `Clone` (RFC-0274 section 8 rules 5a and 6a): std's
implementation calls `clone` through the table and places the result with `Box::new` (2026-12-30; before, the call
through the table made the box itself).

```metel
aspect Shape requires Clone { fun area(&self) -> f64; }
fun copies(shapes: &List<Box<Dyn<Shape>>>) -> List<Box<Dyn<Shape>>> { shapes.clone() }
```

Where only some implementors are `Clone`, an aspect names them: `aspect CloneShape requires Shape + Clone {}`. A pack
that hides an opened anchor is rejected when its target's principal requires `Clone` (RFC-0274 section 4). The answer is
decided wherever the object appears, in a generic body and as an argument of a type whose ownership is derived, so the
ownership of an object type is never undecided (RFC-0224).

### 7. Widening

An object widens by forgetting markers. The principal and its type arguments do not change, nor does the value.

| From | To | |
|---|---|---|
| `Box<Dyn<P + A + B>>` | `Box<Dyn<P + A>>`, `Box<Dyn<P>>` | allowed |
| `&Dyn<P + A>` | `&Dyn<P>` | allowed |
| `&var Dyn<P + A>` | `&var Dyn<P>` | allowed: an exclusive view of one value, which cannot be replaced through it |
| `&var Box<Dyn<P + A>>` | `&var Box<Dyn<P>>` | rejected: a slot, through which a box without `A` could be stored |
| `List<Box<Dyn<P + A>>>` | `List<Box<Dyn<P>>>` | allowed: covariant, representation kept |
| `&var List<Box<Dyn<P + A>>>` | `&var List<Box<Dyn<P>>>` | rejected |
| `Dyn<P>` | `Dyn<P + A>` | rejected: nothing adds a marker implicitly |

The `&var` rows hold for every principal, callable or not: an `&var Dyn<..>` is a view of one value (RFC-0274
section 9a item 8), and the slot is `&var Box<Dyn<..>>`. A type argument widens through parameters inferred covariant
(RFC-0274 section 6a), so a wrapper that writes its field through a shared reference does not widen.

Callable objects also upcast their principal from `Call` to `CallMut` to `CallOnce` (RFC-0232 rule 6, RFC-0274 section
9a item 10), together with forgetting markers, over a row parameter as over a written row. Upcasting the principal of
any other object is not proposed here. There is no downcast.

### 8. Representation

A marker contributes nothing at run time: `Dyn<P + M>` is represented as `Dyn<P>`, so forgetting a marker never changes
the representation, under a type constructor too. The table holds the principal's entries, including the boxing
entries of RFC-0274 section 8 rule 5a, which write a method's `Self` result into storage a placing constructor provides.

### 9. As an existential

Every rule here is the rule of `exists<T: P + M…> T`:

| Rule here | RFC-0274 |
|---|---|
| Identity by principal and the set of markers (section 3) | equality up to the order of bounds (section 1) |
| Coercion checks every aspect, evidence chosen once (section 4) | packing (section 2) |
| Bounds named and their super-aspects only (section 5) | opening gives exactly the retained facts (section 3) |
| A boxed object is `Clone` when its principal requires `Clone` (section 6) | section 4, section 8 rules 5a and 6a |
| Forgetting markers, never through a slot (section 7) | dropping a bound (section 6) |
| Widening under a type constructor (section 7) | sections 6 and 6a |

A later RFC may lift a restriction (two aspects with methods, more than one instance of an aspect), and every type this
RFC admits keeps its meaning: evidence is selected per aspect (section 4) and markers carry none (section 8).

---

## Specification changes

- `declarations/aspects/dyn-aspect.md`: a new section, *Markers*, with sections 1 to 8. Legality-1 gains the identity
  of section 3; the paragraph on erasing a borrow states the coercion of section 4 and the widening of section 7.
- `functions/callable-types.md`: legality-3 drops its last sentence; legality-6 states the widening of section 7 for
  objects over a row parameter as over a written row; legality-7 drops "no other aspect may be added", refers to the new
  section for markers, and no longer admits `+ Copy` on a callable object (the `copy` form of a written function type
  is RFC-0275's).
- `ownership/copy.md`: an aspect object is never `Copy` (section 6).
- `ownership/clone.md`: a boxed object is `Clone` when its principal requires `Clone` (section 6).
- `grammar.md`: none beyond RFC-0274's.

---

## Interactions

- **RFC-0008** (implemented). Section 9's resolution, markers on objects, is specified here, with forgetting through a
  slot excluded. Its "an object is never `Copy`" holds for every object.
- **RFC-0232** (integrated). Rule 9's `+ Copy` on a callable object is withdrawn, and `copy fun` is a bound of a
  parameter's type (RFC-0275, open question 7 for other positions). Rule 6 is the callable case of section 7, with
  upcasting kept.
- **RFC-0274** (under review). Defines `Dyn<A>`, its forms and its rules; this RFC is its marker part.
- **RFC-0275** (under review). Written function types as callable objects.
- **RFC-0237** (draft). The kind of `Dyn`'s argument, a sum of aspects (its section 1), and the meta-aspects `Marker`
  and `Object` that section 2 defines (its section 3a).
- **RFC-0266** (superseded). Replaced by this RFC.
- **RFC-0080.** `Send` and `Sync` are markers under section 2 when they exist.
- **RFC-0104.** Composition of aspects with methods stays there.
- **RFC-0206, RFC-0213, RFC-0224.** Section 6.
- **RFC-0228.** Markers with type arguments are identified by instantiation.

---

## Non-goals

- Two aspects with methods in one object, and `Copy` or `Clone` named in a sum.
- Upcasting the principal of an object other than a callable.
- Deriving markers automatically (RFC-0096).
- Defining `Dyn`, aspect sums as arguments, or opening (RFC-0274, RFC-0237).

---

## Alternatives considered

1. **Exempt values behind `&` from markers,** so that `&Dyn<P + M>` says nothing about the hidden value. Rejected: the
   type would state a false fact, and it would differ from `exists<T: P + M> &T`.
2. **Markers invariant everywhere.** Simpler, but contradicts RFC-0232 rule 6 and RFC-0274 section 6.
3. **Markers invariant behind every `&var`.** Rejected: only a slot needs it, and an `&var` of an object is not one.
4. **Widening under a type constructor for callables only.** Rejected: one `Dyn<B>` cannot widen for some aspects and
   not for others.
5. **A `marker` keyword on aspects.** Explicit, and stops a later method from silently changing which objects are well
   formed. RFC-0008 section 9 chose the mechanical rule, and adding a method already breaks every implementor.
6. **`+ Copy` on objects, with `Box::copy_of`.** Withdrawn (appendix A).

| Language | Composition | Restriction |
|---|---|---|
| Rust | `dyn Trait + Send` | one trait with methods; the rest are auto traits; no `Copy` |
| Swift | `any P & Q` | any protocols, one witness table each |
| Go | interface embedding | declares a new interface |

---

## Compatibility

No release precedes B1, and programs follow the spec. Against today's compiler:
- programs rejected today become accepted: markers after a principal, on any object and over a row parameter;
  forgetting a marker owned, shared, through an `&var` of an object, and under a type constructor; upcasting over a
  row parameter (metel-core#2440);
- `+ Copy` on a callable object, accepted today over a written row, is rejected; `copy fun` as a parameter's type keeps
  its meaning (RFC-0275).

---

## Design resolutions

1. **Markers behind a pointer. Decided.** A value behind `&`, `&var` or `Box` satisfies every marker (section 4).
   Alternative 1 is rejected.
2. **`Copy` on every object. Withdrawn 2026-12-29** (appendix A).
3. **Objects without a principal. Decided.** Kept: `Dyn<Mark>` is `exists<T: Mark> T`.
4. **Upcasting over a row parameter. Decided.** RFC-0232 rule 6 already allows it; the compiler's rejection is an
   implementation gap (metel-core#2440).
5. **Exclusive borrows. Decided.** An `&var` of any object, a callable one included, is an exclusive view of one value
   and forgets markers; the slot is `&var Box<Dyn<..>>`, which does not (section 7). Alternative 3 is rejected.
6. **Type constructors. Decided.** Every object type argument widens through covariant parameters (RFC-0274 section 6a).
   Alternative 4 is rejected.

---

## Appendix A. History

- **2026-12-10, review and decisions with the language owner.** Specified added aspects on `dyn` objects: markers, and
  `Copy` as the one addition carrying evidence, on every object (design resolution 2); an `&var` of a callable object
  as a slot whose additions are invariant (RFC-0232 rule 10); widening under a type constructor wherever a callable type
  argument widens (`spec.functions.callable-types.legality-6`).
- **2026-12-21.** RFC-0274 section 8 made `Dyn<A>` an unsized existential and removed the `dyn` keyword; `dyn P + A…`
  became `Dyn<P + A…>` and `&Dyn<B>` the borrow of one value.
- **2026-12-25, RFC-0172 review.** With objects unsized, `*r` can no longer copy a `Copy` object out of a borrow; the
  copy became an explicit operation into a sized owner.
- **2026-12-29, gap analysis and review round with RFC-0274.**
  - An `&var` of any object, callables included, is a view, and the slot is `&var Box<Dyn<..>>` (resolution 5); RFC-0275
    joins v0.18.0 so that written function types follow.
  - Widening under a type constructor follows RFC-0274 section 6a's inferred variance.
  - One principal per object stays the rule for v0.18.0; `Dyn<P>: P` counts for coherence.
- **2026-12-29, after the usability audit (language owner).** `+ Copy` on objects is withdrawn with `Box::copy_of`,
  which it needed. An unsized object is never copied, so the addition only gave a dedicated table entry and a copy
  function, both built by the compiler for `Copy` alone, and covered only payloads that are `Copy`. RFC-0274 section 8
  rule 5a's general rule, a method returning `Self` callable through an object and returning a box, clones any boxed
  object whose principal requires `Clone`, as Swift's SE-0309 erases `Self` results. The rewrite into the `Dyn<..>`
  spelling followed the same day.

---

## Decision

**Outcome:** *(pending)*
