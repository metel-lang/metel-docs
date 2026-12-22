---
id: rfc-0302
title: "Binding Modes"
date: '2026-12-22'
status: draft
bucket: core
---

> **Opened 2026-12-22 (language owner, Memory model settlement).** The review of metel-docs#940 found that RFC-0122
> section 1 makes pattern positions borrow places, while no RFC says how an array or slice pattern binds references.
> The owner chose one rule for every pattern over extending RFC-0144's statement forms. This RFC replaces RFC-0144 and
> section 1.4 of RFC-0108.

## Summary

A pattern matched through a reference binds by reference. When the value a pattern is matched against has type `&T` or
`&var T`, every binding inside it is a `&` or `&var` reference to the position it matches, in every pattern kind (struct,
tuple, enum variant, record, array, slice) and wherever a pattern appears: `match`, and `let`, which this RFC lets take
any irrefutable pattern. A slice
pattern's `..rest` binds a slice reference. The positions a pattern names are separate places for the borrow checker, so
one pattern splits a reference into disjoint parts.

```metel
fun rebalance(h: &var Handle) {
    let Handle { tickets, bars, .. } := h;        // tickets: &var Tickets, bars: &var List<Bar>; disjoint
    tickets.redeem();
    bars.push(Bar::default());
}

var pair := [Point(x = 0), Point(x = 0)];
let [a, b] := &var pair;                          // a, b: &var Point
swap_x(a, b);

fun bump_first(items: &var [Point]) {
    match (items) {
        [first, ..rest] => { first.x += 1; rest.sort(); }    // first: &var Point, rest: &var [Point]
        [] => {}
    }
}
```

---

## Motivation

- **Bindings through a reference copy today.** RFC-0108 section 1.4 peels the reference and copies what each binding
  matches (`spec.expressions.pattern-matching.matching-through-a-reference.dynamics-2`), so only `Copy` positions can be
  bound, and a binding under `&var` is a copy: `match (p) { Point { x, .. } => x = 5 }` with `p: &var Point` changes a
  local, not `p.x`, and the write is silently lost.
- **Splitting a reference needs a separate form.** RFC-0144 added two statement forms, `&var .{ .a, .b } = h;` and
  `.{ .x, .y } = &point;`, for structs only. They do not work in a `match` arm, for tuples, variants, arrays or slices,
  and they are a second spelling of a pattern that already exists.
- **RFC-0122 needs it.** Section 1 makes a position named by a pattern its own place, so that `let [a, b] := &var pair;`
  gives two disjoint exclusive borrows, and an index expression stays a borrow of the whole value (decided 2026-12-22).
  That decision has no pattern rule to stand on without this RFC.

One rule covers all three: the reference's mode passes to the bindings.

---

## Proposal

### 1. The binding mode

Matching starts in **move mode**: a binding takes the value it matches, a move or a copy as today (RFC-0137 for partial
moves). Matching a value whose type is a reference, `&T` or `&var T`, against a pattern that is not a binding peels the
reference and continues in **shared mode** or **exclusive mode**:

| Matching | Mode inside |
|---|---|
| a value of type `T`, not a reference | unchanged |
| through `&T` | shared |
| through `&var T`, in move or exclusive mode | exclusive |
| through `&var T`, in shared mode | shared: a `&var` reached through a shared layer is read-only (RFC-0122 section 6) |

In shared mode a binding of a position of type `P` has type `&P`; in exclusive mode, `&var P`. Its anchor is that of the
reference that was peeled (RFC-0067), and it borrows the position it matched (section 4). A binding directly against the
whole value (`let q := p;`) is not affected: `q` is `p`, a reference, moved or copied as any value.

- **Positions that are references.** A position whose type is itself a reference is bound by reference too, as a
  `&&U` in shared mode; auto-dereference reaches through it (RFC-0067a). Matching it against a further pattern peels it
  as above.
- **Literals and constants** compare through the reference: `match (&n) { 0 => .., _ => .. }`.
- **`_` and `..`** bind nothing and borrow nothing.

### 2. Copying explicitly

There is one spelling for each intent. To copy positions out of a reference, match the dereferenced place:

```metel
let Point { x, y } := *p;          // x, y: i64, copied; each bound position must be Copy
```

Matching `*p` is matching a place of type `T` in move mode, and a non-`Copy` position cannot be moved out of a borrow
(RFC-0122 section 9), so it is an error that names the position. To bind by reference from an owned value, match a
reference to it: `let Point { x, .. } := &var pt;`. No `ref` or `ref var` binding is offered, so a binding's form never
contradicts the mode it is in (Rust 2024 forbids the mixed forms for the same reason).

### 3. Arrays and slices

An array pattern is `[p1, .., pk]`, with at most one `..` or `..rest` among its positions. Today the grammar allows
`..rest` only last and always named (`ArrayPatternBody` in `grammar.md`); section 3a widens it.

| Matched against | Pattern | Refutable | `..rest` binds |
|---|---|---|---|
| `[T; N]` | exactly `N` positions, no `..` | no | — |
| `[T; N]` | `k ≤ N` positions and a `..` | no | `[T]` in move mode; `&[T]` or `&var [T]` in shared or exclusive mode |
| `[T; N]` | more positions than `N` allows | compile-time error, extending `spec.types.fixed-size-arrays.legality-7` | — |
| `[T]` reached through `&[T]` or `&var [T]` | any | yes: the slice may be shorter | `&[T]` or `&var [T]` |

An irrefutable pattern may be used in `let`; a refutable one only in `match`. Positions before the `..` count
from the front and positions after it from the end. `..rest` is a slice even when the array's length is known: an array
type `[T; N - k]` would need arithmetic on generic constants, and since an array converts to a slice, a later RFC can
sharpen it without breaking a program (open question 2).

### 3a. Grammar

Two changes to `grammar.md`:

```text
LetPatternDeclaration → ( "let" "var" | "let" | "var" ) Pattern ":=" Expression ";"     // replaces RecordPatternDeclaration
ArrayPatternBody      → ( ArrayItem ( "," ArrayItem )* ","? )?
ArrayItem             → Pattern | ".." IDENTIFIER?                                   // at most one rest item
```

- **`let` takes any pattern**, which must be irrefutable for the matched type (a struct pattern, a tuple, a record, an
  exact or `..` array pattern on `[T; N]`). Today it takes only record, tuple and unit patterns
  (`spec.declarations.variables`, record-pattern bindings), and other patterns use `match`. A refutable pattern in `let`
  is an error that suggests `match`. `let var` makes every binding mutable, as today; in shared or exclusive mode it makes
  the binding reassignable, not its referent writable.
- **A rest item may stand anywhere and be unnamed.** `[first, .., last]` and `[.., last]` name back positions; `..` binds
  nothing. Two rest items in one pattern are an error.

### 4. Positions as places

The borrow checker (RFC-0122 section 1) treats each position a pattern names as a place under the matched one:

| Pattern position | Place |
|---|---|
| a struct field, a tuple position | the field, as today |
| a field of an enum variant | that field of the payload, for the matched variant |
| array or slice position `i` before the `..` | front position `i` |
| position `j` after the `..` | position `j` counted from the end |
| `..rest` | the sub-slice from the first position after the front ones to the last before the back ones |

- **Disjoint by construction.** The positions of one pattern do not overlap: the arm is entered only when the length
  is at least the number of positions named, so a front and a back position are never the same element.
- **The source stays borrowed in part.** While a binding is live, an access through the matched reference that overlaps
  its place conflicts (RFC-0122 sections 3 and 4). A place the pattern does not bind stays usable through the source:
  with `let Handle { tickets, .. } := h;` live, `h.bars` is usable. An index expression on the source is the whole value
  (RFC-0122 section 1), so `pair[1]` conflicts with a live `b`.
- **A variant cannot change under its bindings.** A binding into an enum's payload borrows that field, which overlaps
  the enum value, so assigning the enum through the source while the binding is live conflicts.

### 5. Moves

Move mode is unchanged: a by-value pattern on an owned value moves or copies what it binds, partial moves of fields
narrow the value (RFC-0137), and a by-value array pattern consumes the whole array, as destructuring a tuple does; no
per-index moved state is added (RFC-0122 section 1). A binding in shared or exclusive mode never moves.

### 6. Migration

A program that binds a `Copy` position through a reference changes: the binding is now `&P` instead of `P`. Reading it
through a selector is unchanged (auto-dereference); passing it where a `P` is expected, and arithmetic, need `*x`, unless
the operator has an implementation for references (open question 1). Under `&var`, a write to the binding now writes
the matched position, which is what the program meant.

The change ships as the borrow stages do (RFC-0122 section 10): first a warning on every binding whose type would
change, with a fix-it (`*x` at its uses, or `*p` as the scrutinee where all bound positions are `Copy`), then the new rule
behind a flag, then by default in its own release.

### 7. Stages

A binding by reference is a block-scoped local reference, which B0 allows (RFC-0067 section 10). At B0 the bindings are
not checked for conflicts; at B1 the places of section 4 are, within the body; at B2 a binding may be returned or stored
where its anchor allows.

---

## Prior art

- **Rust's default binding modes** (RFC 2005, "match ergonomics"): matching through a reference switches the default to
  `ref` or `ref mut`. This RFC takes the rule and leaves out the explicit `ref` and `mut` binding modifiers, which Rust
  2024 forbids under a default mode because they interacted badly with it. Rust's slice patterns, its MIR places
  `ConstantIndex { from_end }` and `Subslice`, and its refutability of slice patterns are section 3 and 4.
- **Swift** and **C#** bind by value in patterns; neither splits a reference with a pattern.
- **OCaml** and **Haskell** have no references in patterns; a value is shared, not borrowed.

---

## Interactions

- **RFC-0108.** Its section 1.4 (bindings copy) is replaced by section 1; peeling stays its rule.
- **RFC-0144.** Superseded: its struct split is `let Handle { a, b, .. } := h;`, and its shared form `let Point { x, y }
  := &point;`. Its narrowing of the source's residual type (RFC-0137) is not needed: the source is borrowed in part
  (section 4), not narrowed.
- **RFC-0122.** Section 1's pattern positions are section 4 here; section 9's ban on moving out of a borrow is why
  section 2 requires `Copy`.
- **RFC-0067.** A binding takes the peeled reference's anchor.
- **RFC-0137.** Partial moves in move mode.
- **RFC-0053, RFC-0124, RFC-0126.** Arrays, slices and `T[]` views are matched by section 3.

---

## Alternatives considered

1. **Extend RFC-0144's statement forms to arrays and slices.** Smallest change, but a third form beside struct and
   record patterns, still unavailable in `match`. Rejected 2026-12-22.
2. **Bind by reference only for non-`Copy` positions.** No program changes meaning, but a binding's type depends on
   whether its position is `Copy`, and under `&var` a write to a copied binding is silently lost. Rejected.
3. **Explicit `ref` and `ref var` bindings** (Rust before 2018). Every binding states its mode; verbose, and two
   spellings once a default exists. Rejected.

---

## Open questions

1. **Operators on references.** Whether std implements the arithmetic and comparison aspects for `&T` where `T` has
   them, so that `x + 1` with `x: &i64` needs no `*x` (Desugaring through aspects). It shrinks the migration.
2. **`..rest` of a known-length array** as `[T; N - k]`, once generic constants support arithmetic.
3. **`&` patterns.** Whether a pattern `&x` matches a position of reference type and copies its referent, as Rust's
   does, or whether `*` on the scrutinee (section 2) suffices.
4. **`let .. else`** or `if let` for refutable patterns outside `match`; neither exists today.

---

## Decision

**Outcome:** *(pending)*
