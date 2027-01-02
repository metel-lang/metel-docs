---
id: rfc-0292
title: "Function Contracts: Preconditions and Postconditions"
date: '2026-12-14'
status: draft
bucket: extended
---

## Summary

A named function may state what it expects of its arguments and what it ensures of its result:

```metel
fun isqrt(n: i64) -> i64
    expects (n >= 0)
    ensures |r| (r * r <= n && n < (r + 1) * (r + 1))
{
    ..
}
```

- `expects (P)` is a **precondition**: the caller must establish `P`.
- `ensures (Q)` and `ensures |r| (Q)` are **postconditions**: the function establishes `Q`, where `r` names the result.
- `old(e)` inside an `ensures` is the value of `e` when the call began.

A clause is a predicate in the sense of RFC-0202: a pure, total expression. Contracts reuse its discharger, which proves,
refutes or does not know each obligation, with one difference:
- an obligation the compiler cannot decide is **checked at run time**, not rejected;
- one it refutes is a compile error.

A violated contract at run time is a panic that names the clause and **blames** a party:
- the caller, for a precondition;
- the function, for a postcondition.

Contracts are not part of a function's type. They hold through function values, aspect objects and bounds, because the
callee checks them.

It is a design draft. Nothing here is accepted.

---

## Motivation

### The checks are already written, in the wrong place

Today a function that needs a condition on its arguments states it with `assert`:

```metel
fun take(list: &List<i64>, n: i64) -> List<i64> {
    assert_msg(0 <= n && n <= list.len(), "take: n out of range");
    ..
}
```

That works, but:

- **The condition is invisible at the call site and in the signature.** A reader, a tool and the compiler have to read the body to
  learn that `n` must be in range. Documentation repeats it in prose and drifts.
- **The failure blames the wrong party.** The panic points into `take`'s body, though the caller passed the bad `n`. The person who
  reads the message is sent to code that is correct.
- **Nothing is checked about results.** A postcondition written as an `assert` before each `return` is repeated on every exit path,
  and is easy to miss on a `?` exit.
- **Nothing can use the condition.** With the condition in a body, a call with literal arguments that is certain to fail is still
  accepted. An aspect cannot say what every implementation of a method must guarantee.

### Refinement types do not cover it

RFC-0202 gives a value a type that carries a property: `type Percent := i64 satisfying (0 <= self && self <= 100)`. That is the
right tool when the property belongs to the value and is used many times. It does not cover:

- **Relations between arguments**, such as `n <= list.len()`. A refinement constrains one value. A type in Metel never mentions a
  run-time value (RFC-0272), so `n` cannot be typed "at most the length of that list". RFC-0279 explores proofs for this, and says
  nothing waits for it.
- **Relations between the arguments and the result**, such as `r * r <= n`.
- **Relations between the state before and after a call**, such as `v.len() == old(v.len()) + 1` for a push through `&var`.
- **A one-off condition** that does not deserve a named type.

Contracts are for these cases. They are the run-time-checked base on which RFC-0202's discharger, and later RFC-0279's proofs, can
remove checks.

---

## Design

### 1. Clauses

A contract clause follows a function's signature, after its `where` clause if it has one, and before its body:

```metel
fun get<T: Copy>(list: &List<T>, i: i64) -> T
    where T: Display
    expects (0 <= i)
    expects (i < list.len())
{
    ..
}
```

- `expects (P)` states a precondition. `ensures (Q)` and `ensures |r| (Q)` state a postcondition.
- A function may have any number of clauses of each kind. The clauses of one kind are a conjunction, and they are evaluated in
  the order written.
- The predicate is parenthesized, as a condition is in `if (..)` and `match (..)`.
- `expects` and `ensures` are **contextual keywords**: they are keywords only in this position, so no program that names a value
  `expects` changes meaning. `requires` is not used: it is a reserved keyword that lists super-aspects (`aspect A requires B`).

Contracts may be written on named functions, local functions, associated functions, methods and aspect methods (section 5). A
closure literal has none (open question 4).

### 2. What a clause may say

A clause is a predicate in the sense of RFC-0202 section 1: an expression of type `boolean` that is **pure** and **total**.

- **Scope.** An `expects` clause sees the function's parameters, its type parameters and the items in scope at the declaration.
  It sees each parameter after defaults are applied (RFC-0248), so a defaulted parameter is constrained like any other.
- **Reading, never consuming.** A clause reads its operands. It may copy a `Copy` value, borrow shared and call a method that takes
  `&self`. It may not move a value, borrow it `&var` or assign. A clause that would move a non-`Copy` parameter is an error at the
  clause.
- **Purity.** A clause may call only functions that are pure. Until effect rows exist (RFC-0245), "pure" is the restriction that
  RFC-0202 already imposes on predicates: a `comptime fun` (RFC-0132), or a function in `std` documented as callable from a
  predicate, such as `List::len` and the comparison operators. With effect rows, it becomes "a function whose effect row is empty"
  (open question 1).
- **Totality.** A clause should not panic. Where the compiler cannot prove that it does not (an index, a division), a panic while
  evaluating a clause is reported as a failure to evaluate the contract, not as a violation (section 4).

### 3. Postconditions: the result and the state before the call

```metel
fun push_twice(v: &var List<i64>, x: i64)
    ensures (v.len() == old(v.len()) + 2)
{
    v.push(x);
    v.push(x);
}

fun abs(n: i64) -> i64
    ensures |r| (r >= 0 && (r == n || r == -n))
{
    if (n < 0) { -n } else { n }
}
```

- **The result** is named by a binder, `ensures |r| (..)`, which reads as a closure over the result. The binder is optional when
  the clause does not mention the result. There is no reserved `result` name, so no parameter or local is shadowed.
- **`old(e)`** evaluates `e` when the call begins, after the preconditions, and the clause sees that value. `e` follows the
  rules of section 2. Its value must be `Copy`, or be made a copy explicitly (`old(s.clone())`), since it is held across the
  call. `old` is a contextual keyword, valid only inside `ensures`.
- **Parameters in a postcondition.**
  - A parameter of reference type (`&T`, `&var T`) reads its referent's state at exit, which is what `&var` postconditions are
    about.
  - A by-value parameter may have been moved by the body, so it may be named only inside `old(..)`. Naming it outside is an
    error that suggests `old(..)`.
- **Every normal exit is checked.** This includes a tail expression, `return` and an exit through `?`. On a `?` exit the binder
  is the `Err` or `None` value being returned, so a postcondition over a `Result` can say what each outcome means:

```metel
fun parse_port(s: &String) -> Result<i64, String>
    ensures |r| (match (r) { Ok { value } => 1 <= value && value <= 65535, Err { .. } => true })
{
    ..
}
```

  A panic is not a normal exit, and no postcondition is checked on one.

### 4. Discharge and run-time checking

Each clause, at each call, is an obligation for RFC-0202's discharger, with its three answers:

| Answer | Precondition at a call site | Postcondition |
|---|---|---|
| **Proved** | no check is needed; the run-time check is still made until an RFC permits removing it (open question 2) | as for a precondition |
| **Refuted** | compile error at the call, naming the clause and the argument | compile error at the function |
| **Unknown** | checked at run time | checked at run time |

Today the discharger is evaluation, so it answers only when everything a clause reads is known at compile time: in practice, a
call whose arguments are literals or comptime values. Everything else is *Unknown*, and so is checked at run time. A stronger
discharger turns *Unknown* into *Proved* or *Refuted* without changing what any contract means (RFC-0202 section 5).

**Where the check runs.** Preconditions are checked by the callee, on entry, after arguments are bound and defaults evaluated and
before the body runs. Postconditions are checked by the callee on exit, after the result is produced and before control returns.
Checking in the callee means that a contract holds however the function is reached: directly, through a function value, through a
bound or through an aspect object (section 5).

**Order.** On entry:
1. the `expects` clauses, in order, stopping at the first that fails;
2. the `old(..)` expressions, in the order they appear in the `ensures` clauses.

On exit, the `ensures` clauses are checked in order, stopping at the first that fails.

**A violation is a panic** (`runtime.md`, Panics): uncatchable, it prints a message and ends the process. It gets a run-time error
code of its own. The message names:
- the function;
- the clause, by its source text;
- the values the clause read, when they are `Display`;
- the **blamed** location.

For a precondition, the blamed location is the **call site**, because the caller broke the contract. For a postcondition, it is
the **function**, because the function broke its own. A panic while evaluating a clause is reported as "contract could not be
evaluated", with the same blame.

```
contract violated: `take` expects `n <= list.len()`
  n = 7, list.len() = 3
  --> src/main.mtl:12:5 (the call)
```

### 5. Aspects, bounds and objects

An aspect method may carry contracts. They are part of the aspect's interface: they state what every implementation needs and
guarantees.

```metel
aspect Stack<T> {
    fun push(&var self, x: T)
        ensures (self.len() == old(self.len()) + 1);
    fun pop(&var self) -> T
        expects (self.len() > 0)
        ensures (self.len() == old(self.len()) - 1);
    fun len(&self) -> i64;
}
```

The clauses call `self.len()`, a method of the aspect itself. Section 2's purity rule, as proposed, does not allow that yet:
the example assumes that open question 1 is settled in favour of `&self` aspect methods, which is the main case it has to
serve.

- **An implementation inherits the aspect's contracts.** They are checked on every call of the implementation, whether it is
  reached through a concrete receiver, a bound or `dyn Stack<T>`.
- **An implementation may add `ensures` clauses**, which are conjoined with the aspect's. That only strengthens what it
  guarantees.
- **An implementation may not add `expects` clauses.** A caller through a bound or an object knows only the aspect's
  preconditions, and an extra one would break that caller. An `expects` on an implementation method is an error that points to
  the aspect method. (Weakening a precondition is always safe, but there is nothing to write: the aspect's preconditions are
  checked regardless.)
- **A default body** is checked against the aspect's contracts, as any implementation is.

This is the substitution rule of behavioural subtyping, restricted to what can be stated without implication between
predicates: RFC-0202 section 4 has entailment by extension only, so "this precondition is weaker than that one" is not
expressible, and the rule avoids needing it.

**Contracts are not part of types.** A function value's type is `fun(P): R`, the same with or without contracts, and coercion
between callable types ignores them. Since the callee checks its own contracts, nothing is lost. The cost is that a higher-order
function cannot ask for "a callback that ensures `Q`" (open question 5).

### 6. Interactions

- **Generic functions.** A clause in a generic body may use the methods of its type parameters' bounds, subject to section 2's
  purity rule, and is checked for each instantiation like the body. A clause cannot assume more about `T` than the body can
  (RFC-0173).
- **Default and keyword arguments** (RFC-0248, RFC-0223). Clauses see parameters after binding and defaults, so a contract
  constrains a default value too. A default that violates a precondition is reported at the declaration when the discharger
  refutes it.
- **Pipelines and composition** (RFC-0204, RFC-0258). A pipeline stage is an ordinary call, so its contracts are checked as for
  any call, and a violation blames the stage. A `>->` chain calls its operands inside one closure, so a precondition violation
  blames that operand's position in the chain (composition legality-6).
- **`?` and early exits.** See section 3: every normal exit checks the postconditions.
- **Ownership and the move check.** Clauses only read, so they move nothing and add no use that the move check sees beyond a
  shared borrow during the check. `old(..)` holds a copy.
- **`Deinit`** (RFC-0284). A clause cannot call `deinit`, which is not callable. A by-value receiver consumed by the body can be
  named in an `ensures` only through `old(..)`.
- **Refinement types** (RFC-0202). A refined parameter type is a precondition that the type carries:
  - `fun f(p: Percent)` needs no clause, and the check happens once, at `Percent::try_from`;
  - `fun f(p: i64) expects (0 <= p && p <= 100)` checks at every call.

  Prefer the type when the property is reused, and the clause for a relation between several values or a one-off condition.
- **Proofs** (RFC-0279). A proof value in scope is a natural input for a stronger discharger: `Index<'l>` would discharge
  `i < list.len()` for the named list. That is left to RFC-0279.
- **Formal semantics** (RFC-0241). A contract adds no new semantic construct: the run-time meaning is an `assert` on entry and on
  each exit, with a blame label. A Metel-Core sketch is a small extension, and a machine-checked statement of blame correctness
  ("a precondition violation is never blamed on a correct callee") is a natural target for the soundness work.

---

## What this RFC does not cover

- **Type invariants** (`invariant` on a struct). These belong to RFC-0202's sealed types, which check a property once at
  construction. A mutable struct with an invariant re-established after each method is a different and larger design.
- **Loop invariants and assertions inside a body.** `assert` covers the run-time part. A verification-oriented loop invariant is
  only useful with a static verifier.
- **Static verification.** Nothing here requires a solver. RFC-0202 section 5 names where one would plug in, and this RFC's
  obligations are goals of the same kind.
- **Contracts on effects** ("this function does no I/O"). That is RFC-0245's effect rows. *(2026-12-27, direction.)*
  Contracts **on effect operations** are a different thing and are proposed as an extension: an effect's operations may
  state `expects` and `ensures`, and a handler must satisfy them as an aspect's implementation satisfies the aspect's
  (section 5), so callers reason through them whatever handler runs (RFC-0279 section 4a).
- **A clause's own effects.** *(2026-12-27, from RFC-0202 section 2c.)* Under that direction, a clause may call only
  functions that meet RFC-0202 section 2c's conditions for a predicate (an empty row without `Diverge` or panic, no
  writable argument or capture, no control operation, no drop with a `Deinit`), so a proved clause's check can be
  dropped without changing what the program does, and section 2's "failure to evaluate the contract" no longer occurs:
  `expects (1 / n > 0)` is rejected, since division may panic. An effect operation's `ensures` is checked where the
  handler resumes, with the handler blamed. A refinement on a parameter is an `expects` clause (RFC-0202 section 2c), and an operation that keeps a
  refinement says so with `ensures`.
- **Turning checks off.** See open question 2.

---

## Prior art

| Language | Spelling | Result / old state | When checked | Blame | Notes |
|---|---|---|---|---|---|
| Eiffel | `require`, `ensure`, class `invariant` | `Result`, `old e` | run time, per assertion monitoring level | caller for `require`, supplier for `ensure` | origin of design by contract; a redefinition may only weaken `require` and strengthen `ensure` |
| Ada 2012 / SPARK | `Pre`, `Post` aspects, `Type_Invariant` | `F'Result`, `X'Old` | run time under `Assertion_Policy`; SPARK proves them statically | | `Pre'Class` / `Post'Class` for dispatching calls |
| D | `in (cond)`, `out (r; cond)`, `invariant` | named in `out` | run time; removed in release builds | | contracts of overriding functions follow the substitution rule |
| C++26 | `pre (cond)`, `post (r: cond)`, `contract_assert` | named in `post` | implementation-chosen evaluation semantics (ignore, observe, enforce, quick-enforce) | | adopted for C++26 (P2900) |
| Dafny | `requires`, `ensures` | named results, `old(e)` | statically, by a verifier | | no run-time checks |
| Rust | none in the language | | | | experimental, unstable contract attributes exist on nightly; crates use macros |
| Swift, Go, Zig | none | | | | `precondition(..)`, `assert` calls inside the body |

Metel's choice is closest to D's and C++26's syntax, with Eiffel's substitution rule for aspects and Dafny's `old`. It differs
from Eiffel and Ada in having no class invariants (RFC-0202 covers them), and from C++26 in having one evaluation semantics.

---

## Alternatives considered

| Alternative | Why it loses |
|---|---|
| **Keep `assert` at the top of the body** | Invisible in the signature, blames the callee, and cannot be inherited by aspect implementations or refuted at compile time. It is what exists. |
| **`requires` / `ensures`** (Eiffel-style, Dafny) | `requires` already lists super-aspects in an aspect header. One keyword with two meanings, both about "what must hold first", invites confusion. |
| **`pre` / `post`** (C++26) | Short, but `pre` and `post` are common identifiers, and making them contextual reads ambiguously in a body. `expects` / `ensures` are rare as names and say who owes what. |
| **Attributes** (`@requires(..)`) | Metel has no attribute syntax, and a contract is part of a function's meaning, not metadata. |
| **A reserved `result` name in `ensures`** (Eiffel `Result`, Ada `'Result`) | Shadows a parameter or local named `result`. A binder is explicit and costs two characters. |
| **Check preconditions in the caller** | The caller knows the blame site, but a call through a function value or an object does not know the callee's contracts. Checking in the callee holds for every call; the blame site is passed along. |
| **Make contracts part of function types** | Lets a higher-order function demand a contract of its callback, but every callable-type rule (RFC-0232) would need to compare predicates, which needs implication between them. RFC-0202 has entailment by extension only. Deferred (open question 5). |
| **Reject *Unknown* obligations, as RFC-0202 does** | No ordinary call could carry a contract until a solver exists. Run-time checking is what makes contracts usable now. |
| **Allow implementations to weaken preconditions with their own `expects`** | Sound only if the implementation's precondition is implied by the aspect's, which needs implication between predicates. |

---

## Open questions

1. **What may a clause call, before effect rows?** The proposal reuses RFC-0202's restriction (`comptime fun` and a documented
   set of `std` functions). That is narrow: a user's `&self` getter cannot be called unless it is a `comptime fun`. Alternatives:
   - a lighter marker for "callable from a predicate";
   - waiting for RFC-0245's `effects .{}`;
   - allowing any `&self` method and accepting that purity is not checked yet.
2. **Can checks ever be removed?** Proposed: never, in this RFC. A *Proved* obligation needs no check, and removing it is an
   optimization a later RFC can permit once the discharger is specified. A build mode that skips checks (D's release builds,
   C++26's *ignore*) changes behaviour only for programs that already violate a contract, but it makes a contract a hint rather
   than a guarantee. Is that ever wanted for Metel?
3. **Blame through composition and pipelines.** The blamed location for a precondition is the call site. For a `>->` chain, it is
   the operand's position. Is that the right site, or should it be where the chain is applied?
4. **Closures.** A closure literal has no place for clauses, and its parameters are often inferred. Should
   `|x: i64| expects (x > 0) { .. }` be allowed, or should a closure that needs a contract be a local function?
5. **Contracts in callable types.** `fun(i64): i64 ensures |r| (r >= 0)` would let a higher-order function rely on its
   callback. It needs predicate comparison for widening, and so waits for a stronger discharger.
6. **Totality.** A clause that indexes or divides may panic. Should the compiler require such clauses to be guarded (`i < len &&
   list[i] > 0`, with `&&` short-circuiting), or is reporting "could not be evaluated" at run time enough?
7. **Recursion.** A clause may call a function that has contracts. Its contracts are checked too, which can recurse without end
   (`f`'s precondition calls `g`, whose precondition calls `f`). The comptime recursion limit (RFC-0132) covers comptime
   evaluation. What bounds it at run time? One option: a contract's own calls do not check contracts.
8. **Documentation and tooling.** Contracts belong in generated documentation and in hover output. Does the language say anything
   about that, or is it a tooling matter?

---

## Implementation notes

- **Parsing:** two contextual keywords after the signature, and `old(..)` inside `ensures`. No change to expressions.
- **Checking:**
  - a clause is type-checked as a `boolean` expression in a scope of the parameters, plus the binder for `ensures`;
  - the read-only and purity rules are checks on that expression.
- **Lowering:** the callee gets a prologue and an epilogue:
  - the prologue evaluates the `expects` clauses, then the `old(..)` values into hidden locals;
  - an epilogue evaluates the `ensures` clauses, on every normal exit, including the one through `?`.
  The call site passes its location for blame, which the interpreter already has.
- **Discharge:** RFC-0202's evaluation discharger for literal and comptime arguments. Until RFC-0202 is implemented, every
  obligation is *Unknown* and checked at run time, which is a complete implementation of this RFC's meaning.
- **New diagnostics:**
  - a run-time error for a violated contract, and one for a contract that could not be evaluated;
  - a compile error for a refuted obligation;
  - errors for a clause that moves or mutates, for a by-value parameter named outside `old`, and for an `expects` on an
    implementation method.

---

## Decision

**Outcome:** *(pending)*
