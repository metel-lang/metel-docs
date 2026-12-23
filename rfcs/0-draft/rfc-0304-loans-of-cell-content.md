---
id: rfc-0304
title: "Loans of Cell Content"
date: '2026-12-23'
status: draft
bucket: core
---

> **Opened 2026-12-23 (language owner).** RFC-0290 now gives access to a cell's content only through scoped lends,
> `with` and `with_var`, and defers everything that needs a loan of that content (metel-core#2576). This RFC owns the
> deferred design: borrows of content that are returned and stored, `p in 'd`, lends that are such loans, continuations
> that carry them, views of a private domain, and declared brand disjointness. The text of RFC-0067 sections 4 to 6 and
> of RFC-0290 sections 3 and 6a as merged on 2026-12-23 (metel-docs `4021ee0e`) is its starting point. Each part only
> accepts programs that scoped access rejects.

## Summary

A loan of a cell's content, written `p in 'd`, is a loan of the content of the cells of domain `'d` reached from `p`.
It is issued by a borrow of the content, can be returned and stored like any loan, and conflicts with an effect that
writes `'d` (or reads it, for an exclusive loan) while it is live. On it rest four extensions of RFC-0290: getters that
return a borrow of cell content, a lend whose reference holds such a loan, continuations that carry a lend across a
suspension, and views of a private domain. Brand disjointness, `'d # 'e`, lets generic code lend one domain while
writing another.

## Motivation

Scoped access (RFC-0290 section 3) is sound with no loan of content, and rejects these programs:

```metel
// 1. A getter that returns a borrow
pub fun items(&self) -> &(self.items in 'd) List<Item> effects .{ Read<'d> } { self.items.borrow() }

// 2. Writing one cell while another is lent
inv.items.with(|l| for (i in l) { if (i.qty == 0) { inv.changes.set(inv.changes.get() + 1); } })

// 3. Suspending inside a lend (RFC-0290 section 3, rule 4; GAP-OWNERSHIP-005)
c.with_var(|p| { sleep(1).await; p.push(4) })

// 4. A borrow of a private domain's content returned from a method
fun table(&self) -> View<'(self), Map<u32, Ast>> { self.memo.view(|m| m.table.borrow()) }

// 5. Generic code that lends one brand and writes another
fun g<'d, 'e>(a: &Cell<'d, String>, b: &Cell<'e, String>) { a.with(|s| { b.set("x"); s.len() }) }
```

Each is accepted in Rust with `RefCell`, and each fails there at run time in the cases these rules reject.

## Proposal

### 1. Content loans

- **Meaning.** `p in 'd` stands for the loans of `p` together with loans of the content of `'d`'s cells reached from
  `p`, where `p` is a place or an anchor. The cells may be reached through inline storage, `Box`, or a shared pointer
  (`Rc`, `Arc`, `&`). Several domains are written `p in ('d, 'e)`.
- **Every domain on the way is named.** A borrow that reaches a cell of `'e` through the content of a cell of `'d` keeps
  the `'d` loan too: its anchor is `p in ('d, 'e)`, and a narrower anchor is an error.
- **An anchor covers cell content only when `in` says so.** `&(inv) T` admits no loan of the content of the cells
  inside `inv`, as today (RFC-0067 section 4).
- **Issued by a borrow.** `c.borrow()` gives `&(c in 'd) T` with a shared loan, `c.borrow_var()` an exclusive one, and
  each is a temporary unless it is bound or returned.

### 2. Conflicts

By the loan's mode, a shared loan conflicts with writes and an exclusive one with reads and writes:

1. **A call whose effective row has `Write<'d>`** (RFC-0245 rule 7a), or `Read<'d>` against an exclusive loan,
   conflicts with every live `… in 'd` loan. An entry over a brand that may be `'d` counts as one over `'d`.
2. **A direct operation on a cell** conflicts with a live loan of the matching mode only when the cell's storage may
   overlap a cell reached from `p`. Two places are known not to overlap only when they have the same root, neither is a
   prefix of the other, and neither is reached through a shared pointer after the root's own dereference: `inv.changes`
   and `inv.items` through `&inv` are distinct; a cell reached through an `Rc` field may be any cell of `'d`.
3. **Everything that runs at a point counts there:** a drop with its destruction summary (an unknown one as both a read
   and a write), an operation with its interface's declared handler row, a call with its effective row.

So motivation 2 is accepted: `inv.changes.set` writes a cell that does not overlap `inv.items`, and its old value is an
`i64`, whose drop writes nothing.

### 3. Returning and storing

A function that returns a borrow of content writes the anchor, `-> &(self.items in 'd) List<Item>`. An elided anchor
carries the loans in its input's origin, `in` loans included, but never admits one the function takes itself by
reaching content; the error suggests the anchor to write. A stored borrow takes an anchor parameter of its own
(RFC-0067 section 5), never the domain's anchor.

### 4. A lend is a content loan

`with` and `with_var` instantiate the lent reference's quantified anchor (RFC-0303) with the loan `'(c in 'd)` of the
matching mode, instead of a fresh opened anchor (RFC-0290 section 3), with `'s` universal in the closure body. What
changes for a caller is what it can hold: a value that captured the lend's frame holds the loan.

**How the closure is checked.** A function type carries a row, not places, so a closure that reaches `with` as a value
is checked by its row, as in RFC-0290 (`where E: !{ Write<'d> }`). A closure literal written at the call is checked in
place, as RFC-0122 checks a closure literal still in its creating body: section 2 applies to each operation in it with
the content loan live, so a direct operation on a cell known not to overlap the lent one is accepted and a call whose
effective row writes `'d` is not. For a literal, `with`'s row bound is replaced by that check. Motivation 2 is then
accepted:

```metel
inv.items.with(|l| { inv.changes.set(inv.changes.get() + 1); l.len() })   // accepted: a literal; `inv.changes` does not
                                                                          // overlap `inv.items` (section 2, rule 2)
let f := |l: &List<Item>| { inv.changes.set(1); l.len() };
inv.items.with(f)                                                         // rejected: checked by its row, which writes 'd
```

### 5. Continuations carry lends

A continuation is a value whose origin holds the loans of the frames it captured (RFC-0140 section 4). A continuation
that captured a lend holds its content loan, and section 2 rejects a write to `'d` while it is alive. RFC-0290 section
3, rule 4 is then removed:

```metel
effect Pause { ctl fun pause(); }
handle { c.with_var(|p| { pause(); p.push(4) }) }
with Pause { ctl fun pause(k) { parked.set(Some(k)); } }   // parked's origin holds '(c in 'd)
c.set(List::new());                                         // error: writes 'd while `parked` holds the loan
parked.take().unwrap().resume(());                          // the lend ends when the continuation completes
```

**Resuming is a use of the loans the continuation holds,** each in its mode. A reference the handler received that
reborrows one of them suspends it (RFC-0122 section 4), so resuming while that reference is live conflicts:

```metel
effect Inspect effects .{} { ctl fun inspect(s: &String); }
handle { c.with_var(|p| { inspect(&p[0]); p.clear(); }) }
with Inspect { ctl fun inspect(s, k) { k.resume(()); s.len() } }   // error: `s` reborrows the exclusive lend that
                                                                    // `k` holds, and is used after `k` resumes
```

Reading `s` before resuming, and not after, is accepted.

A handler that resumes or abandons inside its clause holds the continuation only there, so its loan ends there. A task
that suspends inside a lend holds the loan, so spawning it where a task must hold no loans of its caller is rejected,
as Rust's `tokio::spawn` rejects a future that holds a `&mut` across `.await`.

### 6. Views of a private domain

A private domain's content cannot be lent past `enter`. A **view** returns a borrow of it, counted at run time:

```metel
extend<S> Private<S> {
    fun view<R>(&self, f: once fun<'d, 'm>(&('m) S<'d>) -> &('m in 'd) R effects .{ Read<'d> })
        -> View<'(self), R> effects .{ .Private };       // R may not mention 'd
}
```

The earlier text of RFC-0290 section 6a, rules 6 to 9, is the proposal: a view turns the entry flag into a count of
readers; it is counted before its selector runs; references from it are anchored to the `View`; a forgotten view leaves
the domain busy. A nested view through an outer view borrows through it, and a view taken through a lock's guard is
anchored to the guard.
The selector's quantified anchors follow RFC-0303.

### 7. Brand disjointness

`where 'd # 'e` states that two brands are distinct, read as disjointness of anchors as sets (RFC-0067 section 8), the
notation of RFC-0270. Each caller proves it, from opened brands or its own bound. Row disjointness over entries of a
brand-indexed interface comes down to it. It accepts motivation 5 with `where 'd # 'e`. A bound that no entry of a row
mentions `'x` at all (`'x != ..E`) is not carried over: negative entries name what matters (`E: !{ Read<'x>, Write<'x> }`).

### 8. Compatibility

Every program scoped access accepts is accepted here, with the same meaning:

- sections 1 to 3 and 6 add forms that do not exist under scoped access;
- section 4 keeps the closure-body check and widens only what a caller may hold;
- section 5 removes a rejection rule, and its new rejections apply only to programs rule 4 rejected;
- section 7 adds a bound that no existing program writes.

## Prior art

- **Rust.** A `&mut` held across `.await` makes the future hold the loan; a `RefCell` borrow held across it compiles
  and panics at run time (Clippy's `await_holding_refcell_ref`). Section 5 is the first, statically.
- **RFC-0140 section 4.** A continuation that captured a `&var` keeps the borrow outstanding.
- **Deterministic Parallel Java.** Region parameters declared disjoint, `R1 # R2`, and effect parameters constrained
  not to interfere with given effects (section 7).
- **Reachability types.** Reachable sets checked disjoint at a call, with declared overlap: the same fact as section 2.
- **GhostCell, `qcell`.** Branded cells with a token; a borrow of content is tied to the token's borrow. Here it is tied
  to the domain's effects.

## Interactions

- **RFC-0290.** Section 3's lends and rule 4, section 6a's private domains; this RFC lifts rule 4 and adds views.
- **RFC-0067.** Sections 4 to 6 state that no anchor covers content and defer `in` to this RFC.
- **RFC-0303.** The lent reference's quantified anchor, instantiated by section 4.
- **RFC-0245.** Effective rows (rule 7a) decide what a call writes; rule 9 merges entries over equal brands.
- **RFC-0270.** `#` for rows, reused for anchors.
- **RFC-0140.** Continuations as values with origins.
- **RFC-0122.** Loans, liveness and conflicts; content loans add a conflict rule against effects.
- **GAP-OWNERSHIP-005.** Closed by section 5.

## Open questions

1. **The may-alias rule for cells behind shared pointers** (section 2, rule 2). No language tracks borrows of shared
   mutable state by place and domain; the rule needs a soundness argument, and the formal model of metel-core#2575.
2. **Effects that name places.** Should `Write<'d>[self.changes]` let a call write one field while another is loaned
   (RFC-0290 open question 17), or does the place rule of section 2 suffice?
3. **Views and run-time counts.** Is section 6 needed once section 3 exists, or is a private domain's content always
   read inside an entry?
4. **`Send` of a continuation that holds a content loan.** A reference is never `Send` (RFC-0140 section 3), so such a
   continuation stays on its fiber; is that enough for executors that run one fiber?

## Decision

**Outcome:** *(pending)*
