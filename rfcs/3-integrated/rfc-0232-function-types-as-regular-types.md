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

> **Status — under review (2026-11-16).**

> **Status — accepted (2026-12-03).** Accepted by the language owner (2026-12-03)

> **Status — integrated (2026-12-03).** Integrated into reference/spec/functions/callable-types.md; every rule carries a Planned marker until Phase A lands

## Summary

A written function type is not a type former of its own. `fun(A, B): R` is the erased callable type
`dyn Callable<.{ .0: A, .1: B }, R>` together with marker aspects that say what the callable may do, and the qualifiers
`once`, `var` and `copy` are the markers:

```metel
fun(i64): i64                  // dyn Callable<.{ .0: i64 }, i64> + CallMany + CallShared      (as today: many, reading, move-only)
once fun(i64): i64             // dyn Callable<.{ .0: i64 }, i64>
var fun(i64): i64              // dyn Callable<.{ .0: i64 }, i64> + CallMany
copy fun(i64): i64             // dyn Callable<.{ .0: i64 }, i64> + CallMany + CallShared + Copy
```

The parameters are one record, the row of the call's argument labels, so a function of any arity is one generic impl
over a row-kinded `Args`. The return is the second type argument. A closure literal has its own anonymous environment
type, which implements `Callable` and earns its markers from its body, and gets `Copy`, `Clone`, `Send` and `Sync` from its
captures the way a declared type gets them from its fields. The erased written type is where a closure, a named function
or any other callable is stored when its type is not wanted.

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
5. **The pieces are already designed.** RFC-0161 gives `Callable<Args, Ret>`, the markers `CallMany` and `CallShared`,
   widening by marker subset, and the model "a closure literal has a compiler-generated environment aggregate that
   implements `Callable`". RFC-0151 made a tuple the row of integer labels. RFC-0219 spelled `copy`. This RFC states what
   they add up to.

---

## 1. The meaning of a written function type

RFC-0240 owns the surface spelling `fun(P...): R`. This RFC owns the generic
spelling `Fun<Args, Ret>`, an ordinary standard library alias for the erased
callable with the default markers of the bare written function type.
`Args` is the argument row, so `Fun<.{ .0: i64 }, String>` describes the same
callable as `fun(i64): String`.

**Rule 1.** `fun(P₀, …, Pₙ): R` with qualifiers `Q` is `dyn Callable<.{ .0: P₀, …, .n: Pₙ }, R> + markers(Q)`, with
`markers` given by the table:

| Written | Markers on the `dyn` |
|---|---|
| `fun(P…): R` | `CallMany + CallShared` |
| `once fun(P…): R` | none |
| `var fun(P…): R` | `CallMany` |
| `once var fun(P…): R` | none (a once, mutating call takes `var self`) |
| `copy fun(P…): R` | the markers above, plus `Copy` |

The bare form keeps today's meaning (many, reading) and its move-only use (RFC-0166); `copy` adds the permission to
duplicate (RFC-0219), `once` and `var` remove `CallMany` and `CallShared` as RFC-0161 section 3 defines them. A qualifier
is therefore a marker, not a field of a type former, and the existing diagnostics for a misused qualifier become
diagnostics about a missing marker.

**Rule 2.** The parameter list is a record. A function with keyword parameters (RFC-0223) has a row with those labels; one
with positional parameters has integer labels. The call `f(a, b)` is `Callable::call` with the row `.{ .0 = a, .1 = b }`,
which is how RFC-0161 already reads a `call` signature. The return type is the second argument.

**Rule 3 (any arity).** An impl or a bound over every function type is written over a row-kinded `Args`:

```metel
extend<..Args, Ret> dyn Callable<Args, Ret> + Copy: Clone;       // the provided Clone of a Copy callable
fun call_twice<..Args, Ret>(f: dyn Callable<Args, Ret> + CallMany, a: .{ Args }) -> .{ .0: Ret, .1: Ret } { .. }
```

This is what #894 and #893 ask for, with no variadic pack and no per-arity impl.

---

## 2. Closure and function environments are types

**Rule 4.** A closure literal has a distinct, unnameable type: the environment aggregate RFC-0161 section 1 already
describes (owned captures are fields in capture-list order, a shared or exclusive capture is a reference field, a
mutating closure holds its in-call guard). The compiler writes its `Callable` impl, with `call`'s receiver chosen by the
body (`self` when it consumes a capture, `&var self` when it mutates one, `&self` otherwise), and derives:

- the markers from that receiver (RFC-0161 section 2);
- `Copy` and `Clone` from the fields exactly as `derives Copy` does for a struct (RFC-0206, RFC-0224: the environment is
  `Copy` when every captured field is, and a `[&var x]` field makes it not);
- `Send` and `Sync` from the fields (RFC-0080 once it exists), with the RFC-0153 rule that a mutating closure is not `Sync`
  falling out of its `&var self` receiver instead of being a special case.

[RFC-0262](../1-under-review/rfc-0262-inferred-closure-capabilities-and-named-capture-initializers.md)
specifies when a literal may omit its qualifiers, how expected types check the result, and
how named capture initializers supply environment fields. The marker mapping and the written
callable type remain governed here.

A named function is the same with no fields: unit-like, `Copy`, `Callable` with the markers of a pure call.

**Rule 5.** A value of an environment type (a closure, a named function, a user type that implements `Callable`) is stored
in a slot of a written function type by the ordinary `dyn` coercion (RFC-0008 section 6). A generic parameter `F:
Callable<Args, Ret> + CallMany` keeps the environment type, so a generic function that takes a closure and returns it keeps
its `Copy` by the usual rule for a type parameter (`derives Copy via F` style flow, RFC-0224). This replaces the contract
retention of metel-core#2000 to #2014: what those retain is the environment type's fields.

---

## 3. Widening is marker subset

**Rule 6.** `dyn Callable<A, R> + M` can coerce to `dyn Callable<A, R> + M'`
when `M` contains every marker in `M'`. Dropping markers from the same
callable signature preserves the payload and the evidence still required.

Marker widening must preserve any linear use obligation. A linear callable
cannot be used where the destination permits it to be discarded.

RFC-0232 owns the conversions that compose this rule through nested callable
signatures. A returned callable can widen in the direction of the outer
conversion. A callable parameter widens in the reverse direction, from the
type the receiving context supplies to the type the original callable accepts.
Apply these checks recursively. The conversion must preserve each guarantee
the destination exposes. Lowering may use a call adapter where the calling
representation requires one. The existing exact-match rule below the first
function level remains in force until these conversions land.

**Gate (metel-core#2159).** The claim that dropping a marker changes no representation is a
condition, not yet a fact: Rust's `dyn Fn` to `dyn FnMut` upcast changes the call entry, and
the receivers here differ too (`self`, `&var self`, `&self`). Widening below the first function
level lands only after the check confirms that every erased callable that is `CallMany` already
carries the by-value call entry, or after this section specifies how a widened value is called.
The nested and generic fixture corpus lands with it.

---

## 4. What this changes in the compiler

Not required at once; each is a consequence, in the order they become possible:

1. `Type::Fun` and `InferType::Fun` stay as the canonical form of an erased callable for now, and their three axes are read
   as the marker set. This is an alias, not a second model.
2. `infer_type_satisfies_aspect`'s function arm goes: `Copy`, `Clone` and the markers are answered by the impls of
   section 1 rule 3.
3. `unify`'s lenient use, call and mutation axes go: the check is the marker subset, applied where a coercion is.
4. A closure literal's inferred type is its environment type; the abstract-body `AbstractType::Closure` contract becomes a
   field list of that type.
5. A generic `F: Callable<..>` is monomorphized or passed as an environment type; the erased form is `dyn`.

---

## Interactions

- **RFC-0161** (under review). Its Phase A (the aspect, the synthesized impls, the markers, bounds) is the prerequisite and
  is unchanged. This RFC differs in three places: the written function type is *the* `dyn Callable` rather than a
  separate flat type (section 1); `+ Copy` on an erased callable is satisfiable (decision 1, which changes RFC-0161
  section 3's "never satisfiable"); and `Args` is the row from the start (RFC-0161's open question 4).
- **RFC-0008** (implemented). A consuming receiver on an owned aspect object (RFC-0161 section 5), and a `dyn` upcast that
  drops marker aspects, are needed. Erased callables with `Copy` evidence follow decision 1.
- **RFC-0134, RFC-0152, RFC-0153, RFC-0166, RFC-0219** (integrated or implemented). The qualifiers and their rules are
  kept; they are re-expressed as markers (section 1) and the first-level restriction of RFC-0152 and RFC-0166 is relaxed
  by variance (section 3, decision 3).
- **RFC-0155** (metel-core#904). This RFC absorbs it. Section 3 and design resolution 3 settle the
  higher-order variance RFC-0155 left open: contravariant parameters and covariant results, by
  marker subset, and no separate subtype lattice.
- **RFC-0163** (accepted, metel-core#936). It specifies the erased use-multiplicity of the bare
  function type. Section 1 and design resolution 2 express the same state as markers: the bare
  form is `CallMany + CallShared` with no `Copy`, and `once`, `var` and `copy` are markers on the
  erased callable. RFC-0163 is not superseded here; the language owner decides at integration
  whether its remaining content folds into this RFC.
- **RFC-0228** (aspects with type arguments). `Callable<Args, Ret>` is an aspect with arguments, so
  its impls have the identity RFC-0228 defines, and a synthesized `Callable` impl must establish
  both the argument row and the result type. Accepting RFC-0232 does not wait on RFC-0228's remaining
  gaps, because a callable has one `Callable` impl.
- **RFC-0151, RFC-0206, RFC-0224.** `Args` is a row; an environment type derives `Copy` through the flow machinery.
- **RFC-0154 and RFC-0240.** RFC-0154 defines the pipe form for closures. RFC-0240 defines the `fun(T): U` surface and its nesting rules.
- **metel-core#702.** The function half of its proposal; its tuple half is done (RFC-0151).

---

## Alternatives considered

1. **RFC-0161 as written.** Keep `Type::Fun` as a flat, three-axis type and add `dyn Callable` beside it. Two ways to hold
   a callable, with the markers duplicated as enum axes and as aspects, and `+ Copy` vacuous on the erased form (so
   `copy fun(T): U` and `dyn Callable + Copy` could not be the same thing). Rejected as the end state, kept as the first
   step.
2. **Rust's model, no erased written type.** A written function type is always a bound `F: Fn(A) -> R`; `dyn` is explicit
   and boxed. Rejected: it removes the written `fun(T): U` from struct fields, array elements and signatures, which
   RFC-0154 and the whole closure cluster keep, and it makes a non-generic higher-order function a generic one.
3. **A nominal `Fn<Args, Ret>` struct with marker parameters.** One type, but the markers become type arguments, so
   widening is a conversion between types of different argument lists, not a subset check, and a closure's environment
   cannot be its type.

---

## Non-goals

- Changing the interpreter's closure representation or the surface syntax of a function type.
- `Callable` overloading (one impl per type, as RFC-0161 section 1 fixes).
- Opaque return types for returning an environment type (`impl Callable`). Related, separate.

---

## Design resolutions

1. **`Copy` on an erased callable. Decided.** Permit `Copy` on erased callables and require
   evidence that the hidden environment is `Copy`. Copying the callable copies its environment
   according to the captures' ordinary `Copy` semantics. Copies of owned mutable captures hold
   independent state. Copies of shared references still refer to the same external values.
   Core retains the copy evidence. MIR lowering determines the layout and how to perform the
   copy, and may copy directly when the layout is known. The interpreter copies the environment
   rather than sharing its mutable storage. This amends RFC-0008 and RFC-0161 for erased callables.
2. **Default markers of the bare form. Decided.** A bare written function type
   `fun(P...): R` promises `CallMany` and `CallShared`, with no `Copy` guarantee.
   Bare `dyn Callable<Args, Ret>` exposes the minimum contract from RFC-0161:
   at most one call, exclusive access, and no `Copy` guarantee. Explicit markers
   add the corresponding guarantees to the erased form.
3. **Variance of nested widening (section 3). Decided.** RFC-0232 specifies and delivers
   nested callable conversions, with contravariant parameters and covariant results.
   This amends the exact-match restriction in RFC-0152 and RFC-0166.
4. **Naming the environment type. Decided.** Ordinary closure literals have
   concrete, compiler-generated environment types. Inference and generic
   `Callable` bounds can preserve those types. Written `fun` types provide
   erased signatures. RFC-0264 owns explicit names for closure environments,
   including the single-declaration and two-declaration forms. RFC-0252 owns
   public opaque identity and the boundary between the public type and its
   representation. Neither proposal is a prerequisite for RFC-0232.
5. **Linear closures and erasure. Decided.** RFC-0194 defines when a closure is
   linear and how its use obligation is discharged. RFC-0232 defines how
   erasure and widening preserve that obligation. A linear closure can be
   erased to a linear callable with a consuming call operation. Widening
   must retain linearity. In particular, `linear fun(): ()` cannot widen to
   `once fun(): ()`, whose caller may leave it unused. The marker subset
   rule in section 3 applies only to conversions that preserve these ownership
   obligations.
6. **Cost of the erased form at a call. Decided.** Generic `Callable` bounds
   preserve the concrete callable type and can enable specialization and
   inlining. Erased types give different implementations a common type. An
   erased call uses the retained call evidence, and lowering may emit a
   direct call when it can prove the target. Standard library authors may
   prefer a generic bound for repeated calls in a hot loop. This is
   performance guidance, with no requirement on standard library signatures.

---

## Implementation notes

Staged, each step independent of the next: RFC-0161 Phase A (the aspect, the markers, the environment impls); the any-arity
impls of section 1 rule 3, which close metel-core#894 and #893; the `unify` simplification; then the environment types of
section 2 and the removal of the abstract closure contracts. The language has no users, so no step needs a deprecation
period.

---

## Decision

**Outcome:** Accepted (language owner, 2026-12-03). A written function type is the erased
`dyn Callable<Args, Ret>` with marker aspects; `once`, `var` and `copy` are markers; `Args` is a row;
a closure literal has its own environment type; widening is marker subset, with the gate in
section 3 (metel-core#2159) before nested widening lands. Design resolutions 1 to 6 are part of the
accepted design.
