---
id: rfc-0011
title: "Operator Overloading Aspects"
date: '2026-05-21'
status: under-review
updated: '2026-12-15'
tracking: 'https://github.com/metel-lang/metel-core/issues/2046'
bucket: extended
---

> **Status — under review (2026-11-15).**

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)

> **Note (2026-12-28).** RFC-0124 (integrated) section 3a makes `SliceIndex<S>` as the meaning of `[]`: `a[k]` is the place
> `*k.index(&a)`, panicking where `k.get(&a)` returns `None`, for sequences and for text's ranges. This RFC's
> indexing aspect, if it keeps one, is that one; RFC-0277's proposal of a total `Index` is deferred to metel-core#2605.

## Summary

Define the set of aspects that map to built-in operators (`+`, `-`, `*`, `/`, `%`, `==`, `<`, etc.), their method signatures, and how the compiler desugars operator expressions into aspect method calls.

---

## Motivation

Currently, operators are hardcoded for primitive types. User-defined types cannot participate in arithmetic, comparison, or equality expressions. Operator overloading via aspects (Rust/Haskell style) makes user types first-class in expressions without adding new syntax.

Additive safety: this feature can be added without breaking any existing v0.x programs.

Requires: the aspect system (v0.2).

---

## Rows and tuples (inherited from RFC-0151, 2026-11-15)

The language owner moved the remainder of RFC-0151 here: `Eq`, `Ord`/`PartialOrd` and `Hash` for every row. A tuple is
the row of integer labels (RFC-0151, implemented), so the rows' comparison is the tuples' comparison, and this RFC owns
it. Measured 2026-11-15 on `develop`:

- `==`, `!=`, `<`, `<=`, `>`, `>=` accept only primitive operands (numbers, booleans, `String`, `char`); they never
  dispatch through an aspect (`LIMIT-TYPE-CONSTRUCTION-003`). A struct with `Eq` is rejected, and so is
  `(1, 2) == (1, 2)` or `(1, 2) < (1, 3)`.
- `core.mtl` declares `Eq` with a single impl, `[T]: Eq where T: Eq`; primitives have none. There is no `Ord`,
  `PartialOrd` or `Hash` aspect.

What this RFC must therefore settle for rows, beside the operator aspects themselves:

- The `Eq`, `Ord`/`PartialOrd` and `Hash` impls of every row whose field types have them, written like the row `Clone` and
  `Display` impls, comparing fields in canonical label order (integers numerically first, then identifiers), so an
  integer-labelled row compares positionally. A field type without the aspect is `T0012`.
- `==`, `<` and the rest on a tuple and on an anonymous record dispatching through those aspects.
- Where `Ord` and `Hash` come from, since neither aspect exists.

Tracked by metel-core#2031 (`Eq`) and #2044 (`Ord`, `Hash`), blocked on this RFC reaching `3-integrated`.

## Operand modes *(option proposed 2026-12-26, from RFC-0277 section 5)*

How an operator takes its operands, by value or by borrow, is a rule for every operator. Metel already needs both
modes: `a == b` on two `String`s must not move them, and RFC-0168's `eq(&self, other: &Self)` and RFC-0062's
`cmp(&self, other: &Self)` are declared borrowing, while `acc = acc + x` on a `String` should reuse `acc`'s buffer,
which needs `acc` consumed.

| Option | Rule | `a + b` on a `BigInt`, borrowing | `acc + x`, reusing `acc` |
|---|---|---|---|
| **A. By value only** (Rust) | Operands are moved; borrowing is an implementation on `&T`, called as `&a + &b` | `&a + &b`, and four implementations (`T+T`, `T+&T`, `&T+T`, `&T+&T`) | `acc + x` |
| **B. The aspect's declared mode** | Each operator aspect fixes a mode per parameter; a borrowed one borrows the operand without a written `&`, as a `&self` receiver does | only if `Add` is declared borrowing, and then no buffer is reused | — |
| **C. The implementation may borrow** | The aspect declares by value; an implementation may take a parameter by borrow, which asks less of the caller. Where the operand types are known, the operator follows the implementation's modes; in generic code (`T: Add`) it follows the aspect's and moves, and the compiler drops a moved operand an implementation only borrowed. That drop needs `Discard`: an implementation may borrow a parameter the aspect declares by value only when the parameter's type is `Discard`, which is checked at the implementation, as an exception to the rule that an implementation's parameter types match its aspect's | `a + b`, `a` still usable | `acc + x` |
| **D. Two aspects per operator** | `Add` by value and a borrowing twin, with a fixed preference | `a + b` | `acc + x` |

Proposed: **B for comparisons and C for arithmetic.** `==`, `!=`, `<`, `<=`, `>` and `>=` borrow both operands, as the
built-in `==` does today. `Add`, `Sub`, `Mul`, `Div` and `Rem` are declared by value, and an implementation may take
either operand by borrow. One principle covers both: an operator is a call whose operands follow the declared modes of
the method that implements it, as a method receiver already does; receivers and operands stay the only places a value
is borrowed without a written `&`.

The rules any choice keeps:

1. **The mode never depends on later use.** `a + b` does not move `a` only when `a` is not used afterwards; the mode
   comes from declarations, so editing later code never changes earlier code.
2. **No search over borrowed and unborrowed operand types.** Rust's proposal to borrow operator operands implicitly
   stalled on inference with a generic `Rhs`: trying both `b` and `&b` can match two implementations. Under C the
   implicit part is the chosen implementation's declared mode, after the implementation is selected by the operand
   types as written.
3. **Generic code is the stricter reading.** Under C, the same `a + b` leaves `a` usable where its type is known and
   moves it in `T: Add` code. Both are sound; the difference is visible, and the generic diagnostic says so.
4. **Compound assignment is its own aspect** (`AddAssign`, `fun add_assign(&var self, rhs: Rhs)`), since a `String`'s
   `+=` appends in place while `s = s + x` moves `s` and writes it back.

RFC-0277 states `+` on text in these terms: `String: Add<&str>` consumes and reuses, `&str: Add<&str>` borrows and
allocates, and the right operand is borrowed in both, so `s1 + s2` keeps compiling. Rule 2 selects by the types as
written, and `s2` is written as a `String`: for that to select `Add<&str>`, selection must try the operand's borrow
and its conversion through `Deref` when the operand is a value and the implementation's parameter is a reference.
RFC-0277 section 9 lists this, the `Output` type of `&str + &str`, and its mixed comparisons as requirements of the
handoff; until then RFC-0277's built-in rule stands.

---

## Open Questions

- **Aspect names**: `Add`, `Sub`, `Mul`, `Div`, `Rem` (Rust-style)? Something else?
- **Return type**: `Add` returns `Self`? Or an associated `Output` type (allows `Vec + Vec = Vec` and `Vec + &Vec = Vec`)?
- **Comparison aspects**: `Eq` (equality, `==`/`!=`) and `Comparable` / `Ord` (ordering, `<`/`<=`/`>`/`>=`) — are these unified or separate?
- **`Display` / `ToString`**: does string interpolation (RFC-0010) depend on a `Display` aspect here? If so, they need to be designed together.
- **Compound assignment** (`+=`, `-=`, etc.): separate `AddAssign` aspects or derived from `Add`? *(Proposed 2026-12-26: separate, section Operand modes, rule 4.)*
- **Operand modes**: by value, by borrow, or as the implementation declares? *(Proposed 2026-12-26: section Operand modes, B for comparisons and C for arithmetic.)*
- **Negation** (`-x`, `!x`): `Neg` and `Not` aspects?
- **Index operator** (`collection[i]`): an `Index` aspect with a method `fn index(self: *Self, i: I) -> T`? Should it panic on out-of-bounds or return `Option<T>`? This is the mechanism needed for `List<T>[i]` (RFC-0054) and future map/set types. If panicking, a separate `IndexChecked` aspect returning `Option<T>` may be warranted alongside it.
  *(Proposed 2026-12-27, from RFC-0277 section 4a:* neither. `c[i]` is a **place**, borrowed or written by the code around
  it, so it cannot return an `Option`, which is a value made at the call; and it should not panic. `Index` is therefore
  implemented only for index types whose validity is in their type: a position or index carrying the collection's
  brand (RFC-0279's `Index<'l>`), a literal on a collection whose size is known when compiling, or one a refinement or
  a contract proves. Fallible access is a method, `get(i) -> Option<&T>` and `get_var(i) -> Option<&var T>`, never
  `[]`. A deliberate panic is `.yolo()`. Applying this to arrays is RFC-0124's question.)*

---

## Decision

**Outcome:** *(pending)*  
**Target:** *(blank until accepted)*

*(Decision rationale goes here when the RFC is evaluated.)*
