---
id: rfc-0266
title: "Marker Aspects on Aspect Objects"
date: '2026-12-03'
status: superseded
bucket: extended
updated: '2026-12-10'
superseded_by: rfc-0286
---

> **Superseded (2026-12-10) by RFC-0286**, which specifies markers together with `Copy`, borrowing and the constraints of a future `Dynamic` existential. Set aside 2026-12-03; kept as a record of the reasoning.

> **Status — superseded (2026-12-10).** Specified with Copy, borrowing and the Dynamic constraints in RFC-0286

## Summary

An aspect object may name marker aspects beside its principal aspect: `dyn Principal + Marker1 + Marker2`. A marker
adds a static guarantee about the erased value and no vtable entry. A value is erased to such a type only when its
type satisfies every named aspect, and an object may forget markers where it is owned or shared.

RFC-0008 section 9 decided this shape on 2026-08-25, as the resolution of an unresolved question. It was never
carried into the specification: RFC-0008's coverage stops at section 8, `dyn-aspect.md` has no rule for `+`, and the
frontend rejects `dyn Run + Mark` as a parse error. RFC-0008 is implemented, so this RFC specifies the decision in
full, including the points section 9 left unstated.

---

## Motivation

RFC-0232 needs it for `+ Copy` on an erased callable. Call capability itself is not a marker: RFC-0161 states it as
three aspects.

A user who declares a zero-method aspect can use it as a generic bound
today, and cannot keep the same guarantee through erasure.

---

## Proposal

### 1. Syntax

```metel
fun audit(job: &dyn Run + Audited) { job.run(); }
let queue: List<dyn Run + Audited> := List::new();
```

In a type, `dyn A + B + C` is one aspect object type. `+` after a `dyn` type always continues that type, so
`&dyn A + B` is a shared reference to `dyn A + B`. Parentheses group as they do elsewhere: `&(dyn A + B)` is the same
type.

### 2. Marker aspects

A **marker aspect** is an object-safe aspect that declares no method and no associated type, and whose required
super-aspects, transitively, are all marker aspects. The property is read from the declaration; there is no keyword
and no fixed list.

The condition covers super-aspects because an erased object exposes their methods. `aspect Mark requires Base {}`,
where `Base` declares a method, can be an object's principal and cannot be added as a marker. An aspect whose only
method is excluded from the vtable (`spec.declarations.aspects.dyn-aspect.legality-3`) is object-safe and is not a
marker.

### 3. Well-formed object types

An aspect object type names at most one aspect that is not a marker, the **principal**, and any number of markers.
An object that names only markers is well formed, as `dyn Mark` is today. Two aspects that are not markers are an
error, as decided in RFC-0008 section 9.

Every named aspect must be object-safe.

### 4. Identity

An aspect object type is identified by its principal and by the **set** of its markers, each by declaration and type
arguments (RFC-0228). Order and repetition do not matter: `dyn Run + A + B`, `dyn Run + B + A` and
`dyn Run + A + A + B` are one type. An import alias does not change the identity. Which aspect is the principal is
decided by section 2, never by position.

### 5. Coercion and bounds

A value of a concrete or generic type `T` coerces to `dyn P + M…` where a value of that type is expected, if `T`
satisfies `P` and every `M` under the ordinary rules, including conditional and negative impls. The error for a
missing marker names it.

An object of type `dyn P + M…` satisfies a bound on each aspect it names and on their super-aspects, subject to the
existing rule for erased interfaces. It satisfies no bound on an aspect it does not name, even when the hidden type
implements it. The type is not an `extend` target, as no aspect object is.

### 6. Forgetting markers

`dyn P + M` converts to `dyn P + M'` when `M'` is a subset of `M`. The principal and its type arguments are
unchanged, and so are the value's representation and vtable.

| From | To | |
|---|---|---|
| `dyn P + M` | `dyn P` | allowed |
| `&dyn P + M` | `&dyn P` | allowed |
| `&var dyn P + M` | `&var dyn P` | rejected |
| `List<dyn P + M>` | `List<dyn P>` | rejected |

An exclusive reference is invariant in the marker set. A holder of `&var dyn P` may assign any `P` object through it,
so widening would let a value without `M` be stored where the owner still reads `dyn P + M`. RFC-0008 section 9 says
that dropping a marker is always safe; this narrows that statement to owned and shared positions.

Under a type constructor the markers match exactly.

Adding a marker is never implicit, and there is no downcast.

### 7. Representation

A marker contributes no vtable entry. `dyn P + M` is represented as `dyn P` is. An object that names only markers
dispatches nothing.

---

## Non-goals

- Two aspects with methods in one object (RFC-0008 section 9; composition sugar is RFC-0104).
- `Copy` on an aspect object. See open question 1.
- Automatic derivation of markers (RFC-0096) and the `Send` and `Sync` aspects (RFC-0080).
- The callable aspects (RFC-0161).
- Widening below the first function level in a callable signature (RFC-0232 section 3, metel-core#2159).
- Upcasting a principal to one of its super-aspects.

---

## Interactions

- **RFC-0008** (implemented). Carries section 9's resolution of multi-aspect bounds into the specification and
  narrows its widening statement (section 6).
- **RFC-0161** (integrated). Uses no marker for call capability.
- **RFC-0232** (integrated). Rule 6, widening by marker subset, is section 6 for callables. Its first-level and
  nested rules stay its own.
- **RFC-0228** (integrated). A marker with type arguments is identified by its instantiation.
- **RFC-0206 and RFC-0213** (`Copy`). `Copy` requires `Clone`, whose method returns `Self`, so `Copy` is not
  object-safe and is not a marker under section 2.

---

## Alternatives considered

1. **Amend RFC-0008 and integrate section 9 in place.** Shorter, but RFC-0008 is implemented, and sections 2, 4 and 6
   above add rules that section 9 never reviewed.
2. **A `marker aspect` keyword.** Makes the property explicit and keeps a later method addition from silently changing
   which object types are well formed. Rejected for now: section 9 chose the mechanical rule, and adding a method to a
   zero-method aspect already breaks every implementor.
3. **General `dyn A + B` over two aspects with methods.** Rejected in RFC-0008 section 9 on representation cost.
4. **Only the built-in markers.** Enough for the markers RFC-0232 names, but leaves user markers usable as bounds and
   lost on erasure.

| Language | Composition | Restriction |
|---|---|---|
| Rust | `dyn Trait + Send` | one trait with methods; the others are auto traits |
| Swift | `any P & Q` | any protocols; several witness tables |
| Go | interface embedding | declares a new interface |

---

## Open questions

1. **`Copy` on an erased value.** RFC-0232 design resolution 1 permits `Copy` on an erased callable with evidence
   retained, while section 2 here excludes `Copy` and RFC-0008 section 2 says an object is never `Copy`. Either this
   RFC admits `Copy` as a built-in addition that carries evidence, or RFC-0232 specifies it for callables alone.
2. **Marker-only objects.** Section 3 keeps them because `dyn Mark` is accepted today. Is there a reason to require a
   principal?
3. **Parentheses.** Rust requires `&(dyn A + B)`. Section 1 accepts the unparenthesized form because a type has no
   other use for `+`. This needs a grammar check against casts and type ascription.
4. **Exclusive references.** Is invariance enough, or should assignment through `&var dyn` be restricted instead?

---

## Decision

**Outcome:** *(pending)*
