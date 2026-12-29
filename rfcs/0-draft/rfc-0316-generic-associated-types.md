---
id: rfc-0316
title: "Generic Associated Types"
date: '2026-12-27'
status: draft
updated: '2026-12-27'
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/2625'
---

> **Draft (2026-12-27).** Nothing here is accepted or implemented. Takes up RFC-0082 open question 2. Syntax not already in
> the spec is illustrative.

## Summary

An associated type may take parameters: anchors, types, or both.

```metel
aspect Lend {
    type Item<'a> where Self: 'a;
    fun next(&var self) -> Option<Item>;                 // Item<'a> for the anchor of `self`
}

aspect Project<'m> {
    type Target;
    type Mapped<U>: Project<'m, Target = U> where U: 'm;
    fun map<U>(self, f: once fun(&var Target): &var U) -> Mapped<U> where U: 'm;
}
```

An implementation defines the type once, for every argument. A use always supplies all of them: `T::Item<'a>`,
`G::Mapped<i64>`. The name without its arguments is not a type, so this adds no higher-kinded parameters.

The two kinds of parameter are independent. Type parameters need nothing that is missing today. Anchor parameters wait for
anchors (metel-core#848).

---

## Motivation

1. **One projection for all guards.** RFC-0242 section 1a gives each guard type its own `map` method. It leaves `g.count` on
   any guard to a `Project` aspect that "needs labels (RFC-0175) and generic associated types". The result type of
   `map` depends on the field's type, which the caller chooses, so no plain associated type can state it.
2. **Results that borrow from `self`.** `type Item;` is fixed by the implementing type alone, so it cannot mention the anchor of
   a method's receiver. An aspect cannot say that `next` returns a slice of its own buffer, or that a container's `iter`
   returns an iterator that borrows from the container, unless the result is a plain `&Item`.
3. **Shape-preserving methods.** An aspect for containers cannot give `map` a result type today (section 7).
4. **The question has been deferred since RFC-0082**, first because "no current use case requires this", and since 2026-12-22 to
   "a later RFC".

**No accepted RFC is blocked on this.** RFC-0242 works with a `map` per type, and RFC-0143 lists the feature as a
non-goal for allocators. The case rests on `Project` and on library aspects that nobody can write yet.

### What an aspect parameter can already do

An associated type with a parameter can often be moved into the aspect: `aspect Mappable<A, B> { type Out; .. }` for
`type Of<B>`, and `aspect LendAt<'a> { type Item; .. }` with `for<'a> LendAt<'a>` (RFC-0303) for `type Item<'a>`. Both were
tried (see Evidence), and each has a limit:

- **Two results in one function.** `F: Map<i64, boolean> + Map<i64, String>` makes `x.fmap(..)` an ambiguous call, `T0013`
  (RFC-0228 section 3, rule 1). A generic function can project a guard to one field type only.
- **Every result type is in the signature.** Each `B` that a body uses needs a bound, and no bound covers all of them, since
  `for<..>` quantifies anchors only (RFC-0303 section 1).
- **Items that hold borrows.** An implementation of `LendAt<'a>` whose item is `&('a) [T]` needs `where T: 'a`, so it does not hold
  for every `'a` (RFC-0303 section 1) unless `T` holds no loans.

---

## 1. Declaration

```
AssocTypeDecl → "type" IDENTIFIER GenericParams? ( ":" BoundList )? WhereClause? ";"
AssocTypeDef  → "type" IDENTIFIER GenericParams? ":=" Type ";"
```

**1a. Parameters.** Anchors come first, then types, as in every generic parameter list. A type parameter may have bounds and
has the default ones (`Sized`, and RFC-0308's `Move`). Row, label and family parameters are errors for now (open question 1).

**1b. Bounds** after `:` hold for the associated type at every argument the `where` clause admits. `type Mapped<U>:
Project<'m, Target = U>` lets a caller project twice.

**1c. The `where` clause** limits the arguments. It may mention the parameters and `Self`. Each use must prove it (3b), and each
definition may assume it (2b).

**1d. `where Self: 'a` is written.** An item that borrows from `self` is a type only at anchors that `Self` outlives. It is
written, not assumed, because some associated types borrow from something else. The compiler **warns** when every
method of the aspect applies the type to the anchor of a borrowed `self` and the clause is missing: no
implementation could then lend its own data, and adding the clause later can break callers.

---

## 2. Definition

```metel
extend<'x, T> WindowsVar<'x, T>: Lend {
    type Item<'a> := &var('a) [T];
    fun next(&var self) -> Option<&var [T]> { .. }
}

extend<'m, T> MappedGuard<'m, T>: Project<'m> {
    type Target := T;
    type Mapped<U> := MappedGuard<'m, U>;
    fun map<U>(self, f: once fun(&var T): &var U) -> MappedGuard<'m, U> where U: 'm { .. }
}
```

**2a. Same parameters.** A definition has as many anchor and type parameters as the declaration, in the same order. The names
are its own. It repeats no bounds and no `where` clause, and can add none: an implementation cannot narrow what callers
of the aspect rely on. This is RFC-0129's rule for methods.

**2b. Checked once.** The right-hand side must be a type, and meet the declared bounds, with the parameters **rigid** and the
declared bounds and `where` clause assumed. Nothing is checked again at a use except the `where` clause.

**2c. Parameters may be unused.** `type Item<'a> := i64;` is an ordinary definition.

**2d. Projections in a definition.** Today a definition may not contain a projection at all: `type Out := T::Out;` is
`T0003`. Wrappers need them, `type Item<'a> := I::Item<'a>;`. With parameters, an unrestricted rule could loop: `type F<U>
:= Self::F<List<U>>;` never reaches an answer. So a definition may project only from **a type parameter of its `extend` header
that is a proper part of the implementing type**:

```metel
extend<I: Lend> Skip<I>: Lend { type Item<'a> := I::Item<'a>; .. }        // `I` is a proper part of `Skip<I>`
type F<U> := Self::F<U>;            // error
type F<U> := I::G<U>::H;            // error: projects from a projection
```

Every step of reduction then moves to a smaller implementing type, so reduction ends. The arguments of a projection follow
the same rule and may otherwise be any type.

---

## 3. Use

**3a. Always applied.** `T::Mapped<U>` supplies every type argument. `T::Mapped` alone is an error that asks for them. Anchor
arguments may be left out together, as for any type (RFC-0067 section 5), and elision fills them: in `fun next(&var self)
-> Option<Item>`, the anchor of the result is the receiver's. In a value path the arguments follow `::<`, as elsewhere.

**3b. A use proves the `where` clause.** `T::Item<'a>` with `where Self: 'a` is a type where `T: 'a` is known. A parameter
`&('a) T` implies it, since that reference is a type only where `T: 'a` (RFC-0303 section 1), so methods and most functions
write nothing.

**3c. Projection on a known type reduces.** `WindowsVar<'(xs), i64>::Item<'a>` is `&var('a) [i64]`. RFC-0082 section 3a's
ambiguity rule and its remedy, an equality with a fresh parameter, are unchanged.

**3d. Projection on a type parameter is opaque**, as today (`associated-types.legality-8`), unless a bound fixes it. Two
applications of it are equal when their arguments are equal.

**3e. Nothing is inferred backwards.** From `T::Mapped<?U>` equal to some type, `?U` is not solved: a definition may ignore its
argument, so several could fit. `U` must come from another argument or be written; otherwise the call is `T0002`. This is
RFC-0228 section 2's rule. In `map` it comes from `f`.

**3f. Ownership class.** An opaque `T::Mapped<U>` has the class of an unbounded type parameter. It is `Copy`, `Clone`, `Discard`
or `Send` where the declaration's bounds, or an equality, say so. It is invariant in every argument.

---

## 4. Bounds and equalities at a use

**4a. One instance.** `where T::Mapped<i64>: Show` and `T: Container<Of<i64> = List<i64>>` speak of one application.

**4b. Every anchor.**

```metel
fun show_all<L: Lend>(l: L) where for<'a> L::Item<'a>: Show { .. }
fun lines<L>(l: L) where L: for<'a> Lend<Item<'a> = &('a) str> { .. }
```

The first form uses RFC-0315 section 6b, where the quantified anchor may appear in the bounded type. The second extends
RFC-0303 section 1 in the same way: the anchor may appear in an argument of the equality's left side.

**4c. The quantifier covers only anchors at which the projection is a type.** `for<'a> L::Item<'a>: Show` ranges over those `'a`
with `L: 'a`, by 1c's clause. RFC-0303 says the same of a quantified callable, whose parameters imply its bounds. It adds
no assumption that a user could miss: whoever uses the bound at `'h` has written `L::Item<'h>`, and proved the clause for it.
Rust reads the same bound as covering every lifetime, which forces `L` to hold no borrows, and calls that a bug.

**4d. Every type cannot be said at a use.** There is no `for<U>` (RFC-0303 section 1). A fact about every `Mapped<U>` belongs in
the declaration (1b). An equality for every `U` would compare functions from types to types; it is not offered.

---

## 5. Aspect objects

A method whose signature uses an associated type is not object-safe (`dyn-aspect.legality-4`), and that includes these. An
aspect such as `Lend` can therefore not be used behind `Dyn`. With an equality for every anchor, `Dyn<for<'a>
Lend<Item<'a> = &('a) str>>` would have one fixed method type. RFC-0274 could allow it as it could for plain associated
types; it is left out here (open question 3). With type parameters it cannot work, since `map<U>` is generic.

---

## 6. Checking and representation

- **Anchors are erased**, so `Item<'a>` has one representation, and nothing about it exists at run time.
- **Type parameters** make the evidence for `T: Project` contain a function from types to types and, for each declared bound,
  evidence that is generic in `U`. RFC-0241's Core needs that kind of member. It needs no functions between types elsewhere:
  every application in a program's types is of a named member to all of its arguments, and equality is reduction (3c)
  followed by comparison.
- **Recursion through bounds is allowed.** `type Mapped<U>: Project<'m, Target = U>` is proved for `MappedGuard` by the
  implementation being checked. The check happens once and does not unfold `Mapped<U>::Mapped<V>::..`.

---

## 7. What it gives

**Projection.** With `Project` as in the Summary, one function takes any guard and projects it as often as it likes:

```metel
fun bump<'m, G: Project<'m, Target = Player>>(g: G) { let s := g.map(|p| &var p.stats).map(|s| &var s.score); .. }
```

`g.count` as syntax for `g.map(|c| &var c.count)` also needs a rule for the selector, and labels if it is to be a library
function. That stays with a later RFC, as RFC-0242 says. **The aspect needs its anchor parameter `'m`:** a mapped guard over
`U` holds a borrow of a `U`, so `U` must outlive the guard's anchor, and an aspect without `'m` has no way to state it.

**Lending iteration.** `Lend` covers windows over a mutable slice and readers that reuse a buffer. `for` loops use `Iterable<T>`,
which returns each element as a value that does not borrow from the iterator. This RFC does not change them.

**Containers that lend an iterator.** `type Iter<'a> where Self: 'a;` with `fun iter(&self) -> Iter;`.

**Shape-preserving containers.**

```metel
aspect Container {
    type Item;
    type Of<B>: Container<Item = B>;
    fun map<B>(self, f: fun(Item): B) -> Of<B>;
}
```

This types `x.map(f).map(g)` in generic code. It does **not** say that `Of<B>` is the same container: an implementation for
`Option<T>` may define `Of<B> := List<B>`. That `T::Of<T::Item>` is `T` can be asked for one use at a time (4a). It is also no
argument for putting `map` behind an aspect: std's three `map` methods differ in how they take `self`.

---

## Prior art

- **Rust** proposed the feature in RFC 1598 (2016) and stabilized it in 1.65 (2022). What this draft takes from it: application
  to all arguments, bounds on the declaration, and `where Self: 'a`. Rust makes a missing `where Self: 'a` an **error** in the
  cases where every method could prove it; 1d warns.
- **Its announcement lists known limits:** the bound `for<'a> I::Item<'a>: Debug` implies `'static` (4c), traits with such types are
  not object safe (section 5), and the borrow checker rejects some correct uses.
- **RFC 1598's pointer families**, `type Pointer<T>` for `Rc` or `Arc`, are the use RFC-0143 decided against for allocators.

---

## Interactions

- **RFC-0082 (associated types, implemented).** Answers its open question 2. `associated-types.legality-4` ("fixes that projection
  to the implementation's concrete type") becomes "for each argument"; 2d relaxes what a definition may contain.
- **RFC-0242 (guards, integrated).** Supplies the associated type its `Project` waits for, and finds that the aspect needs an
  anchor parameter (section 7). The per-type `map` methods stay.
- **RFC-0067 (anchors, integrated).** Its alternatives reject an associated guard type, `type First<'s>: Deref<Target = T>`, as the
  way for aspect methods to return borrows of cell content. This RFC does not reopen that.
- **RFC-0303 (anchor-generic callables, integrated).** 4b and 4c extend its quantified bounds.
- **RFC-0315 (anchor families, draft).** Separate features that meet in two places: 4b uses its section 6b, and a projection with
  one anchor open, `Stashed<T::Item<'_>>`, is a family when it is well formed at every anchor. One with `where Self: 'a` is not.
- **RFC-0149 (method constraints, draft).** Its section 6 derives an equality through one projection step and asks for
  normalization, which 3c defines.
- **RFC-0269 (determined parameters, draft).** The other way to say "one result per key", limited to std's callable aspects.
- **RFC-0305 (destruction effects, draft).** Discusses associated **rows**. Rows with parameters would follow the same rules.
- **RFC-0274 (existentials, under review).** See section 5.
- **RFC-0143 (allocators, draft).** No change. Typed owners stay `Box<T, A>`.

---

## Order of implementation

1. **Type parameters**, with 2d. Independent of anchors, and enough for `Container`.
2. **Anchor parameters**, after metel-core#848 and RFC-0303, with 4b after RFC-0315's section 6b. `Project` and `Lend` need this.

If only one part is wanted, the second has the stronger uses.

---

## Costs

- **Aspects can become harder to read.** `type Mapped<U>: Project<'m, Target = U> where U: 'm` is a lot to take in. It is seen by
  authors of guard types and of code generic over them.
- **`where Self: 'a` is easy to forget**, and expensive to add later. 1d reduces this and does not remove it.
- **2d rejects some definitions that would end**, such as a projection from a projection.
- **Evidence generic in a type** is new for the kernel and for a compiler that does not specialize.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Keep moving the parameter into the aspect | Works for one result type per function. See "What an aspect parameter can already do". |
| Anchor parameters only | Smaller and erased. `Project` needs both kinds. It remains a possible first step, or a stopping point. |
| Higher-kinded parameters, `F<A>` | Covers `Of<B>` and says "the same container". Needs a rule for which parameter of `Result<T, E>` is open, and inference that solves for `F`. An associated type names its own arguments. |
| Assume `Self: 'a` for every anchor parameter | Shorter in the usual case. Wrong for a type that borrows from a method's other argument, which would then be harder to use with no visible reason. |
| Make a missing `where Self: 'a` an error, as Rust does | Some aspects lend nothing on purpose. A warning leaves that choice, at the price of being ignorable. Open question 2. |
| A limit on depth instead of 2d | Accepts more, and makes a program's validity depend on a number. |
| Nothing | Guards keep one `map` each and there is no generic `Project`. No accepted RFC would have to change. |

---

## Open questions

1. **Other parameters.** `type Field<comptime l: Label>` would let a `Project` name a field's type instead of taking `U`
   from the closure. Does `g.count` need it? Rows, `type With<..R>`, are the same question.
2. **The missing clause.** Is 1d's warning enough, or should it be an error?
3. **Objects.** Is `Dyn<for<'a> Lend<Item<'a> = ..>>` worth its own rule in RFC-0274?
4. **`for` over a lending source.** Should `for` accept `Lend`, or `Iterable` be redefined through it? Returning `Option<Item>`
   from `next` in a loop is also what Rust's borrow checker handles poorly in some forms, so RFC-0122's rules should be tried
   on it first.
5. **Is there a use now?** Should this wait until labels (RFC-0175) are settled and `Project` can be designed as a whole?

---

## Evidence

On the interpreter at metel-core `bf77d73`:

| Case | Result |
|---|---|
| `aspect Shape { type Of<B>; }` | `P0001` |
| `type Out := T::Out;`, `B::Out` or `Self::Out` in a definition | `T0003` |
| `aspect Map<A, B> { type Out; .. }`, one bound, one result type | accepted |
| The same with bounds for two result types, calling the method | `T0013` |
| An object of an aspect whose method returns its associated type | `T0025` |

The same designs in Rust, whose rules for these cases this draft follows closely:

| Case | Result |
|---|---|
| `Project` without an anchor parameter, for a guard that holds `&'m mut U` | rejected: `U` may not live long enough |
| `Project<'m>` with `type Mapped<U: 'm>: Project<'m, Target = U>`, mapped twice in a generic function | accepted, runs |
| `Lend` with `type Item<'a> where Self: 'a`, over mutable windows | accepted, runs |
| `LendAt<'a>` for the same type, element type `T` without a bound | rejected; accepted with `T: 'a`, for elements that hold no borrows |
| `Of<B> := Vec<B>` in an implementation for `Option<T>` | accepted (section 7) |

No part of this RFC has been prototyped in Metel. 2d's claim that reduction ends is argued, not proved.

---

## Decision

**Outcome:** *(pending)*
