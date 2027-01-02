---
id: rfc-0228
title: "Aspects with type arguments: impl identity, bound satisfaction and method selection"
date: '2026-11-13'
status: integrated
updated: '2026-12-14'
tracking: 'https://github.com/metel-lang/metel-core/issues/2001'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2510'
impl_status: in-progress
coverage:
  "1": { spec: "spec.declarations.aspects.aspect-implementation-coherence.legality-6" }
  "2": { spec: "spec.declarations.aspects.aspect-bounds-on-function-type-parameters.legality-7" }
  "3": { spec: "spec.declarations.aspects.aspect-bounds-on-function-type-parameters.legality-17" }
  "4": { spec: "spec.declarations.aspects.dyn-aspect.legality-1" }
---

> **Status — under review.** Design settlement is in Function types (metel-core#2001).
> Instantiated aspect identities are part of the callable contract. Every question the tracker listed is resolved below.
> The remaining gaps are compiler defects against rules this RFC already states, and none blocks `Callable<Args, Ret>`.

> **Brought in line with the compiler (2026-12-03).** Most of this RFC is implemented (impl identity and its coherence,
> bound satisfaction by argument list, selection through a bound, `T0013` for every call with no unique target, and a
> `dyn` object choosing the impl of its own identity, metel-core#2062 and #2271; spec text in metel-docs#625).
> A negative impl removing one identity (section 1.3) landed in metel-core#2486, and a projection resolving in the
> impl a bound names (section 1.4) with the fix for metel-core#2063. Remaining work is deferred expected-type
> selection (section 3.2, metel-core#2018).

> **Status — accepted (2026-12-03).** Accepted by the language owner (2026-12-03)

> **Status — integrated (2026-12-03).** The rules are in reference/spec/ (impl identity in the coherence section, bound satisfaction and method selection in the aspect bounds on function type parameters, `T0013` in the aspects index). Expected-type selection, negative-impl identity and bound-directed projections remain compiler work under the implementation tracker (metel-core#2276).

> **Exit narrowed (2026-12-14).** Bound arguments are compared at struct and enum construction with concrete types and
> through a forwarded bound (legality-7, metel-core#2315). What is left is construction of a bounded type inside a
> generic body, which is not checked against the type's bounds at all (metel-core#2510); that is this RFC's exit.
> Expected-type selection (metel-core#2018) was deferred by the design and is not part of it.

## Summary

An aspect may take type arguments (`Conv<T>`, `From<T>`), and a type may implement it for several argument lists at once.
The spec says so in prose (the associated-types section: "use a type parameter on the aspect itself when a type may
implement it for multiple type arguments simultaneously") but leaves four things unstated, and the compiler answers
each of them wrongly or by accident:

1. **What an impl is, for coherence.** The coherence section says "every `(aspect, type)` pair has at most one
   implementation", which contradicts the prose above unless "aspect" includes its arguments.
2. **When a bound that names arguments is satisfied.** `X: Conv<i64>` is satisfied by an impl of `Conv<String>`
   (metel-core#1984, fixed in the compiler ahead of this RFC because it returned a `String` typed as `i64`).
3. **How a method call chooses among several impls.** The registry keeps one method per `(type, method name)`, so a
   second impl of the same aspect for the same type silently replaces the first, and a call through a bound can run the
   wrong impl (metel-core#1987).
4. **Which error says so.**

```metel
aspect Conv<T> { fun conv(&self) -> T; }
struct L { n: i64 }
extend L: Conv<i64> { fun conv(&self) -> i64 { self.n } }
extend L: Conv<String> { fun conv(&self) -> String { "s" } }     // legal: a different aspect identity

fun as_int<X: Conv<i64>>(x: &X) -> i64 { x.conv() }              // calls the Conv<i64> impl
fun as_text<X: Conv<String>>(x: &X) -> String { x.conv() }       // calls the Conv<String> impl

fun main() {
    let l := L(n = 4);
    let a := as_int(&l);          // picks Conv<i64> through the bound
    let b := as_text(&l);         // picks Conv<String> through the bound
    let c: i64 := l.conv();       // T0013: multiple impls match the direct call
}
```

---

## Motivation

The compiler already records an aspect's type arguments per impl (`impl_aspect_env`) and the spec's own text allows
several impls per type, so the feature exists; its rules do not. Three defects came out of one afternoon of work on
block-local impls (metel-core#1979) and each is the same missing sentence:

- `L: Conv<String>` satisfied `X: Conv<i64>` (#1984): the bound check compared the aspect's name only.
- `extend L: Conv<i64>` followed by `extend L: Conv<String>` made `l.conv()` a type error for the first impl
  (`cannot unify String with i64`): the method table is keyed by `(type, name)` (#1987).
- Two functions bounded `Conv<i64>` and `Conv<String>` both ran the same impl (#1987).

---

## 1. Impl identity

The identity of an implementation is the aspect **together with its type arguments**: `Conv<i64>` and `Conv<String>`
are two aspects as far as coherence is concerned. The coherence rules apply per identity.

1. Two impls of the same aspect with arguments that can be equal for some instantiation, for the same target, overlap
   and are `T0015`, as two impls of one argument-less aspect do. `extend L: Conv<i64>` twice is `T0015`;
   `extend L: Conv<i64>` and `extend L: Conv<String>` are not.
2. The orphan rule looks at the aspect's declaring module and the target's outermost constructor, as before. The type
   arguments do not count towards locality: `extend i64: Conv<MyType>` is not allowed in a module that declares only
   `MyType` unless it also declares `Conv`.
3. An explicit negative impl `extend L: !Conv<i64>` removes the identity `Conv<i64>` for `L`, not `Conv<String>`.
   (Implemented in metel-core#2486; before it, the compiler keyed a negative impl by the aspect's name, so
   `extend L: !Conv<String>` removed `Conv<i64>` as well, metel-core#2061.)
4. An associated type an impl binds belongs to that impl's identity: `L: Source<A>` and `L: Source<B>` may bind
   different associated types, and a projection through a bound resolves in the impl the bound names (section 2).
   (Implemented with the fix for metel-core#2063, which also made a call check its `X::Item` against the impl's
   associated type at all.)

## 2. Bound satisfaction

A bound `T: A<X1, .., Xn>` is satisfied by a concrete type exactly when it has an implementation whose identity is
`A<X1, .., Xn>`, the arguments compared after substituting the call's type arguments. A type whose only impls of `A`
have other arguments does not satisfy it: `T0012`, naming the arguments the type does implement
(`` `L` does not implement `Conv<i64>`; it implements Conv<String>``).

- The rule holds at a call, at a construction, for an inline bound and a `where` bound, for a bound inherited through a
  forwarded bound, and for a function imported from another module.
- A conditional or blanket impl must match the requested aspect arguments after substitution, and its own
  conditions must hold. Evidence synthesized by the compiler must likewise establish the exact aspect instance.
  For `Callable<Args, Ret>`, the synthesized evidence must establish both the argument row and the result type
  before the call uses it.
- Determine an aspect argument such as `U` in `X: Conv<U>` through ordinary type inference or an
  explicit type argument. Then check whether `X` satisfies `Conv<U>`. If `U` is still unresolved,
  the call reports `T0002`, even when `X` has exactly one `Conv` implementation. Adding another
  implementation cannot change the inference for `U`.

## 3. Method selection

A method call selects an implementation, never the last one registered.

1. **Through a bound.** For `x: T` with `T: A<X>`, `x.m()` calls the method of the impl `A<X>` of the type `T` is
   instantiated with. The choice is static and has no ambiguity: the bound names the arguments. A type parameter with
   *two* bounds of the aspect (`X: Conv<i64> + Conv<String>`) is the exception: `x.conv()` names no arguments, so it is
   `T0013` ("this type parameter has more than one bound of `Conv`, and each provides `conv`; the call names no type
   arguments to choose between them").
2. **Directly.** A direct call on a concrete receiver reports `T0013` when multiple implementations provide
   a matching method. An expected result type does not resolve the ambiguity in v0.17.0. The diagnostic
   identifies the competing identities and can suggest a call through a bound that names the type arguments.
   Multiple implementations for distinct aspect identities remain legal. Expected-type selection needs
   deferred method resolution and is follow-up work tracked by metel-core#2018.
3. `T0013` is the error for every case in which a call has no unique static target: two different aspects defining the
   same method on one receiver, several impls of one aspect called directly, and a parameter with several bounds of one
   aspect (section 3.1).
4. **Through the type.** *Amended 2026-12-11 (decided in metel-core#2485):* a call `X::f(..)`, where the type `X`
   implements one aspect for several argument lists that each provide `f` and `X` has no inherent `f`, calls the
   implementation whose parameters its arguments fit, so `u32::from(c)` and `u32::from(n)` each reach their own
   `From` impl. An integer or float literal fits a parameter of its own kind of number. Several implementations that
   fit is `T0013`, none is `T0001`. Written as a value, `X::f` has no arguments to choose by and is `T0013`. Before
   the amendment the path took whichever impl was registered last.

**Free-function overloads.** *Amended 2026-12-04:* overloading of free functions is removed in v0.17.0 (decided in
metel-core#2112, implemented in metel-core#2344). This section first kept the existing overload sets for that release.
Distinct aspect instances stay legal, because they never depended on declaration overloading.

## 4. Aspect objects and explicit qualification

- `dyn Conv<i64>` and `dyn Conv<String>` are distinct object types. Erasure selects the impl for the requested
  aspect instance and retains its method evidence, including when both impls have the same concrete target
  (metel-core#2062, fixed in metel-core#2271).
- For a non-generic aspect, the declaration identity alone identifies the aspect. An import alias preserves that
  identity. Same-named declarations in different modules have distinct identities (metel-core#2190).
- RFC-0259 owns the explicit aspect-qualified call form for v0.17.0. A bound naming the
  instantiated aspect also supplies an explicit identity through a generic function.

---

## Alternatives considered

- **Forbid a second impl of one aspect for a type** (the `Deref` model, where one type has one target). Simplest, and
  right for `Deref`, but it removes `From<A>` and `From<B>` on one type, which the associated-types section names as
  the reason to give an aspect a type parameter.
- **Select among multiple direct candidates by expected type.** This would allow an annotated call to
  choose an implementation by its result type. It needs a deferred goal over an inference variable,
  tracked separately in metel-core#2018.
- **Select by explicit qualification.** RFC-0259 covers naming an impl identity directly at the call.
- **Last impl wins** (today). Order-dependent and silently wrong; the coherence section rejects it elsewhere.

## Relationship to existing RFCs

RFC-0060 (coherence) states the rules this one applies per identity. RFC-0082 (associated types) states the prose this
makes normative and the equality-bound syntax (`A<Item = X>`) that composes with section 2. RFC-0040 (bound
enforcement) and RFC-0036 (conditional impls) own the call-site check and the conditional case that section 2 leaves
alone. RFC-0072 and RFC-0081 own negative bounds and negative impls (section 1.3).

## Design resolutions

1. **Staging of section 3.2.** Resolved for v0.17.0. Keep multiple identities and bound-directed dispatch.
   Ambiguous direct calls report `T0013` even with an annotation. Expected-type selection is deferred to
   metel-core#2018.
2. **Locality of arguments (1.2).** Confirmed for v0.17.0. The implementing module must
   declare the aspect or the receiver's outermost type constructor. Owning an aspect argument
   alone does not grant permission to write the impl. For example, declaring `MyType` alone
   does not permit `extend i64: Conv<MyType>` when both `i64` and `Conv` are foreign.
   Any extension to this rule can be considered with the package system.
3. **A qualified call form.** Include explicit aspect qualification in v0.17.0. RFC-0259 owns
   the spelling, receiver passing, and path lookup. A qualified call names the exact aspect
   instance as in `item.Conv<i64>::conv()`, with ordinary dot-call receiver passing.
   Unqualified calls with multiple applicable impls still report `T0013`. The rules of this RFC
   hold without the qualified form: a bound that names the instantiated aspect already selects
   one impl, so accepting this RFC does not wait for RFC-0259 (metel-core#2275).
4. **Free argument in a bound (2).** Confirmed for v0.17.0. Ordinary inference or explicit arguments
   determine the aspect argument before impl lookup. An unresolved argument reports `T0002`.

5. **Free-function overloading.** Removed in v0.17.0 (metel-core#2112, decided 2026-12-04). This replaces the earlier
   resolution, which kept existing overload sets.

---

## Question held for this RFC

A type may implement a callable aspect at several signatures, and a call that cannot choose between them is an error
(RFC-0161). Whether an aspect should be able to limit a type to one signature is not designed (GAP-FUNCTIONS-009).

---

## Decision

**Outcome:** Accepted (language owner, 2026-12-03). An impl's identity is the aspect with its type
arguments; a bound is satisfied only by an impl with those arguments; a method call selects through a
bound's arguments, and every call with no unique target is `T0013`. The design resolutions above
settle the open questions. The remaining compiler work is metel-core#2018 (#2061 and #2063 are done).
