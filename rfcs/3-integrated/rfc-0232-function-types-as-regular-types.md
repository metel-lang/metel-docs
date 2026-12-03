---
id: rfc-0232
title: "Function Types as Regular Types"
date: '2026-11-16'
status: integrated
updated: '2026-12-03'
tracking: 'https://github.com/metel-lang/metel-core/issues/2060'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2136'
impl_status: not-started
---

> **Accepted design.** It reframes RFC-0161 and RFC-0219 and absorbs the idea of metel-core#702 for
> function types. It changes no behaviour by itself: the first step it asks for is RFC-0161 Phase A.

> **Amended (2026-12-03, language owner).** Three callable aspects replace `Callable` with markers (RFC-0161), the
> three object rules of section 4 are stated here, and argument labels are positional.

> **Status — under review (2026-11-16).**

> **Status — accepted (2026-12-03).** Accepted by the language owner (2026-12-03)

> **Status — integrated (2026-12-03).** Integrated into reference/spec/functions/callable-types.md; every rule carries a Planned marker until Phase A lands

## Summary

A written function type is not a type former of its own. `fun(A, B): R` is an erased callable object over one of the
aspects of RFC-0161, and the qualifiers `once` and `var` say which:

```metel
fun(i64): i64                  // dyn Call<.{ .0: i64 }, i64>          (as today: many, reading, move-only)
var fun(i64): i64              // dyn CallMut<.{ .0: i64 }, i64>
once fun(i64): i64             // dyn CallOnce<.{ .0: i64 }, i64>
copy fun(i64): i64             // dyn Call<.{ .0: i64 }, i64> + Copy
```

The parameters are one record, the argument row, so a function of any arity is one generic impl over a row-kinded
`Args`. The return is the second type argument. A closure literal has its own anonymous environment type, which
implements the aspects its body supports and gets `Copy`, `Clone`, `Send` and `Sync` from its captures the way a
declared type gets them from its fields. The erased written type is where a closure, a named function or any other
callable is stored when its type is not wanted.

Today `Type::Fun` carries the same facts in three enum fields (`call_multiplicity`, `use_multiplicity`, `call_mutation`).
This RFC says they are aspects, and that the one place that is not an aspect (the structural `Copy` of a function type) is
the `Copy` aspect.

---

## Motivation

Measured on `develop`, 2026-11-16.

1. **Function types are the one structural kind whose capabilities are not aspects.** `Type::Fun` has three axes and
   `InferType::Fun` the same; metel-core#702 counts 68 and 47 match sites. `Copy` of a function type is the `copy`
   qualifier (RFC-0219), answered by a special arm of the resolver (`infer_type_satisfies_aspect`); `Clone` is the provided
   one of a `Copy` type; `Send` and `Sync` do not exist for it (RFC-0080). A user cannot write `F: Copy` and mean the same
   as `copy fun(T): U`, and cannot write an impl over "every function type".
2. **Widening is a bespoke `unify` rule.** A copyable function is accepted where a move-only one is expected, a many one
   where a once one is, a reading one where a mutating one is (RFC-0152, RFC-0166), at the first function level only.
   `unify` cannot tell which side is expected, so it accepts both directions and the real check is repeated at call
   arguments and at `maybe_dyn_coerce` (metel-core#2049, #2050). The same widening is, for a `dyn` bound, dropping a marker.
3. **Any-arity impls are not expressible.** metel-core#894 (move the function-type aspects into std) and #893 (`Callable`
   for function types) both stall on "a function type of any arity" in an impl target: per-arity impls, variadic packs
   (RFC-0125) or a dedicated `fun(..)` form. With `Args` a row, the answer is an ordinary row-generic impl, the way
   `extend<..R> .{ R }: Copy` already covers every tuple.
4. **The abstract ownership analysis reinvents the environment.** `AbstractType::Closure { signature, owned_captures }`
   and the contract machinery (`merge_contracts`, `bind_template`, `retain_aggregate_closures`, metel-core#2000 to #2014)
   are a hand-built record of a closure's captures. If the closure had a type whose fields were its captures, that is an
   ordinary type fact and a record.
5. **The pieces are already designed.** RFC-0161 gives the callable aspects `CallOnce`, `CallMut` and `Call`. RFC-0151
   made a tuple the row of integer labels. RFC-0219 spelled `copy`. This RFC states what they add up to.

---

## 1. The meaning of a written function type

RFC-0240 owns the surface spelling `fun(P...): R`. This RFC owns the generic
spelling `Fun<Args, Ret>`, an ordinary standard library alias for the erased
callable of the bare written function type.
`Args` is the argument row, so `Fun<.{ .0: i64 }, String>` describes the same
callable as `fun(i64): String`.

**Rule 1.** `fun(P₀, …, Pₙ): R` with qualifiers `Q` is `dyn A<.{ .0: P₀, …, .n: Pₙ }, R>`, with the aspect `A` and
`Copy` given by the table:

| Written | Object |
|---|---|
| `fun(P…): R` | `dyn Call` |
| `var fun(P…): R` | `dyn CallMut` |
| `once fun(P…): R` | `dyn CallOnce` |
| `once var fun(P…): R` | `dyn CallOnce` (a once call takes `self`, which can mutate) |
| `copy fun(P…): R` | the object above, plus `Copy` |

The bare form keeps today's meaning (many, reading) and its move-only use (RFC-0166); `copy` adds the permission to
duplicate (RFC-0219). A misused qualifier is diagnosed as the aspect that is missing.

**Rule 2.** The parameter list is a record with integer labels, whether or not the function's parameters can be passed
by keyword: parameter names are not part of a function type, and a call through one is positional (RFC-0223). The call
`f(a, b)` passes the row `.{ .0 = a, .1 = b }`. The return type is the second argument.

**Rule 3 (any arity).** An impl or a bound over every function type of one form is written over a row-kinded `Args`:

```metel
extend<..Args, Ret> dyn Call<Args, Ret>: Describe;
fun call_twice<..Args, Ret>(f: &var dyn CallMut<Args, Ret>, a: .{ Args }, b: .{ Args }) -> .{ .0: Ret, .1: Ret } { .. }
```

This is what #894 and #893 ask for, with no variadic pack and no per-arity impl. A callable object type may be such an
impl target. The three objects are distinct types, so an impl for every erased callable is written once for each.

---

## 2. Closure and function environments are types

**Rule 4.** A closure literal has a distinct, unnameable type: the environment aggregate (owned captures are fields in
capture-list order, a shared or exclusive capture is a reference field, a mutating closure holds its in-call guard). The
body decides the strongest callable aspect (`CallOnce` when it consumes a capture, `CallMut` when it mutates one,
`Call` otherwise; RFC-0161 section 3). The compiler writes that impl and the ones it requires, and derives:

- `Copy` and `Clone` from the fields exactly as `derives Copy` does for a struct (RFC-0206, RFC-0224: the environment is
  `Copy` when every captured field is, and a `[&var x]` field makes it not);
- `Send` and `Sync` from the fields (RFC-0080 once it exists), with the RFC-0153 rule that a mutating closure is not
  `Sync`.

RFC-0262
specifies when a literal may omit its qualifiers, how expected types check the result, and
how named capture initializers supply environment fields. The mapping and the written
callable type remain governed here.

A named function is the same with no fields: unit-like, `Copy`, and `Call`.

**Rule 5.** A value of an environment type (a closure, a named function, a user type that implements a callable aspect)
is stored in a slot of a written function type by the ordinary `dyn` coercion (RFC-0008 section 6). A generic parameter
`F: CallMut<Args, Ret>` keeps the environment type, so a generic function that takes a closure and returns it keeps its
`Copy` by the usual rule for a type parameter (`derives Copy via F` style flow, RFC-0224). This replaces the contract
retention of metel-core#2000 to #2014: what those retain is the environment type's fields.

---

## 3. Widening

**Rule 6.** An erased callable widens by upcasting to a super-aspect at the same signature (`dyn Call` to
`dyn CallMut` to `dyn CallOnce`) and by dropping `Copy`. Both preserve the payload. An owned value and a shared
reference widen. `&var` is invariant: widening through it would let a weaker value be stored where the owner still
reads the stronger type.

Widening must preserve any linear use obligation. A linear callable
cannot be used where the destination permits it to be discarded.

RFC-0232 owns the conversions that compose this rule through nested callable
signatures. A returned callable can widen in the direction of the outer
conversion. A callable parameter widens in the reverse direction, from the
type the receiving context supplies to the type the original callable accepts.
Apply these checks recursively. The conversion must preserve each guarantee
the destination exposes. Lowering may use a call adapter where the calling
representation requires one. The existing exact-match rule below the first
function level remains in force until these conversions land.

**Gate (metel-core#2159).** An upcast changes the evidence carried with the value. Below the first function level the
value to convert is not at hand, so widening there lands only after the check confirms that no change of representation
is needed, or after this section specifies the adapter. The nested and generic fixture corpus lands with it.

---

## 4. Object rules for the callable aspects

RFC-0008 does not allow a by-value receiver in an object, gives an object no `Copy`, and converts no object to another.
Callable objects need all three. The rules here apply to `CallOnce`, `CallMut` and `Call` alone.

**Rule 7 (consuming call).** The by-value receiver of `call_once` does not prevent object safety. `call_once` is
reachable only on an owned object, and a call through it consumes the object. A `once` slot that is called is consumed
statically, as today; when the hidden value is destroyed is not settled here (RFC-0071).

**Rule 8 (upcast).** Rule 6 is the only object-to-object conversion.

**Rule 9 (`Copy`).** A callable object type may add `+ Copy`. Only a `Copy` value coerces to it. It satisfies `Copy`
and `Clone`, and copying or cloning it copies the hidden value (design resolution 1). No other aspect may be added
with `+`.

General forms of these rules belong with existential types (RFC-0252).

---

## 5. What this changes in the compiler

Not required at once; each is a consequence, in the order they become possible:

1. `Type::Fun` and `InferType::Fun` stay as the canonical form of an erased callable for now, and their three axes are read
   as the aspect and `Copy`. This is an alias, not a second model.
2. `infer_type_satisfies_aspect`'s function arm goes: `Copy`, `Clone` and the callable aspects are answered by the rules
   above.
3. `unify`'s lenient use, call and mutation axes go: the check is section 3, applied where a coercion is.
4. A closure literal's inferred type is its environment type; the abstract-body `AbstractType::Closure` contract becomes a
   field list of that type.
5. A generic callable bound is monomorphized or passed as an environment type; the erased form is `dyn`.

---

## Interactions

- **RFC-0161** (under review). Defines the callable aspects, their closure and function impls, calls and bounds. Its
  Phase A is the prerequisite.
- **RFC-0008** (implemented). Section 4 adds three rules for the callable aspects.
- **RFC-0134, RFC-0152, RFC-0153, RFC-0166, RFC-0219** (integrated or implemented). The qualifiers and their rules are
  kept; they are re-expressed as aspects (section 1) and the first-level restriction of RFC-0152 and RFC-0166 is relaxed
  by variance (section 3, decision 3).
- **RFC-0155** (metel-core#904). This RFC absorbs it. Section 3 and design resolution 3 settle the
  higher-order variance RFC-0155 left open: contravariant parameters and covariant results, by
  marker subset, and no separate subtype lattice.
- **RFC-0163** (accepted, metel-core#936). It specifies the erased use-multiplicity of the bare
  function type. Section 1 and design resolution 2 express the same state: the bare
  form is `dyn Call` with no `Copy`. RFC-0163 is not superseded here; the language owner decides
  whether its remaining content folds into this RFC.
- **RFC-0228** (aspects with type arguments). The callable aspects take arguments, and each of their impls establishes
  both the argument row and the result type.
- **RFC-0151, RFC-0206, RFC-0224.** `Args` is a row; an environment type derives `Copy` through the flow machinery.
- **RFC-0154 and RFC-0240.** RFC-0154 defines the pipe form for closures. RFC-0240 defines the `fun(T): U` surface and its nesting rules.
- **metel-core#702.** The function half of its proposal; its tuple half is done (RFC-0151).

---

## Alternatives considered

1. **A flat function type beside the aspect objects.** Keep `Type::Fun` as a three-axis type and add the objects beside
   it. Two ways to hold a callable, with each capability stated twice, and `copy fun(T): U` different from the object
   with `Copy`.
2. **Rust's model, no erased written type.** A written function type is always a bound `F: Fn(A) -> R`; `dyn` is explicit
   and boxed. Rejected: it removes the written `fun(T): U` from struct fields, array elements and signatures, which
   RFC-0154 and the whole closure cluster keep, and it makes a non-generic higher-order function a generic one.
3. **A nominal `Fn<Args, Ret>` struct with marker parameters.** One type, but the markers become type arguments, so
   widening is a conversion between types of different argument lists, not a subset check, and a closure's environment
   cannot be its type.

---

## Non-goals

- Changing the interpreter's closure representation or the surface syntax of a function type.
- Limiting a type to one callable signature (RFC-0228).
- Opaque return types for returning an environment type. Related, separate.

---

## Design resolutions

1. **`Copy` on an erased callable. Decided.** Permit `Copy` on erased callables and require
   evidence that the hidden environment is `Copy`. Copying the callable copies its environment
   according to the captures' ordinary `Copy` semantics. Copies of owned mutable captures hold
   independent state. Copies of shared references still refer to the same external values.
   Core retains the copy evidence. MIR lowering determines the layout and how to perform the
   copy, and may copy directly when the layout is known. The interpreter copies the environment
   rather than sharing its mutable storage. This amends RFC-0008 for erased callables.
2. **The bare form. Decided.** A bare written function type `fun(P...): R` is `dyn Call`: callable repeatedly through
   shared access, with no `Copy` guarantee.
3. **Variance of nested widening (section 3). Decided.** RFC-0232 specifies and delivers
   nested callable conversions, with contravariant parameters and covariant results.
   This amends the exact-match restriction in RFC-0152 and RFC-0166.
4. **Naming the environment type. Decided.** Ordinary closure literals have
   concrete, compiler-generated environment types. Inference and generic
   callable bounds can preserve those types. Written `fun` types provide
   erased signatures. RFC-0264 owns explicit names for closure environments,
   including the single-declaration and two-declaration forms. RFC-0252 owns
   public opaque identity and the boundary between the public type and its
   representation. Neither proposal is a prerequisite for RFC-0232.
5. **Linear closures and erasure. Decided.** RFC-0194 defines when a closure is
   linear and how its use obligation is discharged. RFC-0232 defines how
   erasure and widening preserve that obligation. A linear closure can be
   erased to a linear callable with a consuming call operation. Widening
   must retain linearity. In particular, `linear fun(): ()` cannot widen to
   `once fun(): ()`, whose caller may leave it unused. The widening
   rule in section 3 applies only to conversions that preserve these ownership
   obligations.
6. **Cost of the erased form at a call. Decided.** Generic callable bounds
   preserve the concrete callable type and can enable specialization and
   inlining. Erased types give different implementations a common type. An
   erased call uses the retained call evidence, and lowering may emit a
   direct call when it can prove the target. Standard library authors may
   prefer a generic bound for repeated calls in a hot loop. This is
   performance guidance, with no requirement on standard library signatures.

---

## Implementation notes

Staged, each step independent of the next: RFC-0161 Phase A (the aspects and the environment impls); the any-arity
impls of section 1 rule 3, which close metel-core#894 and #893; the `unify` simplification; then the environment types of
section 2 and the removal of the abstract closure contracts. The language has no users, so no step needs a deprecation
period.

---

## Decision

**Outcome:** Accepted (language owner, 2026-12-03), and amended the same day. A written function type is an erased
object over `Call`, `CallMut` or `CallOnce`, with `Copy` for `copy`; `Args` is a positional row; a closure literal has
its own environment type; widening is upcasting and dropping `Copy`, with the gate in section 3 (metel-core#2159)
before nested widening lands; the object rules of section 4 are specific to the callable aspects. Design resolutions 1
to 6 are part of the accepted design.
