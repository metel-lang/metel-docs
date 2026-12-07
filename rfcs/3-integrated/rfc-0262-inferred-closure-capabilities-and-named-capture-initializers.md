---
id: rfc-0262
title: "Inferred Closure Capabilities"
date: '2026-12-01'
status: integrated
updated: '2026-12-07'
tracking: 'https://github.com/metel-lang/metel-core/issues/2259'
bucket: addition
coverage:
  "1": { spec: "spec.functions.closures.legality-29" }
  "2": { kind: untestable, reason: "The wording of diagnostics. The rules that raise them are anchored in section 1, and the codes are checked by those rules' fixtures." }
  "3": { kind: untestable, reason: "Compatibility and rollout discussion: what changes for programs and fixtures, not a rule of its own." }
  "4": { kind: untestable, reason: "Requirements that this RFC puts on a later one (RFC-0275), not behavior of the language." }
  "5": { kind: untestable, reason: "Relationships to other RFCs and the amendments they carry, not a claim of its own." }
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2389'
impl_status: not-started
---

> **Status — under review (2026-12-01).** Scheduled for design review in the Function types stage

> **Design under revision (2026-12-06).** A review against the checker found errors, now corrected: a write to a
> by-value capture is allowed where the expected type supplies `var`; the type checker's ownership scan and the move
> checker disagree, so the compatibility claim is narrower; widening already goes through `Option` and nested callable
> types; and error precedence follows legality-19. The two keywords are read as one ordered capability, not two independent axes (section 1), which settles the question
> about the callable-object contract. No design question is open (see "Open questions").

> **Scope (2026-12-04).** Named capture initializers, formerly section 2, moved to
> [RFC-0273](../0-draft/rfc-0273-named-capture-initializers.md). Only the inference is planned for the Function types
> stage. The question about overloaded contexts is gone, because overloading of free functions is removed
> (metel-core#2112).

> **Status — accepted (2026-12-07).** Design settled; two Codex reviews

> **Status — integrated (2026-12-07).** Integrated into reference/spec/functions/closures; implementation tracked by #2389

## Summary

Infer a closure literal's callable capability, one of *reusable*, `var` or `once`, from its captures and body.
At a typed boundary, check the literal's inferred capabilities against the written callable
contract. Keep public callable types explicit. A reusable, read-only callable continues to
use the bare function-type spelling.

## Motivation

A closure literal without an expected type defaults to *reusable*.
The checker already determines whether the closure moves a non-`Copy` capture out or
requires exclusive access to a capture. Today it can make that determination and still
reject a literal for omitting `once` or `var`. A fixed expected type can currently supply
those qualifiers, so moving a literal into a local binding can change whether it needs
them written. The body provides the same ownership evidence in either position.

## 1. Infer the capabilities of a literal

A closure's callable capability is one of three, ordered by what a call needs from the closure:

| Capability | A call takes | Callable aspect |
|---|---|---|
| *reusable*, the bare spelling | `&self` | `Call` |
| `var` | `&var self` | `CallMut` |
| `once` | `self` | `CallOnce` |

A more capable closure, the one lower in the table, fits a slot that asks for less of it: a reusable closure fills a
`var` or a `once` slot, and a `var` closure fills a `once` slot. This is the chain of RFC-0161 and RFC-0232, which is
the chain of the three receiver kinds the language already has. `once var` is another spelling of `once`: a call that
consumes the closure can mutate it, so it asks for no more. `copy` is independent of the capability (RFC-0219).

After resolving the types, captures and operations of a literal, take the strongest evidence in the body:

| Evidence in the closure | Inferred capability |
|---|---|
| A call can consume a non-`Copy` capture under the existing ownership rules | `once` |
| The body calls a captured callable that is `once` and not `Copy` | `once` |
| The literal captures a binding as `[&var x]`, whatever the body does through it | at least `var` |
| The body calls a captured callable whose type is `var` | at least `var` |
| None of the above | *reusable* |

A literal with several kinds of evidence takes the strongest: one that consumes a capture and captures `[&var x]` is
`once`. A `[&var x]` capture needs `var` or `once` (callable-types legality-4); closures legality-25, which asks for
`var` written, is amended to match.

**A call of a captured callable is classified by the operation it selects, as Rust does.** The call selects its
operation exactly as the same call outside the closure would: the least demanding aspect that the callee's type or
bounds provide, in the order `Call`, `CallMut`, `CallOnce` (RFC-0161). The use of the capture is then the use that
operation makes of its receiver:

| The call selects | Use of the capture | Evidence | Capture held by reference (`[&f]`, `[&var f]`) |
|---|---|---|---|
| `Call` (`&self`) | a read | none | allowed |
| `CallMut` (`&var self`) | a write through the capture | at least `var` | needs `[&var f]`; through `[&f]` it is an error |
| `CallOnce` (`self`) | a move, or a copy if the callable is `Copy` | `once`; none if `Copy` | an error (`T0019`) |

The evidence table at the start of this section summarizes this one: a captured callable whose call selects `CallOnce`
gives `once` only if it is not `Copy`, because a `Copy` callable is copied by the call and the capture stays reusable.

A callable that the closure owns and that is `CallMut` gives `var` evidence without permission, although a write to a
by-value capture otherwise needs it: the author chose to hold the callable and the call is its only use, so the closure
that calls it is as `var` as the callable is. The exception is for an owned callable. A captured exclusive reference to
a callable (`p := &var f`, then `[p] || { p() }`) is a reborrow of `p`, and the permission rule applies to it: a written
`var` or `once`, or a `var` or `once` slot. The checker accepts the unqualified form today, which is a change. A native function type, a generic parameter with a callable bound, a callable
aspect implemented by a struct and a closure captured earlier all go through the same rule. They differ only in which
aspects the type provides, and a captured closure provides what the analysis found for it, innermost literal first. An
explicit `f.call_mut(..)` or `f.call_once(..)` is an ordinary method call, classified by its receiver (`&var self`,
`self`) like any method on a capture. A call through a projected place (`s.f()` with a captured `s`) is a use of that
place: a move of the field is a partial move of `s` (see "Partial moves and generic captures"), a call that reads or writes the field is a read
or a write of it. This is how a literal that only composes other callables, as the lowering of `>->` does (RFC-0258),
gets its capabilities.

**A write to a by-value capture needs permission, and a permitted write is `var` evidence.** A literal that assigns to a
capture taken by value, takes `&var` of it, reborrows it exclusively (`inc(p)` for a captured `p: &var i64`, or the
implicit reborrow of a receiver), or calls a `&var self` method on it writes to the closure's own copy of the value; the
original binding is unchanged. The author usually means `[&var x]`, so the write is not inferred from the body alone. It
is permitted when the literal states that it may mutate: a written `var` or `once` on the literal, or a slot that the
literal flows into whose upper bound is `var` or `once` (`apply(|| { v = x; })` with `apply(f: var fun(): ())` is accepted
today and stays so). `once` grants it because a closure that may be consumed may also mutate. A permitted write demands
`var`, so the literal's capability is `var` or `once`. With no permission, as for an unconstrained `let f := [n] || { n += 1 }`
or a slot that is reusable, the error is `T0028` as today, and it asks which of the two the author means. A `[&var x]`
capture states the choice, and a call of a captured `var` callable the author already holds by value, so those two are
inferred without permission. A capture written `[&var x]` forces `var` even if the body only reads `x`, as today.

**A shared capture cannot authorize a write at any capability.** A write use of a capture held by `[&x]`, including an
exclusive reborrow of a captured `&var` (`inc(p)` and `inc(&var *p)` with `[&p]`), is an error whatever the closure is
written or expected as, `once` included. It is never evidence. The access has to be `[&var p]`, or the `&var` has to be
captured by value, and then the permission rule above applies. The checker accepts it today (metel-core#2387).
The evidence comes from one analysis, which takes Rust's upvar analysis as its model for the use analysis, the receiver adjustments and the capture-based
auto traits (rustc decides the closure kind in type checking, after the body is typed, and its borrow checker only
verifies the result). The schedule of capability variables in the next subsection is this RFC's own: rustc fixes the kind
from an expected bound when there is one and reports the use that exceeds it:

- **It runs in the type checker**, after the types of the enclosing function are solved, innermost literal first (a
  captured closure's capability is needed to classify the literal that calls it), and before the capability is
  checked against any slot. How an expected type uses the capability while types are still being solved is the next subsection. The move checker never feeds a result back into types. It verifies the chosen capability
  and reports where the body disagrees with it.
- **It is flow-insensitive.** A capture that is moved on any path counts as moved, whatever happens afterwards. A
  restoration (`s = …` after `take(s)`) still counts, which is today's behavior: `[s] var || { let t := s; s = "b"; t }`
  is `T0027` today.
- **It is type-aware**, so it sees what the checker's syntactic scan (`closure_uses.rs`) does not: that `r?` takes
  `r`, that a capture initialized by `.clone()` is an owned value of its own (`[s.clone()] || { s }` consumes it),
  and that a bare `&var` argument to a `&var` parameter is a reborrow: it is not a move of the capture, but it is an
  exclusive use of what the capture refers to, so it is classified with the writes and never as no use at all.
- **It is shared with the move checker.** Both read one classification of a use as copy, move, borrow or write, so that a
  gap is fixed once. Where the two still disagree, the move checker reports it as an error on the chosen capability. It
  never changes the type.

Moving a branch-local value has no effect on a closure's call multiplicity. For a generic capture,
classify using the bounds in force at the definition. A type parameter with a `Copy` bound
allows copying its captured value. A later instantiation does not upgrade the published
capability of the generic definition.

`copy` and linear obligations continue to follow their own rules. A literal can be
*reusable* and move-only. For example, a closure that owns a `String` and only reads it can
be called repeatedly, even though its environment cannot be copied.

### Expected types and written contracts

Parameter and result types come from the expected callable type while types are inferred, as today. The capability does
not wait for them and does not depend on the order in which arguments are visited. Each literal has a **capability
variable** until the analysis of the enclosing function has run (section 1), and the variable is solved on the chain
*reusable* < `var` < `once` from two kinds of constraint:

- **Demand.** A literal contributes its evidence (`once`, `var` or *reusable*), raised to a written `once` or `var` on
  the literal, which is a floor. The variable is at least the strongest demand of every literal that flows into it.
- **Slot.** A written callable type that the literal flows into, at a `let` ascription, a parameter, a field, a return
  or a typed block tail, contributes the capability it states as an upper bound. A literal fills a slot that asks for
  less of it: a reusable literal fills a `var` or a `once` slot, a `var` literal fills a `once` slot, and a consuming literal fills only a
  `once` slot, even if the receiving function happens to call it only once. This is the widening relation of
  [RFC-0152](../4-implemented/rfc-0152-function-type-multiplicity-widening.md) and RFC-0232, applied when the literal is
  created. It is separate from converting an existing value, which already goes through a covariant aggregate
  (`Option<fun(): i64>` to `Option<once fun(): i64>`) and through a nested callable signature by variance; closures
  legality-15 still says first-order only and is out of date against callable-types legality-6 and -8.
  `|| { 1 }` fills `Option<once fun(): i64>` today.

The variable is solved after the analysis as the strongest demand, and it is an error, reported at the evidence, when that
exceeds a slot's upper bound. The four cases follow:

| Case | The variable |
|---|---|
| A written callable shape, with holes in its parameter or result types | It has the stated capability as upper bound. The holes do not affect it |
| An explicitly specialized generic argument (`first::<once fun(): i64>(..)`) | The same, from the written type |
| A bare generic parameter fixed by a sibling argument or the result | One variable for every literal that flows into the parameter, solved as the strongest demand. `first(\|\| { 1 }, once \|\| { 2 })` is `once` whichever argument is visited first. A written result type that flows out of it is an upper bound |
| A variable fixed only by the literal itself (`let f := ..`, an unresolved parameter) | The literal's own demand |

**One variable per producer, and directional constraints.** Each literal, each join, and each generic destination (a
bare parameter that several arguments flow into) has its own variable. A flow adds a constraint from the producer to the
destination (`demand ≤ variable`, and `variable ≤` an upper bound), never the reverse, so the constraints are monotone
on the chain and a solution is reached in a bounded number of steps. A join does not share the variable of one of its
arms. This matters for a call: a closure `g := [f] || { f() }` that calls a captured `f` classifies the call by the
capability and the `Copy` fact that `f`'s type finally exposes. So a call through a captured callable is classified only
after the capability and the `Copy` fact of that callable are stable, in dependency order, innermost first. A dependency
that is a cycle, and that is not a direct self-call of `let rec` (below), is an error that asks for a written type. The
join of a `copy` `var` arm and a `copy` `once` arm, for example, is `copy` `once`, and a closure that only calls a copy of
it is reusable.

**What waits, and what does not.** Signature equations are emitted at once and never wait for a capability: the
parameter and result types that an aspect bound or a conditional implementation supplies (`Wrapper<F>` implementing
`CallOnce<.{ .0: A }, R>` where `F: Call<.{ .0: A }, R>` fixes `R`) are solved while types are inferred, from the written
or inferred signature alone. What waits for the analysis is the proof that a type has a given capability: a check of a
bound such as `F: Call`, the operation of a call through the variable, and the proof that a capture is `Copy`. A selection
that cannot wait, such as choosing between two implementations by the capability, is an error that asks for a written
type. A binding without a written type has the solved capability, so `let take := [owned] || { owned };` is `once` and a
second call is the existing move error.

The capability of a binding or field with a written type remains the one that type exposes.

The count of calls observed elsewhere is not evidence that a
particular literal is safe to invoke repeatedly, and the number of times a function calls
a parameter does not determine the API contract it intends to promise.

Private definitions and local expressions can use ordinary type inference where it already
determines a type. An API must still state its public callable types under the existing
public signature rules. A written type states the capability it exposes, including when
the bare type spells *reusable*. A local literal in the body of a public
function still infers its own capabilities. This RFC adds no keyword for *reusable*.

### Conditional joins

An `if` or a `match` whose arms are closures, literals or bound values of a callable type, has one capability variable
for its value, and every arm flows into it. The capability of an arm that is a bound value is the one its type exposes.
The join is therefore the strongest of its arms, whatever their order, and it is `Copy` only if every arm is. An outer
written type is an upper bound that flows into every arm, as for any other slot:

```metel
let f := if (b) { [s] || { s.len() } } else { [t] once || { let u := t; u.len() } };   // once
let g: fun(): i64 := if (b) { || { 1 } } else { once || { 2 } };                      // error at `once`, the second arm
```

The solved capability is the one the rest of the pipeline sees. The checker today decides the join in inference as the
strongest, but construction takes the type of the first arm when nothing is expected, so the result depends on the order
of the arms: with the arms above in this order `f()` can be called twice, and with the arms swapped the second call is
`use of moved value` (`T0019`), which is the right answer. A `once` arm that is called twice consumes its captures
twice, so the first order is a hole and not a choice. Construction has to read the solved type of the conditional and
not the type of its first arm, and this holds when the arms are bound values, `let a := [s] || { s.len() };`
and `let c := [t] once || { … };` with `if (b) { a } else { c }`, which calls the `once` closure twice today
(metel-core#2388). Section 3 lists the swapped-arm programs as fixtures.

### Partial moves and generic captures

Every use of a capture, or of a field of one, is classified on its own, and the strongest evidence wins, in whatever
order the uses appear. As the analysis is flow-insensitive, a legal move on any path counts, so a move in one arm of an
`if` is enough.

| Use in the body | Evidence |
|---|---|
| Move of a non-`Copy` field of a by-value capture (`take(p.name)` with `[p]`) | `once`: a partial move of the closure's own environment |
| Read of a `Copy` field (`p.n`), or a move of one, which is a copy | none |
| Move of a field of a capture held by reference (`[&p] once \|\| { take(p.name) }`) | none: it is an error (`T0019`), and `once` does not authorize it |
| Move of a field out of a type with a destructor | none: it is an error as it is outside a closure, and a written `once` does not change that |
| Move of a value whose type is a type parameter, with no `Copy` bound in force at the definition | `once` |
| The same with a `Copy` bound in force at the definition | none |

`[n, x] || { let k := n; x }` with `n: i64` and `x: T` is therefore `once`, because the use of `x` is a move, and it
is reusable if `T: Copy` is in force where the literal is written. The `Copy` use of `n` that comes first does not hide
it. The checker already does this today (`T0027` names `x`), and so does a conditional partial move of a field. A
generic literal has one capability across all instantiations, from the bounds at its definition, and a later
instantiation with a `Copy` type does not upgrade it.

### Recursive closures

A direct call of `let rec`'s own name inside its body (RFC-0198) is typed at the closure's own signature and is not
evidence: it neither moves nor writes a capture. Its receiver access follows the capability after it is solved, so a
recursive call in a `var` closure reborrows the `&var self` that the outer call holds, and in a reusable closure it
reads `&self`. A `let rec` whose solved capability is `once` is rejected, because the first call consumes the closure and
the recursive call would use it after the move. The error names the evidence that made it `once`:

```metel
let rec f := [s] |n: i64| -> String { if (n == 0) { s } else { f(n - 1) } };   // error: `s` is moved at the base case, so f is `once`
```

The recursive name is valid only as the callee of a direct call in the body of its own closure. Aliasing it
(`let again := f`), passing it, or capturing it in a nested closure, whether or not that closure escapes, is not a direct
self-call and has no receiver to reborrow, and is an error. RFC-0198 carries the same restriction.

### Explicit qualifiers on a literal

A `once` or `var` written on a literal states a floor. The literal's capability is at least that one, and its
inferred capability can only raise it. `once var` is `once`. A qualifier the body does not need is allowed, and the literal has the
written type. A qualifier weaker than the body needs is not possible to write: the body decides, and a literal that
consumes a capture but is written without `once` is `once` where nothing expects otherwise, and an error where the
expected type is reusable. Everything after the literal is created is the type's: it widens by the rules above and
never narrows.

For an explicitly `once` literal whose body only reads, and an explicitly `var` literal whose body does not write, when
the closure is not `Copy`:

| | Through its binding | In a `once` slot | In a `var` slot | In a reusable slot |
|---|---|---|---|---|
| `[s] once \|\| { s.len() }` (`s: String`) | `once fun(): i64` | accepted | rejected: the literal is `once` | rejected |
| `[&var c] var \|\| { c }` | `var fun(): i64` | accepted | accepted | rejected: the literal is `var` |

A `Copy` closure is different: a call takes a copy, so a written `once` on one does not restrict it and it fills a
reusable slot, as it does today (`twice(once || { 1 })` runs). That is for `once`. A `Copy` closure that is `var` does not fill a
reusable slot: a copy for each call would discard the mutation, and sharing the state would need a mutation through a
shared receiver. It is `T0001` today and stays so, and the message says why (`[n] var || { n += 1; n }` is `Copy`, and its
calls would not advance it). The checker accepts the rows above today, except that it keeps `once var` as a type of its own that does not fill a `once` slot
(`cannot unify once var fun(): i64 with once fun(): i64`); this RFC makes the two the same type. A qualifier states how the literal may be used, as a written type does
(`let a: once fun(): i64 := …`), for example to keep a callback's contract narrow or to give the arms of a conditional
one type. `[&var x]` continues to force at least `var`.

### Worked examples

Examples use the current pipe spelling for callable types.

```metel
fun take_once(callback: once fun(): String) -> String {
    callback()
}

fun read_twice(callback: fun(): i64) -> i64 {
    callback() + callback()
}

fun main() {
    let owned := "hello".to_string();
    let take := [owned] || { owned };                 // once
    assert(take_once(take) == "hello");

    let text := "abc".to_string();
    let read := [&text] || { text.len() };            // reusable
    assert(read_twice(read) == 6);

    var count := 0;
    let tick := [&var count] || { count += 1; count }; // var: `[&var count]` says so
    assert(tick() == 1);
    assert(tick() == 2);
}

pub fun compute(callback: once fun(): String) -> String {
    callback()
}
```

With a written reusable `fun(): String` contract, a callback that returns an
owned non-`Copy` capture is rejected. Adding `once` to that literal cannot make it fit.
If the API permits one call, its callable parameter should expose the `once` contract.

## 2. Diagnostics

A literal that does not fit its expected type is reported at the literal, naming the capture or operation that decides
the capability and the expected contract. For a consuming literal in a reusable slot: `closure consumes captured
`owned`, but the expected `fun(): String` can be called more than once; take `once fun(): String` or stop moving
`owned``. The error code is `T0027` for a consuming literal and `T0028` for a mutating one, as for the written-qualifier errors
today, and the advice to "write `once`" or "write `var`" goes where nothing expects the capability, since inference
supplies it.

When more than one thing is wrong, one error is reported, for the first failing stage in the order of closures
legality-19: an illegal capture, then `use_multiplicity`, then the capability against the slot, which is one
comparison on the chain. Closures legality-19 lists the `once` and `var` stages and says the two are "reported against
both"; that wording is replaced by the one capability check. A literal written `once` in a
reusable slot has no offending capture to name, so its error names the written qualifier.

A literal bound without a written type and used later at a typed position has no expected type where it is written, so
the mismatch appears at the use (`cannot unify once fun(): String with fun(): String` today). That is the common way
to meet the rule once the qualifier is no longer written, so the use-site error carries a note at the literal: the
capture or operation that made it `once` or `var`. Errors about the capture mode
stay as they are: a write through a `[&x]` capture still asks for `[&var x]`, and a write to a by-value capture still
asks for `var`, `[&var x]` or no write (`T0028`), because the capture list states how a value is captured and this RFC
does not infer it.

## 3. Compatibility and rollout

The change only accepts programs that were errors: a literal that consumes a capture, captures `[&var x]` or calls a
captured `var` callable, without a written qualifier and without an expected type that supplies one. A literal that was accepted with its written qualifiers keeps them, and inference adds
nothing to it. This holds for programs both the type checker and the move checker accept. A program only the type
checker accepts can change: `[r] || { let s := r?; take(s); done() }` with a non-`Copy` `Result` runs today and is
called twice, because the syntactic scan does not see that `?` takes `r`; with the shared classification of section 1 the
literal is `once` and the second call is a use of a moved value, as `--move-check` already reports (`T0027`). Those programs
are already errors under the move check, which becomes the default in the stage Move check default-on of the same
release, so this change is counted as part of that one.

- **Spec.** Closures legality-8 becomes "the literal's call multiplicity follows its body", and legality-25 "the
  literal is `var` when it captures `[&var x]` or calls a captured `var` callable, and a write to a by-value capture
  is permitted by a written `var` or `once`, or by a `var` or `once` slot, and is otherwise `T0028`", with the expected-type check as the error; legality-18 covers the expected type that does not fix a qualifier;
  `call-multiplicity.md` no longer says the qualifier is "written when the body" needs it.
- **`Sync`.** A closure's `Send` and `Sync` follow its captures alone. The extra rule that a `mutating` closure is not
  `Sync` (closures legality-14 and the sentence in capture-semantics, from RFC-0153) is removed, and no marker takes its
  place. Calling a `var` closure needs `&var self`, which a shared reference cannot supply, so two fibers that share a
  `&` to one can never run its body at once. What remains is whether the captures can be shared, and the reference
  rules already say it: `[&var n]` holds a `&var i64`, and the closure is `Sync` exactly when RFC-0080 makes `&var i64` so. Rust has no such rule either.
  The capability is not an input to `Send` or `Sync`.
- **Types.** `once var` is normalized to `once` where a function type is built, so the two are one type and a `var`
  closure, written or inferred, fills a `once` slot, as it does today. Closures legality-20 ("a `Copy` closure is
  necessarily many") is amended to RFC-0161's rule: `Copy` is independent of the capability, and a `Copy` closure that is
  only `once` is called on a copy. `Copy` follows the captures, as in Rust, including that the copy of a `var` closure
  that owns its state has an independent environment (closures capture-semantics already says so).
- **Moves out of reference captures.** `[&p] once || { take(p.name) }` is accepted today by the move check, although
  the same move in a function with `p: &P` is `T0019`. The hole is in the move checker and not in this inference, and
  the section 1 table relies on it being an error. It is fixed once, there.
- **By-value writes.** A literal written `once`, or in a `once` slot, that writes to a by-value capture is accepted. It
  is `T0028` today (`[n] once || { n += 1; n }`).
- **Defects this design relies on being fixed**, each in the move checker or in construction and not in the inference:
  a move of a field out of a `[&p]` capture (metel-core#2386), a write through a reborrow of a captured `&var` under `[&p]`, at every capability (#2387), and the join of bound
  closure values, including arms that differ only in `Copy` (#2388).
- **Joins.** A conditional whose arms have different capabilities takes the strongest in either order of the arms, and
  one whose arms have the same capability and differ only in `Copy` (`copy once` against a move-only `once`) takes the
  move-only fact in either order; today the second call is accepted when the move-only arm is not the first. The
  fixtures cover both orders, for `if` and for `match`. A
  program that is accepted today only because its first arm is the weaker one, and then calls the join more than once,
  is rejected: it can call a `once` closure twice.
- **Fixtures.** The negative fixtures for an unqualified consuming literal, or one with `[&var x]`, with no expected
  type become positive. Those for a write to a by-value capture stay negative (`T0028`), and so do the ones with a
  reusable or `var` expected type, with the new message.
- **Implementation.** The literal's type takes the capability the analysis of section 1 finds, after the literal's
  body is typed; an expected type that is present is checked against it as described below. `>->` (#2346) lowers to a literal and takes its
  `once` and `var` from the captured stages, as the table in section 1 gives.

## 4. Keeping closure environments open

RFC-0275 (under review) proposes that every closure has a type of its own, an environment whose fields are its captures, and
that a written function type is where it is packed. Today RFC-0232 rule 4 gives a literal the written type, and this
RFC is written against that. It does not depend on RFC-0275 and does not wait for it. Systems that read the captures of a
closure, which RFC-0275 section 7 lists (sendability, tracing, linearity, borrows, effects, proofs), put these
requirements on what this RFC specifies, so that RFC-0275 can land later without rewriting it:

1. **The classification keeps the evidence per capture.** For each capture it records how the body uses it: moved,
   written, called (and with which callable operation), or only read. The capability of section 1 is a summary of that
   record, and the record is what sendability, linearity and borrow checking would read. This is the analysis
   of section 1, which keeps its result per capture.
2. **A capability is a fact about the literal, not a qualifier it must carry.** The wording of section 1 is "the literal
   has the capability `once`", and the written qualifier on a type is one way to state it. With RFC-0275 the same fact is
   which of `Call`, `CallMut` and `CallOnce` the environment implements.
3. **A capability can depend on bounds.** For a generic capture the classification uses the bounds in force at the
   definition (section 1). With RFC-0275 the environment implements the aspect of that one capability and the weaker ones by blanket
   implementations: `[x] || { x }` with `x: T` is `CallOnce` unless a bound `T: Copy` is in scope at the definition.
   This RFC publishes the capability for the definition and does not upgrade it per instantiation, which is the rule an
   environment type follows, as in Rust. Implementations that are conditional on a bound could be added later and are
   not part of either RFC.
4. **A written `once` or `var` is a constraint, not an extra type.** The floor of "Explicit qualifiers on a literal" says
   that the literal implements at least the aspect the qualifier names. That reads the same for a written type and for an
   environment.
5. **The capture list stays explicit.** It is the field list of an environment. Capture modes are not inferred here, and
   would not be there.
6. **The expected type is used at one place.** "Created at the expected capability" (section 1) chooses the type of a
   literal from its context, which is why it needs a capability variable that waits for the analysis. If
   RFC-0275 lands, the type of a literal no longer depends on context: the expected type gives the types of its
   parameters and the pack to a written type checks that the environment implements the aspect. The variable then goes
   away, and the join rule reduces to RFC-0275 section 4.

Sendability has one more requirement that this RFC cannot meet: it has to be checked before the closure is erased, and
the draft `spawn` takes a written `fun(): Output` that has no place to say `Send`. That belongs to RFC-0003 and
RFC-0275.

## 5. Relationship to other RFCs

- [RFC-0050](../4-implemented/rfc-0050-closure-capture-lists.md) and
  [RFC-0157](../4-implemented/rfc-0157-copy-and-clone-model-re-analysis.md) supply explicit
  capture lists and capture ownership. A bare capture still copies a `Copy` value and moves other owned values.
- [RFC-0134](../4-implemented/rfc-0134-closure-call-capability.md) and
  [RFC-0153](../4-implemented/rfc-0153-closure-mutation-axis.md) supply the two keywords.
  This proposal reads them as one ordered capability and changes when they must be written on literals. Existing
  [first-order widening](../4-implemented/rfc-0152-function-type-multiplicity-widening.md)
  still applies. RFC-0232 owns widening inside higher-order types.
- [RFC-0161](rfc-0161-callable-object-contract-dyn-callable.md) and
  [RFC-0232](rfc-0232-function-types-as-regular-types.md) own callable markers and
  representation. The same classification supplies the closure's `CallMany` and
  `CallShared` evidence if that representation lands. This RFC specifies source
  behavior and can use the current callable representation.
  [RFC-0240](rfc-0240-spelling-of-written-function-types.md) owns the spelling of written
  callable types. [RFC-0219](../4-implemented/rfc-0219-the-copy-function-type-qualifier.md)
  owns the `copy` qualifier.
- [RFC-0164](rfc-0164-mutating-closures-with-a-propagating-are-call-once.md) owns whether
  an escaping `?` in a `var` closure requires `once`. If adopted, that rule feeds the
  same inference, as one more row of the evidence table: a body that writes captured state and can propagate `?` is
  `once`. The trigger is the body's own write, not the slot the literal is typed into. RFC-0164 carries the amendment.
- [RFC-0194](rfc-0194-linear-closures-and-captures.md) owns the obligation to call a
  linear closure. Inferring an affine `once` capability adds no
  exactly-once obligation, and nothing infers `linear`: a literal that captures a linear value, or any owned value whose
  type the bounds in scope do not prove `Discard` (a bare `T`, or an aggregate that contains one such as `Option<T>`), is
  an error unless written `linear`, whatever capability is inferred. `linear` implies `once`, so a
  written `linear` sets that floor. A conditional or a pack that joins a `linear` arm with an affine one keeps the
  obligation: the affine arm is strengthened to the linear destination, since the obligation of the other arm cannot be
  dropped. RFC-0194 carries the amendment.
  [RFC-0197](rfc-0197-generic-closures.md) owns generic closure
  literals, and this proposal adds no inferred let-polymorphism
  ([RFC-0196](../4-implemented/rfc-0196-remove-inferred-let-polymorphism.md)). A generic literal has one capability,
  inferred on the definition from the bounds in force there, and a written qualifier is a floor. RFC-0197 carries the
  amendment. RFC-0198 (`let rec`) carries one too: a `let rec` whose capability is `once` is the same error with the
  evidence named.
- [RFC-0258](rfc-0258-function-composition.md) lowers `>->` to a closure literal and takes its capabilities from
  this RFC, through the calls of captured callables in section 1.
- [RFC-0245](../0-draft/rfc-0245-effect-rows-and-marker-effects.md) owns effect tracking. Effects of the closure
  body belong to invocation.

## Alternatives

**Keep the current defaults and improve the fix-it.** This keeps capability spelling
visible on every untyped consuming or mutating literal at the cost of writing information
the compiler already has. It also keeps the difference between a local binding and a
typed position.

**A written qualifier as a contract over an independent intrinsic capability.** The literal would keep its inferred
capabilities as a second, separate fact, and a written `once` or `var` would only widen them. It needs two capability
sets on every closure type, and the only observable difference from a floor is a literal that is later used through the
intrinsic capability, which a written type cannot expose. The floor gives the same results through every binding and
slot and keeps one set. It is also how the qualifiers behave today.

**Compute the capability in the move checker and feed it back to types.** Its control-flow view is exact, and a
restoration would not count. But types are inferred before the move checker runs, so every result that depends on the
capability (the operation a call selects, the type of a join, a bound such as `F: Call`) would have to be left open and
patched afterwards. Rust does not do this. It decides the kind in type checking with a flow-insensitive analysis and uses
borrow checking to verify. Today's checker already behaves that way for a restoration, so nothing accepted changes.

**Infer the capture mode as well.** Choosing among move, borrow and clone can alter source
availability, borrow lifetimes or when code runs. The capture list continues to state those
choices explicitly. Capability inference follows after those choices.

## Open questions

The explicit-qualifier question is settled (a written qualifier states a floor, with the alternative under
Alternatives), and so is the write to a by-value capture (permitted by a written qualifier or a `var` or `once` slot, then `var` evidence), and the shape of the capability: one ordered
chain of three, not two independent axes. The analysis that classifies a literal is settled (section 1: one flow-insensitive, type-aware use analysis in the
type checker, as in Rust). Calls of captured callables (section 1: by the operation selected, as in Rust), the order in which
expected types are used (capability variables solved after the analysis), conditional joins (the strongest arm, in
any order), partial moves and generic captures (each use on its own, the strongest wins), recursion (a direct self-call is no evidence, and a `let rec` that is `once` is rejected), the solving order (one variable per producer, directional constraints, signature equations before capability proofs), linearity in a join (the affine arm is strengthened), and the `!Sync` rule for mutating closures
(removed: `Sync` follows the captures) are settled too. A review against the
checker raised these questions, and the last of them, the composition with the drafts, is settled in section 5.

None remain. The compositions with RFC-0164, RFC-0194 and RFC-0197 are settled in section 5, and each of those RFCs carries
the amendment.

## Decision

**Outcome:** Pending review, with no open design question; the review of the whole design remains.
