---
id: rfc-index
title: "RFC Index"
type: index
last_updated: '2026-07-15'
---

# RFC Index

This file is the **curated thematic map** of the RFC corpus. It groups RFCs by design
cluster, points out meaningful cross-RFC relationships, and records non-derivable
judgment about why certain RFCs matter together.

It is **not** the authoritative source for mutable state such as counts, stage totals,
paths, or "what changed most recently." Those facts live in the generated
`REGISTRY.md`, rebuilt by `rfcs/tools/rfc.py`.

Use the two files differently:

- `REGISTRY.md`: exact state inventory, generated, trusted for counts/stages/paths.
- `INDEX.md`: curated reading map, trusted for grouping and cross-reference guidance.

Grouped by theme, not by number, because number order tells you nothing about what's
related. See `PROCESS.md` for the lifecycle rules that govern how RFCs move.

---

## ✅ RFC-0055 overlap — reconciled 2026-07-09

Found while building this index, resolved the same day: RFC-0055 ("Comptime," draft
since 2026-06-05) had gone undiscovered through this session's entire RFC-0092/0093/
0094 drafting, because no index existed to check against. Its foundational execution
model (`comptime let`, `comptime fun`'s restrictions, `comptime if`) was real and
missing from RFC-0092 — folded into RFC-0092 §0. Its recursion/allocation/error-message
open questions are now RFC-0092 Open Questions 6-8. Its aspect-inspection question
(OQ-4) is answered more precisely by RFC-0093's `#derive(Aspect)` registration. Its
`#cfg`-collapses-into-`comptime if` observation independently corroborates RFC-0095's
Open Question 4 rather than needing merging into it. RFC-0055 is now superseded
(`5-superseded/rfc-0055-comptime.md`) — kept as the first concrete proof that
`INDEX.md` and the check-before-opening-a-new-RFC rule (`PROCESS.md`) earn their keep.

---

## ✅ RFC-0083 folded into RFC-0092 — 2026-07-12

RFC-0083 (Public Value Exports, `pub let`) had reached `3-integrated` requiring `pub
let` initializers to be "constant expressions," a concept it never specified itself —
it deferred that definition to RFC-0092, while RFC-0092 only carried the connection as
a pending open question ("added 2026-07-11"). Neither RFC actually owned the
restriction it depended on. Surfaced while deciding whether to implement Codeberg issue
#539 (RFC-0083's tracking issue): implementing `pub let` as drafted would have meant
building a bespoke restricted evaluator now, then reconciling it against `comptime let`
later once RFC-0092 lands. Resolved instead by folding RFC-0083 into RFC-0092 §0a:
public value exports are `pub` applied to `comptime let`, not a parallel mechanism.
Issue #539 closed unimplemented. RFC-0083 is now superseded
(`5-superseded/rfc-0083-public-value-exports.md`); `reference/spec/modules/index.md`'s
`pub let` section (added when RFC-0083 integrated) was reverted to its pre-integration
wording ("public value exports are not supported in the current version"), since the
feature is no longer backed by a settled RFC — the mechanism now lives in draft-stage
RFC-0092 instead, gated on that RFC's own v0.5+ timeline (a real cost, noted in
RFC-0092's own Timing Recommendation).

---

## Comptime / Derive cluster (draft — the newest, least settled cluster)

All v0.5+, none implemented, none accepted. This is where the RFC-0055 overlap (above)
was found and reconciled, and where this session did most of its work.

> **Moved to under review, 2026-07-21.** RFC-0089, RFC-0090, RFC-0091 and RFC-0109 — the
> records/views substrate — were swept from draft to `1-under-review` together, along with
> the new **RFC-0113 (Context Parameters)**. This is `OBJECTIVES.md` Priority 2, the
> declared main medium-term design priority, and the blog's stated short-term commitment
> (`ToRecord`/`FromRecord` working in the interpreter). It also answers Trigger 17, which
> asked whether the next cycle would move a higher-ranked item or keep substituting
> reference/deref ergonomics work for it. The cluster is reviewed as a unit because
> RFC-0091 extends the RFC-0089/RFC-0090 floor and RFC-0109 depends on both — Trigger 6's
> 0089↔0090 dependency direction is the question review has to settle.
>
> **Restructured 2026-07-24 — Trigger 6 settled, and the cluster decomposed.** Trigger 6's
> question resolved by finding the dependency was **accidental**: RFC-0089's floor was
> rewritten from "Option B" to `ToRecord` by a same-day revision on 2026-07-09, which is
> why neither RFC ever stated it as a design position. Per-field multiplicity was always
> meant to wait until records were implemented.
>
> Consequently: **RFC-0090 is superseded by six RFCs** — RFC-0116 (Anonymous Record
> Types), RFC-0117 (Row Narrowing), RFC-0118 (Row Bounds), RFC-0119 (Record Conversions),
> RFC-0120 (Named Records), RFC-0121 (Open Rows) — re-housed by dependency depth rather
> than by topic, so the one piece that depends on nothing can be accepted and built
> independently. **RFC-0089, RFC-0091 and RFC-0109 return to `0-draft`**, deferred until
> records ship. No feature was dropped and no design decision was reversed; this is a
> re-partition.

> **Re-promoted, 2026-09-03 — the deferral condition is substantially met.** RFC-0116/
> RFC-0117/RFC-0118 are implemented/integrated and RFC-0120 is implemented; RFC-0119 (the
> `ToRecord` floor RFC-0215 §3 (split from RFC-0089) actually depends on) is still `1-under-review` but
> milestoned v0.13.1, ahead of where linear types are going. **RFC-0089 and RFC-0091**
> move back to `1-under-review`, **milestoned v0.21.1** — a third design-settlement lane
> alongside RFC-0140/RFC-0003 (implementation deferred until acceptance), not folded into
> v0.20.0's already-large, in-flight substrate milestone. Tracking: metel-core#953
> (RFC-0089), metel-core#954 (RFC-0091). Detail moved out of the "Deferred" list below
> into **Linear closures / concurrency**, where RFC-0049 and RFC-0096 also live.
>
> **RFC-0096 (Auto-Impl Aspects) promoted the same day, separately.** Not part of the
> records deferral at all — it was simply never scheduled, despite RFC-0161 and
> RFC-0080 (both v0.13.1) already depending on it (RFC-0161's own text: "Depends on
> RFC-0096 (hence v0.13.1)"). Milestoned **v0.13.1**, sooner than the linear-types
> cluster that also needs it. Tracking: metel-core#952.
>
> **The largest single consequence, after two corrections:** the records cluster has **no
> dependency on RFC-0076 (Brand Types, `draft`)**. That claim was first made when
> fiat-linearity was deferred, **withdrawn** hours later as overstated (it held only for
> by-value conversion; the by-reference mode looked likely to reinstate a brand through
> reassembly provenance), and then **restored on different grounds** when RFC-0119 dropped
> its by-reference mode outright. Tier 2 is now brand-free because it never touches a
> borrow — a structural property of what it does — rather than because a dependency
> happened to be deferred. The sequence is kept visible in RFC-0119 §5 because the first
> version was used as evidence the decomposition had simplified the design, and that
> evidence only became sound after a second, independent decision.
>
> **RFC-0116 was unaffected throughout** — no conversions, no borrows, no provenance. The
> one external dependency that is certain is RFC-0071 (`3-integrated`, 0% implemented), and
> it gates RFC-0117 onward, not RFC-0116, which is why the split is six-way rather than
> three-way.

- **RFC-0113** *(draft again 2026-12-04, was under review, opened 2026-07-21)* — Context Parameters — a value a call
  tree needs, declared on the callee and resolved *by type* from the caller's scope, with
  ambiguity always a compile error. Fills what `OBJECTIVES.md` Priority 2 calls "the largest
  unwritten hole on the allocator critical path" — the one substrate primitive with no RFC
  of any kind. Generalizes RFC-0065's four separate elision rules (§1/§1a/§1b/§2 all restate
  the same "elide only when the unique answer is determinable" invariant) and adopts its
  reverted-depth-shadowing lesson as §3.1's type-directed filtering. Also retires the
  invented `given` keyword in RFC-0076's capability-token sketch. Deliberately scoped to
  the *threading* only: allocated values stay owned/affine/move-tracked, which is the
  box+brand+borrow-checker column, untouched.

### The records cluster after the 2026-07-24 six-way split

Listed in dependency order. Each can be reviewed and accepted independently once the ones
above it are.

- **RFC-0125** *(re-scoped 2026-11-14, on the assumption that RFC-0151 is adopted)* — Variadic Generics. If tuples are numeric-label rows the driving case (`Copy`/`Send`/`Sync`/`Linear` and `Display`/`Clone` for every arity) is covered by the row impls, and the RFC shrinks to positional recursion over numeric rows (cons, uncons, append, zip, `Callable` argument lists): comptime over rows refined by a dense-integer-label predicate (the end state it works toward), plain comptime, or a built-in renumbering. Original proposal: a type-parameter pack
  (`<..Ts>`) so one impl covers tuples of every arity: `extend<..Ts> (..Ts): Copy where all
  Ts: Copy;`. Supplies the design RFC-0061 §6 deferred as "no design exists", which
  RFC-0096 §7 then inherited and #263 is now blocked on. **Bounds reuse RFC-0123's `all`
  quantifier** rather than inventing a second one — `all Ts: A` over an ordered pack is the
  same construct as `all R: A` over a row's fields, which makes RFC-0123 a likely dependency
  or a candidate for lifting the quantifier out. Proposes a **two-stage** design: packs plus
  `all` bounds first (enough for `Copy`/`Send`/`Sync`, which are marker aspects and need no
  body), deferring body-level expansion (`Display`, `Eq`, `Clone`) where C++ and Swift both
  accumulated their complexity. Records comptime (RFC-0092, Zig's answer) and per-arity
  boilerplate (Rust's answer, twelve blocks × seven aspects) as the two real competitors —
  noting Rust sustains that choice only because macros generate the copies, which Metel has
  no way to do. §1.1 analyses Rust's four drafts (EddyB, Cramertj, Fredpointzero, Bertholet)
  from the lang-team design note and draws five lessons, two of which change the design:
  head-tail recursion is **rejected** because it inherits Rust's tuple-layout blocker, and
  Bertholet's `static for` is recognised as comptime, making RFC-0092 the likely
  *implementation* of stage 2 rather than a rival to it.

- **RFC-0127** *(draft, opened 2026-08-01)* — Associated Functions on Generic Types —
  a no-receiver `fun` in an `extend` block is already declarable, checked, and callable as
  `Counter::new()` on a **non-generic** type; the same declaration on a generic type
  resolves to `T0003 unresolved path`. Opened because the gap is invisible from the design
  side: **140 call sites across 31 files** assume it (`Rc::new` ×18, `BumpAlloc::scoped`
  ×13, `List::new` ×6), and `stdlib/core.mtl` declares `List::new`/`List::from` which work
  only because `List` is a builtin seeded directly into the scheme table — so the standard
  library models an idiom user code cannot write. Cause is narrow: path resolution consults
  `method_scheme_for`, a single-scheme table generic methods are not in, ten lines above an
  enum-variant arm that already mints fresh type arguments the way this needs. The real
  work is **OQ4**, selecting among several bounded impls (RFC-0036) with no receiver to
  select on, which is why this is an RFC and not a bug report. Also carries the two
  turbofish positions (`Tok::make::<i64>` names the function's parameters,
  `Tok<i64>::make` the type's — only the first parses today) and notes `Aspect::method()`
  as out of scope but not to be foreclosed. Related but non-overlapping: RFC-0044 settles
  the three *receiver* forms and never names their absence; RFC-0114's `Construct` aspect and RFC-0100's proposed explicit/inferred
  construction forms both give construction without a *named* alternative constructor.
- **RFC-0126** *(implemented 2026-07-27, #593, split from RFC-0124)* — T[] as a Copy
  Borrowed View — extracts the one part of RFC-0124 that was already settled rather than
  leaving it waiting on RFC-0124's harder open questions. RFC-0054 (`4-implemented`) already
  declared `T[]` "the immutable/read-only array type"; this RFC takes that at face value:
  `T[]` is a non-owning, immutable, unconditionally-`Copy` view produced only by borrowing,
  and array literals retype to `[T; N]`. **Opened because #578 and #579 were blocked on
  exactly this question** — #579's move checker had no rule for `T[]` beyond "not `Copy`",
  which is why six of #267's fixture-migration corpus were stuck on nothing but this.
  Adversarial review (per PROCESS.md) checked both named attack vectors directly against
  the codebase — neither landed — and surfaced a third: literal retyping would break every
  corpus-wide call site passing an unannotated array to a `T[]`-parameterized function (92
  of them), unless `[T; N]` coerces to `T[]` implicitly. Already solved, live, by RFC-0053.
  Implementation (#593) surfaced two more real findings beyond the RFC text itself: forcing
  index-assignment to actually validate exposed a pre-existing bug where generic-struct
  field assignment discarded its type arguments and anonymous records had no arm at all
  (both fixed); and `int_01_statistics.mtl`'s bubble sort needed a real algorithm change,
  not just a retype, since an in-place sort mutating a borrowed slice is impossible once
  `T[]` is immutable and `List<T>` has no index-assignment method either — concrete evidence
  for RFC-0124's still-open "is there a mutable slice" question (Open Question 1), not just
  a theoretical one.

- **RFC-0124** *(integrated 2026-12-28, implementation metel-core#2606; accepted 2026-12-28; under review 2026-12-15 for v0.18.0, metel-core#1292; rewritten 2026-12-28; opened 2026-07-25)*
  — Sequence Types: Fixed Arrays, Slices, and the Growable List — **the storage contract.** States the roles of
  `[T; N]` (inline, fixed), `&[T]`/`&var [T]` (views), `List<T>` (owning, growable, one global-heap buffer) and
  `Box<[T]>` (owning, fixed length), their conversions (`List::from(&[T])`, `from_array`, `into_boxed_slice`,
  `into_list`) and a common set of operations: `a[i]` keeps panicking; one `get`/`get_var`
  over a `SliceIndex` aspect takes an element index or a range, for text too; `split_at_var` added; lengths are
  `u64`; `List::set` becomes `replace` on every sequence; the base of an index looks through `Deref`, so `list[i]` works; `[]` is
  `SliceIndex`'s panicking form, so text gains `&s[a..b]` (amends RFC-0277 section 4a), and a `panicking_index`
  lint (metel-core#2605) lets a program choose never to panic. Growth may move a list's elements, which borrow
  checking makes unobservable; capacity is not part of the contract. Closes GAP-TYPES-002. A total `Index` is
  deferred to metel-core#2605; `List<T, A>` is RFC-0143's.
- **RFC-0133** *(superseded 2026-12-04 by RFC-0124)* — From-Metel List: the
  Runtime-Sized Buffer Gap — can `List<T>` ever be implemented in Metel source, or is
  native/Rust backing structurally permanent? **Proposes no design, deliberately.** Records
  the five prerequisites in dependency order, and its load-bearing finding is an *absence*:
  two of the five — a runtime-sized buffer-allocation primitive in the design, and one in
  the evaluator — **have no owning RFC at all.** That is what makes this indefinite rather
  than distant: no document to wait on, no milestone that could contain it. RFC-0063 is
  routinely cited as where `List`'s buffer comes from and, checked directly, is not (single-
  value allocation only; its own §9 calls `Alloc.alloc`'s signature "undecided and
  unspecified"). Two mutually exclusive things would close it: an RFC specifying batch/
  buffer allocation, or an explicit decision that native backing is permanent rather than
  default — the latter being cheaper, legitimate, and currently unstated anywhere. Tracked
  by `metel-core#276` (retargeted from RFC-0124, and unmilestoned to match its own body).
  Its OQ1 asks the question nothing else does: whether a from-Metel `List` is actually
  *wanted*.

- **RFC-0172** *(integrated 2026-12-26, implementation metel-core#2594; accepted 2026-12-26; under review 2026-12-15 for v0.18.0, metel-core#2452; rewritten 2026-12-25, split 2026-12-26; draft 2026-10-01, extended)* — Sized and Unsized
  Kinds, and a Generalized Unsizing Coercion. `[T]` is unsized, shorthand for the lang item `Slice<T>`, and used as
  `&[T]` or `&var [T]` with its length in the pointer. `Sized` is the first default aspect: implied for type parameters
  and associated types, suppressed with `T: ~Sized`, with general rules for later default aspects. The std-only marker
  `CoerceUnsized` (`Ref`, `RefVar`) and one unsizing conversion, `P<[T; N]>` to `P<[T]>`, one pointer deep. Unsized
  places allow borrowing, indexing and range borrows, element assignment under `Discard`, and no whole reads or moves.
  On 2026-12-26 every part resting on an RFC not yet integrated moved to its owner: existentials to RFC-0274
  section 9a, `str` to RFC-0277, `Box` to RFC-0289 section 6, `RefOwn` to RFC-0301, `Array<T, N>` to RFC-0132.
- **RFC-0173** *(integrated 2026-10-03 — metel-core#1364, v0.14.0; settled in #1334; from #1320/#1323)* — Generic bodies are
  checked against their declared bounds. A declared generic parameter is opaque in its own
  body: it unifies only with itself and supports only what its bounds entail. Extends
  RFC-0040 §3 (bounds as the contract inside a body, already enforced for methods and field
  access) to unification and operators, makes RFC-0036's conditional-impl visibility rule
  true, and states that per-call re-checking (ADR-0010) is an implementation device, not
  semantics. No carve-out for a bare `F` called as a function. Open: operators, closures,
  the `radius<T>` pattern. Milestoned v0.14.0.

- **RFC-0174** *(draft again 2026-12-04, was under review 2026-10-03 — metel-core#1340, unmilestoned)* — Compile-time
  iteration over a row's fields. A `comptime for` loop over `fields(R)`, unrolled per
  instantiation, with computed field access `self.[field.name]` and a checking rule that
  checks the body once against a symbolic field assuming only what `where all R: A` grants
  (so it composes with RFC-0173). Fills the gap RFC-0123 left (the *condition* `all R: A`
  exists, the *body* cannot walk a row), is the same construct RFC-0125's stage 2 needs for a
  parameter pack, and covers a tuple if RFC-0151 makes it a numeric-label row. Does not gate
  #1337/#1338, whose near-term path is compiler-derived impls (RFC-0096). Open: loop and
  access spelling, field order, row construction (`Clone`/`Default`), moves out of `self`.

- **RFC-0175** *(draft, opened 2026-10-06; rewritten 2026-11-07)* — Label Polymorphism — a label is a
  comptime value of a built-in `Label` type, not a kind. A function or impl generic over a field name takes a
  `comptime l: Label` parameter (RFC-0132 §3.6) and uses `.[l]` in row fields, bounds and selection (`r.[l]`),
  so one `get`/`insert` helper works for any field. Owns the type, label equality, comptime-only use and
  diagnostics; spelling is RFC-0188, dotted fields RFC-0221, drain ownership RFC-0122. `field.name` in RFC-0174
  is a `Label`. Settled: field visibility is checked where a row bound is discharged (a grant entitles the
  template, not its callers); a `comptime if` that depends on a parameter checks both arms at the definition
  (RFC-0132 §5); two sibling label parameters need `where a != b`.


- **RFC-0178** *(implemented 2026-10-07 — metel-core#1399, v0.14.0)* — Row Remainder
  Construction — the value-level half of RFC-0121's removal-by-decomposition: a record
  **rest pattern** (`{ token, ..rest }`, binding the unnamed remainder as an owned record)
  and a **row spread** in record literals (`{ ..rest, .auth = a }`), so a generic body can
  take an abstract row apart and rebuild one (typestate over a row, `authenticate`/`with_token`).
  Presence and absence of labels are entailments of the declared bounds and equations
  (RFC-0173); no override, at most one spread; owned scrutinees only, with borrowed
  patterns deferred to RFC-0122. Fixed-label case that RFC-0175's label polymorphism builds on.

- **RFC-0179** *(under-review 2026-10-16, #1471; opened 2026-10-16)* — By-value open-row parameters take the whole
  record — a by-value parameter with an open row tail (`{ .x: f64, ..R }`, `Handle.{ .fd, ..R }`)
  owns the entire argument, so the unnamed fields are the callee's to move, return or drop, not
  forgotten at the call boundary. Replaces RFC-0121 §4's Copy-only by-value width-subtyping rule,
  and makes the inline spelling `{ .f: T, ..Rest }` equivalent to the row equation
  `{ ..R } where R = { .f: T, ..Rest }`. Opened from metel-core#1469/#1471; linear fields (RFC-0091) and `Drop`-impl
  brands (#949) are constraints it states and does not decide; no open questions remain.

- **RFC-0180** *(under-review 2026-10-16, #1473; opened 2026-10-16)* — Literal rows in row arguments — a row argument may
  be a literal row, `Req<..{ host: String, ..R }>`, so the return type of a row-extending
  function or method can be written (today it can only be inferred, and methods cannot infer).
  Additive grammar over RFC-0121 §5's `RowArg`; the literal converts to the row-extension form the
  checker already builds for a spread literal. Includes the closed forms (`..{}`, `..{ host: String }`) so a concrete row such as a builder's
  initial state can be named. Opened from metel-core#1473; unblocks typestate builders written as
  methods; no open questions remain.

- **RFC-0181** *(implemented 2026-11-01; #1480, #1484)* — Anonymous open rows in
  return and function types — records the decision that an open record with an anonymous tail,
  accepted since metel-core#1478 as a parameter, `let`/`var` annotation and closure parameter,
  stays unsupported (`T0032`) in a return type and a written function type: a private factory
  can omit its return type and get the exact record, a public one can write it in full, and a
  named row covers callbacks over one shape. States what an existential return or a rank-2
  function type would cost and when to reopen. No open questions remain.

- **RFC-0123** *(implemented 2026-10-05)* — Field-Wise Row Constraints — a constraint
  applying an aspect to **every field of a row** rather than to the row's type
  (`extend<row R> { ..R }: Display where all R: Display`). Opened after noticing that two
  questions the corpus tracked separately are one missing construct: RFC-0121's
  width-subtyping rule needs "every field in `R` is `Copy`", and RFC-0116 needs "every field
  in `R` is `Display`" before an anonymous record can be printed at all. **Without it no
  record can satisfy any stdlib aspect**, since they are all non-local and the orphan rule
  correctly bans per-shape impls. Depends on RFC-0121, so neither is in v0.12.0 — the gap is
  a stated limit of records as first shipped. Prior art is PureScript's `RowToList` plus
  instance induction, and Haskell `row-types`' `Forall r c`; both derive it rather than
  making it primitive, which is open question 2.

- **RFC-0122** *(integrated 2026-12-22, implementation metel-core#847; accepted 2026-12-22 for v0.18.0, metel-core#2557; rewritten 2026-12-21; was under review 2026-12-15; was draft again 2026-12-04, was under review — accepted and reverted 2026-08-01; opened 2026-07-24)* — Borrow checking over RFC-0067's anchors: shared XOR
  exclusive and a borrow does not outlive its loans. Loans per named field (a dynamic index borrows the container),
  loan-based liveness to the last use with a drop as a use, conflicts by mode with two-phase borrows, reborrows that
  suspend the original, outlives at assignments, calls, stores and returns, writes through a shared layer, closures as
  environments, `T0020` diagnostics naming two points and one binding, and the rollout B1 then B2 (B0 dropped 2026-12-23).

- **RFC-0116** *(implemented in v0.12.0, was #576)* — Anonymous Record Types — the closed `{ .x: f64 }` type-former,
  `{ .x = 1.0 }` values, `Handle.{ .fd }` projection, structural identity, and where records
  are usable (no inherent impls, no non-local aspect impls, no custom `Drop`, not an
  allocator). Also carries RFC-0090 §6's declined "records as the universal foundation"
  reframing. **Depends on nothing** — the only piece of the cluster buildable today, and
  the reason the split is six-way.
- **RFC-0137** *(integrated 2026-08-27 — merged into reference/spec/ownership/index.md and
  types.md, all as "Planned for v0.13.0"; tracked by metel-core#836)* — Nominal Types
  as Branded Rows — formalizes
  `reports/substructural-types/nominal-types-as-branded-rows.md`'s central thesis, left
  deliberately unfolded by that document's own Open Question 7 so it would not gate this
  cluster's nearer review. Proposes that **every** `struct`, not only RFC-0120's opt-in
  `record` kind, is represented as `(brand, row)`: narrowing via partial move produces a
  residual of the *same brand* (`Handle` → `Handle.{ .fd }`), and a struct's own field
  projection (RFC-0116 §4) is recognizably still that struct for impl-resolution
  purposes — closing the gap where `Self.{ .fd }`/`Handle.{ .fd }` today accepts an
  unrelated anonymous record of the same shape exactly as readily as a value actually
  derived from the struct. Keeps RFC-0116/RFC-0090's non-ambient-structural-matching
  guarantee by separating "has a row" (universal under this RFC) from "row is visible to
  structural matching" (stays exactly as opt-in as RFC-0120 already gates it — a
  restatement of the existing three tiers, not a fourth one). Supersedes RFC-0071 §7's
  blanket partial-move-with-`Drop` ban with row-bounded dispatch instead of narrowing it
  by exception. **Discharges RFC-0117 §3's own stated dependency** ("narrowing a nominal
  type… depends on nominal types carrying rows at all") and answers **RFC-0120's Open
  Question 5** ("does a narrowed named record keep its brand") for the general case. Its
  own zero-runtime-cost claim for narrowing and `Drop` dispatch rests on RFC-0071's own
  static-bookkeeping design — verified directly: move-check (`--move-check`, off by
  default) is real, tested code implementing exactly that design, so the claim holds
  against what's actually built, not just against a stated intention.
  **The 2026-08-25 revert's two gaps (widening semantics, conditional-`Drop`-over-`T`)
  are resolved as of 2026-08-27** — the widening resolution required a real correction
  mid-review: narrowing/widening only ever applies to an owned binding, never through a
  reference, since RFC-0071 §7.1 already bans moving a non-`Copy` field out through any
  reference regardless of this RFC. No longer depends on RFC-0114 for widening itself
  (RFC-0114 remains the fix for the pre-existing, RFC-0137-independent
  constructor-invariant-bypass risk). A third gap, sharper than originally framed once
  RFC-0008 moved to `2-accepted`, was also closed: coercion to `dyn Aspect` needed its
  own required-set checkpoint before erasure discards a residual's row, cross-referenced
  on RFC-0008's own side too. **All three sibling revisions its "Relationship to
  existing RFCs" commits to are complete as of 2026-08-27**: RFC-0117's nominal-type
  worked example added this session; RFC-0119's `.to_record()` addition and RFC-0120's
  three-tier table restatement were both already made 2026-08-25, confirmed by
  re-checking rather than trusted from this RFC's own earlier (wrong) "not yet done"
  notes. **Integrated 2026-08-27**: `ownership.md` gains Narrowing, Passing a residual
  to a function, Drop dispatch against a narrowed residual, and Widening subsections;
  `types.md`'s row-bound table gains a representational reframe. Every new rule is
  `blocked`-exempted against metel-core#836 — nothing here is implemented yet, only
  designed and spec-anchored. Cross-checked against RFC-0071 (`3-integrated`),
  RFC-0116/RFC-0118 (implemented), and RFC-0008 (`2-accepted`, the `dyn Aspect`
  coercion checkpoint) — no new soundness gap found.
  **§5 amended 2026-08-28** (with the matching `ownership.md` edit): the `Drop` required
  field set is *declared on the `drop` receiver type*, not inferred from the body — Open
  Question 2's 2026-08-25 fixed-point resolution is superseded as moot. Dispatch rule and
  `dyn Aspect` checkpoint unchanged. Fixed projected receiver form + rationale: RFC-0147
  (via RFC-0109, v0.18.1 — after this RFC's own representation); row-parametric
  form: RFC-0148 (via RFC-0146 → RFC-0121; RFC-0146 + RFC-0148 share v0.18.1, after RFC-0121's v0.14.0).
- **RFC-0117** *(integrated 2026-08-29 — merged into reference/spec/ownership/partial-moves/narrowing.md,
  co-origin with RFC-0137; blocked-exempt on metel-core#858 pending move-triggered
  narrowing)* — Row Narrowing — moving a field out narrows the record's type — or a
  nominal struct's, via RFC-0137's brand-preserving narrowing — to the closed 2^*N*
  subset lattice, no row variables and no unification; path-sensitive via RFC-0071's
  existing move tracking. Depends on RFC-0116 and on **RFC-0071** (`3-integrated`).
  **All three open questions resolved 2026-08-29:** OQ1/OQ2 via RFC-0137 §5's row-bounded
  `Drop` dispatch; **OQ3 by scoping this RFC to *flat* narrowing** — a record-typed field
  is moved as a unit, the residual's row never carries a narrower type for a field it
  still holds, so `R` never recurses and the bound stays 2^*N*. Nested (recursive)
  narrowing — `o.inner.a` narrowing `o.inner` in place — is split to **RFC-0150**.
- **RFC-0150** *(draft again 2026-12-04, was under review, opened 2026-08-29)* — Nested Row Narrowing — the recursive
  extension of RFC-0117: a nested partial move (`o.inner.a`) narrows the inner field's
  type *in place*, so `o : Outer.{ inner: Inner.{ .b }, .tag }`. Split from RFC-0117's
  pre-acceptance review, which established this needs machinery RFC-0117 avoids: a type
  grammar for a branded row whose field type differs from the declaration, recursive
  `(brand, field-map)` identity, tuple-field residuals (RFC-0071 §9a tracks tuple
  elements like struct fields), **recursive `Drop` receiver shapes** rather than a flat
  required-field set, and control-flow-join rules for path-dependent nested residuals.
  Depends on RFC-0117, RFC-0137 (`4-implemented`), and **RFC-0147/0148**'s narrowed
  `drop`-receiver syntax, so it is scheduled after them (provisionally v0.18.1,
  metel-core#900).
- **RFC-0151** *(implemented 2026-11-15, #1956; opened 2026-08-29)* — Tuples as Numeric-Label Rows — make
  `(A, B)` sugar for the anonymous record `.{ .0: A, .1: B }` (a closed row with integer
  labels, numerically ordered), so there is one structural product former. The `(…)`
  surface syntax and `t.0` access stay, with the one-element form `(x,)` and `let` tuple patterns
  added; `Type::Tuple` goes away. Mixed integer and identifier labels are allowed (a call's
  argument list is a mixed row); a partial move leaves a sparse row that nothing renumbers; the
  dense-label property is named `Tuple` (§5a); tuple structs are numbered-label structs. Narrowing
  (RFC-0117), row bounds (RFC-0118), branding (RFC-0137), and the `Copy` / `Ord` derivations then
  apply to tuples with no second column; RFC-0150's tuple-residual open question dissolves and
  RFC-0125 is re-scoped to positional recursion. `()` as the empty row is RFC-0231. Implemented in full.
- **RFC-0165** *(under review, opened 2026-09-02, rewritten 2026-12-04; metel-core#937; **unscheduled**)* — Structural
  Union Types. `A | B` is a value of exactly one of its member types, mainly for errors and JSON-like data. Members must be
  apart for every type argument; a signature with `T | NotFound` implies that condition and each call checks it. Values
  convert at the places where they convert to `dyn Aspect`, inference never creates a union, and the compiler provides
  `From`, so `?` widens errors. Storage is unspecified, which replaces the tagged-or-untagged question. Open: how to write
  the condition, and recursive unions.
- **RFC-0170** *(draft, opened 2026-09-27, amended 2026-12-04)* — Literal Types and Discriminated Structural
  Unions — finite singleton literal types (`"ok"`, `404u16`, `true`) convert to their primitive base
  types and distinguish exact record-union members by a value field. Record subpatterns
  and direct `value.field == literal` tests narrow the union, and discriminator cases are
  exhaustive. It preserves ordinary primitive-literal inference and excludes floats and
  arbitrary comptime expressions. Depends on RFC-0165; it has no schedule or tracker.
- **RFC-0118** *(implemented in v0.12.0, was #577)* — Row Bounds — `<record T: { .x: f64, .. }>` and `!{ token }`,
  replacing the `HasField`/`Lacks` family that never parsed. The trailing `..` is an
  anonymous row variable and is what makes a bound *open*; without it the bound is closed,
  a reading that previously could not be written at all. Explains why implicit structural
  satisfaction is safe here specifically (a bound grants no capability over the type
  itself). Depends on RFC-0116.
- **RFC-0119** *(draft again 2026-12-04, was under review, reopened 2026-12-01)* — Record Conversions — tier 2 `ToRecord`/`FromRecord`, kept as
  separate aspects for the serde reason. **By value only**: RFC-0090 §8's
  `to_record_mut`/`from_record_mut` are dropped as superseded by RFC-0109's named views
  (added 2026-07-08 to "resolve tier 2's borrow gap", ten days before RFC-0109 built that
  mechanism properly). Also drops §8's brand-carrying fiat-linear exception. Between them
  those leave tier 2 with **no RFC-0076 dependency for a structural reason** — it never
  handles a borrow, so it never needs to establish which object one came from — and put
  the tier boundary on a clean line: *by-value conversion is bare; borrowed access is
  branded because it must be.* Depends on RFC-0116, RFC-0117.
- **RFC-0120** *(integrated 2026-10-01)* — Named Records — tier 3 `record X { }`. **One
  capability, post-RFC-0137:** `record X` is `struct X` in every respect except that its
  declaration brand is *structurally visible*, so its declared row satisfies row bounds
  (RFC-0118) and is matched by row-conditional impl resolution (RFC-0121) — which a plain
  `struct`'s brand deliberately is not (RFC-0137 §3). Depends on RFC-0116 only.
  **All open questions resolved (2026-08-30 sweep + adversarial review):** OQ2/OQ5 via
  RFC-0121 §3 / RFC-0137 §2/§3; OQ1's design settled by RFC-0137 §5's row-bounded `Drop`
  dispatch with a recorded v0.13 restriction (a `record` with custom `Drop` takes a
  whole-row `&var self` until RFC-0109/0147/0148's narrowed-receiver syntax lands); OQ3 =
  "same allocator eligibility as `struct`"; OQ4 inherited from RFC-0137. New §5 (all
  record fields public; numeric labels → RFC-0151) and §6 (generic named records).
  **§1 guardrail reviewed and holds** — tier 1 (private row) and tier 3 (published
  structural row) are opposite capability commitments; tier 2 (`#derive(ToRecord)`) is a
  scoped, lossy, brand-stripping bridge, incapable of a row-conditional impl on the
  nominal type. Spec-rule pass (coverage frontmatter + Legality blocks) deferred to the
  `3-integrated` transition. Tracker metel-core#791 (v0.13.0).
- **RFC-0121** *(implemented 2026-10-06)* — Open Rows — `<row R>` / `..R`, row algebra
  (extension is a literal, removal is a where-clause decomposition), row-conditional
  typestate, and the width-subtyping-versus-ownership problem. **The expensive half**, and
  the only piece introducing a row kind or row unification. Depends on RFC-0118, RFC-0120
  (both satisfied).

**RFC-0090's own fate** — superseded 2026-07-24, its dependents re-homed elsewhere:
RFC-0089/RFC-0091 (re-promoted 2026-09-03, see the note above — now under **Linear
closures / concurrency**, below) and RFC-0109 (under review, listed here since it's
part of the same records/views substrate review):

- **RFC-0090** *(superseded 2026-07-24 by RFC-0116–0121)* — Structural Records — Rows and Tiers — bare-row bounds (`HasField`/
  `Lacks` retired 2026-07-23, replaced by `T: { .x: f64 }` / `T: !{ tag: _ }`), `record`
  type-former, three-tier capability model. No dependency on comptime. §1 calls the
  row-bound mechanism an extension of RFC-0080's auto-impl pattern; RFC-0096 §7
  (2026-07-11) works out that it's a family with existential satisfaction, not the same
  mechanism as `Send`/`Sync`/`Linear` — still open. The other 2026-07-11 gap
  (`HasField`'s string-literal bound argument not covered by the grammar) is fixed by
  the 2026-07-23 revision: it never actually parsed, and the bare-row form has no
  string literal to fail on. That revision also folds back two findings from
  `reports/substructural-types/nominal-types-as-branded-rows.md` — tier 3's declaration
  syntax (OQ8, resolved to `record X { ... }`) and a pointer to RFC-0114 for OQ10
  (`FromRecord`/constructor invariants) — while deliberately *not* folding in that
  document's own central, still-exploratory thesis (every struct, not just tier-3,
  carrying `(brand, row)`), which stays a separate track so it doesn't gate this
  cluster's review.
- **RFC-0109** *(draft again 2026-12-04, was under review 2026-08-27, opened 2026-07-18, reconciled against RFC-0137 2026-08-27)* —
  Self-View Narrowing (section 2.1 proposed 2026-12-09: `&h` is accepted where `&Handle.{ .fd }` is expected, for every
  parameter, and `&h.{ .f }` borrows in place) — closes the gap found comparing the records cluster against
  Rust's (unshipped) view-types proposal: a named **view** —
  `view TicketView for Ticketing { golden_tickets }` — is a **name for an RFC-0137
  residual type** (`Ticketing.{ .golden_tickets }`), not a separate mechanism that
  happens to reuse the same `(brand, row)` representation. `self: &TicketView` is
  RFC-0137 §4's residual-typed-parameter rule, spelled through the alias — zero
  call-site syntax, no tier opt-in, no reopening "no implicit coercion." `self` may
  also be a tuple of independently-moded views (`self: (&var BarsView, &TicketView)`,
  unpacked via ordinary `Pattern::Tuple`) for Rust's mixed shared/exclusive
  `&{bars, mut golden_tickets} self` case — the one piece of this RFC that's genuinely
  new machinery rather than inherited from RFC-0137. Paper-only pending RFC-0071's
  move-check (implemented, off by default behind `--move-check` — corrected
  2026-08-27, the same stale "0% implemented" claim RFC-0137 §8 had). Split
  2026-08-27: reference-destructuring patterns (the ad hoc `&var { a, b } = h;` case)
  moved to RFC-0144, and the by-value struct-pattern prerequisite this RFC originally
  defined turned out to be moot — `Pattern::Struct`/`Pattern::Record` were already
  implemented by RFC-0032/RFC-0034/RFC-0107. Amends RFC-0044.
- **RFC-0144** *(superseded 2026-12-22 by RFC-0302's binding modes; was draft again 2026-12-04, was under review 2026-08-27, opened 2026-08-27, split from RFC-0109)* — Reference-
  Destructuring Patterns — the ad hoc, one-off counterpart to RFC-0109's named views:
  `&var { golden_tickets, bars } = h;` (mutable, `h` already `&var`-typed) and
  `{ x, y } = &point;` (shared, reference taken on the right-hand side of a plain
  value) split a struct reference into disjoint per-field sub-references in one
  statement, narrowing the original per RFC-0137 §2. Corrects RFC-0109's original
  `let &var { … } = h;` spelling — `let` in Metel binds one bare identifier only, and
  this was never valid syntax. Needs a new AST kind, `Pattern::RefDestructure`, since
  neither `Pattern::Struct` (any binding mode, doesn't narrow the scrutinee) nor
  `Pattern::Record` (explicitly reserved for genuine `Type::Record`, "never a named
  struct") fits; resolved type-directed the same way a bare `EnumVariant` already
  resolves to `Pattern::Struct`. Paper-only pending RFC-0071, same footing as RFC-0109.
- **RFC-0114** *(draft, opened 2026-07-23)* — Constructor Aspect and Canonical
  Construction — split out of `reports/substructural-types/nominal-types-as-branded-rows.md`
  §6, which found that automatic row-narrowing/widening reopens RFC-0090's open question
  10 (`FromRecord` bypassing constructor invariants) as a general risk reachable through
  ordinary field reassignment, not one scoped to the `FromRecord` conversion alone.
  Proposes a `Construct` aspect (`construct(row) -> Result<Self, Self::Error>`) as the
  one path any value of a nominal type is ever produced through — fresh construction and
  post-narrowing reconstruction collapse into the same operation. **Syntax-independent
  since 2026-07-24:** the RFC-0100 dependency was found not to be real — a brace literal
  that *desugars* to `construct` is not a bypass, so `Point { x = 1.0 }` and
  `Point(x = 1.0)` both work and neither is required. Only §1.1's rule matters, that
  row-to-`Self` is admitted inside `construct`/`construct_unchecked` and nowhere else. A struct with no invariant gets a
  compiler-synthesized identity default (`Error = !`). Collapses RFC-0090's `FromRecord`
  into the same mechanism without amending RFC-0090's own text. A separate, opt-in
  `ConstructUnchecked` aspect (depends on RFC-0026, `unsafe` blocks) gives an explicit
  escape hatch, mirroring Rust's `new`/`new_unchecked`. **Fallibility resolved same day:**
  `Self::Error = !` collapses `Result<Self, !>` to bare `Self` via RFC-0078's
  already-implemented uninhabited-variant exhaustiveness and inhabited-singleton
  coercion rules — provably, not by convention — while a real error type loses the
  automatic-firing sugar in exchange, decided by the same rule rather than a special
  case. Open question remaining: whether `Construct`'s default-impl derivation fits
  RFC-0096's auto-impl pattern, RFC-0093's comptime derive, or needs its own mechanism —
  RFC-0082 explicitly declined general default associated types, for reasons that may or
  may not transfer to this narrower, whole-impl case. **§1.1's single-minting-site rule superseded
  (2026-11-27):** RFC-0100 §3 makes privileged construction impl-scoped and leaves
  invariants to refinement types (RFC-0202); §1.1, §2 and open question 5 have yet to
  absorb that.
- **RFC-0146** *(draft again 2026-12-04, was under review, opened 2026-08-28)* — Row-Polymorphic Self-Views — a method may
  bind its receiver to a lower-bounded row parameter (`fun m<row R>(&self: Self.R) where
  R: { fd, .. }`), so one body type-checks once against the lower bound and is callable
  on any residual of `Self` at least that wide, brand preserved. `R` is compile-time-only
  and erased — no monomorphization; runtime cost identical to an RFC-0109 named-view
  receiver. This is RFC-0121's `<row R>` kind scoped to exactly one position (the
  receiver) and one shape (a lower bound), with none of the row algebra or
  row-conditional impls. Generalizes RFC-0109's *fixed* named residual (`self: &V` =
  `self: &S.{ .a }`) to a *parametric* one. Depends on RFC-0137's integrated
  representation, RFC-0109's residual-typed-receiver form, and either RFC-0121's
  acceptance or a carved-out minimal lower-bounded-row-variable slice (Open Question 1).
  **v0.18.1** (issue #886) — a dedicated "row-polymorphism consumers" point release
  after the v0.14.0 open-rows foundation, modeled on v0.13.1; shared with RFC-0148. Being
  a release after RFC-0121 means it depends on full RFC-0121 and the carve-out is an
  option, not a requirement. Sibling `<row R>` consumer to RFC-0123
  (per-field aspect bounds, orthogonal). Opened
  from a design discussion on the "Drop dispatch against a narrowed residual" spec
  section / `metel-core#858`; the enabling mechanism for RFC-0148, and part of the reason
  RFC-0137 §5's `Drop` required set is now declared on the `drop` receiver rather than
  inferred from its body (§5 amended 2026-08-28).
- **RFC-0147** *(under review, opened 2026-08-28)* — Projection-Receiver Destructors — the
  **fixed** projected `drop` receiver form of RFC-0137 §5's declared-receiver `Drop`
  required set (`fun drop(&var self: Self.{ .fd })`), plus the `drop`-specific rules
  (required set, body containment check, move-check relaxation, `dyn Aspect` coercion
  checkpoint, one-impl-per-type) and the rationale for the 2026-08-28 §5 amendment. §5 no
  longer computes a `Drop` impl's required field set from the destructor body (a fixed
  point over `self`-method calls, resolved 2026-08-25, now superseded) — it is declared:
  `fun drop(&var self)` (whole row), or `fun drop(&var self: Self.{ .fd })` (this RFC,
  receiver via RFC-0109). **Depends on RFC-0109** (Self-View Narrowing, `metel-core#842`,
  **v0.18.1**) — the minimum for §5 to do anything beyond RFC-0071 §7's blanket ban. One
  unchanged dispatch rule (`residual row ⊇ required set`) and unchanged `dyn Aspect`
  checkpoint. Rationale: a computed set makes a field read anywhere in a destructor or
  its helpers silently change which partial moves are legal elsewhere; a declared set is
  a stable contract, and is exactly what the coercion checkpoint needs
  (`Copy`-is-declared-not-derived, applied to teardown). On **v0.18.1** with RFC-0109
  (RFC-0137's branded-rows representation is v0.13.0; §5's narrowed forms slip to
  v0.18.1); `metel-core#858` implements this form. Split 2026-08-28 from
  what was one RFC covering both receiver forms.
- **RFC-0148** *(superseded 2026-12-04 by RFC-0146)* — Row-Parametric Destructors — the
  **row-parametric** `drop` receiver form (`fun drop<row R>(&var self: Self.R) where R: {
  fd, .. }`): one destructor valid against every residual of `Self` whose row satisfies
  the lower bound, `R` erased (no per-residual specialization). Split 2026-08-28 from
  RFC-0147 so it depends only on what it needs: **RFC-0146** (Row-Polymorphic Self-Views)
  → **RFC-0121** (Open Rows), not RFC-0109. Shares RFC-0147's §2 rules (required set, body
  check, move-check, `dyn Aspect` checkpoint) verbatim — it changes only how the required
  set is *spelled*. **v0.18.1** (issue #888), shared with RFC-0146 in the
  "row-polymorphism consumers" point release; RFC-0147's fixed form covers
  `metel-core#858`'s Drop narrowed-receiver need in v0.18.1. Open question
  shared with RFC-0146/RFC-0147:
  whether the fixed and parametric spellings coexist permanently or the fixed one becomes
  sugar once this lands.
- **RFC-0132** — Comptime Execution Model — `comptime let`/`fun`/`if`, `pub comptime let`
  (public value exports), and **comptime-known non-type generic parameters**
  (`comptime N: u64`) — i.e. the const generics RFC-0053 deferred to "a future RFC," now
  with an actual home. §3.6 (proposed 2026-11-07) widens it to `comptime L: Label` parameters and to
  the function-parameter position, for the label model of RFC-0175. Split out of RFC-0092 §0/§0a on 2026-08-13, acting on an escape
  hatch RFC-0092's own Timing Recommendation had written down 35 days earlier and nobody
  could act on because §0 had no independently schedulable identity. **This is now the
  dependency root of the whole cluster** — RFC-0092 depends on it, not the reverse.
  Unblocks three things that were all waiting on the same content without anyone
  connecting them: `metel-core#263`'s hardcoded `[T; N]: Copy` arm, RFC-0124's Open
  Question 3 (now answered by citation), and RFC-0083's public value exports (waiting
  since 2026-07-12). Its OQ1/OQ2 (comptime recursion, comptime allocation) are inherited
  from RFC-0092 OQ6/OQ7 but are **blocking here where they were not there** — you cannot
  ship `comptime fun`/`comptime let` without answering them. §3.1 deliberately spells the
  parameter `comptime N: u64` rather than RFC-0053's guessed `<const N: u64>`; computed
  arities (`[T; N + 1]`) are RFC-0272's. §1.2 (when a comptime value is computed) and §4.2
  (recursion, storage and what may leave comptime, for OQ1/OQ2) were proposed 2026-12-04. **Cross-ref added 2026-08-29:** §3's `comptime N` axis and
  type-parameter instantiation are one problem — `metel-core#288`'s frontend
  monomorphization pass (v0.17.0) should collect both; co-design, not a dependency.
- **RFC-0272** *(draft 2026-12-04)* — Types Computed at Comptime. A type may contain a comptime-known expression: a
  computed array size (`[T; N + M]`), a computed comptime argument, or a call to a comptime function that returns a
  type. Known expressions are evaluated; ones that mention a parameter are compared by fixed rules (arithmetic, and
  equal calls), and generic code is still checked once. `comptime if (T == i64)` lets its arm use the equality. Types
  never depend on runtime values. Takes over RFC-0132 OQ4, answers RFC-0174 question 11, and provides prerequisite (i)
  of RFC-0125's option A.
- **RFC-0171** *(integrated 2026-09-28)* — Prefix Array Type Syntax `[T]` / `[T; N]`
  — the dynamic array type moves from postfix `T[]` to prefix `[T]`, matching `[T; N]`'s
  existing convention (`[T; N]` itself is untouched). Same bracket-mismatch tension as
  RFC-0084 (`6-refused`), opposite resolution — RFC-0084 considered moving `[T; N]` to
  match `T[]`'s postfix convention and refused it; this RFC moves the other spelling
  instead, for reasons RFC-0084 never weighed (`metel-core#1292`'s storage-contract
  framing; RFC-0132 §3, unchanged by this direction; and a nested-array grammar
  asymmetry only found by working through it — `[T]` inherits `Type`'s existing
  recursion for free, `T[N]` would have needed a new postfix-chaining mechanism the
  `Type` grammar doesn't have). Two alternatives weighed and set aside: postfix
  `T[]`/`T[N]` (this RFC's own first draft — smaller migration, ~74 fixture sites
  instead of ~460, but the nested-array gap and weak precedent decided against it) and
  Zig's exact `[]T`/`[N]T` (strongest real precedent, consistent with RFC-0132 §3's own
  Zig-derived choice, but touches both existing spellings and breaks symmetry with
  Metel's own value-level array syntax). Migration is real and flag-day, matching
  RFC-0115's precedent — ~460 interpreter-fixture sites, ~395 doc-corpus sites at time
  of writing. Open question on whether lifting `ArrayType`'s old base-type restriction
  (now permitting `[&T]`, `[|_| -> T]`) needs a guard.
- **RFC-0145** *(draft, opened 2026-08-27; revised 2026-12-17)* — Static Storage Duration — `static X: T := expr;`, one place for the whole program: one address, initial value computed at compile time (RFC-0297), `T: Sync`, changed only through a cell (RFC-0281); no `static var`; out of reach of compile-time code; run-time values computed once through a `Sync` `Lazy` (RFC-0199); no destructor at exit. Replaces module-level `var`. Outside the RFC-0095/0249/0294/0297 cluster: depends on RFC-0281 (cells, which need brands and existential types) and RFC-0199. The first draft's run-time initializers, `Heap` placement (RFC-0143) and `RcToken` were dropped.
- **RFC-0092** — Comptime Core — `type`-as-value, `typeinfo`, single-declaration
  `emit`. **§0/§0a (the base execution model and `pub comptime let`) split out to
  RFC-0132 on 2026-08-13** — retained in place, marked non-normative, because the
  RFC-0055/RFC-0083 reconciliation history recorded in them is part of how this RFC
  reached its shape. Still the dependency root of 0093/0094; now itself depends on
  RFC-0128.
- **RFC-0093** *(superseded 2026-12-04 by RFC-0207 and RFC-0238)* — Derive Registration — `#derive(Aspect)` as request + registration. **Reconciled 2026-11-13** with the implemented `derives` clause (RFC-0207), the `derivable` property (RFC-0212, std-only) and `via` (RFC-0224): the request half is settled and implemented for `Copy` and `Clone`; what remains is the registration half (a user's aspect made derivable by a comptime deriver), behind RFC-0092/RFC-0132, with new open questions on what a registration sets, how a deriver promises it is field-wise (RFC-0227), and template derivations (RFC-0222).
  Depends on RFC-0092. RFC-0206's `Clone` derive depends on this. Answers RFC-0055's
  aspect-inspection open question. Deliberately excludes auto-impl aspects
  (`Send`/`Sync`/`Linear`) from its scope — see RFC-0096.
- **RFC-0096** *(superseded 2026-12-04 by RFC-0080)* — Auto-Impl Aspects — owns the auto-impl mechanism: formalizes the
  recognition rule (closed,
  compiler-intrinsic list, not a declaration-level marker) and the shared
  structural-composition algorithm that RFC-0080 §3.2/§4.2 and RFC-0089 §2 each
  independently invoke as "the auto-impl pattern" without either owning it. Opened
  2026-07-11 while implementing issue #542 (Aspect Impl Coherence pipeline), which
  confirmed `AspectDecl` carries no such marker today. Fleshed out same day: §3
  covers generic types (an auto-impl on a generic struct/enum is an implicit
  RFC-0036 conditional impl, never evaluated eagerly); §4 corrects a plausible
  misreading of RFC-0061 §5's heading — `Drop`'s array-only propagation is not a
  fourth instance of this mechanism, since RFC-0071 §3 already makes `Drop` opt-in
  for structs/enums. Also found, in passing, that RFC-0050 independently derived
  the same closure-capture `Send` rule without citing a shared source — a fourth
  uncited instance of the pattern this RFC names. **Corrected later 2026-07-11:** §1's
  "closed list of three" claim was itself wrong — RFC-0090 §1 independently calls
  `HasField`/`Lacks` an extension of this same pattern, missed on the first pass
  (different INDEX.md cluster). New §7 explains why it's related but not a fourth
  fixed-marker instance (a parameterized family with existential, not universal,
  satisfaction — possibly outside the impl/coherence system entirely). 6 Unresolved
  Questions recorded (unit variants, raw pointers, `Linear`'s missing reference rule,
  the RFC-0061 §5 heading fix, whether the fixed-marker category is expected to grow,
  whether `HasField` goes through coherence at all). No behavior change to
  `Send`/`Sync`/`Linear` themselves.
- **RFC-0094** — Comptime Metaprogramming — generalized `emit`, comptime-callable
  parsing, diagnostics, body-reflection scoping. Depends on RFC-0092 only; independent
  of RFC-0093. §1.1 (proposed 2026-12-04) says when emitted names and expressions become visible.
- **RFC-0095** *(integrated 2026-12-17, v0.18.0; implementation metel-core#2566; split 2026-12-17)* — Attributes and the compiler's attributes. The attribute form `@name(args)` before an item, resolved by name, with unwritten parameters at their defaults; `std::meta`'s kinds of item as receivers, so a position is a type check; the compiler's attributes (`@inline`, `@deprecated`, `@must_use`, `@doc`, `@repr`, `@std_only`, `@repeatable`, lang keys, `@native`) declared without a body in `std::lang`, checked immediately and read directly; arguments are constant expressions (RFC-0297). Comptime calls, library attributes and the metadata model moved to RFC-0298.
- **RFC-0062** *(under review 2026-12-15 for v0.18.0, metel-core#2460; was draft, reduced to ordering 2026-12-04)* — Ord comparison aspect. `Ord: Eq` and `Ordering` in `std::core`. Equality is RFC-0168's.
- **RFC-0168** *(under review 2026-12-15 for v0.18.0, metel-core#1793; was draft, opened 2026-09-09)* — Equality Model and Super-Aspects — splits
  equality into operation-bearing `PartialEq` and reflexivity-marker `Eq: PartialEq`,
  introduces nominal transitive super-aspect refinement, and lowers `==`/`!=` through
  `PartialEq`. Floats are `PartialEq` but not `Eq`; references compare referents rather
  than identity. Reconciles RFC-0062's equality half with RFC-0011 while leaving ordering
  and general operator overloading to their respective RFCs.
- **RFC-0011** *(under review 2026-12-15 for v0.18.0, metel-core#2046)* — Operator Overloading Aspects — operator desugaring. RFC-0093 notes
  derived `Eq`/`Ord` depend on this.
- **RFC-0176** *(under review 2026-12-15 for v0.18.0, metel-core#2460; was draft, opened 2026-10-06)* — Hash Aspect and Structural Hashing —
  defines the public `Hash` aspect, equality-consistent hashing, and conditional
  structural hashing without deciding the unresolved equality or ordering APIs.
- **RFC-0177** *(implemented 2026-11-01; #1296)* — Coercion-Aware Structural Aspect Lookup —
  lets structural aspect-bound lookup consider existing implicit coercions, so an
  owning `[T; N]` literal can satisfy an aspect implemented for the borrowed `[T]`
  view without changing the literal's intrinsic type.
- **RFC-0039** *(draft again 2026-12-04, was under review, opened 2026-06-01; #922)* — `aspect` Alias Syntax —
  `aspect Sortable = Comparable + Display + Clone`, a transparent shorthand for compound
  bounds (not a new aspect requiring its own impl); alias-of-alias allowed, cycles error;
  usable as a struct/enum bound and with `extends Aspect`; diagnostics name the alias.
  Vehicle for RFC-0089's `Affine` alias (`!Copy + !Linear`). Small, standalone. Names
  compound *bounds* — disjoint from **RFC-0160**, which names *types*. Five OQs, each with
  a recommended answer in the RFC.
- **RFC-0160** *(**implemented 2026-09-02**; #921; **v0.13.0**)* — Type Aliases — `public? type
  Name = T;` at **module scope or a function/block body**, optionally parameterised,
  **transparent** (structural synonym, no nominal identity, RFC-0152 widening flows
  through). Fills a real gap: `type Name = T` today exists only as an associated type in
  aspect scope (RFC-0082); RFC-0039 aliases bounds, not types. Motivated by the closure
  cluster making `once var |Request, &Config| -> Response` the noisiest signature form
  (and RFC-0154 §5 requiring nested function types be parenthesized — aliases write that
  paren once). Local aliases are the home for complex one-off closure types. **Co-lands
  with RFC-0154 + the closure cluster in v0.13.0. Does not carry a closure's capture
  list** — that is per-literal, not type info; it only carries what reaches the type
  (`once`/`var`, later `context(...)`). OQs settled: local aliases yes, no alias-specific
  visibility, `extend`-on-alias forbidden for now, cycles rejected, turbofish through
  expansion. Cross-refs RFC-0082 (assoc types — position disambiguates), RFC-0113 (context
  function types — kept in sync), RFC-0131 (local-alias hoisting), RFC-0134/0153/0152/0154.

## Region / Allocator / Lifetime cluster

The six allocator RFCs below have been refused. The earlier cluster was ratified
2026-07-10 via a consistency pass before sweeping: RFC-0063 §9 items 1/2/5 (allocator
teardown discipline, `drop` interaction, partial consumption) were still written up as
open/blocking, even though `reports/implementation/roadmap-2026-07-07.md`'s Phase 0 had
already resolved them in a separate document three days earlier and never synced back —
now fixed in RFC-0063 itself. RFC-0066 and RFC-0068's frontmatter titles/filenames also
still said "Region ..." after the rest of the cluster renamed region → allocator; renamed
to match (`rfc-0066-allocated-value-extraction.md`, `rfc-0068-struct-owned-allocators.md`),
plus a few stale cross-reference bugs (a self-contradictory syntax note, a wrong section
number, a backwards RFC-0067a split direction).

- **RFC-0143** *(draft again 2026-12-04, was under review, opened 2026-08-26; replaced 2026-11-18; metel-core#850)* — Allocator Storage Resources and Custody-Aware Typed Allocation. Replacement text under the same ID: an allocator provides storage, not an initialized value or a universal pointer family. Three layers: `Alloc<@s>` (trusted, non-invalidating storage acquisition tied to a storage identity), `RawStorage<@s>` (an affine, provenance-preserving block with a release protocol), and library-defined typed owners (`Unique`, `ArenaBox`, `OwnedBuffer`, `Rc`). Drops `T@a`, `place a expr` and allocator-selected `Handle<T>` as foundations; resizing is optional; runtime-sized buffers address RFC-0133; GC stays a managed-object protocol. Depends on the revised RFC-0242 (custody, validity, revocation) and proposes replacing RFC-0141’s placement design. It revisits ideas from the six refused allocator RFCs below. Struct-owned allocators need an owning custody package (open). Direction for the rewrite (2026-12-15): one `Box<T, A>` per RFC-0143 section 9.4 replaces the handle family and `@s`.
- **RFC-0063** *(refused 2026-12-02)* — Allocator Handles — the allocator half of the old "region
  handles" premise. Central to the whole cluster.
- **RFC-0065** *(refused 2026-12-02)* — Allocator and Lifetime Ergonomics —
  elision rules for both channels. Depends on RFC-0063 + RFC-0067. §1b added
  2026-07-20: call-site allocator-*argument* elision (`wrap(@a, 42_u64)` →
  `wrap(42_u64)` when exactly one allocator is in scope and the callee's signature
  declares exactly one) — closes the gap §1/§1a never covered (every worked example
  in the cluster, e.g. RFC-0077 §3.3, wrote the argument out in full even when
  unambiguous), the concrete substance behind a real "elision is still too verbose"
  critique. Surveyed against Zig (no such mechanism, by design), Odin (ambient
  `context.allocator`, rejected for the same reason RFC-0075's inter-function
  inference was — invisible at the call site), and Kotlin (context parameters,
  stable as of 2.4 — the closest precedent, since it independently arrived at the
  same "ambiguity is a compile error" invariant this RFC already commits to). Second
  fix the same day, revised once during discussion: an allocator declared two scopes
  out (e.g. `Heap` as an *outer function's* own parameter, with an inner
  `BumpAlloc::scoped((@a) -> {...})` closure) had no stated resolution — a first
  draft proposed silent depth-based shadowing (innermost declared allocator always
  wins), reverted as too close to overload resolution and a silent-refactor hazard
  (adding an unrelated inner allocator would silently change what existing elided
  code means, no diagnostic). Replaced with **type-directed candidate filtering**:
  "in scope" now means in scope *and of the required concrete type*, whenever one is
  known — which resolves `Heap`-vs-`BumpAlloc` for free at any concretely-typed
  position (a call, or an annotation against a non-generic signature), with no
  shadowing rule needed, since the two never share a type. The one residual case — a
  bare allocation expression with no concrete type to filter by — stays a hard
  compile error, matching how Kotlin's own context parameters resolve a genuine
  same-type collision (loudly, not by nesting depth), not a new silent tiebreak.
- **RFC-0066** *(refused 2026-12-02)* — Allocated Value Extraction — individual drop/move-out; the
  RFC that triggered the whole cluster-wide split. Renamed from "Region Pointer
  Extraction" 2026-07-10 to match how every other RFC already referred to it. RFC-0185
  amended extraction to use `*ptr` on 2026-10-26. Re-accepted on 2026-10-30.
- **RFC-0067** *(integrated 2026-12-22, implementation metel-core#848; accepted 2026-12-22 for v0.18.0, metel-core#2557; was under review 2026-12-15; was draft again 2026-12-04, was under review — reverted from accepted 2026-08-02)* — Lifetime Anchors — the narrowed remainder after RFC-0067a
  was split out and accepted separately. Renamed 2026-07-10 from "Lifetime Anchors and
  Allocator-Pointer References" (`rfc-0067-lifetime-anchors.md`) — the dropped half of
  the title duplicated RFC-0063/RFC-0066's own naming.
  **Reverted 2026-08-02.** Accepted 2026-06-28 before any borrow checker was specified —
  "designed against an absence" by its own header — and never re-examined in the nine days
  since that risk was recorded. RFC-0122 has since specified NLL liveness, per-field
  granularity, `T0020` diagnostics, and a stored-reference ban whose removal this RFC
  triggers (#274), none checked against §1. "Unresolved questions: None" replaced with
  five real ones, load-bearing being whether §1's lexical "valid for exactly as long as
  `r` is in scope" survives NLL. Staleness fixed in the same pass: a `null` literal Metel
  has never had, a bare `mut` in prose, two retired `:` separators, and a self-staleness
  note that was itself obsolete. See `OBJECTIVES.md` Trigger 29 (staleness in place —
  distinct from Trigger 14's premature acceptance).
  **Rewritten 2026-12-21** (language owner): anchors and brands are one concept, Rust's lifetimes read as sets of loans
  (`'a`); an anchored reference is `&(items) T` (a bare name is a place, a ticked name an anchor); an anchor opened by a
  binding holds no loans; a borrow of a cell's content is `&(self.items in 'd) T`; aspect methods anchor in their row's
  domains, `&(self in ..E) T`. RFC-0290, RFC-0076, RFC-0242, RFC-0289, RFC-0291, RFC-0274, RFC-0245 and RFC-0300
  respelled; RFC-0139 redesigned. **Revised 2026-12-23:** cell content is lent only by RFC-0290's scoped access; `in`
  loans and `!=` bounds are deferred (metel-core#2576).
- **RFC-0159** *(superseded 2026-12-21 by RFC-0067's merged anchors; was under review 2026-12-15 for v0.18.0, metel-core#2557; was draft again 2026-12-04, was under review, opened 2026-09-01; #920)* — Abstract Regions and a
  Dedicated Identity Channel — the tracked form of the internal exploration
  `abstract-regions-and-identity-channel.md`. **Direction-setting, not syntax.** Proposes:
  (1) replace RFC-0067's binding-specific lifetime anchors with **abstract lifetime
  regions** chosen at the call site; (2) recognise lifetimes, brands (RFC-0076), and
  storage identities (RFC-0143) as **roles over one `RegionIndex` substrate** — shared
  machinery, distinct capability/relation algebras (lifetime: flexible, shortenable,
  ordered; brand: rigid, generative; storage: rigid + validity extent); (3) give the
  substrate a **dedicated non-`<>` parameter channel** (`<>` = "what type/shape?"; new
  channel = "which identity/validity region?"). Explicitly does **not** reserve `[]`
  (collides with RFC-0050 capture lists and `T[]` arrays) — candidates are `<T; r>`, a
  `where identity r` clause, a new delimiter, or contextual `[]`. Carries the 12 §9
  acceptance **Gates** and 10 open questions; §10 mandates a cross-RFC prototype (neutral
  `RegionIndex` model, run the Gates) **before** any normative RFC — RFC-0067 above all —
  is rewritten. Contradicts RFC-0067's premise (RFC-0067a's implemented core untouched);
  gives RFC-0076's brand-kind question a candidate answer (narrows
  `brand-kind-unification.md`); lets RFC-0143 drop `<storage s>`; RFC-0137 is the mixed
  structural-row + identity readability test. RFC-0050 RQ4 updated in parallel.
- **RFC-0067a** *(implemented 2026-07-11)* — Reference Types — plain `&T`/`&var T`,
  auto-deref. No allocator/borrow-checker dependency; already sequenced into Cluster A.
  Integrated into `reference/spec/types/index.md` and `expressions.md`; gained a new
  §3a (type-directed value-copy-out) resolving a gap found writing the worked examples.
  Implemented in `metel-core` (issue #540); §3a amended the same day to state that
  read-copy fires at `return`/`break`/tail-expression positions too (not just `let`/
  ascription) and that read-copy, write-through, and auto-deref all chain through
  multiple reference layers — both found only once the implementation's own regression
  tests exercised a `&&T`-shaped case.
- **RFC-0068** *(refused 2026-12-02)* — Struct-Owned Allocators — primary-constructor syntax
  (`struct Foo(@a: BumpAlloc)`). Renamed from "Struct-Owned Regions" 2026-07-10.
- **RFC-0073** *(refused 2026-12-02)* — AutoAlloc — renamed from AutoRegion; SubRegion interaction
  dropped.
- **RFC-0077** *(refused 2026-12-02)* — Allocator Generics — `<A: Alloc>` impl headers, variance
  for `@a T`.
- **RFC-0139** *(draft, opened 2026-08-24, rewritten 2026-12-15, redesigned 2026-12-21; metel-core#831)* — Garbage-collected heaps. A heap (`GcHeap<R>`, its root type written with the anchor left out) holds values reached through `Gc<'g, T>`, a `Copy` handle with no owner; cycles are collected. Handles exist only inside a mutation block, `with m := heap.mutate();`, which opens a fresh anchor `'g` that cannot leave the block and borrows the heap for the whole block, so `collect(&var self)` runs only between blocks, where no handle exists: the collector finds roots without stack maps, may move objects and needs no write barrier. Long-lived state hangs off the root or stashed roots. A block is an RFC-0290 domain, so fields change through `Cell<'g, T>`. `Trace<'g>` keeps edges within one heap; destructors run at sweep only for types that do not mention `'g`. This is Rust's `gc-arena` without the closure. The 2026-12-18 design (collect wherever `&var` access is held unless a value that exposes the brand is live) is set aside: it needed the inferred loan role RFC-0067 dropped. Replaces the `Alloc::Pointer<T>` draft, which needed the refused `@a T`.
- **RFC-0074** *(draft)* — Shared Pointers (Rc/Arc) — blocked on RFC-0076 (brand
  introduction mechanism unresolved).
- **RFC-0075** *(refused 2026-12-04)* — Region Inference — deliberately deferred until
  real annotation-burden data exists.
- **RFC-0076** *(draft again 2026-12-04, was under review, scheduled 2026-08-27; narrowed 2026-12-21)* — Generative brands and their
  applications. What a brand is moved to RFC-0067 section 3 and RFC-0291; this RFC keeps the primitive brand block and the
  applications: `Rc`/`Arc` alias identity, branded arenas, capability and token-gated access (`RcToken`, `HandlerToken`,
  `JoinToken`), typestate, handler identity. RFC-0074 and RFC-0090's tier-3 `(row, brand)` idea depend on this.

## Aspect system core (accepted — the stable foundation)

The load-bearing accepted RFCs everything else cites. One open item as of 2026-07-11
(RFC-0097, below) — a narrow gap found by scrutiny, not a design problem with the
cluster itself. **Resolved 2026-07-13**: RFC-0097 integrated (issue #555 tracks
implementation).

- **RFC-0129** *(implemented 2026-08-29, opened 2026-08-05)* — Aspect Method Generic Constraint
  Conformance — the substitutability relation between an aspect method's generic
  constraints and its implementation. Implemented in metel-core#897 (#617) and integrated
  into `reference/spec/declarations/index.md` (`implementing-an-aspect` legality-12–14).
  **Cut to a minimal, sound interim on 2026-08-29:**
  after normalization (alpha-renaming, bound reordering, deduplication, inline-vs-`where`
  placement) the implementation method's generic-constraint conjunction must be
  **structurally equal** to the aspect method's, with `GenericParam.is_record` included so
  `<T>` ↔ `<record T>` is caught in both directions. That fixes the metel-core#616
  unsoundness (accepting `<T>` → `<record T>`) while conservatively rejecting safe
  *widening* (`<record T>` → `<T>`, `T: Copy` → `<T>`, `T: Ord` → `T: PartialOrd`) as a
  wrong-no. Keeps §1 (specialize `Self` / aspect args / associated types, then require
  receiver / parameter / result equality) and §4 (narrowing is a `T0012` on the `extend`
  method declaration; the method is not registered for dispatch). Committed to **v0.13.0**
  via metel-core#617. `where` clauses on aspect-method *declarations* stay out (syntax →
  metel-core#896). **Domain inclusion (`D_aspect ⊆ D_impl`), the entailment engine, the
  row-bound table, empty-domain rejection, and the phase-ordering rule moved to RFC-0149.**
  Distinct from RFC-0036's conditional-impl selection and RFC-0118's row-bound satisfaction.

- **RFC-0149** *(draft again 2026-12-04, was under review, opened 2026-08-29)* — Aspect Method Constraint Domain
  Inclusion — carved from RFC-0129 to hold the part that needs real design. Replaces
  RFC-0129's structural equality with **domain inclusion**: an implementation may *weaken*
  generic constraints but never *strengthen* them, proven by a bounded, coherence-aware
  entailment relation `⊢`. `⊢` consults **reachable blanket / conditional `extend` impls**
  — deriving `T: Ord ⊢ T: PartialOrd` from the blanket, with RFC-0060/RFC-0081
  negative-impl priority (disabled for an aspect if *any* reachable `extend X: !A`), full
  premise-conjunction extraction, bare-parameter targets only, and a terminating
  fixed-point chaining walk (RFC-0137's Drop-dispatch shape). Also settles what RFC-0129
  deferred: the complete open/closed/label-only/negative **row-bound entailment table**;
  **empty/contradictory-domain rejection** at a method declaration, including the
  blanket-derived empty domains (`Copy ∧ !Tag` under a reachable `Copy: Tag` blanket)
  RFC-0129 cannot detect; one **associated-type equality implication** step (amends
  RFC-0082 with projection normalization); and a **phase-ordering rule** — which checks
  run at aspect declaration vs. per specialized `extend`, so `Self`- and
  associated-type-dependent conflicts fail at the `extend`, not too coarsely at the
  aspect. Absorbs the whole of metel-core#895, whose tracker is rescoped to this RFC.
  Scheduled for **v0.21.1**. Depends in spirit on RFC-0080 blanket impls (v0.13.1) and
  RFC-0121 open rows (v0.14.0).

- **RFC-0130** *(implemented 2026-08-30, integrated 2026-08-30, accepted 2026-08-23, opened 2026-08-06)* —
  extends Aspect: Renaming `impl
  Aspect` for Consistency with `extend` — renames the anonymous-type-parameter
  (RFC-0035) and return-position (RFC-0037) `impl Aspect` keyword to `extends
  Aspect`, closing the one spot RFC-0098's own Rust-tell sweep (`impl`→`extend`,
  `pub`→`pub`, `mut`→`var`) left untouched: the block form already reads
  `extend Type: Aspect { ... }`, but the anonymous/opaque-type form still said
  `impl Aspect`, spelling the same underlying claim two unrelated ways depending
  on grammatical position. Pure lexical rename — RFC-0035/0037's desugaring,
  independence, and opacity rules are unchanged, as is the T0022 restriction
  (metel-core#240/#622) on where the shorthand is legal at all. Explicitly does
  not touch RFC-0038's still-reserved `dyn Aspect`. Integrated:
  `reference/spec/declarations/index.md`'s `impl Aspect` shorthand subsection and the
  `spec.declarations.aspects.aspect-bounds-on-function-type-parameters` rules now
  spell it `extends Aspect`, RFC-0130 co-origin with RFC-0035/0037. Shipped in
  metel-core#908 (grammar `impl_type` → `extends_type`, `impl` kept reserved so the
  old spelling is a hard parse error, `neg_13` guard). Target v0.13.0
  (metel-core#801).
- **RFC-0008** *(implemented 2026-08-30 — retroactive; shipped metel-core#865/#863/#864,
  all closed 2026-08-28, but the RFC had been left at `2-accepted`)* — Aspect Objects —
  `dyn Aspect`, vtable dispatch, object safety.
  **Split 2026-08-25**: originally written entirely against RFC-0063's `@[r]`
  allocator-handle syntax — read as blocked on RFC-0063 in its entirety, when only the
  region-tagged owned form actually is. This RFC covers `dyn Aspect` against the
  interpreter's existing implicit allocation (`Rc<RefCell<Value>>`, already used by
  `Array`/`Reference`/`MutReference` with no allocator annotation) — object safety,
  vtable dispatch, coercion, ownership/drop, heterogeneous collections. Depends only
  on RFC-0060 (`4-implemented`). Integrated into `reference/spec/declarations/index.md`'s
  `dyn Aspect` section (`spec.declarations.aspects.dyn-aspect.legality-1..6`,
  `.dynamics-1`); coverage frontmatter added for §§1–8 as part of the retroactive
  lifecycle walk. §3 was split into §3/§3a/§3b so each object-safety rule anchors its
  own spec Legality Rule.
- **RFC-0141** *(refused 2026-12-04)* — Aspect Objects: Explicit Allocator Placement (split
  from RFC-0008 2026-08-25) — the `@[r] dyn Aspect` region-tagged extension: same
  design RFC-0008 originally specified for the owned form, now depending on RFC-0063
  (Allocator Handles, `2-accepted`, not integrated or implemented) instead of on
  nothing. Blocked on RFC-0063 reaching real implementation.
- **RFC-0061** *(implemented 2026-07-14, was integrated 2026-07-13)* — Structural
  Aspect Bounds — `T[]`/tuples/function-type bounds. Depends on RFC-0060 and
  RFC-0036; both were in place before implementation. Integrated into
  `reference/spec/declarations/index.md` as a new "Structural Aspect Bounds" section
  right after Aspect Implementation Coherence. Integration also surfaced three real
  groundwork bugs in the interpreter's structural-impl path (non-named impl-target
  crashes, array method-dispatch gating, and structural-target registration being
  skipped entirely), all fixed as part of issue #549 rather than left implicit. The
  initial integrated draft had carried array auto-impl propagation as §5, but that
  dependency has now been rehomed to RFC-0096, leaving RFC-0061 to own structural
  impl lookup/bounds and explicit `std::core` structural impls only.
- **RFC-0071** — Ownership and Move Semantics — affine-by-default foundation.
- **RFC-0036** *(implemented 2026-07-13, was integrated 2026-07-13)* — Conditional Impl
  Blocks — `extend Type<T>: Aspect where T: Bound`, both inline and `where`-clause
  forms. Integrated into `reference/spec/declarations/index.md` right after the basic
  `extend Type: Aspect` example. Fixed a stale error-code collision while integrating:
  the RFC's own §4 example used `T0013`, already claimed (ambiguous aspect
  method/associated-type resolution) by the time this integrated — corrected to reuse
  `T0012` instead, per RFC-0072's own precedent for the negative-bound direction.
  Explicitly defers bare-parameter blanket impls (`extend<T: Bound> T: Aspect`) to
  RFC-0097 (now implemented) — every example in this RFC targets a
  genuinely named type. Worked
  example checks composition with RFC-0082's equality-constrained bounds (both are the
  same `Bound` structure, so no new machinery needed). Implemented (issue #545):
  registry/inference/construction bound-gated impl support, coherence disjointness
  detection (including syntactic negation, §3.1), use-site bound enforcement at every
  point the aspect is required. Independent review found and fixed a real gap the
  implementation's own self-report missed: conditional-impl satisfaction was only
  consulted for direct method dispatch on the receiver, not when the conditionally-
  implementing type was passed through an *unrelated* generic function's own bound —
  such calls were unconditionally rejected regardless of whether the bound actually
  held. Also restored two coherence-negation fixtures (this RFC's own §3.1 examples)
  that the implementation had skipped on a mistaken belief the parser didn't support
  `!Aspect` bounds — it does, at every level (inline, `where`-clause, and impl-level
  polarity). This resolves the "priority over blanket impls"/"blanket-impl-aware
  discharge" blockers noted in RFC-0060, RFC-0072, and RFC-0081's own entries below —
  #548 (2026-07-13) landed that remaining work; see those RFCs' own entries.
- **RFC-0037** *(implemented 2026-07-13, was integrated 2026-07-13)* — Return-Position
  `impl Aspect` — opaque, monomorphised-per-function return types. Integrated into
  `reference/spec/declarations/index.md` right after the parameter-position `impl
  Aspect` shorthand. Worked example checks composition with RFC-0082 (Associated
  Types): a function returning `impl Container` still resolves `Container::Item`
  correctly through the caller's method calls, since the opaque type is a real
  concrete type internally, erased only from the caller's naming surface. Implemented
  (issue #544): per-quantified-var opaque metadata, linked/unlinked discrimination,
  definition-time bound checking, and real opacity enforcement (T0018) checked
  incrementally per-constraint rather than once at the end of solving (the
  end-of-solve version can't tell a legitimate `impl Aspect`-to-`impl Aspect`
  pass-through apart from an actual violation). Independent review found and fixed a
  real `TypeVar`-generator bug that aliased independent opaque-returning calls once
  three or more appeared in one scope, and that the opacity check itself had been
  left entirely disconnected (never called) despite existing in the source.
- **RFC-0060** *(implemented 2026-07-14, was integrated 2026-07-11)* — Aspect Impl
  Coherence — orphan rule, overlap detection, closed-world assumption, auto-impl
  coherence participation, negative-impl priority. Integrated into
  `reference/spec/declarations/index.md` as a new section; also surfaced a real,
  unrelated docs bug while integrating (RFC-0033's recommended error code T0014 was
  already claimed by this RFC's own orphan-rule error, so RFC-0033 was corrected
  rather than silently colliding). Implemented across issues #542, #547, #552, and
  #548: orphan-rule enforcement, concrete and blanket-aware overlap detection,
  blanket-impl-aware closed-world negative-bound discharge, and negative-impl
  priority over blanket positives. RFC-0096 still owns the separate auto-impl
  mechanism itself, but that is no longer part of RFC-0060's unimplemented surface.
- **RFC-0097** *(implemented, confirmed 2026-07-20)* — Orphan Rule for
  Bare-Parameter Blanket Impls. RFC-0060 §1's orphan rule assumes every impl target
  has an outermost type constructor to check — but a bare-parameter blanket
  (`extend<T: Bound> T: Aspect`, the exact form RFC-0060 §3/§5 and RFC-0206 §2 (formerly RFC-0080 §1.2) all
  use as their own running example) has none. Formalizes that target-locality is
  vacuously unsatisfiable for this shape, so such an impl is permitted only via the
  aspect side; no new syntax, no new error code (reuses T0014), no new
  overlap-detection machinery (the orphan-rule fix alone confines any one aspect's
  bare-parameter blanket to a single module). Opened 2026-07-11, same review pass as
  RFC-0096. Integrated into `reference/spec/declarations/index.md`, expanding the
  existing "not covered by this section" deferral note (added while integrating
  RFC-0036) into full spec content with its three worked examples. **Fixed
  2026-07-20:** the frontmatter had claimed `implemented` since integration, but
  `coherence.rs`'s `outermost_id` had no explicit case for "target is the impl's own
  generic parameter" — it happened to return `None` for one by incidental
  name-resolution failure (a bare generic parameter name is never registered in
  `names.symbols`), not by a deliberate check, the same fragile-by-accident pattern
  #545 and #549 each had to fix for their own target shapes. Landed the real check:
  `outermost_id` now takes the enclosing impl's own generic parameter names and
  explicitly returns `None` for a bare `Named(name, [])` matching one of them,
  before ever falling through to name resolution — same observable behavior, now
  deliberate and immune to `resolve_id` someday changing underneath it. Verified
  against both existing fixtures
  (`bare_parameter_blanket_foreign_aspect_is_orphan`,
  `bare_parameter_blanket_local_aspect_permitted`) plus the full suite (546
  integration + 119 unit tests, `cargo clippy --release --lib — -W
  clippy::pedantic` clean) — zero regressions, since the change only narrows an
  already-`None`-producing path to be explicit rather than changing any outcome.
- **RFC-0072** *(implemented 2026-07-12, was integrated 2026-07-10)* — Negative Bounds
  — `T: !Aspect`. Integrated into `reference/spec/declarations/index.md`; its own
  stale bracket-channel allocator examples (`@[r] T`) fixed first. Implemented (issue
  #547): enforcement at all four function-call-expression branches plus generic
  struct/enum literal construction, by inverting the same lookup the positive-bound
  check already uses (this also means negative impls, RFC-0081/#552, are correctly
  consulted for free). §2.3 Copy-implies-!Drop implemented as a narrow, name-literal
  override, per the RFC's own "do not generalize" wording. **Update 2026-07-13:**
  that shared lookup was `impl_aspect_env_has` at the time #547 landed — since
  corrected, while implementing RFC-0036/#545, to `type_satisfies_aspect`, which also
  consults conditional impls (`impl_aspect_env_has` alone can't see those, so a
  negative bound against a conditionally-implementing type was being evaluated
  incorrectly until this fix). Blanket-impl-aware discharge (RFC-0060 §3's fuller
  closed-world form) was blocked on RFC-0036/#545; that dependency has now landed,
  unblocking it. **Update 2026-07-13 (later):** #548 landed the discharge/priority
  logic itself — the `TODO(#545)` comments at each check site are resolved.
- **RFC-0078** *(implemented 2026-07-12)* — Bottom Type `!` — subtyping, coercion, match
  exhaustiveness, inhabited-singleton coercion, `-> !` returns. Integrated into
  `reference/spec/types/index.md`; §4.2's stale pre-split allocator syntax fixed first.
  Implemented in metel-core sprint/25 (issue #538): `!` surface syntax (grammar),
  `panic(msg)` native, general uninhabited-variant exhaustiveness (subsuming
  `Result<T, !>` as the general rule's special case rather than a hardcoded one),
  inhabited-singleton coercion, and `-> !` divergence checking. §4.2 (allocator
  collapse) intentionally out of scope — depends on RFC-0063's allocator syntax,
  not yet implemented.
- **RFC-0081** *(implemented 2026-07-12, was integrated 2026-07-10)* — Negative
  Impls — `extend Type: !Aspect;`. Syntax, finality (conflict with a concrete
  positive impl), and the orphan rule are implemented and tested (issue #552).
  Negative-bound consultation (SS2.3) is now implemented too (issue #547,
  RFC-0072/2026-07-12): `T: !Aspect` checking inverts the same
  `impl_aspect_env_has` lookup (since corrected to `type_satisfies_aspect`, see
  RFC-0072's entry above), which already excludes negative impls, so this
  composes correctly with no extra work. Priority over blanket impls (SS2.1) was
  a property of RFC-0036 (issue #545) — that RFC is now implemented (2026-07-13),
  and `register_aspect_impl` already refuses to register a negative impl as
  positive, so this composes correctly. **Update 2026-07-13 (later):** #548 landed
  the dedicated priority check itself (a `neg_impl_env` registry table consulted by
  `type_satisfies_aspect` before either positive path) — a concrete negative impl now
  overrides a blanket positive impl for its exact instantiation, without disturbing
  the existing negative-vs-concrete-positive conflict rule (§2.2/#552, confirmed by
  a regression this fix initially introduced and then corrected).
- **RFC-0082** *(implemented 2026-07-13, was integrated 2026-07-10)* — Associated
  Types. Integrated into `reference/spec/declarations/index.md`; stale
  `Region`/`@[r]` naming corrected to `Alloc`/`@a`, and §7 (amending retracted
  RFC-0069's `SubRegion`) marked historical-only rather than integrated. Implemented
  (issue #546): §1/§1.1/§1.2 declaration + bound enforcement + bare-name sugar
  (in both directions — explicit `T::AssocType` and an aspect's own bare-name
  method signatures, for concrete impls and generic dispatch alike), §2 impl
  completeness (new error code T0017), §3/§3a real projection resolution with
  ambiguity detection (T0013), §4 equality constraints
  (`Aspect<AssocType = Concrete>`). §6 object safety was blocked on RFC-0008
  (`dyn Aspect`); RFC-0008 is `4-implemented` as of 2026-08-30, and the
  associated-type object-safety rule now lives in
  `spec.declarations.aspects.dyn-aspect.legality-4` (RFC-0008 §3b), tested by
  `neg_28_dyn_aspect_associated_type_in_signature_not_object_safe.mtl`.
- **RFC-0083** *(superseded 2026-07-12, was integrated 2026-07-10)* — Public Value
  Exports (`pub let`). Reached `3-integrated` requiring "constant expression"
  initializers, a concept it never specified — deferred to RFC-0092, which only had it
  as an open question. Folded into RFC-0092 §0a instead of implementing as drafted; see
  the RFC-0083 fold note above. `modules.md`'s `pub let` section reverted to
  pre-integration wording. Codeberg issue #539 (tracking) closed unimplemented.

## Linear types / closures / concurrency

- **RFC-0096** *(superseded 2026-12-04 by RFC-0080)* —
  Auto-Impl Aspects — Compiler-Recognized Structural Aspects — formalizes the
  compiler-intrinsic recognition list (`Send`/`Sync`/`Linear`), the shared structural-
  composition algorithm RFC-0080 §3.2/§4.2 and RFC-0089 §2 each independently assumed
  without ever stating, generic-type handling via an implicit RFC-0036 conditional
  impl, why `Drop` is *not* a fourth instance despite RFC-0061 §5's heading, and how
  `HasField`/`Lacks` (RFC-0090) is related but distinct (a family with existential
  satisfaction, not a fourth fixed marker). Was `0-draft` and untracked despite already
  being a real dependency of scheduled work — **RFC-0161's own text: "Depends on
  RFC-0096 (hence v0.13.1)"** — and RFC-0080's `Send`/`Sync` (also v0.13.1). Milestoned
  to match, ahead of the linear-types cluster below that also needs it. Seven open
  questions, none look acceptance-blocking on their face; UQ3 (no stated reference
  rule for `Linear`) is explicitly flagged as RFC-0089's to close, not this RFC's.
- **RFC-0089** *(under review, reopened 2026-11-30; #953)* — Linear types, the ownership classes,
  and generic `Discard` requirements. Sections 3 to 5 moved to RFC-0215.
- **RFC-0260** *(under review again 2026-12-08, #2241)* — Terminal operations for explicitly linear nominal types and the
  optional checked `Dismantle` aspect. Split from RFC-0089.
  [Terminal operations prior art](https://github.com/metel-lang/metel-docs/blob/main/architecture/reports/linear-terminal-operations-prior-art.md).
- **RFC-0261** *(under review again 2026-12-09, #2242)* — Explicit destructor suppression: a type with its own
  `Drop` is opened only on `self` in its own by-value methods in its defining module, which suppresses its `drop`; no
  `dismantle` marker (decided 2026-12-08). Briefly marked superseded by RFC-0260 on 2026-12-08, then restored.
- **RFC-0283** *(under review 2026-12-09, #2415)* — Panic unwinding and destructor semantics: a panic unwinds
  whether or not it is handled, nested panics continue, and `Copy` and `Deinit` stay exclusive (the rename is
  RFC-0284). Holds the amendments to RFC-0071 decided in metel-docs#874.
- **RFC-0284** *(integrated 2026-12-09, #2416; rename and receiver implemented in metel-core#2420, `discard` with #261)* — `Deinit`: `Drop` is renamed `Deinit` and `drop(x)` `discard(x)`,
  and `deinit` takes `self` by value (reversing metel-docs#50). Implementation and sweep: metel-core#2414.
- **RFC-0285** *(implemented 2026-12-09, #2417; metel-core#2419)* — `Deinit` without an object-safety exception: a by-value method is object-safe,
  callable on an owned object, which it consumes. Removes the `call_once` and `deinit` exceptions; carries RFC-0268's rule.
- **RFC-0091** *(superseded 2026-12-04 by RFC-0147, RFC-0137, RFC-0150 and RFC-0175)* —
  Linear Records — per-field multiplicity via **Option C: automatic downgrade** — a
  mixed-multiplicity struct's binding type changes at the point of partial consumption
  through record recomposition, no explicit `.to_record()` call needed, the "fuller
  vision" layered on top of RFC-0089 alone (which already satisfies RFC-0063 §9 item
  5's deadline without this RFC). The long-standing borrow-before-downgrade blocker is
  resolved via strong-update-on-the-brand in the RFC's own text, not left open — still
  needs re-checking against RFC-0119's current shape rather than the
  superseded RFC-0090 draft this RFC was originally written against. Re-promoted
  alongside RFC-0089 (companion issue), same v0.21.1 lane, same reasoning.
- **RFC-0049** *(superseded 2026-10-29 by RFC-0194)* — `linear fun` Type System. Built on the refused RFC-0046; its
  questions (unconsumed closures, captured linear values, subtyping) are answered by RFC-0194 against the shipped closure model.
- **RFC-0262** *(under review, #2259)* — Inferred Closure Capabilities. Infer
  literal call capabilities from capture ownership and mutation, and check the written public
  callable contract.
- **RFC-0273** *(draft 2026-12-04, split from RFC-0262)* — Named Capture Initializers. `[name = expression]` evaluates
  once when the closure is created, and replaces the `[x.clone()]` form. Not planned for a release.
- **RFC-0050** *(**integrated 2026-09-01**; v0.13.0, #803; impl metel-core#925)* —
  Closure Capture Lists — `[&var count, &config, buf, prefix.clone()]` prefix on a closure
  literal. Specifiers: `&var`/`&` by reference; **bare `ident` = by-value** (copy for
  `Copy`, **affine move** for non-`Copy` — `let y := x` semantics); `[ident.clone()]` for
  an explicit independent copy. The list is **semantically required** whenever a closure
  captures a free non-`Copy` local or captures by `&`/`&var`; omissible only for
  `Copy`-only / no-free-variable closures. Exhaustive once present. The `move` specifier
  was dropped 2026-08-31 (an affine move needs no keyword) and ownership-transfer capture
  then folded back in as bare `[buf]` for non-`Copy` — no keyword, per **RFC-0157 D5**,
  **now decided (2026-09-01, language owner): the closure-capture default is `move`** —
  which also removes RFC-0006's per-call environment re-clone (env moved in once,
  read/mutated in place). One hard change, no `--edition` gate. **Accepted 2026-09-01**
  with RFC-0153, as one v0.13.0 feature area with RFC-0134 (#269) / RFC-0152 (#901); six
  adversarial-review passes applied, all seven Resolved Questions closed. `[...]` composes ahead of
  RFC-0154's base literal spelling.
- **RFC-0134** *(**integrated 2026-09-01**; v0.13.0, #269; impl metel-core#925)* — Closure Call
  Capability — the type-level
  distinction `metel-core#269` needs (does calling a closure consume a non-`Copy`
  capture) to make move checking sound for closures, blocking `metel-core#267`
  (enable move checking by default). Scoped as an affine question, deliberately not
  waiting on RFC-0028's linear-types tower — affine
  is a recorded decision with a stated reopening condition, not an open question.
  Carries **two** multiplicity fields on `Type::Fun` (call, and by-value-use — the
  latter is §1's `Copy` rule, which has nowhere else to live since captures aren't in
  the type). §3's `once`/`many` qualifier prefixes the base function-type spelling,
  which is **RFC-0154**'s concern (`§3a` split there 2026-08-30). **Accepted alongside
  RFC-0152 (co-requirement):** the exact-match multiplicity proposal was withdrawn as
  unusable and replaced with **first-order directional matching** (a `many` value
  satisfies a `once` slot at argument / ascription / return sites), whose first-order
  form is RFC-0152; RFC-0134 depends on that half and the two move to `accepted`
  together. The stale "`use_multiplicity` vs the two `Copy` implications" note is
  resolved (this RFC touches only move-checking `Copy`; the aspect split is
  metel-core#739); §2's predicate (runs on the move checker's own CFG;
  conservative reachability) and the "calling a `once` closure consumes the callee place
  at the call expression" operational rule are now stated spec-precisely.
  **Amended 2026-08-31:** `many` is the **default**, `once` is always written; §2 is now a
  *check* against that default (a `many`/unqualified closure that moves a non-`Copy`
  capture is an error at the definition site), and §3's inference-of-required-multiplicity
  machinery — including the unresolved generic-body path and the bodyless-decl special
  case — is **dropped** (the default covers them). Net simplification; RFC-0152
  co-requirement and v0.13.0 target unchanged. Pairs with RFC-0050's v0.13.0 amendment,
  and **RFC-0153 (mutation axis) now co-lands in v0.13.0** — `Type::Fun` ships with all
  three multiplicity fields (`call_multiplicity`, `use_multiplicity`, `call_mutation`) at
  once. Target v0.13.0 (metel-core#269).
- **RFC-0135** *(refused 2026-11-02, opened 2026-08-13; metel-core#892)* — Multiplicity for Ordinary Types — companion
  to RFC-0134, not a dependency of it. Reframes `Copy` as `many` applied to a type's
  by-value-use operation rather than a closure's call operation — same axis RFC-0134
  already uses, named there (§5) but designed here. For named types (`struct`/`enum`)
  this replaces `extend TypeName: Copy;` with a declaration-site `once`/`many` qualifier;
  for structural types there is no single mechanism to rename — records can never be
  `Copy` today (RFC-0071/RFC-0123), tuples have no impls at all (RFC-0061 §6), and only
  function pointers have a working one (RFC-0061 §7.2). Interacts with **RFC-0071**
  (Ownership and Move Semantics, affine-by-default foundation — see Aspect system core,
  below) more than with RFC-0134 itself. **Milestoned v0.14.2** (metel-core#892) —
  alongside #702 (v0.16.0) and #263 (v0.15.0)'s structural-types
  Copy cleanup, which §3 describes but does not fix. Acceptance blocker: Open Question 3
  (migration — breaking rename vs. permanent alias vs. deprecation window). **RFC-0157
  recommends the `Copy` → `many` rename not proceed** (throws away the most transferable
  Rust term for an internal-consistency gain); RFC-0135's disposition — refuse, narrow to
  de-cruft, or fold into RFC-0158 — is a call for its own review.
- **RFC-0157** *(**integrated 2026-09-01**; v0.13.0, #918; impl metel-core#925)* — Closure Capture Default (Move)
  — **D5 DECIDED (2026-09-01, language owner): the closure-capture default is `move`.**
  Everywhere else in Metel a non-`Copy` value used by value is moved (RFC-0071); RFC-0006
  made closure capture the one clone exception. D5 removes it: by-value capture follows
  `let y := x` (settles RFC-0050's deferred question as "no keyword"), a capture list is
  required the moment a move would occur (OQ4), and RFC-0006's per-call environment
  re-clone is removed with it (env moved in once, read/mutated in place — RFC-0153 §1a).
  Mechanism: RFC-0050 (#803) + the RFC-0134 amendment (#269), one hard change at v0.13.0.
  RFC-0006 → `spec_status: pending`, `amended_by`. Accepted as part of the v0.13.0 closure
  cluster. *Originally "Copy and Clone Model Re-analysis"; the regular-value `Copy`/`Clone`
  model critique (D1–D4, P0–P3, prior art) was extracted to **RFC-0162** on 2026-09-01.*
- **RFC-0162** *(superseded 2026-11-16 by RFC-0206, RFC-0207, RFC-0212, RFC-0213; #924; opened 2026-09-01)* — Copy and Clone
  Model — Regular-Value Design Space — the longer-horizon half split from RFC-0157.
  Drawbacks D1 (implicit-copy use-site invisibility + API-stability hazard), D2 (two-aspect
  split), D3 (`Copy`/`Drop` exclusion, RFC-0071 §4), D4 (six-mechanism non-uniformity),
  **D6** (2026-09-02 — affine semantics is switched off by an *ordinary aspect impl*, and
  would be switched off by a metaprogramming annotation once `#derive` exists: RFC-0093
  makes a `Copy` deriver an unremarkable registration, and nothing forbids one);
  design space P0 → P1 (closed implicit set) → P2 (no implicit copy) → P3 (unify on
  `once`/`many`), plus **Axis C** (where the grant lives: aspect / declaration keyword /
  attribute) and **P4** (keep the model and the name, move the grant to `copy struct Foo`,
  reusing the keyword RFC-0163 already reserves — a direct competitor to RFC-0135's
  declaration qualifier, without the rename); Rust/C++/Swift/C#/Hylo prior-art survey,
  which on Axis C finds Rust the sole outlier (everyone else decides copyability at the
  declaration and puts it out of reach of macros). **Recommendation:** keep Rust's
  regular-value model — no rename (not `many`, not `Dup`), no P1/P2/P3, accept D1; the only
  endorsed value-side changes are RFC-0158 (`Clone`/`Share` split) and relaxing the
  `Copy`+`Drop` ban *if* a soundness argument holds — **it does not dispose of P4**, whose
  familiarity cost is zero. **Milestoned v0.14.2** — the "decisions"
  release that gates the ownership core, alongside RFC-0135 (RFC-0155 follows in v0.18.1); nothing here
  blocks v0.13.0. Five open questions carry reopening conditions (D1 severity, D3
  soundness, RFC-0135 disposition, P4/keyword-vs-aspect, may `Copy` ever be derived).
- **RFC-0158** *(draft again 2026-12-04, was under review, opened 2026-08-31; **v0.14.2**, #919)* — Share and Clone: Separating Aliasing from
  Duplication — split out of RFC-0157's "Axis B, second cut," then narrowed to **purely
  additive**. `.clone()` is specified two ways: RFC-0206 §1 (formerly RFC-0080 §1.1) ("independent owned value")
  vs. §1.2 ("incrementing a reference count") — and `rc.clone()` (RFC-0076 brand-preserving,
  same cell) is the latter. Keeps `Copy` and `Clone` unchanged; tightens `Clone` to mean
  independent duplication only; adds a new **`Share`** aspect (`fun share(self: &Self) ->
  Self`, another handle to the same state; handle-category types only — `Rc`/`Arc`, never
  blanket, never implied). `vec.clone()` untouched; `rc.clone()` → `rc.share()` (plain
  cutover — `Rc` is `0-draft`). No rename, no implicit-copy change, no `#derive` change.
  Amends RFC-0206 §1 (formerly RFC-0080 §1); RFC-0074/0076 `Rc`/`Arc` implement `Share`. Mirrors Rust's
  `Claim`/`Share` direction; one of the two value-side changes RFC-0157 endorses.
- **RFC-0152** *(**integrated 2026-09-01** with RFC-0134; v0.13.0, #901; impl metel-core#925)* —
  Function-Type Multiplicity Widening — a one-directional coercion: a function value is
  usable where a *less* permissive multiplicity is expected (`many` call → `once` call
  slot; `Copy` → non-`Copy`), never the reverse, at **first-order sites** (argument /
  ascription / struct-field-init / return). A **co-requirement of RFC-0134**: RFC-0134's
  `once` qualifier is not sound-and-usable without it, and RFC-0134's exact-match
  alternative was withdrawn — the two transition together. Scoped clean: the
  higher-order / contravariant case and the `Type::Fun` subtype-lattice question were
  split out to **RFC-0155** the same day, so the two remaining Open Questions are
  spec-refinements, not gates. Below the first level of nesting an exact match is
  required (a sound under-approximation); struct fields stay invariant. Target v0.13.0;
  tracker metel-core#901.
- **RFC-0155** *(superseded 2026-12-04 by RFC-0232)* — Higher-Order Function-Type Multiplicity Variance.
  RFC-0232 section 3 states the variance of nested function types.
- **RFC-0166** *(**implemented 2026-09-03**; metel-core#946; **v0.13.0**)* — Written Function
  Types Lower to Move-Only — the conservative v0.13.0 slice split out of RFC-0163. A written function type
  has concrete **`Move`** use-multiplicity; a `Copy` function value is accepted where
  `Move` is required by moving (the ownership lattice, not a special rule); `Copy`-ness is
  forgotten at the boundary and not re-derived; nested function types match the use axis
  exactly. **Deletes** `typeinference`'s Copy-to-Move guess exposed by the closure cluster.
  **No `copy` qualifier, no `Erased` state, no keyword reserved** — those are RFC-0163.
  Sound under every RFC-0162 Axis-A position (P0/P1/P4) and harmless under P2. Forward-
  compatible: `Move` refines to `Erased` under RFC-0163 with no source break.
- **RFC-0163** *(superseded 2026-12-04 by RFC-0219 and RFC-0232)* — Function-Type Use-Multiplicity Surface.
  The `copy` qualifier is RFC-0219, and a bare function type is `dyn Call` with no `Copy` (RFC-0232 section 1).
- **RFC-0153** *(**integrated 2026-09-01**; v0.13.0, #902; impl metel-core#925)* —
  Closure Mutation Axis — the third `Type::Fun` field RFC-0134 §4 reserves and §5
  constrains (compose with `once`/`many` as an independent prefix). Records whether
  invoking a closure needs *exclusive* (`&var`) access to a capture — Rust's `FnMut`.
  **`reading` is a fixed default (RFC-0134-style verify-not-infer), `mut` is written.**
  A `mutating` call is an **exclusive borrow of the callee lvalue place** for the call's
  duration (`&var self`-shaped, **not** a consume; no overlapping/reentrant calls);
  `use_multiplicity` (`Copy`-ness) is fully independent — all 2×2×2 field combinations are
  well-formed. **Widened 2026-08-31:** it also reverses RFC-0006's per-call
  environment re-clone for `mutating` closures — their by-value captures live in **one
  inline environment cell held by the closure value** and are **written back** so mutation
  persists across calls (the returnable counter / `move ||` + `FnMut` case, which the
  closure model otherwise cannot express — RFC-0134 §5). Lands as one hard change with
  RFC-0157's D5 (no edition gate — Metel has no public users); sequenced after
  RFC-0134/RFC-0152. **Co-lands with RFC-0134 in v0.13.0** — `call_mutation` ships in
  `Type::Fun` alongside RFC-0134's two fields, so the type carries all three multiplicity
  axes at once. **Accepted 2026-09-01** with RFC-0050; Open Question 1 closed — the
  qualifier keyword is **`mut`**. Six adversarial-review passes applied; `[&var x]` ⇒
  `mutating`; a permanent runtime in-call flag + interim static rule cover reentrancy /
  callee-eligibility before RFC-0122 (§2f). **`dyn Callable` erasure is no longer in
  scope** — it moved to **RFC-0161** (v0.13.1) so the v0.13.0 cluster ships monomorphic.
  Carries an Alternatives section: the two axes as **independent marker aspects**
  (`Callable<A,R>` + orthogonal `CallMany` / `CallShared`, auto-impl per RFC-0096) on a
  per-closure anonymous type — under which RFC-0152's widening dissolves into
  bound-subsetting; that is now RFC-0161's design space. Tracker metel-core#902 (v0.13.0).
- **RFC-0161** *(integrated 2026-12-03, accepted the same day, #2136)* —
  Callable Object Contract. Three ordinary aspects, one per receiver: `CallOnce`, `CallMut`
  requiring it, `Call` requiring that, each taking the argument row as one parameter. Written
  function types get them from the compiler; a user type writes each. Call syntax and
  bounds (Phase A); the callable objects are RFC-0232's (Phase B). Needs `requires` with aspect
  arguments. Open ends are recorded as GAP-FUNCTIONS-008, 009, 011, 012, 013, 014 and GAP-DECLARATIONS-008.
- **RFC-0169** *(draft again 2026-12-04, was under review, opened 2026-09-22; metel-core#1245)* — Mutable-By-Value
  Receivers and Parameters. `var self` and `var name: T` make a by-value parameter a mutable
  binding for the body. Local to the body: no part of the signature, the function type or
  aspect conformance. RFC-0161 does not depend on it.

- **RFC-0164** *(draft again 2026-12-04, was under review 2026-11-20, #2123; opened 2026-09-02)* — Mutating Closures with a
  Propagating `?` Are Call-Once — follow-up to RFC-0153. A `var` (mutating) closure whose
  body can propagate an error out via `?` is classified `once`: an implicitly-chosen
  mid-mutation exit (any `?` in the body, position determined by runtime error, not the
  author) should not leave a live value a caller can invoke again over an incidental
  partial state. Explicit `return` is unaffected — that exit point is designed. Rides
  RFC-0134 §2's existing CFG analysis; `once` consumes at the call expression so the
  "what partial state is it in" question never arises. This is **Option B** from
  RFC-0153's early-exit review; v0.13.0 shipped the reword-only alternative (a
  `?`-propagating `var` closure stays callable, described as an ordinary mutated value not
  a resumable one), and this records the tightening for v0.13.1. Alternatives weighed:
  status quo, runtime poison, transactional rollback. 4 OQs (reachability standard,
  nested-closure `?`, `[&var x]` scope, diagnostic). Opened as RFC-0163; renumbered to
  0164 (0163 taken by Function-Type Use-Multiplicity Surface).
- **RFC-0154** *(**implemented 2026-09-02**; **v0.13.0**; #903; impl metel-core#903)* — Pipe Notation for Closures
  and Function Types — split from RFC-0134 §3a. Replaces `(...)` for both the closure
  literal and the function type with `|...|`: `|x, y| { body }` (block only; return type
  inferred when omitted) and `|A, B| -> C` (`->` and return type mandatory in a written
  type). RFC-0041 (`4-implemented`) was right to drop `fun` but chose `(...)`, which
  collides with grouping, calls, and — anticipating RFC-0151's `(A, B)` record type —
  ambiguously with tuple/record types. `once` (RFC-0134) and `var` (RFC-0153) prefix the
  `|`; `&` / `&var` wrap outside those. **Supersedes RFC-0041 `closures.legality-1`–`3`**:
  the mandatory `->`-before-body was RFC-0041's disambiguator, and `|...|` carries that
  itself. §5 (nested function types) is a **non-enforced style recommendation**, not a
  parse rule — `->` is right-associative so `|A| -> |B| -> C` is unambiguous. `copy` is
  **not** pre-declared — RFC-0163 owns it. Grammar questions resolved 2026-09-02; F1–F11
  adversarial pass applied. **Carried into `3-integrated`**: reword
  `first-class-functions.legality-1` / `closures.legality-1`–`3` to `|...|` and re-anchor
  their fixtures (umbrella checklist on #903). Co-lands in v0.13.0 with RFC-0160; rejects
  RFC-0134 §3a's `fun(T) -> U` as a revert of RFC-0041.
- **RFC-0003** *(draft again 2026-12-04, was under review, corrected 2026-08-24; scheduled 2026-08-27)* — Concurrency Model — fiber handles,
  channels, `select`, `Send`/`Sync`, aspect-based desugaring (`Spawnable`/`Sendable`/
  `Receivable`/`Selectable`), and a crate-wide pluggable-runtime mechanism (swap the
  scheduler via a type alias at the crate root, resolved by ordinary type inference).
  Corrected 2026-08-24: its own "Decision" section claimed "Accepted" despite sitting in
  `0-draft/`; several of its dependencies (RFC-0001, RFC-0002, RFC-0025, RFC-0028,
  RFC-0043) are now superseded or refused, including the one it leaned on for "the
  linearity checker enforces fiber handles must be joined or detached" (RFC-0028,
  refused, no replacement RFC exists). Pointer/reference syntax updated throughout
  (`*T`/`*mut T` → `&T`/`&var T`); the `Arc<T>` section shrunk to point at RFC-0074
  instead of independently re-deriving it. See `reports/substructural-types/
  structured-concurrency.md` (metel-docs-internal) for the actively-maintained
  continuation of this RFC's open questions (the join-guarantee mechanism specifically).
  Tracked by metel-core#832 in v0.21.1 for design settlement after the v0.20.0
  ownership/lifetime substrate. `GlobalGc` is downstream; local non-sendable GC does
  not wait for the concurrency RFC.
- **RFC-0140** *(draft again 2026-12-04, was under review, opened 2026-08-25)* — Algebraic Effects — `effect`
  declarations desugar to aspects, `handle` desugars to an aspect impl wired through the
  call stack as an implicit bracket parameter; the suspended computation is a first-class
  `@Heap Continuation<V, R>`, affine and one-shot by ordinary ownership rules with no
  effect-specific mechanism. Formalizes `reports/substructural-types/algebraic-
  effects.md` (metel-docs-internal, `status: active`). Most of the safety story falls
  out of RFC-0071 (affine ownership/`Drop`)/RFC-0063 (allocator-tag sendability) applied
  to one new value type; the real tensions are RFC-0067's `&r var T` borrows captured in
  a continuation (restricts async handlers to synchronous resumption), a new
  linear-value-at-effect-site check `linear-types.md` doesn't have yet, and RFC-0010's
  `${...}` full-expression scope making string interpolation an undeclared
  effect-performance site. Carries two pre-registered `2-accepted` blockers from the
  source report's own header: Koka's `fun`/`ctl`/`final ctl` split (this design currently
  allocates a continuation for every operation uniformly) and the interpolation question
  above. Tracked by metel-core#834, milestoned v0.21.1 (new milestone, created
  specifically for this RFC — the furthest-out existing milestone was v0.17.0).
- **RFC-0245** *(draft, opened 2026-11-22)* — Effect Rows and Marker Effects — a checked
- **RFC-0249** *(integrated 2026-12-17, v0.18.0; implementation metel-core#2553)* — Lang items and native bindings. Each lang item is a std-only attribute of its own in `std::lang` (`@lang::copy`, `@lang::some`, `@lang::i64`), so a misspelled key is an unresolved name and each key has its own positions; the spec defines the key set. bare `@native` binds a host function, method or opaque type by the declaration's identity (its path; for an aspect method, the impl's identity, `std::core::u32::From<i64>::from`), with signatures checked against the host, retiring `native(@path)` and `NativeBinding` (#2559). Opaque host types (`@lang::i64 @native pub type i64;`) declare the primitives and `String` in std (#2463). Replaces the `implicit` and `auto` aspect properties, spelling-keyed special cases and the `builtins!` table; `declared` and `derivable` stay until meta-aspects (RFC-0237, RFC-0238). Each RFC that adds a compiler dependency adds its key. No Metel-Core change.

## Small, mostly standalone syntax/ergonomics items

- **RFC-0004** — `main()` return type — should it return `Result`?
- **RFC-0185** *(implemented, v0.15.0)* — Remove type-directed dereference. Retires the implicit read-copy out of a
  reference (RFC-0067a §3a): reading through a reference is always `*r`; selector auto-deref
  stays. It is RFC-0112's declined "Strict Go" alternative and supersedes it. Tracked by
  metel-core#1596; implemented by metel-core#1631.
- **RFC-0183** *(integrated 2026-11-07, #1594)* — Initialization-only `:=`. `:=` introduces a name; plain reassignment returns
  to `=`; compound operators unchanged. Amends RFC-0136 (its "kept" axis does not describe
  reassignment). Open: whether assignment stays an expression (the `f(x = 1)` overlap
  RFC-0136 incidentally removed, RFC-0100). Tracked by metel-core#1594.
- **RFC-0184** *(implemented 2026-10-26 — metel-core#1595, #1625)* — Rename `Perhaps` to `Option`. Pure
  rename; `Some`/`None` and the methods unchanged. Reverses the "deliberate identity" rationale
  recorded in RFC-0098; familiarity won. Hard cut with a `T0003` hint ("`Perhaps` is now
  `Option`"), no alias; `Option` stays shadowable like `Result` and `List`; RFC-0182 was
  rewritten to say `Option`; dated posts stay as records.
- **RFC-0182** *(implemented, v0.15.0)* — `?` on `Option`.
  Early-return `None` from an `Option`-returning function;
  the operand and return type constructors must match, and the mixed cases stay errors
  (bridged by `.ok_or`/`.ok`). Replaces the `?`-on-`Option` rejection in
  `functions.md`; supersedes the unresolved parts of refused RFC-0079 §6 and its Open
  Question 4. Tracked by metel-core#1593 (report: #1589).
- **RFC-0186** *(implemented, v0.15.0)* — Rows as an operator on record parameters. Removes the `row` generic kind and replaces
  `where all R: A` with `where ..R: A`: a parameter is `record R`, `..R` is its row (`..` stays an
  unpacking operator), and the field-wise constraint is `where ..R: A`, with no keyword (amended
  2026-10-27, metel-core#1653; the interim `each` never shipped). Amends RFC-0121 and RFC-0123 and
  respells the quantifier RFC-0125 reuses for packs; RFC-0146, RFC-0174 and RFC-0175 use the syntax it
  replaces. The single change to row declarations (RFC-0187 and RFC-0188 do not touch them). Tracked by
  metel-core#1597.
- **RFC-0187** *(refused 2026-11-07; opened 2026-10-21)* — Anonymous record delimiters — anonymous records
  written `{| … |}` so they never collide with a block (retiring RFC-0116's "the block wins" rule and
  the `({ .x = 1 })` workaround). Syntax only: the semantics of records are unchanged. With RFC-0183's `=` assignment
  it also removes the `{ .x = 1 }` record-versus-block collision. Label spelling is RFC-0188 and the row declaration
  change is RFC-0186. Refused: RFC-0221 (dotted row labels) removes the single-pun collision and RFC-0151 §6 (`()` is `{}`) removes the empty-record case, so no delimiter is needed.
- **RFC-0188** *(superseded 2026-12-04 by RFC-0175)* — Label syntax — labels as compile-time values written `.name`
  and label variables `.[L]` (the spelling RFC-0175 uses, RFC-0151's numeric labels and RFC-0174).
  A row field is a label too, `.x` (RFC-0221). Syntax layer only: the semantics of label polymorphism are unchanged. The rows part of the original split was dropped
  in favour of RFC-0186.
- **RFC-0189** *(under-review 2026-10-28, #1661; opened 2026-10-28)* — Per-label negative row bounds — negative entries inside a row bound
  (`record R: { .x: f64, !token, !id: u64, .. }`), so one braces carries both polarities; `!{ … }` stays as sugar for
  an all-negative open row. Amends RFC-0118 and is additive. Settled 2026-10-28: no nested negation, typed negatives allowed, repeat the entry
  for several types. Negation before the type (`x: !T`) rejected 2026-10-28.
- **RFC-0190** *(draft again 2026-12-04, was under review 2026-10-28, #1637; opened 2026-10-28)* — Try aspect — `?` defined over `Try` (operand: `Output`,
  `Residual`, `branch`) and `FromResidual<R>` (return type), with `Result` and `Option` as the first two impls, so RFC-0182's
  closed rule generalises additively and user types can take part. The `From` error conversion becomes a bound on the core
  `Result` impl. Closes GAP-FUNCTIONS-004. Settled 2026-10-28: reflexive `From<T> for T` added to core, nothing in the prelude, no inference
  defaulting for user types, residuals are `Result<!, E>` / `Option<!>`.
- **RFC-0191** *(under-review 2026-10-29, #1663; opened 2026-10-29)* — One-field record update — `{ ..s, .a = e }` replaces a
  field the checker can see is present, with a value of the field's type; an absent label stays an addition and an undetermined
  one stays `T0012`. Amends RFC-0178 §2 ("no override"); no new syntax. Open: whether a replacement needs a marker at the site.
- **RFC-0192** *(draft again 2026-12-04, was under review 2026-10-29, #1664; opened 2026-10-29)* — Explicit type arguments for record parameters —
  a turbofish argument for `record R` is the record `R` (the remainder `..R` splices), pinned in declaration order alongside
  ordinary parameters. Amends RFC-0023's turbofish rule and closes GAP-FUNCTIONS-005 on implementation. `_` placeholders out of scope.
- **RFC-0193** *(implemented 2026-10-30, #1665, impl #1713; opened 2026-10-29)* — Named declarations write their signature — every parameter
  type is written and an omitted return type means `()` for every named declaration (free functions, methods, aspect-method declarations); there is no
  inference marker. For a private free function the compiler suggests a `let`-bound closure when it applies (not generic,
  recursive, used before its declaration, or extending a parameter's record). Function values in public signatures are written;
  there is no `pub` closure binding. Amends `functions.md` dynamics-1, RFC-0181 §1.1 and the `T0032` advice. Open: hard cut or warning window.
- **RFC-0194** *(under-review 2026-10-29, #1670; opened 2026-10-29)* — Linear closures and captures — a closure that captures a
  `Linear` value (RFC-0089) is itself linear: called exactly once, never dropped, body consumes the capture. Derived from the
  captures like `Copy`; no new syntax or type. Supersedes RFC-0049. Open: how "must-call" is written in a function type (with RFC-0163).
- **RFC-0195** *(implemented 2026-10-30, #1709, impl #1714; opened 2026-10-30; rewritten 2026-10-30)* — Local functions do not capture — a `fun` declared in a body is an item: naming a local of
  the enclosing function (or its type parameters) is `T0003`, with the closure as the fix. Reverses the first draft (a capture list on `fun`). Amends RFC-0173 D1.
  Replacements: RFC-0197 (generic capturing helper), RFC-0198 (recursive capturing helper). Fixes the #1708 inconsistency. Open: error code, enclosing type parameters.
- **RFC-0196** *(implemented 2026-10-30, #1710, impl #1718; opened 2026-10-30)* — Remove inferred let-polymorphism — an unannotated `let`-bound closure has one type; inference never
  invents type parameters. Kept: references to already-generic functions and written open-record closures. With RFC-0193, polymorphism is always written or declared.
  Open: keep the two forms (recommended), sequencing with RFC-0195 (capturing polymorphic helpers).
- **RFC-0197** *(draft again 2026-12-04, was under review 2026-10-30, #1711; opened 2026-10-30; revived 2026-10-30)* — Generic closures — a closure literal may carry a generic binder (type parameters, bounds, `where`,
  row facts), binder next to the parameters: `[caps] once var <T>|x|`. Written binders quantify, inference never does. The spelling of a generic or bounded helper that captures state, now that a `fun` does not
  (RFC-0195). Resolves GAP-FUNCTIONS-007 (#1668). Open: scope of the first version, captures that mention binder variables, monomorphization.
- **RFC-0198** *(draft again 2026-12-04, was under review 2026-10-30, #1667; opened 2026-10-30)* — Recursive closures — `let rec name := closure`: the name inside the body is the closure being called (call dispatch), not a captured
  reference, so the closure stays movable. Return type written, no `once`, no mutual recursion. Resolves GAP-FUNCTIONS-006 (#1667). Open: spelling, return type, dispatch confirmation.
- **RFC-0005** *(refused 2026-12-04, tracked as an issue)* — Warn on unreachable match arms — **empty stub, no content written.**
- **RFC-0014** *(draft again 2026-12-04, was under review 2026-11-20, #2122; panic is a non-resumable effect with handlers, arriving with effects; Drop runs during recovery)* — Panic Recovery. General, reactive question: can a running program
  catch a panic after it fires. See RFC-0142, its proactive sibling.
- **RFC-0142** *(under review 2026-12-15 for v0.18.0, metel-core#2558)* — Division by Zero and Checked Arithmetic Ergonomics. Written
  retroactively 2026-08-25, expanded 2026-08-27: division/remainder by zero and
  integer overflow both panic unconditionally today
  (metel-interpreter/src/evaluator/lvalue.rs), and neither has a type-safe or
  ergonomic alternative — never decided by an RFC. Surveys prior art for both
  separately (division: eight languages; overflow: six) and finds a real asymmetry
  between them — every language treats a zero divisor as strictly worse than
  overflow, because wrapping/saturating are coherent total answers for overflow that
  simply don't exist for division by zero. Lays out six options for division (status
  quo, an Option-returning checked_div, a NonZero<T> wrapper type making division
  total by construction, a fully Result-returning /, deferring to RFC-0014, or a
  lint) and seven for overflow (status quo, checked_*, wrapping_* and saturating_*
  — both already total functions, no wrapper type needed — overflowing_*, a
  contextual checked/unchecked block matching C#, or a lint), independently, without
  pre-selecting either — options-first by design, see its own Decision section.
  Also records, as a separate question settled 2026-08-26 (not by this RFC), that
  RFC-0007 D3 was amended to match already-shipped behavior (overflow panics
  unconditionally, no debug/release split — Metel has no such build-mode concept at
  all) rather than the implementation being changed to match D3's original text
  (metel-core#838, closed).
- **RFC-0015** *(refused 2026-12-04, `.yolo()` stays a method)* — Unwrap Syntax — `.yolo()` vs. a keyword (resolved in practice: `.yolo()`
  is already implemented as a method, though as an interpreter special case rather than
  real dispatch — RFC-0079, which formalized this, was refused 2026-07-10 as redundant
  with already-shipped behavior; the dispatch fix is tracked at
  https://app.clickup.com/t/86cap1wzb, not by this RFC).
- **RFC-0017** — Language Edition System.
- **RFC-0026** — Unsafe Blocks — deferred, depends on a stable memory-safety model
  (RFC-0028, refused — needs re-pointing at whatever supersedes it).
- **RFC-0027** — C FFI.
- **RFC-0033** — Field-Level Mutability — additive `let` field annotation.
- **RFC-0038** *(superseded 2026-12-04 by RFC-0008 and RFC-0252)* — `impl Aspect` in Struct Fields / Existential Types.
- **RFC-0131** *(under review 2026-12-15 for v0.18.0, metel-core#933; was draft again 2026-12-04, was under review 2026-09-01, #933; opened 2026-08-09)* — Hoist `let`/`var` Bindings to the Top of
  Their Containing Block — `fun` declarations are already hoisted (visible regardless of
  declaration order); `let`/`var` are explicitly sequential-only, an asymmetry that
  became a real constraint fixing metel-core#656/#658 (a nested `fun`'s eager,
  order-independent build had to be restricted to blocks with no `let`/`var` at all, to
  avoid the eager build serving a stale, pre-execution snapshot of one). Sketches three
  designs — TDZ-style hoisting with same-block redeclaration banned, full dynamic
  hoisting needing resolve-by-declaration-identity, or narrowing `fun` hoisting further
  via a free-variable check instead — without yet choosing one; the current shadowing
  example (`let x=1; fun get_x(){x}; let x=2;` — `get_x` must still see the first `x`)
  is the concrete case any design has to survive.
- **RFC-0128** *(refused 2026-12-04)* — Exportable Overload Sets and Shadow-versus-Extend Semantics.
  Overloading of free functions is removed (metel-core#2112).
- **RFC-0138** *(implemented 2026-08-27 — metel-core#736/#844)* —
  Generic Functions as First-Class Values — `functions.md`'s unqualified
  first-class-functions claim didn't hold for a `<T>`-declared named function: no
  value form at all, in any position, fully instantiated or not. Extends the
  existing closure let-polymorphism mechanism (deferred `scheme_env` instantiation,
  previously gated on the RHS being a syntactic closure literal) to also recognize a
  bare reference to an already-declared generic function, on both the inference side
  (re-generalizing the alias binding, a latent gap the closure case didn't have) and
  the construction side (a new scope-stacked `fn_table` sources the referenced
  function's own `params`/`body`). A higher-order argument whose receiving parameter
  is concrete instantiates directly against the expected type, no new runtime
  representation needed. Scoped to a bare reference and a higher-order argument, for
  both top-level and nested generic functions — rank-2 positions and a standalone
  turbofish-without-call value form stay documented as out of scope
  (`spec.functions.turbofish.legality-3`), each covered by its own negative
  fixture. Shipped in v0.13.0, metel-core#844.
- **RFC-0107** *(implemented 2026-07-21 — issue #559)* — Unqualified Enum Variants in Match
  Patterns — `Red` instead of `Colour::Red` in a match arm, resolved type-directed
  against the scrutinee's known enum (not a lexical-scope import, so no cross-enum
  collision risk). Generalizes the existing `Option::None`-only special case
  (`Pattern::None`) into a real mechanism; answers RFC-0101's Unresolved Question 1.
- **RFC-0108** *(implemented 2026-07-21 — issue #559)* — Reference-Transparent Match Scrutinees —
  matching a `&T`/`&var T` value directly (`match c { Colour::Red => .., .. }` for
  `c: &Colour`) instead of the current `T0001 cannot unify &Colour with Colour`, with
  no workaround available today (`*expr` doesn't parse — Metel has no general deref
  expression). Extends RFC-0067a's field-access/method-dispatch auto-deref-chain
  principle to match scrutinees, the one place it's currently missing — `self` inside
  method bodies and `for`-loop element bindings already get this transparency via their
  own separate, narrower mechanisms. Sibling to RFC-0107 (§2 there), not overlapping.
- **RFC-0111** *(implemented 2026-07-21 — issue #572)* — Unqualified Enum Variants in Expression
  Position — the expression-position half of RFC-0107, and the follow-up RFC-0107 §5
  explicitly left open. Bare `Red` / `Some { value: 5 }` / `None` resolved type-directed
  against the *expected* type (`let c: Colour = Red;`, return position, monomorphic call
  arguments), which is what finally lets `Literal::None` retire and makes `None` an
  ordinary variant rather than a privileged builtin. Deliberately declines the reverse
  variant→enum index RFC-0107 §1.4 anticipated as the resolution mechanism (action at a
  distance — an unrelated new enum would break distant code); the index survives only as
  a gate on Pass 1 deferral, never to pick an enum. Notes that the Rust analogy the
  request came from actually points at scope import (`use Colour::*`), weighed and
  declined in §2.1 for consistency with RFC-0107's already-shipped choice. Real work is
  in Pass 1, which has no expected-type parameter at all.
- **RFC-0110** *(implemented 2026-07-21 — issue #559)* —
  Explicit Dereference Operator — **the Go half** of what was one RFC. Unary `*expr` for
  reads and for writing through (`*p = v`); auto-deref kept at *selectors only* (field
  access, field assign, method dispatch); bare assignment to a reference-typed identifier
  changed to mean rebind, which is what unlocks repointing — verified unrepresentable
  today (`p = &var b` fails with `cannot unify i64 with &var ?t18`). Demoted from
  `3-integrated` and its spec text backed out when the design changed to the Go model;
  read-side extensions split into RFC-0112. Also corrects its own earlier claim that
  index-path write-through was "kept unchanged" — it does not work through a reference
  today, so it is an addition with real cost.
- **RFC-0112** *(superseded by RFC-0185, 2026-10-26; opened 2026-07-21)* — Auto-Deref Scope and Expected-Type
  Provenance — **the auto-deref half.** Where implicit read-copy fires, and how that
  boundary is *enforced* rather than emergent. Rule: it fires only when the expected type
  was authored in the declaration the expression is lexically inside — not a callee's
  parameter list, a struct's field declaration, another operand, or compiler bookkeeping.
  Enforced by tagging every expected type with its origin, because RFC-0111 wants hints
  widened and RFC-0110 wants auto-deref narrowed *through the same parameter*, so without
  the tag the enum-variant work would silently re-add call-argument auto-deref. Verified to
  be a zero-behavior-change formalization; also documents that RFC-0067a §3a's text claims
  two positions (struct fields, match arms) it does not actually cover. Its §4.2 records
  where RFC-0110's "what does `&i64 == &i64` do?" open question actually led: nowhere near
  auto-deref — `==` has no operand check at all, so it typechecks and then aborts at runtime
  for references, structs, enums (including `Option`), arrays, tuples and unit. Filed as
  issue #561; aspect-dispatch design fix at #259 / RFC-0062.
- **RFC-0098** *(implemented)* — Surface Keyword Renames — `extend Type` /
  `extend Type: Aspect` (reordered target-first, Swift precedent — not `impl X with Y`
  as first drafted), `public` → `pub`, `mut` → `var` (bindings, reference types, and
  reference expressions together). Three independent, purely lexical renames with no
  semantic change. Amends RFC-0032/0042/0044/0067A's surface syntax only — each
  already-implemented RFC's actual semantics (field-visibility enforcement, binding
  mutability, reference/auto-deref behavior, receiver dispatch) are untouched. Opened
  2026-07-13, accepted and integrated 2026-07-14.
- **RFC-0099** *(refused 2026-12-15 in v0.18.0 Surface settlement, metel-core#806; was under review)* — Dot-separated module paths. Proposed `.` in place of `::` for module, type, enum-variant and associated-function paths and `.<` for turbofish. Refused: `::` now separates static members (modules, types, aspects) from value members, and full dots clash with associated-type projections on types that are also compile-time values, aspect-qualified calls (`item.conversions::Conv<i64>::conv()`), the `self` module root and module shadowing. Paths keep `::`.
  static/module, and enum-variant paths, and `::<` → `.<` for turbofish. Not a pure
  rename: `.` already means field/method access (RFC-0045), so this RFC has to settle a
  real disambiguation rule before the grammar change is well-formed. Capitalization-
  based disambiguation (Option A) was reviewed and rejected — it fails on real fixture
  code (`std::core::Option::Some`, and the RFC's own worked example) since module path
  segments are lowercase, same as values; resolved at name-resolution time instead
  (Option B), reusing the existing `Expr::ResolvedPath` pattern already in the codebase.
  Turbofish (RFC-0023), found as a third, separate use of `::` this RFC also addresses,
  is respelled `.<` rather than left as `::<` (a "same disambiguation guarantee, just
  spelled to match" token substitution, not a new ambiguity). Amends RFC-0030's path
  grammar, reserved path roots (`root::`/`std::`/`self::`/`super::` → `.`-spelled), and
  RFC-0023's turbofish syntax. Reopened after acceptance to compare the full-dot design
  against a narrower context-limited dotted-path alternative before any integration.
- **RFC-0100** *(integrated 2026-11-27, #807; implementation #2197)* — Nominal construction through a unified type and value namespace. Plain call-syntax construction, `Struct(args)`, sound because a module's type and value declarations share one namespace — a struct and a function can never carry the same name, so the call is never ambiguous, fixing the original argument-dependent lookup bug at its source rather than with dedicated syntax. The earlier `new T(...)`/expected-target `.(...)` consolidation (RFC-0226) is withdrawn; the compact inferred form is deferred to its own future RFC. Whole-row construction arguments are split to RFC-0257, to depend on RFC-0255's shared section grammar instead of this RFC's own. Section 3 keeps the existing nominal brace literal, for structs and enum variants alike, for privileged construction anywhere inside the type's own `extend` blocks (revised 2026-11-27 from constructor-body-only: an ergonomics feature, invariants left to refinement types, RFC-0202; the condition-position restriction dropped, since Metel already parenthesizes conditions); no dependency on RFC-0114. Rollback of the prior constructor-call implementation is complete (#1945). Keyword arguments remain independently implemented under RFC-0223. Integrated into the Language Spec ahead of implementation, each rule exempted per ADR-0050 section 6; namespace unification, call-syntax construction, and enum variant construction are now implemented (metel-core#2198, #2199, #2201) — section 3's impl-scoped brace literal (#2200) is next; section 6 is split to RFC-0257.
- **RFC-0115** *(implemented 2026-07-24 in `develop`, ships v0.12.0, #575)* — Field Initializer Separator — `field_init` changes from
  `ident ":" expr` to `ident "=" expr`, so `Point { x = 1.0, y = 2.0 }`. **Split out of
  RFC-0100 on 2026-07-24**, which had bundled this with call-shaped construction; that
  made a settled, dependency-free question hostage to a contested one, with "the
  invariant gets a permanent exception" as the downside if RFC-0100 never landed.
  `field_init` is the *only* site in the grammar where `:` introduces a value, so this
  one-token change completes the `:` classifies / `=` defines invariant
  (`reports/syntax/colon-classifies-equals-labels-walrus-binds.md`) with no exceptions left. Braces,
  punning (`Point { x }`), and pattern destructuring all unchanged. Carries no grammar
  risk, unlike both of RFC-0100's separator proposals — `field_init` matches
  `ident ~ "="` directly, so the label never routes through `expr` and nothing can shadow
  it. Second motivation, and the stronger one: it aligns nominal struct literals with
  RFC-0090's settled anonymous record values, making `Point { x = 1.0 }` literally
  `{ .x = 1.0 }` plus a brand — the relationship RFC-0090 tier 3 claims holds
  semantically, now visible in the syntax.
- **RFC-0136** *(implemented 2026-08-31; accepted, integrated, and shipped the same day after two Codex adversarial-review rounds; opened 2026-08-23)* — Walrus for Kept Bindings — extends
  the classify/define invariant with a third token: `let`/`var` declarations, plain
  reassignment, and associated-type *definition* (`type Item = i64` in an impl) all
  currently spell "define" with `=`, the same
  token `field_init`, `assoc_binding`, and RFC-0100's not-yet-live keyword arguments use
  for a value or type consumed once at the site and not kept as a name. A **normative
  invariant** (rescoped after review to *separator sites that choose between `=` and
  `:=`* — not every binder; `param`/`generic_param`/`for`-in/pattern bindings have no
  separator and are untouched) puts `:=` on a separator that introduces a *kept* name
  (referenceable later in the same scope/body/arm), with the kept name on `:=`'s left;
  `=` stays on one-shot labels. Future separator sites (standalone `type` aliases,
  `comptime let`, pattern field renaming, default params) inherit that choice; PROCESS.md
  gains a review-gate for it. Grammar edits: `let_decl`/`let_mut_decl` and `assign_op`'s
  plain-`=` alternative → `:=`, plus `assoc_type_def` (a distinguishing paragraph argues
  why it moves but the use-site `assoc_binding` does not). Resolves RFC-0100's
  `f(x = 1)`/`assign_expr` collision as a side effect. Largest syntax-migration surface
  proposed to date — every `let` and plain reassignment in the corpus.
  **All five open questions resolved 2026-08-31:** compound operators (`+=` etc.) stay
  `=`; migration is a hard switch with **no transition alias** (no public users) and an
  **AST-level** rewrite whose ordering is spelled in OQ#4 and whose corpus scope defers
  to PROCESS.md's "changes existing syntax" checklist, tracked at metel-core#804;
  `comptime let` (RFC-0132, examples updated) and pattern field renaming (metel-core#706)
  take the `=`/`:=` choice and operand order from the invariant; enum discriminants stay
  `=`. **Two Codex adversarial-review rounds** were folded in — the kept/not-kept design
  is unchanged; round 2 rescoped the over-broad invariant, argued the
  `assoc_type_def`/`assoc_binding` split, and spelled the migration ordering. Shipped in
  metel-core#910 (grammar flip + AST-driven corpus rewrite + `neg_14`/`neg_15` hard-switch
  guards) with `reference/spec/` swept to `:=` and RFC-0136 co-origined onto the immutable-
  and mutable-binding legality rules. Declaration-side default parameter
  values are a separator site under the invariant (`x: T := e`) but the production is a
  future RFC's. Target v0.13.1 (metel-core#910). See
  `reports/syntax/colon-classifies-equals-labels-walrus-binds.md`.
- **RFC-0101** *(draft)* — Grammar-Enforced Naming Case Conventions — PascalCase for type
  declarations (struct/enum/aspect/generic params) and enum variants, camelCase for
  `fun` declarations (free functions, methods, associated functions), SCREAMING_CASE for
  constants (module-level, immutable `let` bindings — no dedicated `const` keyword
  needed, since the grammar already distinguishes `let` from `var`), snake_case for
  everything else that introduces a name (function-local `let` bindings, parameters,
  struct fields) — enforced as a real compile-time check (a post-parse AST pass, not
  literally embedded in `grammar.pest`), not just a style convention. PascalCase-types,
  snake_case-bindings, and the (currently unused) constants row all need zero renames
  across `stdlib/` and the test suite; camelCase-for-`fun` is the one real, active
  change, requiring a full rename pass across every existing function and method.
  Surfaced from reviewing RFC-0100's keyword-argument/ascription collision, but
  deliberately scoped as its own RFC rather than folded into that one — it's a general
  readability property, and does *not* rescue RFC-0099's own disambiguation question
  (module path segments share casing with
  values, an orthogonal problem). Opened 2026-07-14.
- **RFC-0102** *(integrated 2026-07-14)* — Bodyless Extend Blocks for Marker Aspects and
  Negative Impls — `extend Type: Aspect;` / `extend Type: !Aspect;` (no braces) as
  sugar for an empty-bodied `extend` block, valid in exactly the situations an empty
  body is already accepted today (positive impls, when every method has a default
  body or the aspect declares none, the true marker-aspect case). Pure desugaring, no
  new semantic category — mirrors `fun_decl`'s existing `(block | ";")` alternative.
  **For negative impls, the bodyless form isn't optional sugar — the old
  `extend Type: !Aspect { }` braces spelling is retired outright**, since a negative
  impl's body is never meaningfully non-empty (nothing `{ }` could say that `;`
  doesn't), matching this project's own precedent (RFC-0100, RFC-0042) for retiring a
  strictly-superseded spelling rather than keeping two. §5 extends the aspect clause
  to a comma-separated, per-item-polarity list for the same bodyless case
  (`extend Type: A, B, !C;`, desugaring to N independent single-aspect blocks; any
  negative item forces the whole list bodyless), reusing RFC-0036's existing `bound`
  grammar directly — strictly scoped to bodyless/empty-bodied extends, since a shared
  non-empty body across multiple aspects has no principled disambiguation and isn't
  attempted. Depends on RFC-0098's `extend Type: Aspect` grammar shape. Opened
  2026-07-14, accepted and integrated 2026-07-14.
- **RFC-0103** *(integrated 2026-07-14)* — Bodyless Aspect Declarations — a bodyless
  spelling for the aspect *declaration* itself (`aspect Copy2;` — pure sugar for
  `aspect Copy2 { }`, legal whenever the braced form already would be, no permanence
  guarantee attached, unlike an earlier draft's dropped `marker` keyword). This is
  the aspect-declaration analogue of RFC-0102's bodyless `extend`-block sugar, and
  nothing more.
- **RFC-0105** *(superseded 2026-11-16 by RFC-0236; split from RFC-0103 on 2026-07-14)* — Struct-Embedded Aspect
  Lists — the deferred `struct Token: Copy2, Serializable, !Send { value: String }`
  / `enum ... : ...` proposal. Reuses RFC-0102 §5's `extend_aspect_list`, where
  struct/enum bodies stay fields-only: negative items are fully satisfied by the list
  itself, while every positive item declares a checked, module-wide *obligation*
  discharged by an ordinary, separately-editable `extend` block elsewhere. Split out
  so the larger declaration-surface and coherence/auto-impl questions can be judged
  separately from RFC-0103's smaller bodyless-declaration feature. A still-earlier
  `marker` keyword (permanently gating which positive items
  the list alone could satisfy) was dropped outright once every positive item became
  an obligation uniformly — the permanence guarantee it offered stopped being
  load-bearing. Its last two open questions are now resolved: the obligation check
  runs inside the same already-existing whole-graph coherence pass (`coherence.rs`,
  RFC-0060) rather than a new stage, since that pass already collects every
  `Decl::Impl` across every loaded module before checking orphan/overlap rules —
  confirmed directly against the actual implementation, not assumed; and a real
  interaction with RFC-0096 (Auto-Impl Aspects, superseded) was found and fixed by placing
  a requirement on RFC-0096's own implementation instead of special-casing it here —
  `Send`/`Sync`/`Linear` must be injected into the same aspect-implementation
  registry an ordinary `extend` block populates (RFC-0096 §5 already half-commits to
  this: "an auto-impl is an ordinary positive impl for coherence purposes"), so this
  RFC's obligation check needs a single, mechanism-agnostic registry lookup with zero
  special-casing, rather than querying a separate `satisfies` predicate keyed to
  three specific aspect names (an initial draft of §4, reversed once it was clear
  that coupled this RFC to RFC-0096's internals unnecessarily). Depends on RFC-0102
  and (for §4) places a new implementation requirement on RFC-0096. Opened
  2026-07-14, accepted 2026-07-14.
- **RFC-0106** *(implemented 2026-07-14)* — Optional Braces for Empty Constructors —
  zero-field structs may be written as either `Empty` or `Empty {}`, and zero-field
  enum variants as either `Type::Variant` or `Type::Variant {}`. Implemented as a
  narrow parser/typechecker change only: non-empty constructors are unchanged, and
  empty enum-pattern braces were not added as part of this RFC. Opened 2026-07-14,
  implemented 2026-07-14.
- **RFC-0104** *(superseded 2026-11-16 by RFC-0236)* — Multi-Aspect Extend Blocks with Shared Bodies — split out
  of an earlier draft of RFC-0103's own struct/enum-embedding section, since it's a
  separate feature that doesn't depend on anything there. Lifts RFC-0102 §5's
  bodyless-only restriction for `extend` blocks specifically: `extend A: Aspect3,
  Aspect4 { ... }` with a real, shared, non-empty body. Disambiguation reuses a
  tolerance that already exists in today's single-aspect impl checking (extra methods
  beyond what an aspect requires already become ordinary inherent methods,
  uncontested) — generalized to multiple aspects by checking each one's own
  required-method coverage independently against the same shared pool. The one new
  rule: if two named aspects in the same list declare a method with the identical
  name, the whole combination is rejected outright rather than guessing or
  introducing a qualified-declaration syntax. Depends on RFC-0102. Opened 2026-07-14.
- **RFC-0156** *(implemented 2026-08-31; accepted, integrated, and shipped the same day
  after one Codex adversarial-review round; opened 2026-08-31)* — Parenthesize `match` Scrutinee —
  require `match (x) { … }` and make the bare `match x { … }` a parse error, aligning
  `match` with `if` / `while` / `for` / `for`-in, which all already require the
  parentheses (`match` accepts them today only incidentally). Pure surface syntax:
  matching, exhaustiveness, arm typing, RFC-0108 reference-transparent scrutinees,
  RFC-0107 bare-variant patterns, RFC-0018 arm blocks all untouched. Grammar becomes
  `"match" ~ (unit_lit | tuple_or_paren) ~ "{" ~ …` — the `tuple_or_paren` alternative
  keeps tuple scrutinees (`match (a, b) { … }`) working, the `unit_lit` alternative keeps
  `match () { … }` (both found in review). Integration added
  `spec.expressions.pattern-matching.legality-3`. Shipped in metel-core#912: grammar flip
  + mechanical corpus sweep (pest-pair + source-span rewriter, 93 fixtures + stdlib +
  spec/tutorials) + `neg_16` hard-switch guard + `match_scrutinee_parenthesized`.
  v0.13.0.
- **RFC-0167** *(**implemented 2026-09-28**; metel-core#991; **v0.14.0**)* — Reclassify
  unsoundness-only runtime errors as internal errors; split R0002. Six documented
  `R00NN` runtime errors (R0003/R0006/R0008-R0011) should never fire for a
  well-typed program if the type checker is sound — their firing means the
  compiler is wrong, not the user's program, which is what `I00NN` (internal
  error) already means for I0001/I0002. `R0001`/R0002's `main`-entry-point checks
  (does `main` exist, is it a function) are purely static and currently deferred
  to evaluator startup for no reason — become a Legality Rule instead. R0002
  separately turns out to be overloaded across three unrelated failure modes
  (found while investigating metel-core#986/#987), split three ways. Surfaced by
  metel-core#986's runtime-error reachability audit, which tried and failed to
  construct a legitimate repro for any of the six across two rounds, and found a
  real related bug (metel-core#989, aspect dispatch resolution keyed by bare
  name) instead of one.
- **RFC-0199** *(draft 2026-11-01)* — `Lazy<T>`: a std type owning a `once` closure and a result slot, so
  "evaluated at most once" is an ownership fact. No syntax. Builds on RFC-0134; read with RFC-0203.
- **RFC-0200** *(draft 2026-11-01)* — `newtype`: a one-field nominal type with explicit aspect forwarding.
  The nominal alias RFC-0160 rejected and left room for. Read with RFC-0202.
- **RFC-0201** *(draft 2026-11-01)* — Pattern synonyms: named, user-defined patterns exposing a matching
  interface that differs from the representation. Adjacent to RFC-0109 and RFC-0170.
- **RFC-0202** *(draft again 2026-12-04, was under review 2026-11-19 — metel-core#2098, unmilestoned; drafted 2026-11-01, rewritten 2026-11-14)* — Predicates and refinement types. One mechanism for a pure, total,
  compile-time-evaluable predicate over a subject: a value known only at run time gives a sealed nominal type with a checked
  construction (`type T := U satisfying (…)`, `try_from`, literals checked at compile time); a row, known at compile time, gives an
  aspect granted by shape (`Dense`, `Tuple`), usable as a bound with no wrapper. Entailment by extension, propositional coherence,
  obligations as three-valued goals, flow-sensitive refinement and a solver as named extension points. Open: mutation of sealed
  values, implicit versus declared analyzability. Supplies the predicate RFC-0151 section 5a names and RFC-0125's Option A needs.
  Builds on RFC-0200.
- **RFC-0203** *(draft 2026-11-01)* — List comprehensions: sugar over iterator adapters and `collect`.
  Depends on RFC-0190 and RFC-0124.
- **RFC-0204** *(implemented, #2265)* — Pipelines. `x |> f(a)` evaluates the input before the stage
  and inserts it as the first positional argument. A stage may end in `?`. Independent of RFC-0205.
  Reusable composition moved to RFC-0258.
- **RFC-0258** *(under review 2026-12-02, #2269; v0.17.0; narrowed 2026-12-03)* — Function
  composition. `f >-> g` means one closure that calls the stages in order, with `?` on a stage for fallible functions.
  Depends on RFC-0262 for the inferred call capability.
- **RFC-0205** *(draft 2026-11-01)* — Hole sections (`(_ * 10)`) and operator functions (`ops::add`). A `_` that is a
  whole argument of a call is a placeholder (RFC-0314) instead.
- **RFC-0314** *(draft 2026-12-27, addition)* — Placeholder arguments. Explicit partial application: `clamp(_, 0, 3)` is a
  function over the parameters marked `_`, and `connect(_, ..)` combines with defaults; a missing argument stays `T0004`. It
  means one closure that captures the other arguments, as a `>->` chain does (RFC-0258), so `once`, `var`, `Copy` and loans
  follow from the closure rules. Shares one rule with RFC-0205's sections: a `_` belongs to the innermost call or section.
  Omitted arguments (`clamp(5)` as a function) and currying are rejected alternatives.
- **RFC-0315** *(draft 2026-12-27, core)* — Anchor families. A type parameter `R<'_>` stands for a type with one anchor left
  open, so `GcHeap<Ring>` (RFC-0139) and `Private<Memo>` (RFC-0290) have rules instead of a convention: what may be passed
  (`Ring`, `Pair<'a, '_>`), when two are equal, how one is inferred, and what `for<'g> R<'g>: A` means. Erased, one
  representation. Not higher-kinded types: `F<A>` with a parameter `F` stays an error.
- **RFC-0316** *(draft 2026-12-27, core)* — Generic associated types. An associated type may take anchor and type parameters,
  `type Item<'a> where Self: 'a;` and `type Mapped<U>;`, and is always used applied. Answers RFC-0082 open question 2 and
  supplies what RFC-0242's generic `Project` waits for. A definition may project only from a proper part of the implementing
  type, so reduction ends. No accepted RFC is blocked on it.
- **RFC-0317** *(draft 2026-12-30, core, tracking metel-core#2630)* — Associated rows. An aspect member `row Effects;` that each
  implementation fixes, as an associated type is fixed (RFC-0082), so one aspect serves a pure implementation and one that
  reads a domain. Projection `T::Effects`, bindings `Iterator<Effects = .{}>`, invariant. A lang-item aspect's row member may
  be computed by the compiler: RFC-0305's `Discard::Effects`, and RFC-0290's `T::Knot<'d>` for cell reads that may diverge.
  Flix's associated effects are the precedent.
  Independent of RFC-0204.
- **RFC-0318** *(draft 2026-12-31, extended, tracking metel-core#2640)* — Function values with a typed environment. A std
  struct `Closure<F, Env := ()>`, where `F` is a written function type: a sized value made of an environment of type
  `Env` and one code pointer, with the code erased and the environment's type kept. A closure literal whose written
  capture list has those types converts to it where one is expected, and a named function converts to
  `Closure<fun(A): R>`, one code pointer. So a `Copy` struct, a dispatch table, a module-level constant or a C callback
  with user data can hold a callback without a type parameter or an allocation. A left-out `Env` follows RFC-0143's
  elision of type parameters: `()` in a field, any environment in a parameter. Placeholder calls (RFC-0314), composition
  chains and named environments convert by their fields' order. Revised the same day from a std type `FnPtr<fun(A): R>`
  for the empty case only, and then from a capture-list sugar `[E1, ..] fun(A): R`; sugar for a non-empty
  environment is deferred to a later RFC.
- **RFC-0206** *(implemented 2026-11-16, #1808; accepted 2026-11-05, #1785)* — Copy and Clone: a sealed implicit copy and an explicit clone. `Clone` is the explicit duplication aspect with Rust's signature; `Copy` is a std-declared aspect, with RFC-0212's properties over RFC-0213's super-aspect relation, granted only in the declaration (`copy struct P`, the one-word form of `derives Copy`), whose implicit copy is the representation copy (it runs no user code) and which brings a provided `Clone`. Settled against RFC-0089's multiplicity lattice (`affine` default, `Drop` and `Linear` exclude `Copy`); exact per-instantiation condition; built-in kinds are std impls or compiler rules. A user-writable hook (the earlier `ImplicitClone` design) is a deferred extension.

---

## Settled (reference only — not part of active tracking)

**Implemented:** RFC-0006, RFC-0007, RFC-0010, RFC-0018, RFC-0019, RFC-0020, RFC-0021,
RFC-0022, RFC-0023, RFC-0030, RFC-0031, RFC-0032, RFC-0034, RFC-0035, RFC-0040,
RFC-0041, RFC-0042, RFC-0044, RFC-0045, RFC-0053, RFC-0054, RFC-0057,
RFC-0058, RFC-0059, RFC-0060, RFC-0061, RFC-0098, RFC-0106.

Also implemented but not yet folded into this list (Cluster A, landed
2026-07-15/17 — see `REGISTRY.md` for the exact, generated set): RFC-0036,
RFC-0037, RFC-0067A, RFC-0072, RFC-0078, RFC-0081, RFC-0082, RFC-0097,
RFC-0102, RFC-0103.

**Superseded:** RFC-0001 (→ later pointer work), RFC-0002 (aspect bound syntax),
RFC-0043 (Regular Pointers, `*T`/`*mut T` → RFC-0067a's `&T`/`&var T`; file was never
moved out of `4-implemented/` despite RFC-0067a's own text saying so since
2026-06-28 — caught and fixed 2026-07-20 while drafting RFC-0110),
RFC-0009 (module system → RFC-0030), RFC-0012 (→ RFC-0092/0093/0094/0095), RFC-0013
(integer overflow), RFC-0016 (stdlib foundation), RFC-0024 (linear types → RFC-0028,
which was then refused — RFC-0089 re-homes this), RFC-0029 (module system gaps),
RFC-0052 (lifetime system → RFC-0067; predates the 2026-07-02 allocator/anchor split
and depended entirely on refused prerequisites RFC-0025/0028/0051), RFC-0055 (comptime
→ RFC-0092/0093/0095, reconciled 2026-07-09 — see above), RFC-0083 (public value
exports → RFC-0092 §0a; see fold note above).

**Refused:** RFC-0025, RFC-0028, RFC-0046, RFC-0047, RFC-0048, RFC-0051, RFC-0056,
RFC-0064, RFC-0069, RFC-0079, RFC-0084, RFC-0085, RFC-0086, RFC-0087 —
mostly the earlier region/lifetime model iterations that didn't survive the 2026-07-05
split, plus RFC-0046 (linear closure capture — its `move`-capture idea was carried by
RFC-0050 for a while, then dropped there 2026-08-31; not a live successor), plus
RFC-0064 (structured fork-join `||`, retracted 2026-07-07 — its one guarantee, a fiber
cannot be silently abandoned, relocated onto `JoinHandle<T>` from `spawn`), plus
RFC-0084 (refused 2026-07-10 — reverted in place to reaffirm RFC-0053's
`[T; N]`/`[expr; N]` exactly, with nothing left of its own to propose), plus RFC-0079
(refused 2026-07-10 — most of `Option<T>`/`Result<T, E>` was already implemented and
spec'd by the time it was written, and its `?`-operator section was factually wrong
relative to already-shipped `From`-based coercion; real remaining gaps tracked at
https://app.clickup.com/t/86cap1wzb).

---

## Maintenance note

This file is intentionally **manual and curated**. Update it when a current RFC needs
thematic placement, a cluster description changes, or a relationship note becomes
misleading. Do **not** duplicate stage counts, generated status summaries, or other
derivable facts here — those belong in `REGISTRY.md`, and `rfc.py check` treats that
generated file as the exact source of truth.

- **RFC-0207** *(implemented, #1786, #1800)* — Declaration clauses: `derives` and the colon list. Two clauses after a type's name: the colon list (user `declared` markers, an unchecked promise) and `derives` for aspects the compiler generates (`derives Copy`, `derives Clone`); `derives` replaces the request half of RFC-0093's `#derive`. The class keywords `copy` and `linear` (RFC-0089) are sugar for these clauses; affine is the default and has no keyword. Cut down from the earlier `header`/`derivable`/`provides` design.
- **RFC-0208** *(integrated 2026-11-30, #1789; binder slice)* — Row-only generic parameters. `<..R>` binds ordinary field rows, including numeric rows; RFC-0254 proposes universal type-row extraction. Variant inventories are under review in RFC-0210.
- **RFC-0209** *(superseded 2026-11-26 by RFC-0243 and RFC-0250)* — Per-aspect row visibility. Proposed a header entry making a nominal type's row visible to the row-conditional impls of that one aspect. Its opt-in principle is independently stated in RFC-0243's Decisions; the actual grant mechanisms that ship are RFC-0202 section 6 (a predicate fact, colon list) and RFC-0250 section 0 (adopted behavior, always named) — neither uses this RFC's header-entry/template design. See its own Reconciliation section for what carried forward and what didn't (RFC-0210, RFC-0217, RFC-0222 depended directly on the mechanism and now need a successor).
- **RFC-0210** *(under review, #1791; unmilestoned)* — Enum variant types and variant rows. Explores variant-preserving construction and variant inventories, reconciled with the ordinary field-row binder and enum extraction in RFCs 0208 and 0254. Amended 2026-12-04: a constructor has its enum's type unless a variant type is written or expected, and the first version has no methods or aspect implementations on individual variants. Briefly milestoned in v0.17.0 Row visibility (2026-11-26), then removed the same day: that stage's own RFCs (RFC-0243 open question 6, RFC-0254's extracted-row table) name this RFC as where enum handling is deferred to, but neither is blocked on it.
- **RFC-0211** *(implemented 2026-11-16, #1830; integrated 2026-11-13, #1792)* — Aspects on residuals. What a residual `T.{ .fields }` satisfies in v0.16.0: structural `Copy` with its provided `Clone` when the brand grants `Copy` and the present fields are `Copy`, the existing `Drop` dispatch, and `T0012` for everything else (a written impl never applies to a residual; a derived impl waits for RFC-0217). The row-template half is RFC-0217.
- **RFC-0217** *(superseded 2026-12-04 by RFC-0214)* — Row templates for aspects on residuals. The end state: a granted aspect's row template applies to every residual of the granted brand, replacing the native structural `Copy` of v0.16.0. Needed RFC-0209 (now superseded — no successor mechanism yet) and RFC-0210. Already self-described as not a dependency of anything shipping, including the Copy/Clone settlement.
- **RFC-0212** *(implemented, #1795, #1803)* — Aspect declaration properties. What an aspect declaration may state: `declared` (granted only in a type's declaration), `auto` (deferred), and the std-only `implicit` (a by-value use copies the representation instead of moving). Lets `Copy`, `Send`, `Sync` and `Linear` be ordinary declarations instead of special cases by name.
- **RFC-0213** *(implemented, #1796, #1801)* — Super-aspects. The nominal refinement relation `aspect A: B` split from RFC-0168: a proof of `A` proves `B`, an impl of `A` requires `B`, negative closure, and a `deriving` mark making the derivation of the sub-aspect derive the super-aspect.
- **RFC-0224** *(integrated 2026-11-10, #1940; implementation #1941)* — Stated flow for the ownership markers of generic types. The declaration surface and rules for RFC-0206 section 6's stored condition: `derives Copy via T` states the flow set of parameters a marker depends on (checked sufficient against the fields, may be larger, mandatory on `pub` types when non-empty), instead of the `when` placeholder (#1815). General for the "every field" markers (`Copy`, `Discard`, `Send`, `Sync`), normative for `Copy` and its provided `Clone` in v0.16.0. Rules for residuals, projections (rejected), conditional exclusions (rejected) and negative evidence. Policy-narrowed `Copy` decided out (2026-11-10). Revised after an adversarial review: it does not compute a class; linearity and `Drop` stay RFC-0089's. Relates to RFC-0206/0207/0213/0089.
- **RFC-0227** *(implemented, #2067; tracker metel-core#2002, v0.16.0)* — Derivation arguments. Replaces RFC-0224's `via` keyword with arguments to the derivation: `derives Clone(A, B)`, `derives Copy()`; the compiler-provided field-wise derivations take a flow (a list of the declaration's type parameters), a derivation with no parameters takes none, and the `pub` rule applies to every field-wise derive. Registration of user derivations is a later RFC.
- **RFC-0228** *(integrated 2026-12-03, #2276, Function types)* — Aspects with type arguments. The instantiated aspect identifies an impl, its evidence, and its associated types. Calls through a bound select that identity. Ambiguous direct calls report `T0013`. Expected-type selection is deferred.
- **RFC-0259** *(integrated 2026-12-03, #2278, Function types)* — Aspect-qualified calls. Owns explicit call-site selection of an instantiated aspect and its receiver method, deferred from RFC-0228.
- **RFC-0214** *(draft again 2026-12-04, was under review, opened 2026-11-04; tracker metel-core#2003, Views and projections)* — Aspect impls for residuals. Generalises RFC-0137's row-bounded `Drop` dispatch to any aspect: an impl declares the residual it needs on its method receivers, targets one exact shape or view, or is generic over the whole row (`extend Doc: A<record R>`). Not a dependency of the Copy/Clone settlement.
- **RFC-0216** *(draft 2026-11-05)* — Constructing rows and residuals from per-field results. A computed-label record literal and a defining-module residual construction, so `Clone`/`Default` can be written once over a row inside a `comptime for` body (RFC-0174 open question 7). Construction half of RFC-0214's row-generic impl. Not a dependency of the Copy/Clone settlement.
- **RFC-0221** *(implemented, #1847)* — Dotted row labels. Anonymous record fields and row/projection labels are `.name`; nominal declarations, brace construction and patterns use bare member names. The label rule survives the RFC-0100 rollback (#1945). Anonymous outer delimiters are separately under review in RFC-0225; unit and empty-record types remain distinct.
- **RFC-0225** *(implemented 2026-11-12, #1943; #1949)* — Dot-prefixed anonymous records. Writes types as `.{ .x: i64 }` and values as `.{ .x = 0 }`, consistently extending the opener to patterns and row constraints. Revisits RFC-0221's delimiter alternative and RFC-0187's refused goal; specifies empty records, projections and the retained `..{ ... }` literal-row spelling. Scheduling lives in #1943's milestone.
- **RFC-0229** *(draft 2026-11-14, narrowed 2026-12-09)* — Single-field projection shorthand. `Type.field` for `Type.{ .field }` in type position only (`fun f(h: &Handle.fd)`). No expression-position form: `v.field` stays field access, a type named in an expression keeps the braces, and the call-site case is RFC-0109 section 2.1's borrowed narrowing (`describe(&h)`); records the value-position alternatives and why each was not adopted. `Type.a.b` reserved for RFC-0150. Builds on RFC-0137, RFC-0116, RFC-0221 and RFC-0225.
- **RFC-0230** *(draft 2026-11-14; metel-core#2021)* — Negative label entry without the dot. Writes a negative row-bound entry as `!label` / `!label: T` instead of `!.label` / `!.label: T`, positive entries staying `.label`. Amends RFC-0189 section 1 and reverses, for negative entries, the choice RFC-0221 made on purpose; asks whether only negated entries drop the dot, what `!.0` and `!.[L]` become, and whether the labels inside `!{ }` keep theirs. Related: RFC-0188, RFC-0175, RFC-0225, RFC-0229.
- **RFC-0233** *(draft 2026-11-16; metel-core#2055)* — Field sub-patterns in struct and variant patterns. A struct or variant pattern entry takes `field: pattern` (rename, literal, nested pattern) as a record pattern's does; bare names stay, field names stay undotted, visibility (RFC-0032 section 5) and RFC-0107's resolution unchanged. Extends RFC-0107 without amending it.
- **RFC-0234** *(implemented, #2066; tracker metel-core#2064)* — Super-aspect derivation is an obligation. A `deriving` mark on a super-aspect no longer generates it: `derives Copy` requires `Clone` to be derived in the same clause (`derives Clone, Copy`; `copy struct` declares both), and a hand-written `Clone` beside it is an error. The `Clone` of a `Copy` type is the copy, by construction. Split from RFC-0227.
- **RFC-0235** *(implemented, #2068; tracker metel-core#2065, v0.16.0)* — Super-aspects written with `requires`. A dedicated keyword introduces an aspect's super-aspects (`aspect Ord requires Eq`, `aspect Copy requires derived Clone, !Drop`) and the mark that a super-aspect must be derived is spelled `derived`, so the colon after a declared name always means "is an instance of". Prerequisite of RFC-0236.
- **RFC-0236** *(draft 2026-11-16)* — Inline implementations in a declaration. A struct, enum or aspect declaration carries its aspect implementations in named blocks beside its fields (`Display { fun fmt .. }`, `Token { .. }` for inherent methods); `extend` adds only what the declaration does not list. Supersedes RFC-0105 and RFC-0104. Depends on RFC-0235.
- **RFC-0237** *(draft 2026-11-16)* — Aspects as comptime values. An aspect, with or without arguments, is a comptime value of kind `Aspect`; comptime parameters and bounds may name it; an aspect may declare that its `Self` is an aspect, so an aspect can be the subject of an impl. Prerequisite of RFC-0238. Waits on comptime (RFC-0092, RFC-0132).
- **RFC-0238** *(draft 2026-11-16)* — Derivation registration. An aspect becomes derivable by implementing the std aspect `Derivable` for itself (`extend Serialize: Derivable { type Args; comptime fun derive(..) }`); `derives A(args)` resolves through that impl, the orphan rule decides who may register, and `derivable` stops being a std-only property. Supersedes the registration half of RFC-0093 when accepted. Depends on RFC-0227 and RFC-0237.
- **RFC-0239** *(implemented, #2072; tracker metel-core#2071, v0.16.0)* — Arguments on the `copy` class keyword. `copy(T) struct Foo<T>` is `derives Clone(T), Copy(T)`: the class keyword takes the flow of the declaration it stands for, so a `pub` generic copyable type keeps the one-word form. `copy struct` with no list is unchanged; an explicit entry beside it replaces the keyword's, and a list plus an explicit entry is an error. Depends on RFC-0227 and RFC-0234 (implemented).
- **RFC-0240** *(accepted, #2134)* — Surface function type syntax. Writes `fun(T): R`, preserving grouping and prefix qualifiers. Declarations and closure result annotations keep their arrow. RFC-0232 owns the callable semantics and generic alias.
- **RFC-0241** *(under-review 2026-11-19 — metel-core#2095, theme Core representation; drafted 2026-11-17)* — Metel-Core: a formal semantic foundation for Metel. Direction-setting, not syntax. Proposes a minimal explicitly typed core language and abstract machine defining ownership, borrowing and memory-access semantics independently of the surface syntax and the compiler, formalized incrementally in Lean 4 (declarative judgments, executable checkers, preservation/progress/memory safety). Four staged scopes (ownership, borrowing, origins, brands and access witnesses), the arena case study, differential testing against the compiler, Metel-Core as the compiler's typed representation layer (section 7: layers L0-L5, design rules, staging, generics options left open; checks as a filter so compiled code need not wait on the borrow checker; refinement as a later Core extension, section 7.9, read with RFC-0202). Adjacent to RFC-0122, RFC-0159, RFC-0076, RFC-0143.
- **RFC-0242** *(integrated 2026-12-22, implementation metel-core#2571; accepted 2026-12-22 for v0.18.0, metel-core#2556; was under review 2026-12-15; was draft 2026-11-17, replaced 2026-11-18, rewritten 2026-12-15)* — Library-defined references: dereference, guards and anchors. Written for the target model with origins, not B0. `Deref` returns `&T` with `self`'s origin and drives auto-dereference and indexing; guards are values holding a reference and releasing in their destructor, linear where a leak would break the library's invariant. Anchors replace `@s`, `depends valid` and `revokes`: a dependent (arena box) holds a shared loan of its anchor, so freeing or resetting, which take it exclusively, conflict under the ordinary borrow rules. Where identity matters (GC arenas, branded cells), the anchor's brand is an invariant origin (RFC-0159). `&T` and `&var T` stay the only reference types (#2117 option A proposed). Lending functions are kept as an alternative and as the B0 stopgap; access witnesses deferred (#2116).
- **RFC-0254** *(integrated 2026-11-30; metel-core#2195)* — Universal row extraction and retiring record parameters. Gives every type an extractable row and replaces the record generic parameter kind.
- **RFC-0253** *(integrated 2026-11-30; metel-core#2194)* — Generic targets in residual type projections. Proposes instantiated nominal projection bases and generic transparent aliases, retaining brands and visibility.
- **RFC-0257** *(superseded 2026-12-04 by RFC-0255)* — Whole-row construction arguments. Split from RFC-0100 section 6: the constructor's own exact-label, sole-argument whole-row binding rule, now consuming RFC-0255's shared `..value`/`..{ entries }` section grammar instead of a narrower, construction-specific version. Blocked on RFC-0255 (and, by extension, RFC-0256 as a sibling consumer) reaching at least `2-accepted`.
- **RFC-0256** *(draft again 2026-12-04, was under review 2026-11-27, #2207)* — Whole-row argument expansion at ordinary calls. Split from RFC-0255: sole-section positional and keyword expansion, generic density and callable evidence, and interaction with rest parameters. Depends on shared section extraction; does not gate RFC-0255.
- **RFC-0255** *(draft again 2026-12-04, was under review 2026-11-27, #2206)* — Row sections: shared extraction and contextual field assembly. Contextual field sources use ordinary records as their storable form; proposes borrowed extraction through ordinary auto-dereference and symbolic generic rows. Ordinary call expansion is split to RFC-0256. Preserves consumer-specific update and construction rules; records compatibility changes and deferred ownership/derivation work.
- **RFC-0252** *(draft 2026-11-25)* — Opaque types and borrowable projections. Explores shared abstract-type machinery, projection origins, disjointness, and composition with existential packages.
- **RFC-0251** *(superseded 2026-12-04 by RFC-0252)* — Opaque views for private state. Explores abstract borrowable views and explicit disjointness contracts, deferred from the row-visibility settlement.
- **RFC-0250** *(under review 2026-12-15 for v0.18.0, metel-core#2196; was draft again 2026-12-04, was under review 2026-11-26, metel-core#2196, section 0 only)* — Named extend blocks. Explores naming reusable row-conditional aspect implementations and explicit nominal selection, including coherence, privacy, anonymous records, residuals and comptime interactions. Section 0 is decided: `extend T: A using Name;`, always named, for a by-reference-only aspect backed by an existing row-conditional impl — RFC-0243's migration bridge, deferred from v0.17.0 (2026-11-28) to the Surface settlement theme. The rest (multiple providers, label mapping, comptime values, residual selection) stays open design work.
- **RFC-0243** *(integrated 2026-11-30 — metel-core#2099; stage Row visibility and named records)* — Row visibility follows field visibility: retiring the named record kind. A struct and a `record` differ by one bit (the row is visible to structural matching, which forces every field public). After views (RFC-0109, RFC-0144, RFC-0146 to RFC-0148), asks whether that bit needs a declaration kind. Core questions decided (2026-11-25): bounds see the public row, the `record` kind is retired, a nominal type explicitly opts in to a row-based impl — the narrow opt-in case through RFC-0202 section 6 (a predicate fact) and RFC-0250 section 0 (adopted behavior, always named); the general case stays open in RFC-0250. Every opt-in grant is deferred from v0.17.0 (2026-11-28): the stage retires `record` and accepts the loss of migrated records' blanket matches as a documented break, with no migration tool. RFC-0209, which this RFC originally built its per-aspect framing on, is now superseded. Options-listing draft with worked examples: keep `record` (O1); public row ambient (O2); public row for bounds with nominal granting for impls (O3, the settled direction); per-field `derives Exposed` (O4); hybrid (O5); `ToRecord` as the mechanism (O6); label namespacing (O7); opaque views for private parts with four disjointness policies. Adjacent to RFC-0120, RFC-0137, RFC-0109, RFC-0119, RFC-0202, RFC-0241.
- **RFC-0244** *(implemented 2026-11-23, #2150, #2153)* — Unconditional derivation and the conditional marker. A bare `derives A` and the `copy` keyword are unconditional (empty flow); `derives A?` and `copy?` compute the flow from the fields; `copy(T)` and `copy()` of RFC-0239 are removed. One rule for every field-wise derivation. Amends the default of RFC-0227, is the rule RFC-0238 section 2 applies to a derivation's `Flow` parameters, and supersedes the argument list of RFC-0239. Cost: a bare `copy` on a generic type whose fields need a parameter becomes an error (fix-it: `?`), and `pub` conditionally-Copy types write `derives Clone(T), Copy(T)`. The keyword's computed form `copy?` was later removed: a conditional type writes `derives Clone(..), Copy(..)` (RFC-0246 question 6).
- **RFC-0246** *(draft again 2026-12-04, was under review 2026-11-23, #2172)* — Derivation arguments. Owns the target-dependent flow type, lowering through an ordered comptime parameter list with a positional rest and explicit defaults, and visibility of computed public flows.
- **RFC-0247** *(under review 2026-11-23, #2173)* — Variadic parameters. `..rest: .{ R }` collects additional positionals as a tuple. The stage Row visibility and named records owns the row-binder prerequisite. A variadic declaration can become a function value at a known arity.
- **RFC-0248** *(under review 2026-11-24, #2181)* — Default parameter values and the rest marker. A final bare `..` explicitly selects unbound defaults in declaration calls, including a whole-rest default if no extra positionals were supplied. RFC-0246 owns derivation lowering and public-flow visibility. A function value with defaults applied is a closure around a direct call.
- **RFC-0265** *(draft again 2026-12-04, was under review again 2026-12-03, #2274, not scheduled)* — First-Class Callable Defaults. A callable type guarantees which argument slots may be omitted, and the value supplies those defaults through a fixed completion entry point. Builds on RFC-0248 and RFC-0232. **Reopened 2026-12-03** to reconcile with the three callable aspects (GAP-FUNCTIONS-011).
- **RFC-0231** *(implemented 2026-11-14, #2024, metel-core#2028)* — Unit as the empty row. `()` is the empty closed row `.{}` and the primitive unit type is retired as a separate type. Extracted from RFC-0151 section 6 and implemented before it. An anonymous empty residual becomes `()`; a branded one stays branded, and the spec's "neither empty form is `Unit`" is amended accordingly. Accepts `extend (): A`, prints `()`, deletes `Type::Unit` and `Value::Unit`: about 76 sites, and RFC-0221's text already relies on the unification, which the compiler has not done (measured: `()` and `.{}` do not unify).
- **RFC-0264** *(superseded 2026-12-04 by RFC-0275 section 5)* — Named closure environments. A named closure declares a concrete callable environment. A separate opaque type or a single opaque closure declaration can publish a stable name while keeping captures private. Builds on RFC-0232 and RFC-0252.
- **RFC-0266** *(superseded 2026-12-10 by RFC-0286; draft 2026-12-03, set aside the same day)* — Marker aspects on aspect objects. `dyn Principal + Marker…`, as decided in RFC-0008 section 9 and never integrated: what counts as a marker, identity, coercion evidence, and widening by forgetting markers, which stays invariant behind `&var`.
- **RFC-0271** *(draft 2026-12-03)* — Composition methods and user-defined fallible composition. A `then` method, a
  fallible method over user `Try` types and spreading tuple results, split from RFC-0258.
- **RFC-0270** *(draft 2026-12-03)* — Joining disjoint rows. One row formed from two row parameters proved disjoint,
  and named as such by an equation. First intended use: default arguments through callables (RFC-0265).
- **RFC-0267** *(draft 2026-12-03, set aside the same day)* — Aspect-supplied super-aspect implementations. An aspect supplies the implementation of a direct super-aspect, which is used wherever the stronger aspect holds; a written one serves only the remaining cases. A narrow exception to RFC-0060's ban on specialization.
- **RFC-0268** *(superseded 2026-12-09 by RFC-0285; draft 2026-12-03, set aside the same day)* — Consuming methods on owned aspect objects. A by-value `self` method no longer prevents object safety; it is callable on an owned object, which it consumes, and not through a reference. Amends RFC-0008's receiver rule.
- **RFC-0269** *(draft 2026-12-03)* — Determined aspect parameters. A standard-library aspect may mark parameters that the
  implementing type and the other arguments determine; the callable aspects would mark their result, so it can be
  inferred (GAP-FUNCTIONS-014). Rewritten from a version in which the type determined every parameter.
- **RFC-0274** *(integrated 2026-12-30, implementation metel-core#2554; accepted 2026-12-30; under review 2026-12-15 for v0.18.0, metel-core#2453; was draft 2026-12-04, core)* — Existential types. A value with a type that only its creator knows, and the facts
  about it. General rules for what `dyn` (RFC-0008, RFC-0266) and function types (RFC-0232) do one by one. Took over the
  existential packages of RFC-0252. Owns GAP-DECLARATIONS-008 and GAP-FUNCTIONS-013. Revised 2026-12-21: an
  existential that holds its hidden type by value is unsized and a pointer to it carries the evidence, so
  `P<exists<T: B> Body>` is `exists<T: B> P<Body>`; `Dyn<A>` replaces the `dyn` keyword; a written function type is
  `Dyn` of a callable aspect, generic over the closure in parameter position.
- **RFC-0275** *(integrated 2026-12-30, implementation metel-core#2638; accepted 2026-12-30; draft 2026-12-04, core)* — Closure environments. Every closure has a type whose fields are its captures, and is
  packed into a written function type where one is expected. Changes rule 4 of RFC-0232. Replaces RFC-0264. Owns
  GAP-FUNCTIONS-012.
- **RFC-0276** *(draft 2026-12-04, core, metel-core#1357)* — Packages and identity. What a package is, how it is named, and which
  package may implement an aspect. Extends RFC-0030 and RFC-0060.
- **RFC-0277** *(integrated 2026-12-27, implementation metel-core#2113; accepted 2026-12-27; under review 2026-12-15 for v0.18.0, metel-core#2113; was draft 2026-12-04, revised 2026-12-14, metel-core#2113)* — Strings and string literals. `String`, `str` used
  as `&str` and `Box<str>`, the type of a literal (any type through a `FromStringLiteral` aspect, `&str` by default), and what
  a length counts. Follows RFC-0124's slice model and RFC-0172; the revision adds what text can do under the first checker, the change to
  today's programs and prior art.
- **RFC-0278** *(draft 2026-12-04, exploratory)* — Session types. A conversation between two fibers as a library over linear types
  (RFC-0089, RFC-0003).
- **RFC-0279** *(draft 2026-12-04, exploratory)* — Proofs about run-time values. Erased proofs about values that are named by
  brands (RFC-0076), beside the refinements of RFC-0202.
- **RFC-0280** *(draft 2026-12-04, exploratory)* — Calling Rust through generated bindings. A tool over RFC-0027 and RFC-0026.
- **RFC-0281** *(refused 2026-12-21: metel-core#2518 chose RFC-0290 and RFC-0300; was under review 2026-12-15 for v0.18.0, metel-core#2518; was draft 2026-12-04)* — Shared values that can change. `Cell` and its relatives, and what `&T` no longer promises. RFC-0290 is
  its alternative.
- **RFC-0289** *(integrated 2026-12-26, implementation metel-core#2596; accepted 2026-12-26; under review 2026-12-15 for v0.18.0, metel-core#2516; was draft 2026-12-14, core)* — Owning pointer: `Box<T>`.
  One owned value in its own heap allocation. Places through it come from the marker aspect `OwnsTarget` (revised
  2026-12-23): `*b` is a place of `b` like a field, so borrows of its parts are disjoint and moving out is a partial
  move. Drop, recursive types (`T0064`) and the primitive `own T` of Metel-Core; sized `T` in this stage, unsized
  contents with RFC-0172 and RFC-0274. Section 10.1 sets the allocator direction: `Box<T>` is the elided form of
  `Box<T, A>`. Replaces the single-owner use of the refused `@a T` (RFC-0063, metel-core#2116).
- **RFC-0290** *(under review 2026-12-15 for v0.18.0, metel-core#2518; was draft 2026-12-14, core)* — Shared mutation as an effect. Cells `Cell<'d, T>` in a branded mutation domain,
  read and written through a `Mutate<'d>` effect that a `domain 'd { }` block handles. Restores what `&T` promises outside
  the effect and checks content borrows at compile time. An alternative to RFC-0281, not an addition (its section 7). Needs
  RFC-0076, RFC-0245 and RFC-0140. RFC-0287 to 0289 were taken by docs PRs #885, #886 and #910.
- **RFC-0291** *(draft 2026-12-14, core)* — Brand introduction by binding and rest-of-block `with`. A function that makes
  something fresh returns a brand existential; `let` opens it and names the brand after the binding. `with x := f(..);`
  passes the rest of the block to `f`, with non-local exits, covering domains, handlers, context values, locks and cleanup.
  Replaces RFC-0076's allocation-site rule; its brand block and function form stay as meaning. RFC-0287 to 0290 were taken
  by docs PRs #885, #886, #910 and #911.
- **RFC-0292** *(draft 2026-12-14, extended)* — Function contracts: preconditions and postconditions. `expects (P)` and
  `ensures |r| (Q)` clauses, with `old(e)`, on functions and aspect methods. Clauses are RFC-0202 predicates; an obligation
  its discharger cannot decide is checked at run time in the callee, and a violation panics with blame on the caller or the
  function. Aspect implementations inherit contracts and may only add `ensures`. Not part of function types.
- **RFC-0295** *(draft 2026-12-16, core)* — Option parameters. A parameter marked `named` has a default, is passed only by name, and is left out without RFC-0248's `..`; one option is `named x: T := d`, several `named { .. }` (a group of one is an error, so one spelling per declaration). Parameters without `named` keep RFC-0248. No longer needed by attributes, which imply their defaults (RFC-0095); proposes the same one-or-group form for RFC-0113's `context`. Kept open (2026-12-16) for ordinary functions.
- **RFC-0296** *(draft 2026-12-16, core; direction revised 2026-12-17)* — Generated declarations. Code is generated by comptime functions whose results written declarations bind (`pub let UserBuilder: type := builder(User);`, `extend User: Serialize := serialize_impl(User);`), Zig's model: names and implementation headers are written, so they resolve like any declaration, with no expansion step and no generating attributes. Attributes stay metadata and checks (RFC-0095). Details open.
- **RFC-0297** *(integrated 2026-12-17, v0.18.0, core; implementation metel-core#2568; initializers are constant expressions until RFC-0132)* — Module-level declarations. Split out of RFC-0294 §3: module-level items are declarations and statements belong to functions. A module-level `let` is a constant computed at compile time and comptime-known (Rust's `const`), may hold allocated values as never-freed static blocks, and may not hold cells (fix-it to RFC-0145's `static`); there is no module-level `var` until RFC-0145; no module has statements and `fun main()` is the entry point; module-level `comptime let` is an error with a fix-it to `let`.
- **RFC-0300** *(draft 2026-12-20, core)* — The Shared effect: change made by other fibers. A marker effect `.Shared`
  (RFC-0245) on every operation that reads or writes state another fiber can reach, or whose result depends on one:
  `Mutex`/`RwLock` locking, atomic operations, channels, `Arc` counts, the possibly-last drop of an `Arc` whose value's
  destruction can be observed; not on `Arc::clone` or exclusive access. A row without it, `.Private` and `Write<#d>`
  sees no change by anyone else, completing RFC-0290 section 4's promise of `&T`. Never discharged; part of option A
  of metel-core#2518 (chosen 2026-12-20).
- **RFC-0308** *(draft 2026-12-26, core)* — Self-referential values and the `Move` aspect. A field may borrow another
  field of the same value through a relative anchor, `&(self.arena) Node`, whose loan moves with the value; a stable
  owner (`Box`, `String`, `List`, arenas: `StableTarget`) keeps the value movable, an inline owner makes it immovable.
  `Move` is a default aspect (`T: ~Move`, `extend T: !Move;`); owners are frozen, literals build dependents from earlier
  fields, values without `Move` are built in their result location, dependents drop first. Owns RFC-0067 question 7 and
  the custody part of metel-core#2116.
- **RFC-0309** *(under review 2026-12-28, tracking metel-core#2600; draft 2026-12-28, core)* — Tuple spelling `.( )`. Tuples are written with a leading dot in values,
  types and patterns, `.(1, "a")`, `.(i64, String)`, `let .(x, y) := p;`; the empty tuple is `.()` only and a
  one-element tuple `.(a)`, so parentheses only group and the trailing-comma rule goes; a tuple scrutinee is
  `match .(a, b) { .. }`. Amends RFC-0151 and RFC-0231; lands with the parser and a parser-based rewrite of the
  repository's programs, in a three-step cutover. The composition rename it first carried is RFC-0310.
- **RFC-0310** *(under review 2026-12-28, tracking metel-core#2601; draft 2026-12-28, core)* — The composition operator `>=>`. Function composition `f >-> g`
  (RFC-0258) is spelled `f >=> g`, with the same meaning, precedence and associativity; `>->` becomes an error.
  `>=>` is matched in its operator slot, so `_ if c: Id<T>=> ..` still parses; a chain in a pipeline is bound first.
  Split from RFC-0309.
- **RFC-0311** *(draft 2026-12-28, core)* — Compile-time values and parameters. What is known at compile time,
  local `comptime let`, and compile-time parameters of any comparable data type (integers, `boolean`, `char`, labels,
  and structs, enums, tuples and arrays of them): written among the arguments or inferred in `< >` when determined
  (RFC-0293's rule), checked once, instantiated per value. A `u64` parameter is a bare array length, `[T; N]`, so std
  writes `[T; N]: Copy` (metel-core#1811). Takes RFC-0132 sections 1 and 3 (metel-core#726). Builds on RFC-0312.
- **RFC-0313** *(under review 2026-12-29, tracking metel-core#2623; draft 2026-12-29, core)* — Bitwise operators and
  integer literal bases. `&`, `|`, `^`, `<<`, `>>` and `!` on integers, with compound assignment, through
  RFC-0011-shaped aspects (`!` one `Not` for `boolean` and integers); above comparison, parenthesized when mixed with
  arithmetic or each other; two's complement stated; a shift out of range panics; `0x`, `0o`, `0b` literals.
- **RFC-0312** *(integrated 2026-12-29, implementation metel-core#2608; accepted 2026-12-29; under review 2026-12-29, tracking metel-core#726; draft 2026-12-29, core)* — Compile-time length parameters. The minimum that makes `[T; N]` work:
  `comptime N: u64` in a generic list, written bare as a length or type argument and read as a `u64`, inferred or
  given by turbofish, checked once, instantiated per length; no computed lengths. `[T; N]` is the lang item
  `Array<T, N>`, declaring `Copy` and `Clone` (metel-core#1811). Takes RFC-0132 sections 3.1 to 3.5 (metel-core#726).
- **RFC-0307** *(integrated 2026-12-24, implementation metel-core#2588; accepted 2026-12-24; under review 2026-12-24, tracking metel-core#2587; draft 2026-12-24, core)* — Unit result in written function types. `fun(i64)` means `fun(i64): ()`,
  as an omitted result already means `()` in declarations (RFC-0193) and is inferred in closures. Amends RFC-0240,
  which requires the result type. No new ambiguity: `:=`, `,`, `)`, `effects` and `where` end the type as before.
- **RFC-0306** *(integrated 2026-12-24, implementation metel-core#2586; accepted 2026-12-24; under review 2026-12-24, tracking metel-core#2585; draft 2026-12-24, core)* — Block expressions and expression bodies. A block is an expression;
  `while`, `for`, `loop`, closures without a return annotation and both `if` branches take an expression body, which
  extends as far right as possible; mixed `if` branches are allowed (removes RFC-0022 rule 5); a `fun` takes a
  braceless body after `:=` (`fun double(x: i64) -> i64 := x * 2;`), and a body with a block, `match` or braced
  branch is written as a block. Amends RFC-0022 and RFC-0154.
- **RFC-0305** *(draft 2026-12-23, core)* — Destruction effects. Every type has a destruction row, decided by type in
  the clauses of the drop check; a body's row includes its drops; a type parameter's destruction row is a row parameter
  joined like RFC-0245 rule 4b's, limited by `T: drops .{ .. }`. Needs RFC-0245's rows; integrated before RFC-0290,
  RFC-0300 and RFC-0139, which rely on it (metel-core#1674).
- **RFC-0304** *(draft 2026-12-23, core)* — Loans of cell content. Owns what RFC-0290's scoped access defers
  (metel-core#2576): returned and stored borrows of cell content, `p in 'd`, and their conflicts with effects; lends
  that are content loans; continuations that carry a lend across a suspension (lifting RFC-0290 section 3, rule 4,
  GAP-OWNERSHIP-005); views of a private domain; brand disjointness `'d # 'e` after RFC-0270. Only accepts more.
- **RFC-0303** *(integrated 2026-12-24, implementation metel-core#848; accepted 2026-12-24; draft 2026-12-22, core)* — Anchor-generic callable types. A function type may declare anchor
  parameters, `fun<'s>(&var('s) T): &var('s) U`, chosen at each call; the general form is an anchor-quantified aspect,
  `for<'s> Call<..>`, in bounds and aspect objects. Left-out anchors in a function type's own parameters are its own,
  so `fun(&T): ()` takes a reference of any anchor and cannot keep it, which lending callbacks (RFC-0067 section 6,
  RFC-0242 section 1a's `map`) need. Only anchors are quantified; erased, no run-time change.
- **RFC-0302** *(draft 2026-12-22, core)* — Binding modes. A pattern matched through `&T` or `&var T` binds every
  position by reference in that mode, in every pattern kind, in `match` and in `let`, which takes any irrefutable
  pattern; copying is written by matching `*p`, with no `ref` bindings. Array patterns gain an unnamed or middle `..`,
  slice patterns are refutable and bind `..rest` as a slice reference, and pattern positions are borrow places
  (front, from the end, sub-slice) for RFC-0122. Replaces RFC-0144 and RFC-0108 section 1.4; staged migration.
- **RFC-0301** *(draft 2026-12-21, core)* — Owning references. A third reference mode `&own(a) T` (`RefOwn<'a, T>`,
  lang key `ref_own`) that owns the value and borrows its storage: ownership passes when it is made, the place is
  moved out, the storage stays lent until it ends. Hands over unsized values without allocating (`&own dyn Job`);
  `Box` provides one through `DerefOwn` (`&own *b`), replacing RFC-0289's refusal to move out of `*b` by a general rule;
  arena allocation may return `&own(arena) T` (open). Moved out of RFC-0289 open question 8 and RFC-0067; for the
  v0.18.0 Drop and partial moves stage.
- **RFC-0299** *(draft 2026-12-17, core)* — Private names in public signatures. A public signature (`pub fun`, `pub`
  inherent method, `pub` field, `pub let`, `pub type`, `pub aspect`) may not name a type or aspect less visible than
  itself: `T0009` at the name. Generalizes visibility legality-8's private-field rule to declarations; only written
  names are checked at the declaration, and type privacy at each use (as in Rust) rejects any expression in another
  module whose type names a private declaration; values of private types still travel opaquely through `-> extends A`.
- **RFC-0298** *(under review 2026-12-17, split from RFC-0095; for v0.19.0 with RFC-0132)* — Library attributes and metadata. `@f(args)` invokes a comptime function in any code, `value.@name(args)` a comptime method; a library attribute is a comptime function `K -> meta::With<K, M>`, declared with the `attribute` sugar (no body: the record of its arguments; a check body; `-> M` computed metadata; `= a(..), b(..)` composition) or directly; `@with`, `@apply`, `@repeatable`, `@inherited`; attributes apply nearest first; metadata read with `get`/`get_all`/`has`, keyed by the attribute function's own type. The design RFC-0095 recorded 2026-12-15 to 2026-12-17.
- **RFC-0294** *(integrated 2026-12-17, v0.18.0, core; implementation metel-core#2567)* — Cyclic imports, acyclic evaluation. Modules may import each other in cycles; the loader registers every declaration before resolving names and checks by declaration, on demand. What must not cycle is evaluation: a module-level initializer, `comptime let` or attribute evaluation may not depend on itself (an error naming the chain). Nothing at module level runs at run time (RFC-0297, split out 2026-12-17), so a cycle of modules needs no initialization order. Replaces the circular-import ban of RFC-0009/RFC-0030; lets std's `core`, `lang`, `attr` and `meta` modules refer to each other (RFC-0249, adversarial review 2026-12-16).
- **RFC-0293** *(draft 2026-12-15, core; metel-core#2560)* — Parameters by stage and supply. No separate generic-parameter concept: a parameter's stage (static or dynamic) follows from its sort (types, rows, labels, brands, origins are static; values are dynamic unless `comptime`), and its supply is part of the signature: written `( )`, inferred `< >`, or resolved (bounds and context parameters). A determinacy rule, checked at the declaration, allows inference only where unification recovers the parameter uniquely, so `get(.id, user)` and `@size_of(i64)` take written static parameters while `first<T>(xs: &List<T>)` infers. Supersedes RFC-0132 section 3.6d's two equivalent spellings; Core gets one function form with staged parameters.
- **RFC-0286** *(under review 2026-12-10, core; out of v0.18.0 2026-12-30, now the starting point of metel-core#2634, which superseded #2441)* — Added aspects on aspect objects. `dyn P + A…`: markers and
  `Copy` after a principal, identity by set, coercion (behind `&` too), bounds, ownership, widening by forgetting additions
  (never through `&var`), representation; kept within what a future `Dynamic<B>` existential (RFC-0274, RFC-0237) gives.
  Replaces RFC-0266; specifies RFC-0008 section 9 and RFC-0232 rule 9.
- **RFC-0282** *(integrated 2026-12-11, #2358, Function types)* — Calls through Self and type parameters. `Self::f(..)` and `T::f(..)` reach a function without a receiver through the implementing type or a bounded type parameter. Default bodies are resolved per implementation; in the interpreter, a type parameter whose bounds declare a function without a receiver receives hidden type evidence. `Self::f` resolves as the target's path `X::f`; two bounds declaring `f` are `T0013`. Adjacent to RFC-0127 (generic targets) and RFC-0259 (receiver-qualified calls); supplies the calls RFC-0114, RFC-0119 and RFC-0190 assume.
  Needed by RFC-0145 and RFC-0199.
- **RFC-0232** *(integrated 2026-12-03, amended the same day, #2287)* — Function types as regular types. A written function type is an erased object over `Call`, `CallMut` or `CallOnce` (RFC-0161), plus `Copy` for `copy`; the argument list is a positional row; a closure literal has a written function type; widening is upcasting and dropping `Copy`, with nested widening gated on metel-core#2159. Callable objects alone have a consuming call, upcasting, `Copy` and their own rule for exclusive borrows.
- **RFC-0226** *(superseded 2026-11-11)* — Explicit and inferred nominal construction. Consolidated into RFC-0100; retained here as the proposal history.
- **RFC-0223** *(implemented, #1854)* — Keyword arguments at every function call. `name = value` binds free, associated, method and aspect-call arguments; declarations keep `:`. Split from RFC-0100; keyword arguments remain implemented independently of its constructor-call rollback. Depends on RFC-0183 so `f(x = 1)` is never a positional assignment.
- **RFC-0222** *(draft 2026-11-07)* — Builder aspect. `derives Builder` would give a struct a typestate builder written as a std row template, not a generated type: `Building<T, Need, Have>` tracks the fields set in its type, one generic `set(.label, v)` keyed by a comptime `Label`, and `build()` only when `Have` equals `Need`, calling `new T(..fields)` (RFC-0100/0114). No per-struct code. Named setters (`.host(v)`) and field defaults are out of scope; its own Costs section already named RFC-0209 as one of a "dependency pile" blocking acceptance, and RFC-0209 is now superseded — this RFC needs a real replacement for the grant mechanism, not just RFC-0209's resolution, before it can proceed.
- **RFC-0215** *(superseded 2026-12-04 by RFC-0089)* — Partial consumption of mixed-multiplicity structs. Split from RFC-0089: partial consumption through `ToRecord`, the brand-carrying conversion for fiat-linear structs, `NonLinear<T>`; keeps RFC-0089's section numbers 3 to 5. RFC-0089 is now the lattice, the `Linear` aspect and the class keywords.
- **RFC-0218** *(integrated 2026-11-07, #1837)* — Spell visibility `pub`. Reverses section 2 of RFC-0098: the visibility keyword is `pub` again, `public` becomes the reserved legacy spelling with a fix-it. A token rename with no semantic effect; composes with the prefix keywords (`pub copy struct`). Targeted at v0.16.0.
- **RFC-0219** *(implemented 2026-11-15, #1839, #2048)* — The `copy` function-type qualifier. A narrow split of RFC-0163 in the style of RFC-0166: `copy |T| -> U` requires a capture-proved copyable callable and lets the holder copy it; bare `|T| -> U` stays move-only; no `Erased` state. Contextual keyword. Targeted at v0.16.0 (Copy migration stage).
- **RFC-0220** *(draft again 2026-12-04, was under review 2026-11-06, #1840)* — Binding-level linear qualifiers. An extension of the type-level model: `linear let`, `linear` parameters, returns and fields make a binding stricter than its type (never looser), so an ordinary resource such as a `File` must be closed explicitly without making `File` linear. Local discipline: no propagation through containers. `affine` bindings deferred. In the Linear types theme; not part of v0.16.0.
