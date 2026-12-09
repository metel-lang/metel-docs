---
id: rfc-0285
title: "Deinit Without an Object-Safety Exception"
date: '2026-12-09'
status: draft
bucket: core
---

## Summary

RFC-0284 declares the destructor `fun deinit(self)`, taking its receiver by value. The receiver rule of aspect objects
requires `&self` or `&var self`, so `dyn Deinit` is object-safe only through an exception written into that rule,
beside the one for `call_once`. This RFC sets out two ways to remove the exception for `deinit`:

- **Option A: a general by-value receiver rule.** Any method may take `self` by value. On an owned object the call
  consumes it, and through a reference it is an error. Both exceptions go.
- **Option B: the destructor is a declaration, not a method.** `Deinit` declares no methods, so the receiver rule never
  meets it. The `call_once` exception stays.

The options do not exclude each other: B can be adopted now and A later. Nothing here changes a program the interpreter
accepts today, which still spells the aspect `Drop` with `fun drop(&var self)`.

---

## Motivation

The spec as integrated by RFC-0284 reads, in `spec.declarations.aspects.dyn-aspect.legality-2`:

> A method's first parameter must be `self: &Self` or `self: &var Self` to be object-safe; a by-move receiver, no
> receiver at all, or `Self` in any other signature position, is not. The consuming method of a callable object is an
> exception, and so is the method of `Deinit`, which is never called by name.

The two exceptions have different reasons. `call_once` is callable, and its call consumes an owned object
(`spec.functions.callable-types.legality-9`). `deinit` is never called by name (`spec.ownership.drop.legality-3`), so
an object offers it to no caller at all. A list of named exceptions does not say which reason a third method would
need, and a reader of the receiver rule has to follow links to learn why `dyn Deinit` is allowed.

---

## 1. Option A: a general by-value receiver rule

This is the rule of RFC-0268 sections 1 and 2.

### 1.1 Object safety

A method's receiver may be `self`, `&self` or `&var self`. A method with no receiver, or with `Self` anywhere else in its
signature, still prevents object safety.

### 1.2 Calling

A method with a by-value receiver may be called only on an owned object, and the call moves the object. Through `&dyn A`
or `&var dyn A` the call is an error that says ownership is needed. The aspect's other methods stay callable through a
reference.

```metel
aspect Consumer { fun consume(self) -> i64; }

fun finish(c: dyn Consumer) -> i64 { c.consume() }    // c is moved
fun peek(c: &dyn Consumer) -> i64 { c.consume() }     // error: consume needs an owned object
```

### 1.3 What follows

- `call_once` needs no rule of its own: legality-9 of callable types is a case of 1.2.
- `deinit` is object-safe by 1.1. That it cannot be called is a separate rule, `spec.ownership.drop.legality-3`,
  which is unchanged. Object safety and callability become two questions.
- `dyn-aspect` legality-2 loses both exceptions.

### 1.4 Cost

- RFC-0268 proposed this rule and was set aside on 2026-12-03, leaving the general rule to RFC-0274 (existential types,
  GAP-DECLARATIONS-008). In RFC-0274 section 4, consuming calls follow from opening an existential by value. Option A
  decides that part ahead of RFC-0274, for `dyn` only.
- It adds a new error: a by-value method called through a reference to an object.
- It amends RFC-0008 (implemented), RFC-0232 section 4 (integrated) and RFC-0284 section 2.

---

## 2. Option B: the destructor is a declaration

### 2.1 Declaring it

`std::core::Deinit` declares no methods. It requires a destructor declaration, which an implementation writes without
`fun`:

```metel
aspect Deinit { deinit(self); }          // in std::core: a destructor, not a method

struct File { fd: i32 }

extend File: Deinit {
    deinit(self) { close(self.fd); }
}
```

`deinit` is a declaration kind of its own, legal only in an `aspect Deinit` and in an implementation of it. It is not a
keyword elsewhere: a method named `deinit` in any other aspect or type is an ordinary method.

The receiver rules of RFC-0284 section 2 hold unchanged: `self` is owned by the body, which may borrow it, move a field
out or take it apart, and may not move it whole. The narrowed forms of drop dispatch keep their spelling:
`deinit(self: Self.{ .fd })` and `deinit<..R>(self: Self.{ .a, .b, R })`.

### 2.2 What follows

- `dyn Deinit` is object-safe because `Deinit` has no methods. `dyn-aspect` legality-2 loses the `Deinit` exception and
  says nothing about destructors.
- `deinit` cannot be called because there is no method to call. `x.deinit()` finds no method, and `Deinit::deinit` names
  nothing. `spec.ownership.drop.legality-3` becomes a consequence instead of a ban: it states that a destructor is not a
  member, and the error for a call is the ordinary "no such method".
- An object's ending runs the hidden value's destructor because every owning object knows how to end its value, which
  RFC-0274 section 4 states for existentials in general ("needs no bound"). The destructor is part of that ending, not a
  dispatched call.
- The `call_once` exception stays, and remains GAP-DECLARATIONS-008's and RFC-0274's to generalise.

### 2.3 Cost

- A new declaration kind, for one aspect.
- RFC-0284 section 2 and the integrated spec text change their spelling: "the method of `Deinit` is declared
  `fun deinit(self)`" becomes "the destructor of `Deinit` is declared `deinit(self)`". The interpreter work in
  metel-core#2414 has not started, so only docs change.
- Tools that list an aspect's methods (documentation, completion) do not show the destructor as a method.

---

## 3. Comparison

| | Option A | Option B |
|---|---|---|
| `deinit` exception in the receiver rule | removed | removed |
| `call_once` exception | removed | stays |
| How `deinit` is uncallable | a separate ban (legality-3) | nothing to call |
| New syntax | none | a destructor declaration |
| New error | by-value call through a reference | none |
| Relation to RFC-0274 | decides consuming calls for `dyn` first | independent; agrees with section 4 |
| Reverses an earlier decision | RFC-0268's set-aside | no |

**Recommendation: Option B.** It removes the `deinit` exception without deciding what RFC-0274 owns, and it makes the
ban on calling `deinit` structural. Option A stays available afterwards, through RFC-0274 or a revived RFC-0268, to
remove the `call_once` exception.

---

## Interactions

- **RFC-0284** (integrated, metel-docs#877). Option B changes its section 2 spelling and `drop.legality-2`/`-3`; option A
  changes neither.
- **RFC-0008** (implemented). Option A replaces its receiver rule; option B leaves it as it was before RFC-0284.
- **RFC-0232** (integrated). Option A folds its consuming-call rule into the general one.
- **RFC-0268** (set aside). Option A is its rule.
- **RFC-0274** (draft). Owns the general form of consuming calls and of ending an object.
- **RFC-0147 and RFC-0283.** The narrowed receivers and panics inside a destructor are unaffected by the choice.

## Non-goals

Upcasting an object to a super-aspect, `Copy` on objects, and methods with no receiver (GAP-DECLARATIONS-008).

## Open questions

1. Option A, option B, or B now and A with RFC-0274?
2. Option B: is the aspect's requirement written `deinit(self);` in `aspect Deinit`, or is `Deinit` a language aspect
   whose requirement is stated only in the spec?

## Decision

**Outcome:** *(pending)*
