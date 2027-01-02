---
id: rfc-0169
title: "Mutable-By-Value Receivers and Parameters"
date: '2026-09-22'
status: draft
updated: '2026-12-04'
tracking: 'https://github.com/metel-lang/metel-core/issues/1245'
bucket: addition
---

> **Status — under review (2026-09-22).**

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

## Summary

`var self` and `var name: T` declare a by-value receiver or parameter that the body may reassign and mutate, as it may a
`var` local. The marker is local to the body: it is no part of the signature, of the function's type or of what a caller
observes.

---

## Motivation

A parameter is always `let`-shaped, so a body that computes by updating its own copy opens with a rebind:

```metel
fun bump(n: i64) -> i64 {
    var n := n;
    n = n + 1;
    n
}
```

`fun bump(var n: i64)` and `fun step(var self)` are parse errors. The same rebind is needed for a receiver, under a new
name, since `self` cannot be redeclared. RFC-0033 already writes `var self` as if it existed.

---

## Proposal

### 1. Syntax

`var` may precede a by-value receiver or a named parameter in a function, method, aspect method or closure literal:

```metel
fun bump(var n: i64) -> i64 { n = n + 1; n }

extend Counter {
    fun stepped(var self) -> Counter { self.n = self.n + 1; self }
}

let next := |var y: i64| -> i64 { y = y + 1; y };
```

The receiver forms become `self`, `var self`, `&self` and `&var self`.

### 2. Meaning

A parameter or receiver marked `var` is a mutable binding for the whole body. Everything that is legal on a `var`
local holding that value is legal on it: assignment, assignment to a field, taking `&var`, and calling a `&var self`
method. Nothing else changes. The argument is moved or copied into it as into an unmarked parameter, it is dropped when
an unmarked parameter would be, and the caller's storage is never written.

A `var` parameter whose type is a reference may be re-pointed. It grants no new access to what the reference points at.

In a closure literal, a `var` parameter is not a capture. Mutating it does not make the closure a `var` closure, and
the closure's own `once` and `var` qualifiers say nothing about its parameters.

### 3. Signatures

`var` is not part of a signature:

- a function's type, its overload identity and its keyword names ignore it;
- an implementation method conforms to an aspect method whether or not either side writes `var`
  (`spec.declarations.aspects.implementing-an-aspect.legality-12` compares receiver form, and `self` and `var self`
  are the same form);
- adding or removing it changes no caller.

Where there is no body, `var` has nothing to apply to and is an error: an aspect method without a default body, and a
`native` function. It is also an error on `&self` and `&var self`, whose spellings are unchanged.

---

## Interactions

- **RFC-0044** (implemented). Adds the marker to the by-value receiver. The three receiver forms keep their meaning.
- **RFC-0161** (integrated). Not a dependency. A `once` callable has no markers whether or not its `call` mutates the
  value it consumes, so `self` and `var self` mean the same to a caller. RFC-0161 accepts both through section 3.
- **RFC-0008** and object safety. `var self` is a by-value receiver and is treated exactly as `self`.
- **RFC-0134 and RFC-0153.** `var` before a closure's parameter list qualifies the closure; `var` before a parameter
  name inside it marks that parameter.
- **RFC-0033** (draft). Its `var self` examples take the meaning given here.
- **RFC-0136.** Adds no separator between a name and an initializer.

No program that parses today changes meaning.

---

## Non-goals

- Writing back to the caller. That is `&var`.
- `var` in a destructuring parameter. Parameters are names today; a proposal that adds patterns decides this.
- A lint for a `var` that is never used.

---

## Alternatives considered

- **Keep the rebind.** Costs a line in every such body and a second name for a receiver.
- **Specify it as sugar for `var x := x;`.** The rewrite cannot be written for `self`, and defining it that way invites
  differences in drop order and diagnostics that the direct rule does not have.
- **Make `var` part of the signature**, so a reader or the compiler learns whether the body mutates its copy. No caller
  can observe the difference, and an aspect would force or forbid a choice that is the implementation's.
- **Infer mutability from the body.** `var` is written everywhere else a binding is mutable.

| Language | By-value parameter |
|---|---|
| Rust | `mut x: T`, `mut self`; not part of the signature |
| Swift | immutable; copy into a local `var` |
| Go | assignable |
| Kotlin | immutable |

---

## Open questions

1. **Closure parameters.** The proposal includes `|var y: i64|`. Confirm, or restrict the first version to declarations.

---

## References

- RFC-0044 (Explicit Receiver Semantics), RFC-0134 (Closure Call Capability), RFC-0153 (Closure Mutation Axis),
  RFC-0033 (Field-Level Mutability), RFC-0161 (Callable Object Contract).

---

## Decision

**Outcome:** *(pending)*
