---
id: rfc-0317
title: "Associated rows"
date: '2026-12-30'
status: draft
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/2630'
---

> **Status — draft (2026-12-30).** Drafted at the language owner's request, after the expressiveness and cost pass on
> RFC-0290 (metel-docs-internal `reports/rfc-0290-prior-art-2026-12-29/`). Three drafts already wait for it: RFC-0305
> (`Discard`'s destruction row), RFC-0143 (`Dealloc`'s row) and RFC-0290 (aspects over cells, and the `Diverge` that a
> read of a generic cell adds).

## Summary

An aspect may declare a **row member**, `row Effects;`, that each implementation fixes, as it fixes an associated type
(RFC-0082). The aspect's methods name it in their rows, so one aspect serves an implementation that performs nothing and
one that reads a domain, without making the first look effectful or forbidding the second.

```metel
aspect Iterator {
    type Item;
    row Effects;
    fun next(&var self) -> Option<Item> effects .{ Effects };
}

extend<T> ListIter<T>: Iterator { type Item = T; row Effects = .{}; .. }
extend<'d, T: Copy> CellIter<'d, T>: Iterator { type Item = T; row Effects = .{ Read<'d> }; .. }

fun sum<I: Iterator<Item = i64>>(it: &var I) -> i64 effects .{ I::Effects } { .. }
```

---

## Motivation

RFC-0245 section 5 fixes one row for an aspect method, and every implementation's row must be a subset of it. An aspect
meant for both pure and stateful implementations then has two bad choices:

- **A narrow row.** `fun next(&var self) -> Option<Item> effects .{}` cannot be implemented by an iterator over the
  content of a `Cell<'d, List<T>>` (RFC-0290), whose `next` performs `Read<'d>`.
- **A wide row.** With no declared row the method has the top row of markers and no operations (RFC-0245 rule 4a), so
  it cannot read a domain either, and a bounded context cannot call it at all. A row that names every effect any
  implementation might have makes every pure iterator look effectful to its callers.

Java's checked exceptions show where this ends: programmers declared `throws Exception`, and no `java.util.function`
interface declares a checked exception. Flix hit the same wall with regions. It could not implement `Foldable` for
`MutList[a, r]`, because the effect differed per instance. Its fix, associated effects, touched 11 standard type classes
and enabled 28 new instances (Lutze and Madsen, "Associated Effects", PLDI 2024).

A row parameter on the aspect, `aspect Iterator<..E>`, works but makes every user name `E`, and two implementations
for one type with different rows become two aspects. A row decided by the implementation is the associated-type pattern
applied to rows. Metel already has that pattern for types (RFC-0082) and for nothing else.

Three drafts need it:

1. **RFC-0305**: `Discard`'s destruction row, `T::Effects`, computed by the compiler, with no `drops` keyword.
2. **RFC-0143**: `dealloc`'s row as a row member of `Dealloc`.
3. **RFC-0290**: aspects implemented over cells. It also needs a way to resolve, where `T` is known, whether reading a
   `Cell<'d, T>` adds `Diverge` (RFC-0290 section 2, *Reading may diverge*).

---

## Proposal

### 1. Declaring a row member

`row Name;` inside an aspect declares a row member. It may carry a bound, as a row parameter may (RFC-0245 section 4):
`row Effects: !{ .Private };`. It is a row of effect entries, never a record row.

### 2. Using it

Inside the aspect, the member is used bare in a row, as a row binder is (RFC-0208): `effects .{ Effects, .Log }`.
Outside, it is projected from a type: `T::Effects`. In a row it stands for its entries, and a row is a set, so an entry
written beside it and also in it is one entry (RFC-0245 rule 9).

### 3. Fixing it

Each implementation fixes the member with `row Effects = .{ .. };`. RFC-0245 section 5's rule becomes: an
implementation's method row must be a subset of the aspect's declared row **with the members substituted**. An
implementation that fixes `Effects = .{}` has methods that perform nothing.

### 4. Projection and bindings

They follow RFC-0082's rules for associated types:

- On a concrete type, `ListIter<T>::Effects` reduces to the fixed row.
- On a bounded parameter, `I::Effects` stays abstract. It is a row variable for every purpose of rows: unions, widening,
  negative bounds. RFC-0290 section 3, rule 3 checks a negative bound against it again where `I` is instantiated.
- A bound may bind it: `I: Iterator<Effects = .{}>` (performs nothing) or `I: Iterator<Effects = E>` with a row binder
  `E` (passed on).

### 5. Variance

An associated row is invariant, as an aspect's row parameter is (RFC-0067 open question 3, decided 2026-12-22). A
`Dyn<Iterator<Item = T, Effects = .{}>>` does not convert to one with a wider row.

### 6. Aspect objects

`Dyn<Iterator<Item = T, Effects = E>>` binds the member. A `Dyn` that leaves it unbound has the top row of markers and no
operations, as a function type with no row in a field does (RFC-0245 rule 6). Its methods may then be called only where
that row is allowed.

### 7. Rows computed by the compiler

A lang-item aspect may say that the compiler computes its row member structurally for every type, as it computes the
aspect itself. An implementation may not fix such a member by hand. Two uses are planned:

- **`Discard::Effects`** (RFC-0305): the destruction row of a type.
- **RFC-0290's knot condition**: whether a `Cell<'d, T>`'s content may hold a callable or object whose row reaches `'d`,
  a row with `.Private` counting as reaching the brands a private domain's entry may have opened. An operation on the
  cell that gives out its content or a reference to it performs it.
  It resolves to `.{ Diverge }` or `.{}` once `T` is known, and stays abstract in generic code, where a bound fixes it.
  It needs a row member that takes the brand, `row Knot<'d>;`. That is a generic associated row, the row counterpart
  of RFC-0316.

---

## Interactions

- **RFC-0082** (associated types): same declaration, projection and binding rules, extended to a member of kind row.
- **RFC-0245**: section 5's subset rule gains member substitution; rule 9 (rows are sets) covers projections.
- **RFC-0208**: a member is used bare in a row, as a row binder is.
- **RFC-0274** (`Dyn`): bindings in an aspect object, and the unbound default.
- **RFC-0316** (generic associated types): a row member with parameters, `row Knot<'d>;`, is its row counterpart.
- **RFC-0290, RFC-0305, RFC-0143**: the three users listed in Motivation.

---

## Alternatives considered

| Option | Why not |
|---|---|
| A row parameter on the aspect, `aspect Iterator<..E>` | Every bound and object names `E`; two implementations for one type with different rows become two aspects |
| A fixed wide row on each method | Every pure implementation looks effectful (Java's `throws Exception`) |
| An inferred row per implementation, with no declaration | A caller bounded by the aspect could not name the row, and a `pub` API would change when an implementation's body does (RFC-0245 rule 4) |
| A special keyword per use (`drops`, RFC-0305) | One spelling per use, where one general member serves all three |

---

## Prior art

| Language | Feature | What it shows |
|---|---|---|
| Flix | associated effects (Lutze and Madsen, PLDI 2024) | the same design; 11 type classes changed, 28 new instances |
| Rust | associated types; the effect-generics and keyword-generics work | the associated-type pattern; no shipped effect member |
| Java | checked exceptions on functional interfaces | what a fixed row on an interface method leads to |

---

## Open questions

1. Does a row member get a default, `row Effects = .{};`, as an associated type may, and does an implementation that
   omits it take the default?
2. Is a generic associated row, `row Knot<'d>;`, part of this RFC or of RFC-0316?
3. Is the keyword `row`, or is a member declared with `type Effects: Row;` as a type of kind row (RFC-0237's kinds)?

---

## Decision

**Outcome:** *(pending)*
