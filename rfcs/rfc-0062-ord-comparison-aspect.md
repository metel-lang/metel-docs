---
id: rfc-0062
title: "Ord Comparison Aspect"
date: '2026-06-11'
status: under-review
updated: '2026-12-15'
bucket: addition
tracking: 'https://github.com/metel-lang/metel-core/issues/2460'
---

> **Reduced to ordering (2026-12-04).** The first version also proposed `Eq`. RFC-0168 owns equality (`PartialEq`, `Eq` and the
> equality operators) and left ordering to this RFC. The survey of 2026-07-21 that led to the split is in the git history.

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)

## Summary

Add an `Ord` aspect for total orders and an `Ordering` enum to `std::core`, so that generic code can sort, compare and take a
minimum. Today `<`, `<=`, `>` and `>=` are built into the language for some primitive types, and no bound lets a generic
function use them.

---

## Motivation

- `min`, `max` and `clamp` over any ordered type need a bound. One function per type is no alternative, because overloading is
  to be removed (metel-core#2344).
- `List<T>` needs `sort`, `min` and `max`.
- User code that orders or searches values needs the same bound.

---

## Design

### `Ordering` and `Ord`

```metel
pub enum Ordering { Less, Equal, Greater }

pub aspect Ord: Eq {
    fun cmp(&self, other: &Self) -> Ordering;
}
```

`Ord` is a total order. It refines `Eq` (RFC-0168) through a super-aspect (RFC-0213), and `cmp` must agree with `eq`: it returns
`Equal` exactly when `eq` is true. This proposes the answer to question 4 of RFC-0168. The compiler does not check the law, as for
`Eq`.

### Standard implementations

`std::core` implements `Ord` for the integers, `boolean`, `Char` and `String`. Arrays and slices are ordered element by element
when their elements are. The bodies for primitives are native, as for `Display`.

Floats do not implement `Ord`, for the reason they do not implement `Eq`: a NaN has no place in a total order. See question 1.

### Operators

The operators stay built in at first, and `Ord` is used through bounds. For every primitive that implements `Ord`, the operators
and `cmp` must agree. Defining `<` through an aspect, as RFC-0168 does for `==`, belongs to RFC-0011.

### What it allows

```metel
pub fun min<T: Ord>(a: T, b: T) -> T {
    match (a.cmp(&b)) { Ordering::Greater => b, _ => a }
}

pub fun max<T: Ord>(a: T, b: T) -> T {
    match (a.cmp(&b)) { Ordering::Less => b, _ => a }
}

pub fun clamp<T: Ord>(x: T, low: T, high: T) -> T { min(max(x, low), high) }
```

---

## Interactions

- **RFC-0168** (equality): supplies `Eq`, which `Ord` refines. Accept it first.
- **RFC-0213** (super-aspects, implemented): the relation between the two.
- **RFC-0011** (operators): the operators over aspects.
- **RFC-0176** (`Hash`): independent. `Hash` does not imply `Ord`.
- **RFC-0238** (derivation): a derived `Ord` compares the fields in declaration order, and an enum's variants in declaration order.

---

## Open questions

1. **Floats.** `PartialOrd`, with a `cmp` that may give no answer, a separate total order on floats as a named function, or both?
2. **`sort`.** In place on `&var self`, or returning a new list?
3. **Methods of `Ordering`,** such as `reverse` and `then`.

---

## Decision

**Outcome:** *(pending)*
