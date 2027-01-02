---
id: rfc-0208
title: "Row-Only Generic Parameters"
date: '2026-11-02'
status: implemented
updated: '2026-12-10'
tracking: 'https://github.com/metel-lang/metel-core/issues/1789'
coverage:
  "1": { spec: "spec.types.generics.row-binders.legality-1" }
  "2": { spec: "spec.types.generics.row-binders.legality-1" }
  "4": { kind: untestable, reason: "Implementation-cost discussion, not fixture-observable behavior." }
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2167'
impl_status: implemented
---

> **Status — under review (2026-11-03).** The shared binder slice (sections 1 and 2, with today's row equations)
> is prepared for acceptance with RFC-0243, RFC-0253 and RFC-0254 in the stage "Row visibility and named records"
> (2026-11-29).

> **Status — accepted (2026-11-30).** Accepted as a cluster with RFC-0208, 0243, 0253 and 0254 for the v0.17.0 stage Row visibility and named records, after five adversarial review rounds (language owner, 2026-11-30)

> **Status — integrated (2026-11-30).** Integrated into reference/spec/ with the rest of the Row visibility cluster (RFC-0208, 0243, 0253, 0254); unimplemented parts carry Pending markers

> **Status — implemented (2026-12-10).** Implemented in v0.17.0 (Row visibility and named records); the implementation issue is closed.

## Summary

A structural bound can be written directly on a type parameter. A parameter declared with
`<..R>` instead binds a row. Use its bare name wherever a row is expected.

```metel
fun read_id<T: .{ .id: i32 }>(v: &T) -> i32 { v.id }
fun read_tail<..R>(v: .{ .id: i32, R }) -> i32 { v.id }
extend<..R> .{ R }: Display where R: Display { … }
```

## 1. Type bounds, row binders and extraction

1. In bound position, `T: .{ .id: i32 }` requires exactly the named field. Write
   `T: .{ .id: i32, .. }` to permit other fields. A value parameter typed `.{ .id: i32 }` names an exact anonymous
   record type. A borrowed row view, `&.{ … R }` or `&var .{ … R }`, accepts only an anonymous-record referent,
   so `*v`, whole-value assignment and the `.{ R }` blankets never act on a struct's memory (2026-11-29). An owned
   struct reaches an owned `.{ … }` parameter only by an explicit spread, `.{ ..s }` (RFC-0243 Settled design point
   3a; no implicit conversion); a borrowed struct goes to a bounded `&T`. The bound preserves the argument type and its brand. RFC-0243 governs
   which fields of a nominal type are eligible.
2. A parameter bound by `<..R>` denotes labelled fields. Use `R` as a record tail
   (`.{ .id: i32, R }`), as the entire row of an anonymous record (`.{ R }`), as a row
   argument (`Packet<R>`), or as a residual tail (`Handle.{ .fd, R }`). The enclosing
   residual supplies the brand. `Handle.{ .fd, R }` matches only residuals of `Handle`;
   `R` supplies their remaining fields and must exclude `.fd`. A same-shaped residual of
   another brand does not match. The empty remainder is `Handle.{ .fd }`, which a named
   view may name (RFC-0109). A value annotation `v: R` requires a type and is an error.
3. In an operand position, `..T` extracts the row of a type whose row is available.
   `where T: Clone` constrains the type itself. `where ..T: Clone` constrains every
   field in its available row. For an already-bound row, write `where R: Clone`.
   Applying extraction to a row is a kind error with the suggested replacement `R`.
4. Extraction observes the same visibility as the operation that made the row available.
   Under RFC-0243's public-row option, matching a public bound against a residual exposes
   only its present public fields. Binding a remainder cannot reveal private fields: a tail
   anchored on a nominal type binds its full remaining representation, which is opaque where
   any of it is invisible (RFC-0243 Settled design point 2).
5. RFC-0186's `<record T>` is retired by RFC-0254, in the same v0.17.0 stage as this
   binder (2026-11-28): existing declarations are rewritten to `<..R>` with `.{ R }`, or to
   `<T>` with `..T` where the brand must be kept. Row parameters are erased.
6. A row parameter may carry a structural bound at its binder or in a `where` clause.
   `<..R: .{ .id: i32, .. }>` and `<..R> ... where R: .{ .id: i32, .. }` impose
   the same requirement. A closed bound is exact and `..` allows additional fields. A row
   binder takes every row-bound form of `spec.types.generics.row-bounds`, including
   absence bounds (`<..R: !{ .token }>`) and negative entries (`.{ !.secret, .. }`). A
   bound's right-hand side is a shape, written `.{ … }`, not a type.
7. `..{ .id: i32, .name: String }` is a row literal, usable where a row is expected,
   including as an explicit row argument, `f::<..{ .id: i32 }>(value)`. A row literal
   without a tail denotes exactly its listed fields. An open row literal may include a
   bound row, as in `..{ .id: i32, R }`, when `.id` is provably absent from `R`; duplicate
   or not-provably-disjoint labels are rejected. `.{ .id: i32 }` names an anonymous record
   type. `..T` extracts the available row of a type, while `R` uses an already-bound row.
   Explicit row arguments (`f::<..{ .id: i32 }>`) are outside the shared slice: RFC-0192 is
   written around the retired `record R` and still rejects splice arguments, so a rewrite of
   it owns them. Today they are rejected on row-parameter functions, and no migration needs
   them.
8. **Row equations carry over unchanged (2026-11-29).** Today's equations (RFC-0121,
   `spec.types.generics.open-rows.legality-2`) are part of the slice, respelled for the
   binder: `fun strip<..R, ..Rest>(d: .{ R }) -> .{ Rest } where R = ..{ .token: String, Rest }`.
   That keeps every current `<record R>` use expressible after RFC-0254's cutover, including
   several equations on one row and a method-level equation on an impl's row. An equation
   whose row ends in an anonymous tail (`where R = .{ .auth: String, .. }`) is respelled as
   the equivalent bound, `where R: .{ .auth: String, .. }`
   (`spec.types.generics.open-rows.legality-2`). An equation establishes its own tail's
   disjointness: in `R = ..{ .token: String, Rest }`, `Rest` lacks `.token` by definition,
   so rule 7's provable-absence condition holds for it. An opaque anchored tail
   (RFC-0243 Settled design point 2) takes no equation; outside its module the direct
   spelling, naming a private field, is rejected too, by visibility. New equation
   solving, and inference across generic boundaries beyond today's rule, is a non-goal of
   this RFC.
9. **Kind errors, one rule.** A row where a type is expected (`v: R`, `List<R>`, `-> R`)
   suggests `.{ R }`; a type where a row is expected (`.{ T }`, `Packet<T>` for a row
   parameter) suggests `..T`; extraction of a row (`..R`) suggests `R`.

RFC-0254 retires `record T` and makes `..T` available for every type; both land with this
binder's shared slice in the stage "Row visibility and named records" (2026-11-28). The slice is
sections 1 and 2 of this RFC, row equations included (rule 8).
References here to `record T` describe the language before that stage.

## Enum interaction

RFC-0210 is under review alongside this RFC. `<..R>` here binds one ordinary field-row
kind; it does not automatically bind an enum's variant inventory. RFC-0254's current
direction gives an enclosing enum an empty ordinary extracted row. How variant types,
variant inventories and their binders or extraction are expressed remains open in
RFC-0210. In particular, `..E` cannot simultaneously extract the empty field row and
an inventory of variants. A future generalization must specify member kinds and bounds
and reconcile this syntax; no such generalization is adopted here.

## 2. Numeric rows and variadics

`<..R>` binds one row kind, including rows with numeric labels. RFC-0151 is implemented:
tuples are numeric-label anonymous records. There is no separate tuple-pack kind to
disambiguate. RFC-0125's remaining positional row operations, including renumbering,
and RFC-0247's variadic call parameters are separate questions. A tuple-shaped use of
the row binder does not by itself specify a positional splice or renumbering operation.

The stage "Row visibility and named records" owns the shared binder slice (language owner,
2026-11-28; metel-core#1789, #2167), because RFC-0254 replaces `<record T>` with it. The
slice covers binding and inferring a row, forming `.{ R }` from it, and checking field-wise
bounds such as `where R: Display`, together with today's row equations (rule 8). Function
types (variadic parameters, RFC-0247) and Effect rows and markers use the same binder and come
after that stage. None of them needs new equation solving.

## 3. Alternatives considered

Earlier drafts required `..R` at every row use. That made extracting a row from a
type and referring to fields already bound as a row look identical. Restoring the
`row` keyword would also duplicate the proposed binder.

## 4. Costs

Parsing and kind checking must recognize bare tails and distinguish a bare row in
`where R: A` from a type parameter constrained by the same aspect. Diagnostics need
the declaration of the parameter to suggest the correct spelling.

## Relationship to existing RFCs

- **RFC-0186** — amended: `record R` is retired by RFC-0254 in the same stage, and this
  binder is its replacement for row uses.
- **RFC-0121 / RFC-0123** — open rows and field-wise constraints, the origin of `..R` and
  `where ..R: A`.
- **RFC-0125** — positional operations over numeric rows.
- **RFC-0151** — implemented tuples as numeric-label rows; no separate tuple-pack kind.
- **RFC-0247** — proposed variadic call parameters collect arguments into a row.
- **RFC-0137 / RFC-0146** — branded rows and row-polymorphic self-views, the places a residual
  tail appears.
- **RFC-0192** — turbofish for record parameters; its argument rule for a row parameter is an
  open question below.
- **RFC-0210 / RFC-0254** — enum variant inventories are distinct from the ordinary
  field row in the current direction; enum extraction and variant types need joint review.
- **RFC-0209** — superseded; nominal row-template derivation is deferred.

## Open questions

1. **Resolved (language owner, 2026-11-26; scope 2026-11-29).** The row-literal spelling is
   `..{ .name: i64 }`. Explicit row arguments are outside the shared slice and owned by a
   rewrite of RFC-0192 (rule 7), which today rejects splice arguments.
2. **Resolved (2026-11-29): row equations.** The left operand is the bound row `R` and a
   literal row on the right is written `..{ .token: Token }`; an open literal may use a
   provably disjoint row tail, `..{ .token: Token, Rest }` (language owner, 2026-11-25).
   Today's equation semantics carry into the slice unchanged (rule 8). New solving and
   inference across generic boundaries are a non-goal of this RFC, not an open question.
3. *(Pruned, PROCESS.md's "prune harder" rule, 2026-11-26.)* A lint or rewrite for
   `record R` parameters used only as `..R` is a tooling convenience, not a design
   question blocking acceptance.
4. **Row bounds at the binder or in `where`:** both are allowed with the same meaning
   (language owner, 2026-11-25).
5. **Tuple packs:** resolved. RFC-0151's numeric rows use the same row kind (language
   owner, 2026-11-25); positional operations remain with RFC-0125.
6. **Residual tails:** `Handle.{ .fd, R }` preserves `Handle`'s brand and requires a
   disjoint remainder (language owner, 2026-11-25); what `R` binds, and that an opaque `R` takes
   no `where` clause or explicit row argument, is RFC-0243 Settled design point 2. The rewrite
   of RFC-0192 that will own explicit row arguments inherits that restriction. RFC-0146's separate `Self.R` receiver form is respelled `Self.{ .fd, R }` when
   it is integrated.

---

## Decision

**Outcome:** Accepted (language owner, 2026-11-30), as the shared binder slice: `<..R>` binding and inference,
bare `R` in row positions, `.{ R }`, field-wise and structural bounds (every row-bound form), row literals, today's
row equations respelled (rule 8), one kind-error rule (rule 9), and borrowed row views of anonymous records only.
Explicit row arguments are left to a rewrite of RFC-0192; new equation solving is a non-goal. The stage "Row
visibility and named records" delivers it (metel-core#1789, #2167); Function types and Effect rows and markers use
it. Accepted together with the rest of the cluster (RFC-0208, RFC-0243, RFC-0253, RFC-0254) for the v0.17.0 stage "Row visibility and named records", after five adversarial review rounds (metel-docs#776). Integration into `reference/spec/` and implementation are the stage's remaining work.
