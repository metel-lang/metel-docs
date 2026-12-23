---
id: rfc-0303
title: "Anchor-Generic Callable Types"
date: '2026-12-22'
status: draft
bucket: core
---

> **Opened 2026-12-22 (language owner, Memory model settlement).** The review of metel-docs#941 found that RFC-0242
> section 1a's projection, `fun map<U>(self, f: once fun<'s>(&var('s) T) -> &var('s) U)`, uses a callable type
> generic over an anchor, which no RFC defines, and the owner chose to take it out of the specification until one does.
> The same gap breaks every callback that takes a reference its callee lends, so this RFC also corrects RFC-0067's
> elision for function types.

## Summary

A callable type may be generic over anchors. `fun<'s>(&var('s) T): &var('s) U` is a function that can be called with a
reference of any anchor, and returns a reference with the same one; each call chooses `'s`, as each call of a generic
function chooses its anchor parameters. The general form is an anchor-quantified aspect, `for<'s> Call<..>`, written in
a bound or an aspect object; `fun<'s>(..)` is its spelling for function types, as `fun(..)` is for `dyn Call<..>`.

Left-out anchors in a function type's own parameters are that function type's anchors, not the enclosing function's,
so the usual callback needs no annotation:

```metel
extend<T> List<T> {
    fun each(&self, f: fun(&T): ()) {             // f: fun<'s>(&('s) T): ()
        for (i in 0..self.len()) { f(&self[i]); }   // lends an element for one call
    }
    fun sort_by(&var self, less: fun(&T, &T): boolean) { .. }
}

extend<'m, T> Guard<'m, T> {
    fun map<U>(self, f: once fun(&var T): &var U) -> MappedGuard<'m, T, U> { .. }   // f: once fun<'s>(&var('s) T): &var('s) U
}
```

Anchors are erased: an anchor-generic callable has one implementation and one representation, and nothing changes at
run time. Type parameters are not quantified; a callable generic over a type is an aspect with a generic method.

---

## Motivation

**A callee that lends its own storage cannot call the callback today.** RFC-0067 section 7, rule 2, makes each
left-out anchor in a parameter's type a fresh anchor parameter of the function. For `fun each(&self, f: fun(&T): ())`
that anchor is a parameter of `each`, so the caller chooses it: `f` accepts references of that one anchor, which can be
any loan the caller has. `each` holds no such reference. The one it has, `&self[i]`, borrows from `self` for one
iteration, and nothing guarantees that this loan is the one the caller chose, so the call `f(&self[i])` is rejected by
RFC-0122 section 5. Writing the anchor does not help either: `fun each<'a>(&('a) self, f: fun(&('a) T): ())` lets `f`
keep the element past the call, and an exclusive version (`&var self`, `fun(&var('a) T)`) suspends `self` for as long
as `'a` lives, so a second element cannot be lent.

What the callee needs is a callback that works for **every** anchor: one that cannot keep the reference, since it does
not know how long the reference lives. Rust writes that `for<'a> Fn(&'a T)`, and elides it in its `Fn(&T)` sugar.

**The idiom is already in the integrated text.** RFC-0067 section 6 recommends "lending through a callback",
`fun with_first<R>(&self, f: once fun(&T): R) -> R`, for state behind a private domain, and RFC-0242 section 1a gives
guards a `map` projection. Neither works under rule 2 as written; both work with this RFC and need no change.

**The cost is lowest now.** Anchors are specified and not yet implemented (metel-core#848). No program checked under
RFC-0067's rules exists, so correcting the elision for function types changes no accepted program.

---

## Proposal

### 1. Anchor-quantified aspects

An aspect application in a bound or an aspect object may quantify anchors: `for<'s, 't> A<..>`. It holds for a type
when the type implements `A` at every choice of the quantified anchors.

```metel
fun apply<F>(f: F, xs: &List<String>) -> i64 where F: for<'s> Call<.{ .0: &('s) String }, i64> { .. }
let g: Box<dyn for<'s> Call<.{ .0: &('s) String }, i64>> := Box::new(|s: &String| -> i64 { s.len() });
```

- **Satisfied by an implementation generic over the anchor**, or by one that does not mention it.
  `extend<'s> Len: Call<.{ .0: &('s) String }, i64>` satisfies `for<'s> Call<.{ .0: &('s) String }, i64>`; an
  implementation for one fixed anchor does not.
- **Only anchors are quantified.** `for<T> ..` is an error: a value generic over a type is an aspect with a generic
  method, and it would need a representation per instantiation.
- **A quantified anchor must appear in the aspect's arguments other than a result.** For the callable aspects, it must
  appear in the parameter record. One that appears only in the result would be chosen by no one and is an error, as in
  Rust (E0582).
- **Bounds are implied by well-formedness, not written.** `for<'s> Call<.{ .0: &('s) &('a) T }, ..>` ranges over the
  anchors `'s` for which `&('s) &('a) T` is a type, that is those with `'a: 's`. No `where` is written on a quantifier.

### 2. Function types

A function type may declare anchor parameters after `fun`, before its parameter list:

```metel
fun<'s>(&('s) T): &('s) U            // dyn for<'s> Call<.{ .0: &('s) T }, &('s) U>
once fun<'s>(&var('s) T): &var('s) U // dyn for<'s> CallOnce<.{ .0: &var('s) T }, &var('s) U>
```

The qualifiers keep their place (`once`, `var`, `copy`), and `fun<'s>(..)` elaborates as `fun(..)` does
(`spec.functions.callable-types.legality-1`), with the anchors quantified over the aspect.

### 3. Elision inside a function type

A function type is a signature, and its left-out anchors follow the rules of a signature (RFC-0067 section 7) at its
own level:

1. **In a function type's parameter types,** each left-out anchor is a fresh anchor of that function type, quantified
   by it. This replaces rule 2 for anchors inside a function type: rule 2 still gives the enclosing function a fresh
   anchor parameter for a left-out anchor in its own parameter types, outside any function type. Integration amends
   `spec.types.anchors.elision.legality-1`, which makes a left-out anchor in a parameter type a fresh anchor parameter
   of the enclosing function: it then reads "in a parameter type, outside any function type written in it". Without
   the amendment the integrated rule alone cannot type a lending callback such as RFC-0067 section 6's `with_first`.
2. **In a function type's result type,** a left-out anchor is the anchor of its one parameter that carries anchors, when
   exactly one does. Otherwise it is an error that lists the parameters the result could borrow from, as rule 3. A
   function type has no receiver, so rule 3's receiver case does not apply.
3. **The function value's own anchor,** what its captures borrow, is not one of these: it follows the position the
   function type is written in, rules 2, 3a and 4 of RFC-0067, unchanged. `f: fun(&T): ()` in a parameter list is a
   value whose captures borrow from a fresh anchor parameter of the enclosing function, and that accepts a reference
   of any anchor.

So `fun(&T): ()` is `fun<'s>(&('s) T): ()`, `fun(&var T): &var U` is `fun<'s>(&var('s) T): &var('s) U`, and
`fun(&T, &T): &T` is an error that asks for the anchor. A written anchor is never quantified: `fun(&('a) T): ()` takes
references of `'a`, an anchor of the enclosing declaration, as today.

The rule applies wherever a function type is written: a parameter, a result, a field, a `let`, a type argument, an
alias. Inside a written aspect application (`Call<.{ .0: &T }, ()>`) left-out anchors follow the enclosing position, as
for any other aspect; the quantification is implied only by the function-type spelling, whose purpose is callables.

### 4. Calls

A call of a value whose type quantifies anchors chooses them for that call, as a call of a generic function chooses its
anchor parameters (RFC-0122 section 5). The argument's loans fit the chosen anchor, and the result holds them, narrowed
as RFC-0122 section 4 says for a result whose anchor names a parameter.

**What is outside the quantifier is fixed before it is instantiated.** A type parameter or row written outside the
quantifier, such as `R` and `E` in `f: once fun(&T): R effects .{ ..E }`, is chosen for the whole call of the function
that takes `f`, not for each call of `f`, so it cannot mention a quantified anchor. `c.with(|p| p)` asks for an `R`
equal to `&('s) T` for every `'s`, and is rejected as not general enough (Rust's E0582), whatever the caller of `f`
then instantiates `'s` with. A native caller, such as RFC-0290's `with`, instantiates it as any caller does; what it
passes is its own rule (RFC-0290 section 3).

```metel
extend<'m, T> Guard<'m, T> {
    fun map<U>(self, f: once fun(&var T): &var U) -> MappedGuard<'m, T, U> {
        let target := f(&var *self);     // 's is the loan of *self for this call; target holds it
        ..
    }
}
```

### 5. Closures

A closure literal has a written function type (`spec.functions.callable-types.legality-4`), so section 3 applies to its
written parameter types. Checked against an expected type that quantifies anchors, its body treats them as universal,
as a function body treats its anchor parameters: it may assume only that the reference is valid for the call. Storing
the argument into a capture is then an outlives error (RFC-0122 section 5):

```metel
var seen: List<&String> := List::new();
names.each([&var seen] |s: &String| { seen.push(s); });
// error: `s` may borrow for this call only, and `seen` outlives it
//   help: collect owned values, `seen.push(s.clone())`, or name the anchor in `each`'s signature
```

A closure that should keep its argument is passed where the anchor is named:
`fun each_kept<'a>(&('a) self, f: fun(&('a) T): ())`.

### 6. Conversions

A quantified type converts to each of its instances: a `fun(&T): U` is usable where `fun(&('a) T): U` is expected,
for any `'a`, since it accepts that anchor among all others. The reverse is rejected. Nested callables convert by the
variance rule of `spec.functions.callable-types.legality-8`, with instantiation as one more step. A conversion is a
check, not a change of representation, since anchors are erased.

### 7. Erasure and implementation

Anchors are compile-time only: an anchor is a set of loans the checker reasons about (RFC-0067 section 8), and no value carries one. So an anchor-quantified callable has the representation
of the same callable without the quantifier, and calling it is the same call. The cost is in the checker:
instantiating quantified anchors at a call, treating them as universal in a closure body, and checking an
implementation against a quantified bound, the same operations it performs for a generic function's anchor
parameters.

### 8. Grammar

```text
FunType           → FunTypeQualifier* "fun" AnchorParams? "(" TypeList? ")" ":" Type
AnchorParams      → "<" ANCHOR ( "," ANCHOR )* ">"
QuantifiedAspect  → "for" AnchorParams AspectApplication
Bound             → QuantifiedAspect | ...
AspectObject      → "dyn" ( QuantifiedAspect | AspectApplication ) ( "+" ... )*
```

`fun<` cannot begin anything else in a type position, and `for<` cannot begin a bound today, so neither form makes an
existing program ambiguous. A function declaration's own generic parameters (`fun name<..>`) are unaffected.

---

## Prior art

- **Rust** has higher-ranked trait bounds, `for<'a> Fn(&'a T) -> &'a U`, and elides them in the `Fn` sugar by the same
  rules as a function signature, which is section 3 here. It restricts quantification to lifetimes in stable code and
  rejects a lifetime that appears only in the return type (E0582). Its pain points are closure literals whose
  higher-ranked type must be inferred without an expected type; section 5 avoids inference by applying section 3 to a
  literal's written parameter types.
- **Swift** has no named lifetimes; a closure parameter that is not `@escaping` cannot be stored, which is the
  guarantee section 5 states for every anchor-quantified parameter.
- **Mojo** origins are not quantified in function types; a callback that borrows is written with an origin parameter of
  the enclosing function, the shape this RFC replaces for lending callbacks. *(To be confirmed against current Mojo
  documentation before review.)*

---

## Interactions

- **RFC-0067.** Section 7's rules 2 and 3 now apply at the level of each function type as well as of each function
  (section 3). Its "lending through a callback" idiom works as written. Section 5's long form of a function type is
  `exists<F: for<'s> Call<..> where F: 'a> F`.
- **RFC-0122.** A call through an anchor-quantified callable is checked as a call of a function with anchor parameters
  (sections 4 and 5); a closure body checked against one treats the anchors as universal.
- **RFC-0242.** Section 1a's `map` is written `f: once fun(&var T): &var U`, and enters the specification with this RFC.
- **RFC-0232, RFC-0161.** The callable aspects are unchanged; `fun<'s>(..)` elaborates over them as `fun(..)` does.
- **RFC-0269.** A result determined by the arguments is determined at each choice of the quantified anchors.
- **RFC-0274.** An aspect object with a quantified aspect is an existential whose bound is quantified; opened anchors
  are not quantified, since they are not chosen by a caller.

---

## Alternatives considered

- **Keep rule 2 and write `fun<'s>` every time.** Every callback that takes a reference would need the annotation, and
  the elided form would mean something a callback almost never wants: a reference chosen by the caller of the
  enclosing function, which the callee does not have.
- **Rust's `for<'s> fun(..)` for function types too.** One spelling per construct: a function type is a signature, and
  a signature's generic parameters follow `fun`, as in `fun name<..>(..)`. `for<..>` is kept for the general form,
  where there is no `fun` to attach to.
- **Quantify type parameters as well.** That is rank-N polymorphism over types: an erased callable would need a
  representation for every instantiation, or dictionary passing, and inference becomes undecidable in general. A
  generic method on an aspect covers the use.
- **Infer the quantification from the body.** Whether a callable keeps its argument would then be visible in its
  callers' signatures and change when the body changes, which RFC-0067 rules out for anchors.

---

## Open questions

1. **The `for` keyword in bounds.** `for` begins a loop in statements; in a bound it begins a quantifier, and the two
   positions do not overlap. A different spelling (`<'s> Call<..>`, or `forall`) is possible if the reuse reads badly.
2. **Quantified anchors in a bound on a type parameter's own aspects.** `where T: for<'s> Parse<'s>` is section 1's
   form; whether the aspect declarations RFC-0228 checks need anything for it beyond section 1 is to be confirmed when
   the bound checking is written.

---

## Decision

**Outcome:** *(pending)*
