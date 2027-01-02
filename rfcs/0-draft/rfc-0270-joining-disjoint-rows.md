---
id: rfc-0270
title: "Joining Disjoint Rows"
date: '2026-12-03'
status: draft
bucket: extended
---

> **Status — draft (2026-12-03).** Opened while discussing how RFC-0265 could carry default arguments without a computed
> record type. Not reviewed.

## Summary

Allow two row parameters to be joined into one row when they are provably disjoint, and one row to be named as the join
of two by an equation. Syntax in this RFC is provisional.

---

## Motivation

A row can be extended today by labels that are written out, and an equation can name the labels removed from a row and
the remainder (RFC-0121, RFC-0208 rule 8):

```metel
fun strip<..R, ..Rest>(d: .{ R }) -> .{ Rest } where R = ..{ .token: String, Rest } { .. }
```

Two row parameters cannot be combined. A signature therefore cannot say that one argument row is made of two others.
RFC-0265 needs that for a callable with defaults, whose full argument row is its required slots and its defaultable
slots, and whose defaultable slots divide at each call into those supplied and those omitted. A generic merge of two
records, and an adapter that moves some fields from one parameter to another, need it too.

The missing fact is already recorded. GAP-TYPES-008: a record literal takes one spread, because bounds can state that a
row lacks a label but not that two rows share none. It suggests a bound such as `R # S` and says it needs an RFC of its
own, which this is meant to be. RFC-0319 section 2 (formerly RFC-0252 section 3) and RFC-0255 name that notation as a candidate without adopting it,
and the draft post `blog/rows-next-2026-10-15.md` sketches `where A # B`, after Ur/Web's `[r1 ~ r2]`.

---

## Proposal

### 1. Disjointness

Two rows are disjoint when no label can occur in both. For row parameters this must be proved: from a bound, from an
equation that joins them, or from the concrete rows at an instantiation. The absence bounds of
`spec.types.generics.row-bounds` name labels. A constraint between two row parameters is new. It is written here
`where A # B`, the candidate notation, and is symmetric. A bound such as `A: !B` is not used: the right-hand side of a
row bound is a shape, not a row parameter (RFC-0208 rule 6).

### 2. Joining

`.{ A, B }` is the record type with the fields of `A` and of `B`, and `..{ A, B }` is the row. Written labels may be
added: `..{ .id: i64, A, B }`. Every pair of parts must be disjoint, or the join is rejected with the diagnostic a
possibly present label produces today (`T0012`). Joining is commutative and associative.

A join renumbers nothing. Two rows that both hold `.0` are not disjoint (RFC-0125 owns positional renumbering).

A record value of a joined type is built from the two parts:

```metel
fun merge<..A, ..B>(a: .{ A }, b: .{ B }) -> .{ A, B } where A # B { .{ ..a, ..b } }
```

This needs a record literal with two spreads, which is accepted only for rows proved disjoint. Today a literal accepts
one.

### 3. Equations

`where R = ..{ A, B }` states that `R` is the join of `A` and `B`, and so that they are disjoint.

An equation is solved only when at most one of its row variables is unknown. Known `A` and `B` give `R`. Known `R` and
`A` give `B`, and fail if `A` is not contained in `R`. With two unknowns nothing is chosen; if other constraints do not
settle one of them, the result is `T0002`.

Inside a generic body, rows are compared by their parts: two joins are equal when they hold the same row variables and
the same written fields. No other decomposition is searched for.

### 4. Splitting a value

Given `v: .{ A, B }`, a program needs to obtain the two parts as `.{ A }` and `.{ B }`. A rest pattern removes written
labels only, so splitting along row parameters needs a form of its own. See open question 2.

Each field goes to exactly one part, so ownership is divided without copying. A joined record is `Copy` when both parts
are, and carries every obligation of either part.

### 5. At run time

Rows are erased from types (RFC-0208). Building or splitting a join over abstract rows needs to know which labels belong
to which part. An implementation may carry that as evidence passed with the call. A function or method that is generic
only over rows can then have a single run-time entry for all instantiations, which an existential package would need in
order to keep such a method (RFC-0274).

---

## Interactions

- **RFC-0121** (implemented), **RFC-0180** (implemented), **RFC-0208** and **RFC-0243** (integrated). Their rows,
  literal rows, binders and bounds are unchanged. This extends what one row may be built from.
- **RFC-0125** (under review). Concatenation that renumbers positions stays there.
- **RFC-0067, RFC-0290, RFC-0245** (2026-12-23). `#` is also the planned bound for anchors, read as sets of loans and
  opened anchors (RFC-0067 section 8): `'d # 'e` says two brands are distinct (metel-core#2576). Row disjointness over
  entries of a brand-indexed interface comes down to it, `..{ Mutate<'a> } # ..{ Mutate<'b> }` when `'a # 'b`. Effect
  rows are sets and merge an overlap (RFC-0245 rule 9), so there `#` only proves entries distinct; it never makes a
  join legal.
- **RFC-0255** and **RFC-0256** (under review). Row sections and argument expansion stay exact; a general join is not
  assumed by them.
- **GAP-TYPES-008** and **RFC-0178** (implemented). Sections 1 and 2 would close the gap: two spreads in one literal for
  rows proved disjoint. RFC-0191's rules for written labels are unchanged.
- **RFC-0274** (draft). Existential types that keep row-generic methods.
- **RFC-0319** (draft, split from RFC-0252). Its section 2 concerns disjoint *borrow
  footprints* of opaque projections. Disjoint labels do not by themselves prove that two places do not overlap.
- **RFC-0265** (under review). The first intended use.

---

## Non-goals

- Computing a row from another, such as wrapping every field type. That belongs to compile-time evaluation (RFC-0174).
- Overlapping or overriding merges, where one row's field replaces another's.
- Borrowing a sub-row, including two exclusive borrows of disjoint parts of one value. Disjoint labels are one fact it
  would need; the borrowing itself belongs to the reference and borrow-checking designs (RFC-0109, RFC-0122).
- Renumbering positional labels.
- Implementations whose target is a join of two row parameters, which would not determine its parts.

---

## Alternatives considered

- **Compile-time evaluation over rows.** It could express joins and computed rows, and does not exist yet.
- **A compiler-known type for each use**, such as RFC-0265's earlier completion row. A special case per feature.
- **One entry for each call shape.** Enough for trailing defaults without any row feature, but it needs several
  signatures on one value and a rule that chooses among them.

---

## Open questions

1. **Spelling.** Is `#` the notation for disjointness, and is `.{ A, B }` the join?
2. **Splitting a value** along row parameters: a pattern, a method or a library operation.
3. **Equation solving.** Is the one-unknown rule enough for the intended uses, and does it keep inference independent
   of order?
4. **Evidence at run time** in a compiled profile: its form, and its cost where the rows are known.
5. **Visibility.** How a join interacts with private fields and anchored tails (RFC-0243).

---

## Decision

**Outcome:** *(pending)*
