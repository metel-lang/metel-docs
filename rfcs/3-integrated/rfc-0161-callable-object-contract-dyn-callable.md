---
id: rfc-0161
title: "Callable Object Contract (dyn Callable)"
date: '2026-09-01'
status: integrated
tracking: 'https://github.com/metel-lang/metel-core/issues/923'
updated: '2026-12-03'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2136'
impl_status: in-progress
coverage:
  "1": { spec: "spec.functions.callable-types.legality-11" }
  "2": { spec: "spec.functions.callable-types.legality-12" }
  "3": { spec: "spec.functions.callable-types.legality-14" }
  "4": { spec: "spec.functions.callable-types.legality-13" }
  "5": { spec: "spec.functions.callable-types.legality-14" }
  "6": { kind: blocked, reason: "Callable objects are Phase B, the written function types of RFC-0232.", ref: "metel-core#2287" }
---

> **Status — under review (2026-09-01).**

> **Status — accepted (2026-12-03).** Accepted by the language owner (2026-12-03)

> **Status — integrated (2026-12-03).** Integrated into reference/spec/functions/callable-types.md and super-aspects.md; every new rule carries a Planned marker

## Summary

A value is callable when it implements one of three aspects, one per receiver: `CallOnce`, `CallMut` and `Call`.
Closures and named functions implement them, and so may a user type. This RFC defines the aspects, call syntax and
bounds (Phase A). Callable objects (Phase B) are the written function types of RFC-0232.

---

## Motivation

A function type names one concrete shape of callable. A generic bound over "anything callable with this signature" is
not expressible, a user type cannot be called, and a wrapper cannot keep the capabilities of what it wraps. No callable
aspect is in `std::core` today (`spec.declarations.structural-aspect-bounds.legality-8`).

Two aims shape the design: as few rules specific to callables as possible, and nothing that stands in the way of
replacing `dyn` with an ordinary existential type. Where a later feature can settle a question better, this RFC leaves
a recorded gap in place of a rule.

---

## Proposal

### 1. The aspects

```metel
aspect CallOnce<..Args, Ret> {
    fun call_once(self, args: .{ Args }) -> Ret;
}

aspect CallMut<..Args, Ret> requires CallOnce<Args, Ret> {
    fun call_mut(&var self, args: .{ Args }) -> Ret;
}

aspect Call<..Args, Ret> requires CallMut<Args, Ret> {
    fun call(&self, args: .{ Args }) -> Ret;
}
```

They are ordinary aspects. The receiver of each method is fixed, so conformance needs no exception, and a type cannot
claim a capability without a method that has it.

**Prerequisite.** `requires` takes no aspect arguments today. This RFC needs `requires D<P>` to require the
implementation of `D` at `P`, extending RFC-0228.

`Args` is the argument row (RFC-0151), taken as **one parameter**: a call `f(a, b)` passes `.{ .0 = a, .1 = b }`, a
call with one argument passes `.{ .0 = a }`, and a call with none passes `()`. The row has integer labels, including
for a named function whose parameters can be passed by keyword: parameter names are not part of a callable's
signature, and a call through a callable value is positional (RFC-0223, `T0041`).

`Call` means callable through shared access. What a `&self` method may write is decided by the reference rules, not by
this RFC (RFC-0122 section 2g).

### 2. User types and wrappers

A user type writes an implementation of each level it supports:

```metel
struct Offset { amount: i64 }

extend Offset: Call<.{ .0: i64 }, i64> {
    fun call(&self, args: .{ .0: i64 }) -> i64 { args.0 + self.amount }
}
extend Offset: CallMut<.{ .0: i64 }, i64> {
    fun call_mut(&var self, args: .{ .0: i64 }) -> i64 { self.call(args) }
}
extend Offset: CallOnce<.{ .0: i64 }, i64> {
    fun call_once(self, args: .{ .0: i64 }) -> i64 { self.call(args) }
}
```

A wrapper that is as capable as what it holds writes three conditional implementations:

```metel
struct Logged<F> { inner: F }

extend<..A, R, F> Logged<F>: CallOnce<A, R> where F: CallOnce<A, R> { .. }
extend<..A, R, F> Logged<F>: CallMut<A, R>  where F: CallMut<A, R>  { .. }
extend<..A, R, F> Logged<F>: Call<A, R>     where F: Call<A, R>     { .. }
```

Nothing checks that the implementations of one type behave alike. See Gaps.

### 3. Written function types

The values of the written function types, which closure literals and named functions are, implement the aspects their
qualifiers name. The compiler writes the implementations:

| Type | Implements |
|---|---|
| `fun(P…): R` | `Call`, `CallMut`, `CallOnce` |
| `var fun(P…): R` | `CallMut`, `CallOnce` |
| `once fun(P…): R`, `once var fun(P…): R` | `CallOnce` |

each at `<.{ .0: P₀, … }, R>`. So a parameter of a written type is called as before, and its value satisfies a matching
bound. A closure literal's qualifiers give its type, and its body and captures are checked against them (RFC-0134,
RFC-0153). A named function used as a value, including an instantiation of a generic one, has the written type of its
signature.

`Copy` follows today's rules (`copy`, RFC-0219) and is independent of the three aspects: calling a `Copy` value that is
only `CallOnce` consumes the value passed, and the caller may pass a copy.

A closure has no type of its own beyond its written type. See Gaps.

### 4. Calling

`e(args)` calls `e` through the strongest of the three that is known at the call:

| Known | Method | What happens to `e` |
|---|---|---|
| `Call` | `call` | borrowed shared; may be reached through `&` |
| `CallMut` | `call_mut` | borrowed exclusively, by the rule for a `var` closure (`spec.functions.closures.legality-10`) |
| `CallOnce` | `call_once` | moved |

The arguments are evaluated left to right and each is checked against its position in `Args`, before the row is
formed. An `&var` argument is reborrowed there, as for a parameter of that type
(`spec.ownership.references-and-moves.legality-1`), so passing it does not move it.

If the callable implementations or bounds known for `e` have more than one signature, `e(args)` is an ambiguity error
(`T0013`), and a qualified call names the method (RFC-0259).

Use of a consumed callable is reported by the move checker, which is not yet on by default (metel-core#267). A `var`
closure keeps its guard against reentrant calls.

### 5. Bounds

`F: Call<A, R>` and its super-aspects are ordinary bounds. `F: Call` proves `F: CallMut` and `F: CallOnce`. A generic
`F` keeps the concrete type and its other aspects.

### 6. Callable objects (Phase B)

An object names the level it keeps as its aspect: `dyn Call<A, R>`, `dyn CallMut<A, R>` or `dyn CallOnce<A, R>`.
RFC-0232 defines them, with the rules they need beyond RFC-0008: calling an owned `dyn CallOnce`, upcasting
downwards, `Copy`, and a restriction on exclusive borrows. Those rules are for the callable aspects alone.

---

## Gaps

| Gap | Until then | Owner |
|---|---|---|
| Generating the weaker implementations from the strongest | a user type writes each, and nothing makes them agree | RFC-0238, with RFC-0094 |
| One signature per callable type | a type may have several; a call that cannot choose is an error | RFC-0228 |
| The object rules of section 6 for aspects in general | only the callable objects have them | RFC-0274 |
| Omitting defaulted arguments through a callable value | defaults belong to direct calls | RFC-0265 |
| A closure type distinct for each literal | a closure has its written function type | RFC-0275 |
| Borrowing a user callable exclusively as a function type | it is passed by value or behind `&` | RFC-0274 |
| Inferring a result type from a callable bound | the call annotates it | RFC-0269 |

---

## Interactions

- **RFC-0232** (integrated). The written form `fun(P...): R` is one of the three objects. It owns that mapping, the
  object rules, nested variance and widening.
- **RFC-0228** (integrated). Each aspect has impl identity by its arguments.
- **RFC-0259** (integrated). A qualified call names one of the three methods.
- **RFC-0265** (under review). Must be reconciled with three aspects.
- **RFC-0134, RFC-0152, RFC-0153, RFC-0166, RFC-0219** (integrated or implemented). The closure qualifiers keep their
  rules; sections 3 and 4 state them as aspects.
- **RFC-0122** (under review). Section 2g makes a place behind a shared layer unwritable, for callables as for all
  values.
- **RFC-0169** (under review). Not a dependency.
- **RFC-0194** (under review). A linear callable is `CallOnce`; what obliges it to be called is that RFC's.
- **RFC-0262** (under review). Inferred closure qualifiers feed section 3.

---

## Non-goals

- Closure types of their own, and their names (RFC-0275).
- Variance of nested callable signatures (RFC-0232 section 3).
- Passing a row to a call as separate arguments (RFC-0256).
- Borrow checking of exclusive calls (RFC-0122).

---

## Alternatives considered

- **One `Callable` aspect with marker aspects**, each implementation choosing the receiver of `call`. Needs an
  exception to method conformance, markers only the compiler may implement, and call checking that reads them. An
  existential would have to change how a method receives `self` according to its bounds.
- **One consuming aspect, also implemented for reference types.** Needs implementations and bounds on references, and
  an existential carrying a bound about a reference to its hidden type.
- **A stronger aspect that supplies the weaker implementations**, with priority over written ones (RFC-0267, set
  aside). A narrow form of specialization, which interacts with negative bounds and with signatures.
- **Blanket forwarders.** A wrapper then needs implementations made disjoint by negative bounds, and generic proofs
  need a case split.
- **A rule that the implementing type determines the signature** (RFC-0269).
- **`call` with one parameter per argument.** The declaration cannot express it without a variadic parameter.
- **The return type, or the row and the return type, as associated types.** It would remove the impl parameters of a
  wrapper that appear only in bounds. Probed on 2026-12-03 and not chosen: with only the return associated, the row
  stays an aspect argument and a direct call on a composed wrapper still fails; with both, a type has one signature.
  Neither can be implemented today (metel-core#2288 to #2292), and RFC-0232's objects would need `dyn` to state the
  associated types.
- **A flat function type beside the aspects' objects.** Two ways to hold a callable; rejected by RFC-0232.

---

## Integration checks

Combinations with other accepted features, checked on 2026-12-03:

| Combined with | Case | Result |
|---|---|---|
| RFC-0228, free aspect arguments | `fun apply<A, R, F: Call<.{ .0: A }, R>>(f: F, x: A) -> R` called without an annotation | `T0002`; annotating the result resolves it (GAP-FUNCTIONS-014) |
| RFC-0228, several instances | a type with `Call` at two signatures is called | `T0013`, never a silent choice |
| RFC-0213, super-aspects | `extend T: Call<A, R>` without `CallMut<A, R>` | rejected as a missing super-aspect, at the same arguments |
| RFC-0008, object safety | a generic method added to a callable aspect | would stop objects satisfying its bound; the three aspects have none |
| RFC-0219, `Copy` | a `Copy` value that is only `CallOnce` is called | the value passed is consumed; a copy may be passed |
| RFC-0071, drop | a called `once` object | when the hidden value is destroyed is GAP-FUNCTIONS-010 |
| RFC-0223, keywords | a named function with keyword parameters used through a bound | the call is positional |

No unsoundness was found. The reduced probes ran against one-argument aspects, since rows as aspect arguments and
`requires` with arguments are not implemented.

---

## Open questions

None.

---

## References

- RFC-0061 section 7.1 and metel-core#893 (the original reservation), RFC-0008 (Aspect Objects), RFC-0151 (rows),
  RFC-0232 (Function Types as Regular Types).

---

## Decision

**Outcome:** Accepted (language owner, 2026-12-03). Three aspects, `CallOnce`, `CallMut` requiring it and `Call`
requiring that, each taking the argument row and the return type as arguments, with `requires` extended to aspect
arguments. The written function types implement the aspects their qualifiers name, and a call uses the strongest one
known. The gaps listed above are accepted as part of the design. Callable objects are RFC-0232's.
