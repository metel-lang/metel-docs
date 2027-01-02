---
id: rfc-0268
title: "Consuming Methods on Owned Aspect Objects"
date: '2026-12-03'
status: superseded
bucket: undecided
updated: '2026-12-09'
superseded_by: rfc-0285
---

> **Set aside (2026-12-03, language owner).** Kept as a record of the reasoning; not proposed for review. The consuming call is stated for `call_once` in RFC-0232 section 4. The general rule is left to RFC-0274 (GAP-DECLARATIONS-008).

> **Status — superseded (2026-12-09).** RFC-0285 carries its rule forward: by-value receivers are object-safe and consume an owned object

## Summary

A method with a by-value receiver no longer prevents its aspect from being erased. On an owned aspect object it may be
called, and the call consumes the object. It cannot be called through a reference.

This amends the receiver rule of RFC-0008 object safety.

---

## Motivation

```metel
aspect Consumer { fun consume(self) -> i64; }
fun a(x: dyn Consumer) -> i64 { 0 }   // T0025 today
```

An owned object holds its value, so there is something to move. Excluding the whole aspect rules out erasing one-shot
tokens, builders and, for RFC-0161, anything that is only callable once. An existential type that opens into an owned
value would need no such exclusion.

---

## Proposal

### 1. Object safety

A method's receiver may be `self`, `&self` or `&var self`. A method with no receiver, and `Self` anywhere else in a
signature, still prevent object safety. The other rules of RFC-0008 section 3 are unchanged.

`var self` (RFC-0169) is `self`.

### 2. Calling

```metel
fun finish(c: dyn Consumer) -> i64 { c.consume() }    // c is moved
fun peek(c: &dyn Consumer) -> i64 { c.consume() }     // error: consume needs ownership
```

A call of a by-value method requires an owned object and moves it, by the ordinary rules for a by-value method on a
value of that place. The hidden value is passed to the implementation, which owns it as it would in a static call.
Through `&dyn` or `&var dyn` the call is an error that says ownership is needed. The aspect's other methods remain
callable through a reference.

### 3. Bounds

An owned object supplies every method of its aspect and satisfies a bound on it, under the existing rule for erased
interfaces. A reference to an object is not the object, and gains nothing here.

Erasing a borrowed value stays legal for such an aspect. Its by-value methods are not reachable through that borrow.

---

## Interactions

- **RFC-0008** (implemented). Section 1 replaces the receiver rule, and
  `spec.declarations.aspects.dyn-aspect.legality-2` changes with it.
- **RFC-0161** (integrated). Makes `dyn CallOnce` usable.
- **RFC-0071** (ownership). A consuming call is a move. Its use-after-move errors are the move checker's, which is not
  yet on by default (metel-core#267).
- **RFC-0089 and RFC-0194** (linear types and closures). Whether a linear value may be erased, and what obliges its
  consumption afterwards, are theirs.
- **RFC-0169** (under review). `var self`.

No program that is accepted today changes meaning. Aspects with a by-value method become erasable. `std::core` has
none.

---

## Non-goals

- Methods with no receiver, or `Self` outside the receiver.
- Upcasting an object to a super-aspect.
- `Copy` on an aspect object.

---

## Alternatives considered

- **For one callable aspect only.** A rule naming one `std` aspect, which an existential type would have to repeat.
- **Keep the exclusion** and have users wrap a one-shot value in a type with a `&var self` method and a run-time check.

| Language | By-value method behind erasure |
|---|---|
| Rust | not callable on `dyn Trait`; `Box<dyn FnOnce>` is a special case |
| Swift | `consuming` methods are callable on an owned `any P` |

---

## Open questions

None.

---

## Decision

**Outcome:** *(pending)*
