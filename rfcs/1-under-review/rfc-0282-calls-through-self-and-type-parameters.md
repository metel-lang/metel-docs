---
id: rfc-0282
title: "Calls through Self and type parameters"
date: '2026-12-06'
status: under-review
bucket: addition
updated: '2026-12-06'
tracking: 'https://github.com/metel-lang/metel-core/issues/2358'
---

> **Status — under review (2026-12-06).** Design settlement on metel-core#2358: the forms and their typing are proposed; open questions on which type parameters carry evidence and on disambiguation

## Summary

Let `Self::f(..)` and `T::f(..)` call a function without a receiver through the type that `Self` or the type
parameter `T` stands for:

```metel
aspect Shape {
    fun make(side: i64) -> Self;
    fun twice(side: i64) -> Self {
        Self::make(side * 2)          // the implementing type's `make`
    }
}

fun build<T: Shape>() -> T {
    T::make(4)                        // the `make` of whatever type `T` is at this call
}

let s: Square := build();             // runs `Square::make(4)`
```

Today both lines are rejected with `T0003 unknown enum \`Self\`` and `unknown enum \`T\``. No RFC or spec page
defines either form. Inside an aspect's default body or a generic function, there is no way to reach a
constructor such as `make`, `zero` or `empty` of the type being abstracted over.

The forms only name what the call site already knows, so the checking rules are short. The real design work is
at run time. The interpreter evaluates a generic body once, without its type arguments, and a call with no
receiver has no value to dispatch on. This RFC proposes passing the implementing type as hidden evidence where
a body needs it.

---

## Motivation

### Constructors through a bound are unreachable

An aspect can declare a function without a receiver, and a concrete type can implement it. Callers can reach it
only by naming the concrete type, `Square::make(4)`. Code that is generic over the aspect, which is the reason
to write the aspect at all, cannot call it:

```metel
aspect Monoid {
    fun zero() -> Self;
    fun plus(&self, other: &Self) -> Self;
}

fun sum<T: Monoid>(items: &[T]) -> T {
    var total := T::zero();           // rejected today
    for (x in items) { total = total.plus(&x); }
    total
}
```

The only workaround today is to make the caller pass a value, a closure, or a dummy receiver to dispatch on.
Each one changes the function's signature to work around a missing call form.

### Draft RFCs already assume it

- **RFC-0114 (`Construct`)** defines all construction as `Self::construct(row)`.
- **RFC-0119** writes `from_record` as sugar for `Self::construct(row)`.
- **RFC-0190** keeps `as` desugaring to `T::from(value)`.

None of the three proposes the form, and each assumes it.

### The implementation has a private copy of it

RFC-0248's defaults on an aspect function without a receiver (metel-core#2352) needed exactly this call. The
hidden defaults companion of `make` must call the implementing type's `make`. Because no written form exists,
the parser uses an internal path segment, `Self..impl`, which cannot be written in source. Each implementation's
copy of the default body then replaces that segment with the implementing type (`ast::with_impl_type`). With
this RFC, the companion writes `Self::make(..)` and the special case goes away.

---

## Proposal

### 1. The forms

A **path call through `Self`** is `Self::f(args)`, optionally `Self::f::<A>(args)`. It may appear:

- in an inherent `extend` block, where `Self` is the block's target;
- in an aspect implementation `extend X: A`, where `Self` is `X`;
- in a default body in an aspect declaration, where `Self` is the implementing type, abstract while the body is
  checked.

A **path call through a type parameter** is `T::f(args)`, optionally `T::f::<A>(args)`, where `T` is a type
parameter in scope: a function's, an `extend` block's, or an aspect method's own.

In both forms, `f` must be a function **without a receiver**. A method with a receiver is called with a
receiver: `x.f()`, or `x.A::f()` under RFC-0259. A path call that passes a receiver as the first argument is a
separate question (metel-core#2356). This RFC rejects `Self::f(x)` and `T::f(x)` for a receiver method, and the
diagnostic suggests the dot form.

In expression position, `Self` and a type parameter in scope take precedence over an enum or other item of the
same name as a path's first segment, as they already do in type position. No grammar change is needed: both
forms already parse as paths.

### 2. Resolution and typing

**Through `Self` in an inherent block or an implementation.** `Self::f` means exactly what the target's own
path means: `Counter::f` in `extend Counter`, `Square::f` in `extend Square: Shape`, and `Tok<T>::f` in
`extend<T> Tok<T>`, with the block's own type arguments. Because the type arguments are fixed by the block,
this case does not need RFC-0127's inference of a generic target's arguments. It does need RFC-0127's lookup
of functions on a generic target, which it can share.

**Through `Self` in an aspect's default body.** `Self` is bounded by the aspect itself and by the aspects it
requires. `Self::f` resolves to a function without a receiver declared by one of those aspects, typed from the
aspect's declaration with `Self` left abstract. The default body is checked once against that signature. At
run time, each implementation's use of the body calls that implementation's `f` (section 3).

**Through a type parameter.** `T::f` resolves to a function without a receiver declared by an aspect in `T`'s
bounds, including the aspects those aspects require. Its signature is the aspect's, with `Self := T` and the
bound's aspect arguments and associated-type bindings substituted, the same substitution a method call through
the bound uses under RFC-0228. If no bound declares `f`, the call is rejected and the error names `T`'s bounds.
If more than one bound declares it, the call is ambiguous (`T0013`), as an unqualified method call is.

**Arguments.** Calls through either form bind arguments like any other call. That includes keyword arguments
(RFC-0223) and defaults with `..` (RFC-0248), where the defaults come from the aspect's declaration as they do
for `Square::make(..)`.

### 3. Dynamic semantics

The call runs the implementation of `f` for the type that `Self` or `T` stands for at that point in the
program:

- in an implementation, that is the implementing type;
- in a default body, it is the type whose implementation is running;
- in a generic function, it is the type argument the function was called with.

How that type is known is an implementation choice. A compiled backend that specializes generic bodies per
instantiation resolves every such call statically. The interpreter does not specialize, so this RFC sets the
following rule for it:

- **Default bodies** are already instantiated once per implementation (inference, lowering and construction
  each copy or recheck them with the target in scope). `Self` is replaced by the implementing type in each
  copy. This is what RFC-0248's companion does today.
- **Generic functions and methods** take a hidden **type evidence** argument for each type parameter whose
  receiverless functions the body calls, directly or through a generic callee that needs evidence for the same
  parameter. The evidence identifies the implementing type, the way a `dyn` object's evidence identifies its
  hidden type. Each call site supplies it from the instantiation that the checker has already solved. A caller
  that is itself generic forwards its own evidence. Which parameters need evidence is computed over the call
  graph, to a fixed point for recursive functions.
- **Function values.** Since RFC-0196, a generic function used as a value is instantiated where it is used. The
  function value closes over its evidence then, so calling it later passes nothing extra.

Evidence is invisible in the language: it never appears in a signature, a function type, or a diagnostic.

### 4. What does not change

- **Object safety.** An aspect with a function without a receiver is already not object-safe
  (`spec.declarations.aspects.dyn-aspect.legality-2`), so no `dyn` object ever needs these calls.
- **Path calls on concrete types.** `Square::make(4)` and `Square::unit()` resolve as before. Generic targets,
  `Tok::make(7)`, stay with RFC-0127.
- **Receiver-qualified calls.** `x.Conv<i64>::conv()` stays as RFC-0259 defines it.

---

## Worked examples

```metel
aspect Empty {
    fun empty() -> Self;
    fun or_empty(value: Option<Self>) -> Self {
        match (value) {
            Option::Some { value } => value,
            Option::None => Self::empty(),   // §2: aspect default body
        }
    }
}

struct Bag { items: [i64] }

extend Bag {
    fun fresh() -> Bag { Bag(items = []) }
    fun two() -> [Bag] { [Self::fresh(), Self::fresh()] }   // §2: inherent block
}

extend Bag: Empty {
    fun empty() -> Bag { Self::fresh() }   // §2: implementation, Self = Bag
}

fun pair<T: Empty>() -> [T] {
    [T::empty(), T::empty()]      // §3: evidence for T
}

fun pair_again<T: Empty>() -> [T] {
    pair::<T>()                   // forwards its own evidence for T (§3)
}

fun main() {
    let bags: [Bag] := pair_again();
    assert(bags.len() == 2);
    let b := Bag::or_empty(Option::None);
    assert(b.items.len() == 0);
}
```

Rejected:

```metel
fun bad<T: Display>() -> T {
    T::empty()                    // error: no bound of `T` declares `empty`
}

aspect Area {
    fun area(&self) -> i64;
    fun doubled(&self) -> i64 {
        Self::area(self) * 2      // error: `area` takes a receiver; write `self.area()`
    }
}
```

---

## Prior art

- **Rust.** `Self::new()` in impls and trait default methods, and `T::default()` through a trait bound.
  Rust monomorphizes, so it has no run-time question.
- **Swift.** Static protocol requirements are called as `T.zero` and `Self.init()`. Unspecialized generic code
  receives witness tables (evidence) for its type parameters.
- **Haskell.** Return-type polymorphism (`mempty`, `minBound`) is the same problem. It is solved by dictionary
  passing, which is section 3's evidence restricted to the parameters that need it.

---

## Alternatives considered

- **Pass evidence for every bounded type parameter**, with no call-graph analysis. This is simpler, but every
  generic call pays for it, almost all for nothing. Kept as a fallback (open question 1).
- **Require a value or a closure instead.** This is today's workaround. It changes signatures and does not
  work for default bodies.
- **Only `Self`, not `T`.** This covers default bodies and RFC-0114, but leaves generic functions with the
  workaround. Since `Self` in a default body already needs the same resolution rule, `T` adds only the
  evidence.
- **The qualified spelling `<T as A>::f()`.** This is Rust's disambiguator. RFC-0259 chose receiver-first
  qualification, which has nothing to attach to without a receiver (open question 2).

---

## Interaction with other work

- **RFC-0127 (associated functions on generic types).** Independent but adjacent. RFC-0127 resolves
  `Tok::make` by inferring `Tok`'s arguments. This RFC never infers the target's arguments, because `Self` and
  `T` name a type that is already known. Both can share the lookup of a generic target's functions.
- **RFC-0228 (instance selection through bounds).** `T::f` substitutes a bound's aspect arguments the same way.
- **RFC-0259 (aspect-qualified calls).** Covers only calls with a receiver. See open question 2.
- **RFC-0248 (defaults).** `T::make(..)` applies the aspect's defaults. The internal `Self..impl` path segment
  is replaced by `Self::make(..)`.
- **RFC-0114, RFC-0119, RFC-0190.** These supply the calls they assume (`Self::construct`, `T::from`).
- **metel-core#2356 (path calls with a receiver).** Out of scope; this RFC rejects that form with a hint.
- **metel-core#2354 (default bodies unchecked without an implementation).** Section 2 types a `Self::f` call
  against the aspect's declaration. Whether that is checked once for every default body, or only in each
  implementation's copy as today, follows from how #2354 is fixed.

---

## Costs

- **Checker.** Two new path-head cases in inference and construction: `Self`, and a type parameter in scope.
- **Interpreter.** Hidden evidence arguments on generic functions, the call-graph analysis that decides which
  parameters need them, and dispatch from evidence instead of a receiver value. This is the bulk of the work.
- **Move checker.** None: evidence is not a value the program owns.
- **Spec.** A section in `functions/calls.md` and a cross-reference from aspects.

---

## Open questions

1. **Which parameters carry evidence.** The call-graph analysis of section 3, or evidence for every bounded
   type parameter (simpler, but paid by every generic call)? Or evidence for a parameter whose bound declares
   any function without a receiver (local to the signature, no analysis, paid only by such bounds)? Leaning:
   the last of these, since it needs no fixed point and is predictable from the signature alone.
2. **Disambiguating two bounds that declare `f`.** Error only, as this RFC proposes, or a qualified spelling
   such as `T::Shape::f()`, which would mirror RFC-0259's segment order without a receiver? Leaning: error only
   in the first release, with RFC-0228's bound-based helper as the workaround.
3. **An inherent and an aspect function of the same name.** In `extend X: A`, if `X` also has an inherent
   `f`, which one does `Self::f` call? `X::f` already has an answer for concrete paths, so the leaning is to
   reuse it exactly, but that rule should be confirmed and written down in the spec.
4. **`Self` in a free function inside an `extend` block's scope.** Nested local functions in a method body:
   does `Self` still mean the block's target there? Leaning yes, as for type annotations.

---

## Decision

**Outcome:** *(pending)*
