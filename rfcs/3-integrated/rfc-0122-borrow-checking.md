---
id: rfc-0122
title: "Borrow Checking"
date: '2026-07-24'
coverage:
  "1": { spec: "spec.ownership.borrow-checking.places-and-loans.legality-1", deferred: [{ ref: "rfc-0302", what: "a pattern through a reference binding references to its positions, as `let [a, b] := &var pair;` does" }] }
  "2": { spec: "spec.ownership.borrow-checking.liveness.legality-1", deferred: [{ ref: "rfc-0074", what: "`Rc` and `Arc` handles among the trusted storage types of drop checking" }, { ref: "rfc-0289", what: "`Box<T>` declaring its trusted drop fact" }, { ref: "rfc-0124", what: "`List<T>`'s global-heap element buffer declaring its trusted drop fact; each further buffer type std exposes declares its own" }, { ref: "rfc-0143", what: "the drop fact of storage in an allocator other than the global heap" }] }
  "3": { spec: "spec.ownership.borrow-checking.conflicts.legality-1" }
  "4": { spec: "spec.ownership.borrow-checking.reborrows.legality-1" }
  "5": { spec: "spec.ownership.borrow-checking.outlives.legality-1", deferred: [{ ref: "rfc-0274", what: "opened anchors as identities in origins, and their escape check" }] }
  "6": { spec: "spec.ownership.borrow-checking.writes-through-a-shared-layer.legality-1" }
  "7": { spec: "spec.ownership.borrow-checking.closures.legality-1" }
  "8": { spec: "spec.ownership.borrow-checking.liveness.legality-3" }
  "9": { spec: "spec.ownership.references-and-moves.legality-1" }
  "10": { kind: untestable, reason: "The rollout of the checker in two implementation steps; it states no rule of its own." }
  "11": { spec: "spec.ownership.borrow-checking.diagnostics.legality-1" }
  "12": { kind: untestable, reason: "States how the checker runs over Metel-Core, which the language specification does not describe." }
  "13": { kind: untestable, reason: "Where the earlier text went; no rule." }
status: integrated
updated: '2026-12-23'
tracking: 'https://github.com/metel-lang/metel-core/issues/2557'
bucket: core
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/847'
impl_status: not-started
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15)

> **Rewritten 2026-12-21 for Memory model settlement (metel-core#2557, #2116).** The rules are restated over RFC-0067's
> anchors, which are sets of loans: what a loan is, when it is live, which accesses conflict with it, the outlives check
> at returns, assignments and stores, reborrows, closures and drops. The stages B0, B1 and B2 are stated (section 10).
> Revised 2026-12-23 (language owner): stage B0 is dropped; the spec states B2, and B1 then B2 are the rollout.
> Decisions of the earlier text are kept: per-field granularity (section 1), last-use liveness (section 2), two analyses
> over one place abstraction (section 1), the diagnostic contract (section 11), the closure clauses (section 7), writes
> through a shared layer (section 6) and the opt-in rollout (section 10). Two are reversed: stored references are legal
> and checked at B2, and the checker is loan-based, which the old section 2c deferred until a control-flow graph existed;
> Metel-Core gives it one. Section 13 says where the rest of the earlier text went.

> **Status — accepted (2026-12-22).** Memory model settlement: borrow checking over RFC-0067's loans, stages and diagnostics; open questions decided (language owner, 2026-12-22)

> **Integration (2026-12-22).** Sections 1 to 9 and 11 are in `reference/spec/ownership/borrow-checking.md`, with `T0020` in the error-code reference. Two parts wait for the RFCs they rest on: the cell-content exception of section 3 and the opened-anchor bullet of section 5 enter with RFC-0290 and RFC-0274. Section 7 replaces the spec's inner-closure restriction (`spec.functions.closures.legality-11`); its `T0030` fixtures change with the implementation (metel-core#847).

> **Status — integrated (2026-12-22).** Spec text integrated 2026-12-22 (Memory model settlement)

## Summary

Two rules, checked statically:

> **Shared XOR exclusive.** At any point, a place may have any number of live shared loans, or exactly one live
> exclusive loan, and never both.
>
> **A borrow does not outlive its loans.** A value whose type mentions an anchor is used only where every loan in that
> anchor is still live.

RFC-0067 gives the names: an anchor (`&(x) T`, `'a`) is an **origin**, a set of loans. This RFC gives the
rules: where loans are issued, when they are live, which accesses conflict with them, and how origins flow through
assignments, calls, returns and stores. It adds no syntax.

```metel
var x := P(v = 1);
let c := &var x;
let d := &var x;          // error: `x` is already borrowed exclusively by `c`, used again below
c.v = 2;

fun leak() -> &P {
    let local := P(v = 1);
    &local                // error: returns a loan of `local`, which ends here
}
```

---

## Motivation

`&var T` is called exclusive, and nothing defines or enforces it. Ownership says how many owners a value has and `Copy`
whether it may be duplicated; neither says what is borrowed at a point, which is the question exclusivity needs. These
programs are accepted today, because the interpreter deep-clones and no pass checks:

```metel
fun both(a: &var P, b: &var P) { a.v = 10; b.v = 20; }
both(&var x, &var x);                       // two exclusive borrows of one place

let r := &var x;
x.v = 99;                                   // the owner writes under a live exclusive borrow
print(r.v.to_string());
```

A compiler entitled to assume that `a` and `b` do not alias could reorder the writes. Nothing earns that entitlement
today. The compiled profile, RFC-0290's promise about `&T`, RFC-0242's guards and anchors, and RFC-0139's collected heaps
all rest on these rules.

---

## Proposal

### 1. Places and loans

A **place** is a root (a local, a parameter, a temporary) followed by projections: a field, a tuple position, a
dereference, an index. The move checker (RFC-0071) and this checker are **two analyses over one place abstraction**:
each has its own state, and they agree about what a place is.

A **loan** is issued where a place is borrowed, and records the place and a **mode**, shared or exclusive:

| Issued by | Mode |
|---|---|
| `&p`, a `&self` receiver, a `[&p]` capture | shared |
| `&var p`, a `&var self` receiver, a `[&var p]` capture | exclusive |
| a library reference built on these (RFC-0242) | the mode of the reference it holds |

**Granularity.** A statically named field or tuple position is its own place, so `&var p.x` and `&var p.y` coexist. An
index is the whole container, a constant index on `[T; N]` included: `&var v[i]` and `&var pair[0]` borrow the whole
value, since for a library type indexing is a call to `IndexVar`, which borrows its receiver. A position named by a
pattern is its own place, as a field is: under binding modes (RFC-0302), `let [a, b] := &var pair;` gives two disjoint
exclusive borrows, as does `[first, ..rest]` on a slice, whose positions are counted from the front or the end and whose
rest is a sub-slice (RFC-0302 section 4). Computed boundaries need a splitting method. This matches the move checker, which
tracks partial moves per field and not per index. A type with a destructor may be
partially borrowed, though not partially moved: a borrow returns the value whole.

### 2. Liveness

Each reference type's anchor is an origin (RFC-0067 section 8). A **loan is live** at a point when it was issued on some
path to that point, has not been killed since, and belongs to the origin of a value that is live there. A value is live
from where it is made to its last use, and **a drop is a use** of every anchor in its type when the type has drop glue
(RFC-0067 section 8). A value is not live after it is moved.

**Writes and kills.** Writing through a reference (`*r = 1`) is a use of `r`'s loans, checked as a write to its
referent; it kills nothing. Assigning a new value to a place `q` is checked first as a write to `q`, and then kills the
loans of places under `*q`, which were issued *through the old value at `q`*. When `q` holds a reference, that write
conflicts with live loans of `q` itself and of its prefixes, not with loans of places under `*q`: those lie in the old
referent, which the assignment does not touch. When `q` owns what lies under it, a field or a `Box`'s content, the
write conflicts with loans of places under it as with any write. A reborrow made before the assignment then
no longer depends on the slot `q`, so `q` may be used again; it still holds the loans the old value held, which the
assignment does not kill (section 4), so what the old value pointed to stays borrowed:

```metel
var q := &var x;
let r := &var *q;     // r's origin: the loan of `*q`, and q's loan of `x`
q = &var y;           // kills the loan of `*q` only
x = 0;                // error: `x` is still borrowed through `r`
*r = 1;
```

An assignment through a reference to a slot that holds a reference, `*s = &var y`, kills the loans of places under `**s`
in the same way.

**What a drop uses follows the type.** A type with a `deinit` of its own uses every anchor in its type when dropped,
since the `deinit` receives `self` and may read any field. A type without one uses what dropping its fields uses, on
each path after partial moves; a reference, or any type with no drop glue, uses nothing; a type whose destruction is
not known (a type parameter, an aspect object, a closure's environment once it is passed, returned, stored or
converted) uses every anchor in its type; a closure still in the body that created it is checked by what it owns. An
enum is checked over every variant, except one constructed as a known variant on the path and not changed since.
The storage contract applies first, whatever its fields' declared types. The standard
library's storage types are trusted to drop only their elements: dropping a `Box<T>` (RFC-0289) or a `List<T>`'s element
buffer, in the global heap, uses what dropping the `T`s uses; `Rc` and `Arc` handles join them with RFC-0074, each
handle taken to be the one that releases its value; storage in
another allocator is a type whose destruction is not known until allocator parameters are specified (RFC-0143,
RFC-0289). A `deinit` counts wherever an implementation could
apply, so a conditional `Deinit` in generic code is assumed, and the rule is decided before instantiation. A container built on them with
no `deinit` of its own is checked by its fields, and a type that releases a resource keeps its `deinit` on a field whose
type does not mention the elements. No body is checked and nothing is inferred, so a change to a destructor's body
never changes what its callers may do. The storage contract stage and raw storage (RFC-0143) decide which storage
types std exposes; each declares its fact: `Box<T>` in RFC-0289 (proposed in metel-docs#944), `List<T>`'s global-heap
buffer in RFC-0124, `Rc` and `Arc` in
RFC-0074, and storage in other allocators in RFC-0143.

A later RFC may let a `deinit` promise, as unsafe code (RFC-0026), that it only drops a type parameter's values, as
Rust's `#[may_dangle]` does. That narrows the rule for its own type, accepts more and rejects nothing, and the storage
types' facts become instances of it; its parameter names the binder with RFC-0095's `meta::TypeParam` (section 8).
Rust's earlier inference from parametricity (RFC 769) failed because blanket implementations and reflection reach an
unbounded `T`, which Metel has too; a checked form of the promise was drafted and dropped for the same reason.

```metel
var names: List<&String> := List::new();
let s := String::from("ana");
names.push(&s);
// `s` is dropped before `names`: accepted, since `List` has no `deinit` and its buffer only drops `&String` values

struct Watch<'a> { name: &('a) String }
extend<'a> Watch<'a>: Deinit { fun deinit(self) { log(self.name); } }   // dropping a Watch<'a> uses 'a
```

So a borrow lasts until its last use, not to the end of a scope:

```metel
let r := &var x;
r.v = 1;              // r's last use
let s := &var x;      // fine: no loan of `r` is live
c.bump();             // each `&var self` call's loan ends inside the call
c.bump();
```

The check is loan-based: it asks which loans are live at a point, as Polonius does, rather than how long a reference
lives. That accepts a reference returned on one path of a `match` and unused on the others (Rust's "NLL problem case
#3"), and it is what RFC-0067's anchors mean. It needs a control-flow graph; Metel-Core's control flow is structured
(no `goto`), so the graph is reducible and the analysis is a dataflow pass over Core (section 12).

### 3. Conflicts

An access to a place conflicts with a live loan of an **overlapping** place in a conflicting mode:

| Access | Conflicts with a live shared loan | with a live exclusive loan |
|---|---|---|
| read, copy, `&` | no | yes |
| write, `&var`, a `&var self` call | yes | yes |
| move, drop | yes | yes |

A place is named by the path that reaches it: `(*p).x` is rooted at `p`, and is not resolved to the place `p` refers to.
Two places overlap when they have the same root and one is a prefix of the other. Places with different roots do not
overlap. A cell's content is never loaned: it is lent only inside RFC-0290's scoped access, whose exclusion is decided
by the closure's effects, not by places (RFC-0067 section 4). An access through a reference is authorized by the reference's own origin: its loans
are of places with other roots, so the access is not checked against them, while an access to those places by their own
roots is, for as long as the reference is live. With `let p := &var pt;` live, `pt.y = 1` conflicts with `p`'s loan of
`pt`, and `p.y = 1`, rooted at `p`, does not.

- **Call-site aliasing.** `both(&var x, &var x)` issues two exclusive loans of `x` that are both live at the call: an
  error, found in the caller with no help from the callee's signature.
- **Two-phase borrows.** An exclusive loan issued for a method receiver or an argument written `&var p` is *reserved*
  where it is evaluated and *activated* where the call starts. At reservation it is checked as a shared loan: it
  conflicts with a live exclusive loan and with writes, not with live shared loans. At activation it is checked as an
  exclusive loan against every loan live at that point. So `v.push(v.len())` and `f(&var x, read(r))`, where that is
  `r`'s last use, are accepted, and `f(&var x, &x)` is not: the shared argument is live at activation. Activation is
  checked against every live loan other than the reserved loan itself. Between the two,
  reads of the place are allowed and writes are not. Only loans issued by `&var` at a call, and the receiver's, are
  two-phase (RFC-0067 section 1).
- **Moves.** A place cannot be moved from while borrowed, and a moved-from place cannot be borrowed (the move checker).

### 4. Reborrows

A reborrow borrows through a reference: `&*p`, `&var *p`, `&var p.field` where `p: &var T`, and passing a `&var T` where
a `&var` parameter is expected, which reborrows instead of moving `p` (this replaces the interim rule of RFC-0071 section
9, question 5). It issues a new loan of a place under `*p`, such as `(*p).x`. The new loan depends on `p`'s: the result's
origin holds the new loan **and** `p`'s loans, so the reborrow is valid only while `p`'s loans are, and `p`'s loans stay
live while it is.

**A reborrow suspends the part it borrows.** While the new loan is live, an access through `p` conflicts with it as
section 3 says for its place: with `let q := &var p.x;` live, `p.x` and `*p` are unusable through `p`, and `p.y` is
not. The same holds for a function result whose anchor names an argument (RFC-0067 section 10), with the places the
anchor names: `-> &var(p) T` suspends all of `*p`, and `-> &var(p.x, p.y) i64` only those fields (RFC-0067's `pick`).

**A call narrows its argument's loan where the signature says so.** If the result's anchor names places under the
parameter, the result's origin holds, in place of the loan issued for an argument `&var pt`, for each, a loan of the corresponding place
under the argument, in the argument's mode: after `let r := pick(flag, &var pt);`, `r` holds loans of `pt.x` and `pt.y`,
and `pt.z += 1` is accepted. An anchor that names the parameter itself holds a loan of the whole argument place. The
result's anchor is a union, and each entry adds on its own: an anchor parameter adds what the call instantiates it
with, so `&var(p.x, 'a)` keeps the `'a` loans whole. Outside the result, an anchor in an invariant position of a
parameter's type is the caller's origin there (section 5), so `put(&var dst, &x)` with
`dst: &var Option<&('a) i64>, x: &('a) i64` puts the loan of `x` in the anchor of the reference `dst` holds, whatever
`put`'s body does.
**Each loan keeps its own mode.** A `&var` reached through a shared layer can be reborrowed only as `&` (section 6).

### 5. Outlives

Origins flow wherever a value does, and each flow requires that the source's loans fit the destination:

- **Assignment and initialization.** `let y: &('a) T := x` requires `x`'s origin to be within `'a`.
- **Calls.** Arguments flow into parameters; each anchor parameter of the callee is instantiated with an origin, and its
  `where 'a: 'b` and `T: 'a` bounds are checked at the call.
- **Stores into an aggregate.** Storing `&x` into a field gives the aggregate's anchor parameter a loan of `x`
  (`Holder<'(x)>`, RFC-0067 section 5), and the aggregate is then live only while that loan may be.
- **Returns.** A result's anchor may name only loans that outlive the call: those in the parameters' origins (RFC-0067
  section 7). A loan of a local, a temporary or a by-value parameter ends at the return, so returning it is an error.
  An anchor that names a place under a reference parameter, `&var(p.x, p.y) i64`, admits a loan of a place rooted at
  `p` under one of those paths (`&var p.x`, `&var (*p).x.v`) together with `p`'s own origin; in the caller it stands for
  the narrowed loans of section 4. When the argument is itself a reference, `pick(flag, q)` with `q: &var Point`, the
  result holds loans of `(*q).x` and `(*q).y` and `q`'s origin, so those fields of `q` are suspended and `q`'s referent
  stays borrowed.
- **Opened anchors** hold no loans and accept none (RFC-0067 section 3, rule 2). As identities they are elements of
  origins (RFC-0067 section 8), and inference keeps them: a value whose origin holds an opened anchor flows only where
  that anchor is in scope, inside the binding or block that opened it. RFC-0291's escape rule for brand blocks and
  RFC-0139's for mutation blocks are this check.

Within a body every origin is inferred (RFC-0067 section 7, rule 1). At a function's boundary, its anchor parameters are
universal: the body may assume only the bounds it declares.

### 6. Writes through a shared layer

A place reached through a `&T` layer is not writable, whatever lies beneath it. It cannot be assigned, borrowed as
`&var`, or used as the receiver of a `&var self` method, through any number of reference layers. Reading through the
layers is unchanged, and an `&var` reached this way can be reborrowed as `&`.

```metel
struct Bump<'a> { n: &var('a) i64 }

extend<'a> Bump<'a> {
    fun go(&self) { *self.n = *self.n + 1; }       // error: `n` is reached through `&self`
    fun go2(&var self) { *self.n = *self.n + 1; }  // fine
}

fun poke(r: &&var i64) { **r = 5; }                // error
```

`&T` is `Copy`; if writing through `& &var T` were allowed, copying the outer reference would give any number of
writers. This replaces the spec's rule that a shared outer layer keeps an inner `&var`'s write access. Cells (RFC-0290)
are written through `&` by their effects, which this rule does not concern.

### 7. Closures

A closure's environment is a value whose fields are its captures (RFC-0275), so the rules above apply to it as to a
struct:

1. **A by-value capture is a move** at the closure literal, checked by the move checker, or a copy when its type is
   `Copy` (`spec.functions.closures`, capture semantics).
2. **A `[&x]` or `[&var x]` capture is a loan of `x`** held in a field of the environment, live while the closure is,
   until its last use or drop. A live `[&var x]` closure conflicts with any other access to `x`; a live `[&x]` closure
   allows reads and `&x`, not writes or `&var x`. A `[&var x]` capture makes the closure `var` whatever its body does
   (`spec.functions.closures.legality-25`); when the body never writes through it, the compiler warns and offers `[&x]`.
3. **Calling a `var` closure** borrows the callee exclusively for the call (`CallMut`'s `&var self`). A reentrant call,
   through the same closure or another one holding `[&var x]` to the same `x`, is the two-exclusive-loans error. This
   replaces RFC-0153's run-time in-call flag (metel-core#1712).
4. **A `once` call** consumes the callee: a move.
5. **A returned closure** carries its captures' anchors in its type (RFC-0067 section 7), so at B2 a closure that
   borrows `self` may be returned with `self`'s anchor; RFC-0050's interim rejection is lifted there.
6. **An inner closure that borrows a by-value capture of an enclosing closure** is a reborrow of a field of the outer
   environment (section 4), checked as any other; RFC-0050's interim rejection is replaced.

### 8. Copy views

`T[]` (RFC-0126) and `&str` are shared references to unsized sequences, `&('a) [T]` and `&('a) str` (RFC-0124, RFC-0277).
Copying one copies the loan into a second value with the same origin, so the loan lives while any copy does, and an
exclusive access to the backing storage conflicts with it as with any shared loan.

### 9. Moving a field out through an exclusive reference

Moving a field out of an owned value narrows its type to the residual (RFC-0137). Moving one out through a `&var` is not
allowed: when the borrow ends the owner would have a hole that its type does not show, and no soundness argument exists
for either writing it back or narrowing the owner's type through the signature. A non-`Copy` field is moved out through
a reference only by `replace` or `take` (or, later, an owning reference, RFC-0301). Draining a field selected by a label
parameter (RFC-0175) waits on this (open question 1). A later extension may accept moving a field out when every path
writes it back before the borrow ends, if a panic inside that window aborts, as Rust's `take_mut` does; it belongs with the
Drop and partial moves stage and RFC-0283's unwinding, not with this RFC.

### 10. Rollout

The spec states B2, every rule of this RFC. The implementation reaches it in two steps (RFC-0067 section 10), each an
implementation limit against the spec, not a stage of the language. Stage B0, which checked escapes and no conflicts,
was dropped on 2026-12-23 (language owner).

| Step | The checker |
|---|---|
| **B1**, Basic borrow-conflict checking (first checker) | Every rule of sections 1 to 8 that applies within a body: loans, liveness with drops as uses (section 2's rule by type), conflicts, reborrows and their suspension, writes through a shared layer, closures, copy views, cell lends, and section 5 at every call: each callee's `where 'a: 'b` and `T: 'a` bounds. It also rejects what it does not yet check across a function boundary or into an aggregate: a value whose type mentions a loan is not returned, not stored in a field or element (local aggregates included), not assigned to a `var` outside its block and not captured outside an explicit list (metel-core#1360, #274, #1361), so no callee's result carries a loan and every reborrow is written in the body (RFC-0067 section 10). No general memory-safety claim. |
| **B2**, Full borrow verification (the spec) | What B1 rejects: section 5 for stored and returned references and for results that escape a block, closures that escape. General static memory safety is claimed here only. |

**B1 to B2 is monotone.** On what B1 accepts, B2 checks exactly what B1 checks; B2 also lifts B1's escape restriction.
So what B1 accepts, B2 accepts, with the same meaning.

**Rollout.** Each step ships opt-in behind a flag first, the corpus migrates under it, and enabling it by default is a
separate decision in its own release, as move checking did (metel-core#2464). When B1 ships, its escape restriction is
recorded as a `LIMIT-*` record against the borrow checker's Architecture Spec page (ADR-0057), lifted by B2. The
checker is built in the new pipeline over Metel-Core (Rewrite backlog), not in the current interpreter.

### 11. Diagnostics

Every borrow diagnostic names **two program points and one binding**: where the conflicting loan was issued, where the
conflict occurs, and the binding whose later use keeps the loan live. No anchor variable that the program did not write
appears in it.

```text
[T0020] main.mtl:6:13: cannot borrow `x` as exclusive more than once
  `x` is already borrowed exclusively by `c`, created at main.mtl:5:13
  that borrow is still live because `c` is used again at main.mtl:9:20
  help: the borrow ends after its last use; move that use before line 6
```

```text
[T0020] main.mtl:4:5: cannot return a reference to `local`
  `local` is a local of `leak`, and its loan ends when `leak` returns
  help: return the value itself, or borrow from a parameter
```

Three properties are normative: a loan is attributed to the binding that holds it, never to an anonymous region; the
reason it is live is the later use that keeps it, with its location; and the `help:` names a concrete edit. A drop that
keeps a loan live names the binding and says that its destructor runs at the end of its scope. Borrow errors have the
code `T0020`, registered in the error-code reference at integration.

### 12. In Metel-Core

The checker runs on Core after ownership elaboration (RFC-0241), where every reference is `Ref` or `RefVar` (RFC-0067
section 11), every anchor is an origin variable, and drops are explicit. The formal model's status for these rules may be
sketched or deferred to metel-core#2083 at acceptance (language owner, 2026-12-15).

### 13. Where the earlier text went

| Earlier section | Now |
|---|---|
| Summary, motivation, the three accepted programs | Summary and Motivation |
| §1 Scope | Section 1; allocator interaction is RFC-0289 |
| §2.1 granularity, §2.3 one place abstraction | Section 1 |
| §2.2 last-use liveness | Section 2 |
| §2.4 the deep-cloning evaluator | Motivation; the checker is built in the new pipeline (section 10) |
| §2.5 diagnostics, `T0020` | Section 11 |
| §2b, gaps after the premature acceptance | Closed: 1 by section 2, 2 by section 5, 3 by RFC-0067 section 5 and section 5, 4 by section 7, 5 by section 4, 6 by section 8 |
| §2c, Polonius deferred | Reversed (section 2): Core provides the control-flow graph its condition asked for |
| §2d, stored references legal and unchecked | Legal, and checked at B2 (section 5); rejected by B1, which forbids storing a loan |
| §2e, interim rules elsewhere | Each is replaced by a section here: RFC-0071's reborrow rule by section 4, RFC-0050's capture freeze and RFC-0153's callee rule and flag by section 7, RFC-0050's returned-closure rejection by section 7, item 5 |
| §2f closures | Section 7 |
| §2g writes through a shared layer | Section 6 |
| §2h moving a field out through `&var` | Section 9 |
| §3 migration and rollout | Section 10 |
| The decision history (accepted and reverted on 2026-08-01) | This file's history before 2026-12-21 |

---

## Prior art

- **Rust.** Shared XOR exclusive, two-phase borrows, reborrowing and drop check are Rust's. Its NLL checker computes
  liveness of regions; Polonius, its loan-based successor, is what section 2 specifies. Metel has no
  `#[may_dangle]` yet: drops are checked by type, with std's storage types trusted, and a later RFC may add the unsafe
  promise (section 2).
- **Swift's exclusivity enforcement** checks the same rule for `inout` accesses, statically where it can and dynamically
  otherwise. Metel checks statically only, with run-time checks confined to library types (RFC-0290 section 6a).
- **λRust and RustBelt** give the model the formal work builds on (RFC-0241).

---

## Interactions

- **RFC-0067.** The names this checks: anchors, elision, opened anchors, cell loans, stages.
- **RFC-0071, RFC-0137.** Moves, partial moves and residuals, over the same places.
- **RFC-0242.** Library references hold a `Ref` or `RefVar` and are checked through it; guards and anchors.
- **RFC-0290.** Cell content is lent by scoped access, checked by effects rather than loans (metel-core#2576 defers
  content loans).
- **RFC-0050, RFC-0153, RFC-0275.** Closures (section 7).
- **RFC-0126, RFC-0124, RFC-0277.** Copy views (section 8).
- **RFC-0241.** The checker runs on Core.

---

## Alternatives considered

1. **Lexical liveness.** A borrow lives to the end of its scope. Two sequential `&var self` calls would conflict unless
   temporaries were special-cased. Rejected 2026-08-01.
2. **Region liveness (NLL) as the specification.** Rejects a reference returned on one path and unused on another. Kept
   as an implementation strategy where it agrees with section 2, not as the rule.
3. **Banning stored references until anchors exist.** Rejected 2026-09-29: it blocks iterators, views and guards and
   buys no safety the stages do not already give.
4. **One analysis for moves and borrows.** Rejected: two analyses over one place abstraction let each be built and
   tested alone.
5. **Run-time exclusivity checks** (Swift's dynamic enforcement, `RefCell`). Kept to library types that choose them.

---

## Open questions

None blocks acceptance.

1. ~~**Moving a field out through `&var`**~~ (section 9). Decided 2026-12-22 (language owner): forbidden for now; only
   `replace`, `take` and `swap`. Write-back with abort on panic is a later extension; RFC-0301 transfers ownership.
2. ~~**`[&var x]` closures that only read**~~. Decided 2026-12-22 (language owner): such a closure stays `var`
   (`spec.functions.closures.legality-25`), so its class follows from its capture list, and the compiler warns, with a
   fix-it to `[&x]`, when the body never writes through a `[&var x]` capture (section 7). Inferring `Call` from the body
   was the alternative.
3. ~~**A checked `may_dangle`.**~~ Decided 2026-12-22 (language owner): drops are checked by type, with std's storage
   types trusted (section 2). A checked attribute was drafted and dropped; Rust's unsafe form may come with RFC-0026,
   and inference from the body was rejected.
4. ~~**Indexed places**~~ (RFC-0067 question 4). Decided 2026-12-22 (language owner): an index is the whole value;
   pattern positions are places (section 1).

---

## Decision

**Outcome:** Accepted 2026-12-22 (language owner) for v0.18.0, Memory model settlement. The open questions are decided or
assigned in the text; integration into the spec is the next step.
