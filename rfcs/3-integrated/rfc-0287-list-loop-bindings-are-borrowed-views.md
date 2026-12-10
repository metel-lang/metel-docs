---
id: rfc-0287
title: "List Loop Bindings Are Borrowed Views"
date: '2026-12-10'
status: integrated
bucket: core
coverage:
  "1": { spec: "spec.expressions.control-flow.for-in.legality-2" }
  "2": { spec: "spec.expressions.control-flow.for-in.legality-2" }
  "3": { kind: untestable, reason: "States what stays unchanged: a user-defined Iterable keeps its owned binding." }
updated: '2026-12-10'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2439'
impl_status: not-started
---

> **Status — integrated (2026-12-10).** Fast-tracked by the language owner (2026-12-10); spec text for-in.legality-2

## Summary

A `for` loop over a `List<T>` binds each element as an element of a borrowed view, exactly as a loop over `[T]`
already does. The binding may be read and borrowed. A non-`Copy` element may not be consumed through it.

```metel
fun main() {
    var names: List<String> := List::new();
    names.push("ab");
    var out: List<String> := List::new();
    for (name in names) {
        let n := name.len();      // reading is allowed
        let r := &name;           // borrowing is allowed
        // out.push(name);        // error under the move check: `name` is borrowed from a `List<T>` view
    }
}
```

---

## Motivation

`List<T>: Iterable<T>` hands out each element through `List::get`, which clones it (metel-core#2439). A loop over a
list of a non-`Copy` type therefore gets an owned copy of every element, which the element type never agreed to. The
copy happens in native code, where the move checker cannot see it. It is harmless while the evaluator deep-clones
values, and becomes real once moves are (metel-core#277). For an element type that is `Deinit` or linear, it would be
unsound.

The spec already has the right rule for `[T]`: "A `[T]` loop binding denotes an element of an immutable borrowed view:
with move checking enabled, a non-`Copy` binding may be read or borrowed but not consumed." Lists are the other common
iterable, and no program in the fixture corpus consumes a list loop binding.

Reading other `List` elements by borrow (`get`, `map`, `filter`, `fold`, `find`) changes the std API and depends on
borrow checking (RFC-0122). It is left to a separate RFC; this one fixes only the loop, whose signature does not change.

---

## Proposal

### 1. The binding

A `for-in` binding over `[T]` or `List<T>`, directly or behind `&` or `&var`, denotes an element of an immutable
borrowed view. It may be read, copied when its type is `Copy`, and borrowed with `&`. Consuming a non-`Copy` binding is
an error (`T0019`) under the move check, in a generic body as in any other.

### 2. The list

The list is not consumed by the loop and stays usable after it. Each loop keeps its own cursor
(`spec.runtime.built-in-aspects.iterable-t.legality-1`, unchanged).

### 3. Other iterables

A user-defined `Iterable<T>` is unchanged: its loop binding is the owned `T` that `next` returns.

Nothing changes at run time today. The rule makes the copy unobservable, so an implementation of real moves (#277)
may yield each element in place.

---

## Specification changes

- `expressions/control-flow/for-loops.md`: the prose names `List<T>` beside `[T]`, and a new Legality Rule,
  `spec.expressions.control-flow.for-in.legality-2`, states point 1 for both.

---

## Interactions

- **metel-core#2439.** The loop part of the fix; borrowed `get` and closures, and consuming variants, stay there.
- **RFC-0122** (draft). Not needed: a view binding is checked like an array's.
- **metel-core#277.** Can rely on list loops never consuming an element.

---

## Alternatives considered

1. **`T: Clone` on `List<T>: Iterable<T>`.** Rejected: a list of `dyn` objects, which are never `Clone`, could not be
   iterated at all (prototyped on #2439: eight fixtures failed).
2. **Wait for borrowed iteration (`Iterable<&T>`).** Leaves the hole open until borrow checking lands, for the
   commonest use of a list.

---

## Decision

**Outcome:** *(pending)*
