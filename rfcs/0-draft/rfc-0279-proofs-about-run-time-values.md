---
id: rfc-0279
title: "Proofs About Run-Time Values"
date: '2026-12-04'
status: draft
bucket: extended
---

## Summary

A refinement type (RFC-0202) checks a property of one value once and remembers it in the type. This RFC is about properties
that relate several values, such as "this index is in bounds of that list", and about properties that a program proves
instead of testing. It proposes proofs as ordinary values that exist only while type checking, with names for run-time
values that are supplied by brands (RFC-0076).

It is exploratory. Nothing here is accepted, and nothing waits for it.

## Motivation

```metel
fun get_both(list: &List<i64>, i: i64, j: i64) -> i64 { list[i] + list[j] }
```

Each access checks its bound, although the caller may already have checked. A refinement type cannot help. `i` is in bounds
of one particular list, and a type in Metel never mentions a run-time value (RFC-0272).

Other properties of this kind are: two sorted lists were sorted by the same order, a key is present in a map, a lock
protects this value.

---

## 1. Three ways to talk about a run-time value

| Way | How | Cost |
|---|---|---|
| **A. Names** | A fresh brand stands for the value. A proof mentions the brand | No new kind of type. The user writes names |
| **B. A solver** | Types contain logical formulas, and a solver decides them (Liquid Haskell, Flux) | Little to write. A large part of the checker is outside the language, and a failure is hard to explain |
| **C. Dependent types** | Types contain run-time values (Idris, Lean, F*) | The most general. It changes the kernel, and every other feature with it |

Proposed: A first. It tests how far names go, and it excludes neither of the others.

## 2. Named values and proofs

```metel
name_list(list) |list: Named<'l, List<i64>>| {
    match (check_index(&list, i)) {
        Some { value: i } => list.at(i),      // i: Index<'l>, so no check
        None => 0,
    }
}
```

- `Named<'l, T>` is a value of type `T` with a name. The brand `'l` is fresh and is equal to no other name.
- `Index<'l>` is an integer with a proof. It can only be made by a check or from another proof.
- `at` accepts an `Index<'l>` only for the list with the same name.

A proof with no data of its own is a value that is erased:

```metel
struct Proof<P>;                                           // no data at run time

fun trans<'a, 'b, 'c>(x: Proof<Le<'a, 'b>>, y: Proof<Le<'b, 'c>>) -> Proof<Le<'a, 'c>>;
```

`Le<'a, 'b>` is a type that is never used for a value. It is the statement. A library that defines a statement also defines
the only functions that create proofs of it, and it is responsible for them. This is the trusted part, and it is small and
visible.

## 3. Proofs and change

A proof about a list is wrong after the list becomes shorter. So a proof must not outlive the state it describes. Two
rules cover this:

1. While a named value is borrowed as shared, it cannot change. Proofs that are only used inside that borrow stay true.
2. An operation that changes the value consumes the named value and returns one with a new name. A function can return
   proofs that carry old facts over: after `push`, every old index is still in bounds.

A value that can change through shared access (RFC-0281) breaks the first rule. Such a value cannot be named.

## 4. Proofs that are checked

With section 2 alone, `trans` is trusted. To check it, the body of a proof function would have to be a proof: a program of
the statement's type that always ends. This needs functions that are known to terminate, and equality of values as a type.
Both come close to option C, so this RFC stops before them. The question for later is whether the predicates of RFC-0202
and their goals (*Proved*, *Refuted*, *Unknown*) can be the statements, with proofs as another way to reach *Proved*.

### 4a. Direction: layers by effect row, with comptime as tactics *(proposed, language owner, 2026-12-27)*

| Layer | Effect row (RFC-0245) | Runs | Trusted |
|---|---|---|---|
| Predicates and specification functions | empty, no `Diverge`, no panic | compile time and run time | they define what a fact means |
| Proofs (`Proof<P>`, lemmas) | the same, and erased | compile time only | checked by a small checker |
| Tactics, written as `comptime fun` | compile-time effects, and `Diverge` under a fuel limit | compile time only | no: only their output is checked |
| Ordinary code | any row | run time | specified by contracts (RFC-0292) |

- **Comptime is the automation, not the logic.** A comptime function runs only at compile time and evaluates closed
  terms, and its loops are bounded by limits rather than proved to end, so it cannot be the logic. It already has the
  property proof code needs, erasure. As Lean 4's tactics produce proof terms that a small kernel checks, comptime
  functions may search, simplify and fail, and only the proof objects they produce are checked. This is how derivers
  already relate to the type checker.
- **Totality** of a proof is RFC-0245 section 7's check for `Diverge`: a recursion needs a decreasing measure, as
  Dafny's `decreases` does.
- **The checker** is open: a solver, as Verus and Dafny use (largely automatic, with Z3 in the trusted base), or a kernel,
  as Lean and Rocq have (small and trustworthy, with tactics doing the work). Other open parts: unbounded integers in
  specifications, while overflow panics in code (RFC-0142); how a proof speaks about memory and borrows (Verus uses
  linear ghost permissions, close to Metel's ownership); and diagnostics for a failed proof.
- **Effectful code** is reasoned about through contracts on effect operations (RFC-0292): an effect's operations may
  state `expects` and `ensures`, a handler must satisfy them as an aspect's implementation must, and callers reason
  through them whatever handler runs. Prior art: Hazel, a separation logic for effect handlers (de Vilhena and Pottier,
  POPL 2021), built on Iris, which ties this to the choice of Rocq and Iris for the language's own soundness proof.

## 5. What the language must provide

| Need | Where |
|---|---|
| Fresh names that cannot be confused | RFC-0076, RFC-0159 |
| A function that accepts code for any name: `fun<'l>(..)` as an argument | RFC-0197, and a decision on such types |
| A value that has no run-time data and may be copied | `Copy` on an empty struct |
| A proof that is stored with its value | RFC-0274, with a brand as the hidden parameter |

---

## Prior art

- Noonan, *Ghosts of Departed Proofs* (Haskell Symposium, 2018): names for values and erased proofs, as a library.
- Flux adds refinements with a solver to Rust. Liquid Haskell does so for Haskell.
- F* and Lean combine programs and proofs in one language; Lean 4's tactics are programs that produce checked proofs.
- Verus (Rust) separates specification, proof and executable functions, with an SMT solver; Dafny has ghost code and
  `decreases`.
- de Vilhena and Pottier, *A Separation Logic for Effect Handlers* (POPL 2021), Hazel, built on Iris.

## Open questions

1. Is the first useful case indexing without checks? It has a clear measure: how many checks disappear, and how much is
   written for it.
2. How is a name introduced without a closure around the code? A `let` that opens a hidden name (RFC-0274) would be
   flatter.
3. Can a predicate (RFC-0202) be reused as a statement about a named value? *(2026-12-27: a predicate is an ordinary
   function with an empty, total row, not a `comptime fun`; section 4a.)*
4. How are trusted functions marked? Writing `unsafe` (RFC-0026) for them is the obvious candidate, because a wrong one can
   lead to an access out of bounds.

## Decision

**Outcome:** *(pending)*
