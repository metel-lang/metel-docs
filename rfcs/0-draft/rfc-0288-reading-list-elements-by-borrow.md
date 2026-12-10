---
id: rfc-0288
title: "Reading List Elements by Borrow"
date: '2026-12-10'
status: draft
bucket: core
---

## Summary

`List<T>` reads its elements by borrow instead of copying them, and offers consuming variants for when the caller
wants owned elements:

```metel
fun main() {
    var names: List<String> := List::new();
    names.push("ada");
    names.push("bo");
    match (names.get(0)) { Option::Some { value } => assert(value.len() == 3), Option::None => {} }  // value: &String
    let lengths := names.map(|n: &String| -> i64 { n.len() });                                       // borrows each
    let long := names.find(|n: &String| -> boolean { n.len() > 2 });                                  // Option<&String>
    let upper := names.into_map(|n: String| -> String { n });                                         // consumes `names`
}
```

A `T: Clone` bound is not the answer: it would make a list of `dyn` objects unreadable. Borrowing works for every
element type, including `Deinit` and linear ones.

---

## Motivation

`List::get(&self, i) -> Option<T>` is native and clones the element, and `map`, `filter`, `fold`, `find`, `concat` and
iteration read through it (metel-core#2439). A shared borrow of a list therefore hands out owned copies of elements whose
type never agreed to be copied. The duplication happens in native code, where the move checker cannot see it. It is
harmless while the evaluator deep-clones every value, and becomes observable when moves are real (metel-core#277). For an
element type that is `Deinit` or linear (RFC-0089), it is unsound.

RFC-0287 already removes the copy from `for` loops. This RFC covers the rest of the API.

**Why not `T: Clone`.** Prototyped on metel-core#2439, a `Clone` bound on the reading methods broke eight fixtures. Two
were lists of `dyn` objects, which are never `Clone`, so a list of them could no longer be read at all. Others were
generic code over `List<U>` and std's own `EnvVar`.

---

## Proposal

### 1. Borrowed access

| Method | Today | Proposed |
|---|---|---|
| `get(&self, i: i64)` | `Option<T>` | `Option<&T>` |
| `find(&self, pred)` | `pred: fun(T): boolean`, returns `Option<T>` | `pred: fun(&T): boolean`, returns `Option<&T>` |

The returned borrow is a borrow of `self`'s element. It must not outlive the list or survive a mutation of it: a `push`
may move the backing storage. That is the rule of borrow checking (RFC-0122), and these two methods change only once
it is enforced.

### 2. Borrowed transforms

| Method | Proposed |
|---|---|
| `map<U>(&self, f: fun(&T): U) -> List<U>` | `f` borrows each element for its call |
| `fold<A>(&self, init: A, f: fun(A, &T): A) -> A` | the same |
| `filter(&self, pred: fun(&T): boolean) -> List<T>` | only where `T: Clone`: the kept elements are cloned, explicitly |
| `concat(&self, other: &List<T>) -> List<T>` | only where `T: Clone` |

A closure parameter's borrow lasts for the call. A closure must not keep it after the call, for example by storing it
in a capture; that is the capture-escape check (metel-core#1354). These methods may therefore change before the rest
of RFC-0122 lands, once that check is in place.

### 3. Consuming variants

| Method | Meaning |
|---|---|
| `into_iter(self) -> ListIntoIter<T>` | owned iteration: `ListIntoIter<T>: Iterable<T>` yields each element by value |
| `into_map<U>(self, f: fun(T): U) -> List<U>` | each element is moved into `f` |
| `into_filter(self, pred: fun(&T): boolean) -> List<T>` | the kept elements are moved, not cloned |
| `append(&var self, other: List<T>)` | moves `other`'s elements onto the end of `self` |

These need no borrow checking and can land first.

### 4. `as_slice`

`as_slice(&self) -> [T]` keeps its signature: `[T]` is already a non-owning borrowed view
(`spec.types.arrays`). Its native implementation must not copy the elements.

### 5. Iteration

`for x in list` binds an element of a borrowed view (RFC-0287) and does not change. `for x in list.into_iter()` gives
owned elements and consumes the list. A borrowing iterator object (`iter(&self)`, a struct holding `&List<T>`) is not
proposed: the loop already borrows, and the object would need RFC-0122 for a stored borrow.

---

## Specification changes

- `runtime.md`, the `List<T>` table: the signatures of sections 1 to 4, and the new methods of section 3.
- `runtime.md`, `Iterable<T>`: `ListIntoIter<T>` implements it.

---

## Compatibility

Every closure passed to `map`, `fold`, `filter` or `find` today takes `T`; it takes `&T` after this RFC. Every
`get` and `find` result is a borrow instead of an owned value. Both are source-breaking, and the implementation carries
a migration of the corpus. For a `Copy` element, the closure reads `*x` where it read `x` (open question 2).
`filter` and `concat` over an element type that is not `Clone` become unavailable. Such code moves to `into_filter`
and `append`.

---

## Interactions

- **RFC-0287** (integrated). Iteration; this RFC leaves it unchanged.
- **RFC-0122** (draft). Section 1 waits for it; section 2 waits for the capture-escape check (metel-core#1354).
- **RFC-0089, RFC-0194.** Linear element types are readable only by borrow, and consumable only through section 3.
- **metel-core#277.** Real moves make the remaining copies observable; this RFC removes them.
- **metel-core#2448.** A native method called through a borrow of an element fails at run time today; section 1 needs
  it fixed.

---

## Alternatives considered

1. **`T: Clone` on every reading method.** Rejected: lists of `dyn` objects become unreadable (Motivation).
2. **Keep owned reads, and copy only `Copy` elements.** Needs two signatures per method, chosen by whether `T` is `Copy`;
   overloading was removed from the language.
3. **Consuming variants only.** Forces the owner to give up the list to read it.
4. **Borrowed iterator objects (`iter()`) now.** Needs stored borrows (RFC-0122); the loop already borrows.

---

## Open questions

1. **Order.** Section 3 can land at once, section 2 after metel-core#1354, and section 1 after RFC-0122. Should the RFC
   be integrated in those parts, or as a whole?
2. **`Copy` elements.** Should a closure written `|x: i64|` be accepted where `fun(&i64): U` is expected, reading
   through the borrow, so that lists of numbers keep their current spelling?
3. **Cloning helpers.** Should the copying behaviour remain available under explicit names (`map_cloned`, `get_cloned`)
   for `T: Clone`?
4. **Names.** `into_map` and `into_filter`, or `map_into` and `drain_filter`?

---

## Decision

**Outcome:** *(pending)*
