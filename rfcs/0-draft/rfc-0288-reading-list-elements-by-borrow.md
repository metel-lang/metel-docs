---
id: rfc-0288
title: "Reading List Elements by Borrow"
date: '2026-12-10'
status: draft
bucket: core
---

> **Parked behind RFC-0122** (language owner, 2026-12-10). Borrowed element access needs borrow checking. This RFC
> proposes no interim rule. Until RFC-0122 is in place, `List` keeps copying its elements, and that copy is a known gap
> under `--move-check` (metel-core#2439).

## Summary

`List<T>` reads its elements by borrow instead of copying them. Iteration becomes an ordinary `Iterable`
implementation over a borrow, rather than a rule tied to particular types. Consuming variants give owned elements to a
caller that gives up the list:

```metel
fun main() {
    var names: List<String> := List::new();
    names.push("ada");
    names.push("bo");
    for (name in &names) { assert(name.len() > 0); }               // name: &String, names is kept
    let lengths := names.map(|n: &String| -> i64 { n.len() });      // borrows each element
    let first := names.get(0);                                      // Option<&String>
    for (name in names) { consume(name); }                          // name: String, names is consumed
}
```

---

## Motivation

`List::get(&self, i) -> Option<T>` is native and clones the element. `map`, `filter`, `fold`, `find`, `concat` and
iteration all read through it (metel-core#2439). A shared borrow of a list therefore hands out owned copies of elements
whose type never agreed to be copied. The duplication happens in native code, where the move checker cannot see it. It
is harmless while the evaluator deep-clones every value, and becomes observable once moves are real (metel-core#277).
For an element type that is `Deinit` or linear (RFC-0089), it is unsound.

**Why not `T: Clone`.** Prototyped on metel-core#2439, a `Clone` bound on the reading methods broke eight fixtures. Two
were lists of `dyn` objects, which are never `Clone`, so such a list could no longer be read at all.

**Why not a loop rule for `List`.** RFC-0287 proposed binding a `List` loop element as a borrowed view, as a `[T]`
loop already is. It was dropped: it special-cases one type, leaves user collections out, and keeps the runtime copy.
The fix belongs in `Iterable`.

---

## Proposal

### 1. Iteration through `Iterable`

Whether a loop borrows or consumes is decided by the `Iterable` implementation the loop uses, not by the type's name:

| Loop | Implementation | Binding | The list afterwards |
|---|---|---|---|
| `for x in &list` | `&List<T>: Iterable<&T>` | `&T` | kept |
| `for x in &var list` | `&var List<T>: Iterable<&var T>` | `&var T` | kept |
| `for x in list` | `List<T>: Iterable<T>` | `T`, moved out | consumed |

A borrowing implementation keeps a cursor that holds a borrow of the list. That is a stored borrow, so it needs
RFC-0122. A user collection gets the same choice by implementing the same aspect.

`[T]` and `[T; N]` keep their behaviour. A `[T]` loop binding remains a view element
(`spec.expressions.control-flow.for-in`). Whether that becomes `[T]: Iterable<&T>` is open question 2.

### 2. Borrowed access

| Method | Today | Proposed |
|---|---|---|
| `get(&self, i: i64)` | `Option<T>` | `Option<&T>` |
| `find(&self, pred)` | `pred: fun(T): boolean`, returns `Option<T>` | `pred: fun(&T): boolean`, returns `Option<&T>` |

The returned borrow is a borrow of the list's element. It must not outlive the list, or survive a mutation of it: a
`push` may move the backing storage.

### 3. Borrowed transforms

| Method | Proposed |
|---|---|
| `map<U>(&self, f: fun(&T): U) -> List<U>` | `f` borrows each element for its call |
| `fold<A>(&self, init: A, f: fun(A, &T): A) -> A` | the same |
| `filter(&self, pred: fun(&T): boolean) -> List<T>` | only where `T: Clone`: the kept elements are cloned, explicitly |
| `concat(&self, other: &List<T>) -> List<T>` | only where `T: Clone` |

A closure's parameter borrow lasts for the call. A closure must not keep it after the call, for example by storing it
in a capture. That is the capture-escape check (metel-core#1354).

### 4. Consuming variants

| Method | Meaning |
|---|---|
| `into_map<U>(self, f: fun(T): U) -> List<U>` | each element is moved into `f` |
| `into_filter(self, pred: fun(&T): boolean) -> List<T>` | the kept elements are moved, not cloned |
| `append(&var self, other: List<T>)` | moves `other`'s elements onto the end of `self` |

Owned iteration is `for x in list` (section 1).

### 5. `as_slice`

`as_slice(&self) -> [T]` keeps its signature, because `[T]` is already a non-owning view (`spec.types.arrays`). Its
native implementation must stop copying the elements.

---

## Specification changes

- `runtime.md`, `Iterable<T>`: the three `List` implementations of section 1, replacing "lists implement
  `Iterable<T>`".
- `runtime.md`, the `List<T>` table: the signatures of sections 2 to 5.
- `expressions/control-flow/for-loops.md`: a loop over a borrow uses the borrowing implementation.

---

## Compatibility

All three changes are source-breaking, and the implementation carries a migration of the corpus.

- **Loops.** `for x in list` consumes the list. A loop that reads the list afterwards becomes `for x in &list`.
- **Closures.** Every closure passed to `map`, `fold`, `filter` or `find` takes `&T` instead of `T`. For a `Copy` element
  the closure reads `*x` where it read `x` (open question 3).
- **Results and bounds.** `get` and `find` return borrows. `filter` and `concat` over an element type that is not
  `Clone` become unavailable; such code moves to `into_filter` and `append`.

---

## Dependencies

- **RFC-0122** (draft): sections 1 and 2, stored and returned borrows.
- **metel-core#1354**: section 3, the capture-escape check.
- **metel-core#2448**: a native method called through a borrow of an element fails at run time today.
- **metel-core#2449**: a loop over a type parameter bounded by `Iterable` does not type-check today.
- **metel-core#277**: once moves are real, the remaining copies become observable; this RFC removes them.
- **RFC-0089, RFC-0194**: linear element types are read only by borrow, and consumed only through section 4 or an owned
  loop.

---

## Alternatives considered

1. **`T: Clone` on every reading method.** Rejected: lists of `dyn` objects become unreadable (Motivation).
2. **A loop rule for `List` (RFC-0287).** Dropped by the language owner: it special-cases one type (Motivation).
3. **Owned reads for `Copy` elements and borrowed reads otherwise.** Needs two signatures per method, chosen by whether
   `T` is `Copy`, and overloading was removed from the language.
4. **Consuming variants only.** Forces the owner to give up the list to read it.

---

## Open questions

1. **Order.** Section 4 needs no borrow checking. Should it be split out and land first, or wait with the rest?
2. **`[T]`.** Should a `[T]` loop become `[T]: Iterable<&T>`, so that no type has a loop rule of its own?
3. **`Copy` elements.** Should a closure written `|x: i64|` be accepted where `fun(&i64): U` is expected, reading
   through the borrow, so that lists of numbers keep their current spelling?
4. **Cloning helpers.** Should the copying behaviour remain available under explicit names (`map_cloned`, `get_cloned`)
   for `T: Clone`?

---

## Decision

**Outcome:** *(pending)*
