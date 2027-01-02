---
id: rfc-0290
title: "Shared Mutation as an Effect"
date: '2026-12-14'
status: under-review
bucket: core
updated: '2026-12-23'
tracking: 'https://github.com/metel-lang/metel-core/issues/2518'
---

> **Revised (language owner, 2026-12-23).** A cell's content is accessed only inside a scoped lend, `with` and
> `with_var` (section 3), whose lent reference cannot leave the call (RFC-0303). Returned borrows of content (`p in 'd`,
> `borrow`, `borrow_var`, loans recorded at a place), the views of section 6a and the declared distinctness bound
> `'d # 'e` are deferred to metel-core#2576, an extension that only accepts more. Negative row bounds are RFC-0189's
> entries, `where E: !{ Write<'d> }`, not a `lacks` keyword (RFC-0245 section 1).
>
> **Acceptance moved to v0.19.0 (language owner, 2026-12-21).** v0.18.0's Memory model settlement records the choice of
> this model (metel-core#2518, option A) and refuses RFC-0281. This RFC and RFC-0300 are accepted with effects in v0.19.0,
> together with what they need: RFC-0245, RFC-0291 and the handlers of RFC-0140.
>
> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15). Section 6a
> (private domains) added 2026-12-19; brands respelled `#d` (RFC-0291). The same day: reading split from writing
> (sections 2 and 3), and the shorter forms of section 6b; brand distinctness for negative bounds (section 3); stored callbacks (section 6c). On 2026-12-20: worked examples (appendix A); loans under the brand
> recorded at a place (section 3); domains opened with
> RFC-0291's `with d := domain();`, borrows of a cell's content returned as loans under the domain's brand (section 3,
> RFC-0067), and views of a private domain (section 6a). Adversarial review (2026-12-20, language owner chose option A
> of metel-core#2518): operations performed under a loan, places through shared pointers, drops that read, the order of
> views and entries, the `.Private` marker, `Send` of a private domain, row variance, packing, returned-borrow elision,
> cleanup on unwind, repeated row entries (sections 1, 3, 4, 6a to 6c; RFC-0300, RFC-0245 rule 7a). Confirmation round
> the same day: a call's effective row and the destruction of what it consumes (section 3), no existential hides a domain
> brand (section 1), what the markers promise (section 6a, rule 4), dropping a private domain's state, nested private
> domains and locks (section 6a), form 2's guarantee (section 6c), cycles (section 9). On 2026-12-21, respelled for
> RFC-0067's merged anchors (language owner): a domain is an opened anchor `'d`, which holds no loans, and a borrow of a
> cell's content is `&(self in 'd) T`. The text keeps the word *brand* for an opened anchor used as an identity.
> Adversarial review of the merged anchors the same day: the ban on hiding a domain brand is RFC-0067's packing rule, and
> brands opened through shared references are not counted as distinct (sections 1, 3).

> **Soundness pitfalls (2026-12-29, language owner, after the prior-art study in metel-docs-internal
> `reports/rfc-0290-prior-art-2026-12-29/`).** Six fixes:
> - `Cell<'d, T>` and `Domain<'d>` are invariant in `'d` (section 2);
> - an opened brand is fresh per opening, not per place in the source (section 3, rule 1a);
> - a negative bound is checked again when its row or its brand is instantiated (section 3, rule 3);
> - a distinctness bound, when introduced, is an error where it cannot be proved, never a warning (section 3);
> - continuations are one-shot, so no lend or entry is resumed twice, and the check reads rows, not the stack
>   (section 3, with RFC-0245 section 6 and RFC-0140 section 2);
> - brands are parametric: nothing tells them apart at run time or compile time (RFC-0291 section 2, rule 8).
>
> **Termination (2026-12-29, language owner).** Reading a cell whose content may mention its own domain adds `Diverge`
> (RFC-0245 section 7, *Totality*), since rows without `Diverge` serve refinements, contracts and proofs. This answers
> open question 20.

> **Expressiveness and cost (2026-12-30, language owner).** Section 6a, rule 2b: an entry is released around an outgoing
> call by a statically checked `release`. Section 6c: a fourth form, writes queued until the outermost update ends, and
> the cost of re-entry stated. Section 3: `with_vars` lends several cells together. Section 2: whether a cell read adds
> `Diverge` is resolved where the content type is known, through a row member the compiler computes (RFC-0317).
> Motivation, point 4, reworded; appendix B sketches what a soundness proof needs. Section 6b: row aliases and
> principal row inference stated.
>
> **Re-entry checked statically (2026-12-30, language owner).** Section 6a, rule 2: an entry's closure performs no
> `.Private` outside a `release`, so entries nest only through `release` and `enter` never finds its flag set. `try_enter`
> and `Busy` are removed; the flag stays as an assertion that only unsafe code or a native can trip. `ctl` operations
> handled outside an entry are rejected in it, as in a lend, and a private domain's destructors may not perform
> `.Private`. A per-state-type marker is open question 21. Rule 2 needs written rows on std's aspects and `pub`
> functions, and RFC-0317. Appendix A.5 lays out a widget tree.
>
> **Adversarial review (2026-12-30), two rounds, applied.** An operation on a `Cell<'d, T>` performs `T::Knot<'d>` when
> it gives the program the content or a reference to it, by its signature, not only `get`, `with` and `with_var`; a
> callable whose row has `.Private` counts as reaching every brand that a private domain's entry may have opened
> (section 2). Rule 6 of section 6a, statics entered by their path, is withdrawn: a static is borrowed by `enter`'s own
> receiver, by its methods and by a shared lazy's accessor, and an entry through the borrow could re-enter one through
> the path. A shared lazy computes outside its entry (section 6a). It is open
> question 22, with a marker indexed by the receiver's anchor as the candidate. Open question 23 asks whether a
> continuation stored in an entry's own state is rejected.

## Summary

A value that is shared and still changes lives in a **mutation domain**. A domain is named by a generative brand `'d`
(RFC-0076). Its cells have the type `Cell<'d, T>`. Reading or writing a cell is an operation of the effect `Mutate<'d>`,
so it appears in the effect row of every function that does it (RFC-0245). `with d := domain();` (RFC-0291) opens the
brand, gives its owner `d`, handles the effect for the rest of the block, and keeps every cell of `'d` inside it.

```metel
struct Button<'d> { label: String, clicks: Cell<'d, i64> }

fun press<'d>(b: &Button<'d>) effects .{ .m: Mutate<'d> } {
    b.clicks.set(b.clicks.get() + 1);
}

fun total() -> i64 effects .{} {
    with d := domain();
    let b := Button(label = "ok", clicks = Cell::new(0));
    press(&b);
    press(&b);
    b.clicks.get()
}
```

`total` has no effect that a caller can see: the change happens inside the domain and ends with it.

This RFC is an alternative to the untracked cells of RFC-0281 (`Cell`, `RefCell`, `TokenCell`), not an addition to them
(section 7). It needs generative brands (RFC-0076), effect rows (RFC-0245) and handlers (RFC-0140), which are drafts. All
syntax is illustrative. Nothing here is accepted or implemented.

---

## Motivation

1. **Shared mutation is unowned.** RFC-0281 collects `Cell`, `RefCell`, `TokenCell` and `Mutex` and keeps Rust's model.
   It also lists what `&T` stops promising once they exist: two reads of one place can differ, a checked refinement can stop
   holding (RFC-0202), an opened existential can change its hidden type (RFC-0274), a comptime value cannot be shared
   (RFC-0132), and a map key can change its hash. To get any of these back it needs a new automatic marker, `Frozen`.
2. **`RefCell` does not fit the first checker.** Its `borrow` returns a guard that holds a reference, and B1 never
   stores a reference (RFC-0067 section 10). And
   its failure is at run time: a second borrow while the first is open panics.
3. **Metel already plans effect rows.** RFC-0245 makes a function's effects part of its type, with polymorphism over rows.
   Tracking mutation there costs little extra machinery. The effect row already says "this code reads files"; it can also say
   "this code changes shared state".
4. **The formal model wants one primitive.** RustBelt proves `Cell`, `RefCell` and `Mutex` sound one by one, each with
   its own semantic argument. A heap effect handled by a scoped handler is a single construction. Its type safety is well
   studied (Tofte and Talpin; Launchbury and Peyton Jones's `runST`; Koka; Flix, where it is a conjecture), but the
   relational claim this RFC makes (section 4: a computation whose row lacks `Write<'d>` cannot observe a change to
   `'d`) is proved only for `runST`, with an Iris logical relation 24 years after `runST` appeared (Timany, Stefanesco,
   Krogh-Jespersen and Birkedal, POPL 2018). Negative bounds over rows have one ancestor, Deterministic Parallel Java,
   proved on paper; no system that combines rows, negative brand bounds and handlers has a mechanized proof. Appendix B
   lists what one needs. *(Reworded 2026-12-30: the earlier text said the construction had been studied for thirty
   years and that Iris has proofs of state behind handlers, which overstated what is proved.)*

---

## Proposal

### 1. Domains

```metel
fun domain<R, ..E>(body: once fun<'d>(Domain<'d>): R effects .{ Mutate<'d>, E }) -> R effects .{ E };

with d := domain();
// 'd is a fresh brand, distinct from every other (RFC-0076 freshness and rigidity)
// the rest of the block may perform Mutate<'d>; domain handles it
```

- A domain is opened by the library function `domain`, written with RFC-0291's `with`: the rest of the block is the body,
  it may perform `Mutate<'d>`, and the row of the call does not contain it. There is no `domain` block of its own.
- **`d: Domain<'d>` is the domain's owner.** Reading, writing and lending cells of `'d` are uses of it (section 3).
  `Domain<'d>` holds no data and is never copied.
- The brand cannot escape. The body's result may not mention `'d`, so no cell of the domain leaves it. This is the
  rigidity and escape rule of RFC-0076, applied to the result type. **No existential hides a domain brand:** `pack
  Cell::new(1)` as `exists<'x> Cell<'x, i64>` is an error wherever it is written, so a cell cannot leave the body through
  its result, an assignment to a variable outside it, a capture or an operation's payload either. This is RFC-0067
  section 3, rule 4: a pack hides an anchor only if it was opened in the packing body, and `'d` is opened by `domain`,
  not by the body that would pack it. `Private::new` (section 6a) opens its domain itself and packs it together with the
  flag that guards its entry, so it satisfies the rule.
- A function may take a domain as a brand parameter, `fun press<'d>(..)`, and declare `Mutate<'d>` in its row. A
  caller with that effect in scope satisfies it.
- Domains nest. An inner domain's cells and an outer domain's cells have different brands and are never confused.

The word "region" is avoided: RFC-0159 uses it for lifetimes.

### 2. Cells and the effect

```metel
effect Read<'d> effects .{} {                // its handlers perform nothing (RFC-0245 rule 7a)
    fun get<T: Copy>(cell: &Cell<'d, T>) -> T;
}
effect Write<'d> effects .{} {
    fun new<T>(value: T) -> Cell<'d, T>;
    fun replace<T>(cell: &Cell<'d, T>, value: T) -> T;
}
// Mutate<'d> is both: the row entries Read<'d> and Write<'d>, which most signatures write
```

**Invariant in the brand** *(2026-12-29)*. `Cell<'d, T>` and `Domain<'d>` are invariant in `'d`, whatever the variance
that inference would give a parameter used only as a brand (RFC-0274 section 6a). Otherwise
`fun f<'a, 'b>(c: Cell<'a, T>) -> Cell<'b, T> where 'a: 'b` would turn a cell of one domain into a cell of another, and a
lend under one brand would no longer exclude writes to the cell. An opened brand is already invariant and never unifies
with another (RFC-0067 section 3, rule 5); this rule extends that to brand parameters. A type that holds a `Cell<'d, ..>`
is invariant in `'d` through RFC-0274 section 6a. GhostCell's proof had to restrict the rule of RustBelt that equated two
lifetimes, and qcell's covariant markers let two brands meet (RUSTSEC-2022-0007).

**Reading may diverge** *(2026-12-29; by signature, 2026-12-30)*. An operation on a `Cell<'d, T>` whose `T` may
mention `'d` (a callable or object whose row reaches `'d`, a stored continuation, a type holding cells of `'d`) also
performs `Diverge` (RFC-0245 section 7, *Totality*) when it gives the program the content or a reference to it: when
`T`, or a reference to `T`, is in its result or in a parameter of a closure it takes. That is `get`, `replace`, `take`,
`with`, `with_var` and `with_vars`, and any later operation of the same shape; `new` and `set` give nothing out. The old
value that `set` drops cannot tie the knot by itself: a destructor that reads a cell and calls its content performs
that read, which counts in the destructor's row and so in `set`'s destruction summary (section 3, rule 3). The first
form of this rule listed `get`, `with` and `with_var`, and missed `replace`, which ties the knot as well:

```metel
slot.set(Box::new(|| { let f := slot.replace(Box::new(|| {})); f(); slot.set(f) }));
(slot.replace(Box::new(|| {})))();     // loops; without this rule every row is Mutate<'d> and none has Diverge
```

**A row with `.Private` reaches the brands an entry may have opened.** A callable stored in a private domain's state
cannot name the opened brand; it reaches the domain by entering it, which its row shows only as `.Private`. So for this
rule a callable or object whose row has `.Private` may mention every brand opened by `enter` (section 6a) and every
brand parameter, which an entry's brand may instantiate. It does not mention a brand opened by `domain` (section 1): a
cell of such a domain is read again only through `Read<'d>` in the callable's row, which the rule already sees, and no
existential hides a domain brand (section 1), so no entry can reach one otherwise. A list of buttons in an application
domain whose callbacks enter private domains (section 6c, form 3) therefore stays total. Without the rule, a callback
stored in its own private domain loops through `release` with no `Diverge` in any row:

```metel
// state: cb: Cell<'d, Box<dyn fun() effects .{ .Private }>>; the callback captures p, an Rc of this Private
let cb := move || p.enter(|s, e| { let f := s.cb.take(); e.release(|| f()) });
```

Before section 6a's rule 2b, the second `enter` panicked and ended the loop; with `release` it is accepted, and the cell
operation `take` now performs `Diverge`. A listener list that mutates its own domain (appendix A.4) therefore has `Diverge` in
its rows, which is the truth: a listener that emits again can loop. Cells of plain data are unaffected.

*Resolved where `T` is known* (2026-12-30). Whether `T` may mention `'d` is decided where `T` is concrete, not inside
generic code, so a generic function over `Cell<'d, T>` does not add `Diverge` for every caller:

```metel
fun total<'d, T: Add + Copy>(c: &Cell<'d, List<T>>) -> T effects .{ Read<'d>, T::Knot<'d> } { .. }
total(&prices);        // T = i64: T::Knot<'d> is .{ }, and the call is total
```

The condition is a row member that the compiler computes for every type (RFC-0317 section 7): `T::Knot<'d>` is
`.{ Diverge }` when `T` may hold a callable, object or continuation whose row reaches `'d`, or cells of `'d`, and `.{}`
otherwise, with `.Private` in a row counting as reaching the brands an entry may have opened. In generic code it stays abstract, a row variable like any other; a bound fixes it, `T: Knot<'d, Effects =
.{}>` in the general spelling, for code that must stay total over every `T` it accepts. Its spelling follows RFC-0317's
open questions 2 and 3.

- **The handlers do nothing beyond the operation.** `effects .{}` on `Read<'d>` and `Write<'d>` bounds what a handler
  does besides the operation itself (RFC-0245 rule 7a). The store that `replace` makes is the `Write<'d>` entry, which
  is counted where it is performed; the old value that `set` drops is a drop at the call (section 3, rule 3). The
  handlers are native and sealed: no program installs another handler of `Read<'d>` or `Write<'d>`.
- **Reading and writing are two effects.** A `get` is a load of a `Copy` value: it runs no code of the program and gives
  out no reference. A `replace` or `set` changes a cell and can drop a value, whose destructor runs code. Section 3 uses
  the difference. `new` is a write: it changes nothing that exists, but keeping it with writes is the conservative
  choice (open question 10).

- **Operations return once.** Each is classified `fun` (RFC-0245 section 6): it never captures a continuation. The
  handler of `domain` is native, so a `get` is a load and a `replace` a store. The cost is in checking, not at run time.
- **Methods.** `Cell::new(v)`, `c.get()`, `c.set(v)` and `c.replace(v)` are the operations above, written as methods.
  `set` is `replace` with the old value dropped after the new one is in place, because the old value's destructor may reach
  the same cell. `take` exists where `T` has a default.
- **A cell is an ordinary value.** `Cell<'d, T>` can be stored in fields, lists and boxes, and moved. It is not a
  reference, so B1's escape restriction does not apply to it, unless its payload's type mentions a loan, which B1
  restricts as any value. It is never `Copy` and never `Clone`: copying a cell would give two cells, which
  is never what sharing means. Sharing is `&Cell<'d, T>`, or `Rc<Cell<'d, T>>` for shared ownership.
- **Exclusive access needs no effect.** `&var Cell<'d, T>` gives `&var T` with no operation, since nothing else can
  reach the cell.
- **Linear values** are exchanged with `replace`, and the result must be consumed. `set` needs `T` to be discardable.

### 3. Lending the content

Reading a whole `T` needs `T: Copy`. A larger value is **lent** to a closure for one call. A borrow of a cell's content is
never returned or stored: it exists only inside the lend.

```metel
extend<'d, T> Cell<'d, T> {
    fun with<R, ..E>(&self, f: once fun(&T): R effects .{ E }) -> R
        effects .{ Read<'d>, E }  where E: !{ Write<'d> };
    fun with_var<R, ..E>(&self, f: once fun(&var T): R effects .{ E }) -> R
        effects .{ Mutate<'d>, E }  where E: !{ Read<'d>, Write<'d> };
}
```

- **Several cells at once** *(2026-12-30)*. A lend's closure cannot write the domain, so
  `a.with_var(|x| b.with_var(|y| swap(x, y)))` is rejected at the inner call. `with_vars` lends several cells of one
  domain together, each exclusively, and checks when it is called that no cell is given twice:

  ```metel
  fun with_vars<..Ts, R, ..E>(cells: (..&Cell<'d, Ts>), f: once fun(..&var Ts): R effects .{ E }) -> R
      effects .{ Mutate<'d>, E }  where E: !{ Read<'d>, Write<'d> };      // illustrative, RFC-0125 packs

  Cell::with_vars((&a, &b), |x, y| swap(x, y));      // panics if a and b are one cell
  ```

  Everything but the alias test is checked when the program is compiled; the test compares the cells' addresses, one
  per pair. It is qcell's `rw2` and `rw3` for any arity. GhostCell has no counterpart: its token lends one cell at a time
  (Yanovski et al., ICFP 2021, section 3.2.2). A cell counted at run time for every borrow is open question 18.
- **The lent reference cannot leave the call.** `f`'s parameter type leaves its anchor out, so it is the function type's
  own (RFC-0303): `fun(&T): R` is `fun<'s>(&('s) T): R`. Each call of `with` or `with_var` **creates a fresh
  call-scoped anchor** (RFC-0303 section 4), lends `&('lend) T` and instantiates `'s` with it. Unlike the domain's
  opened anchor `'d`, it may be outlived by the anchors live across the call, so `c.with(|p| *p)` reads a
  `Cell<'d, &('a) String>` whose `'a` borrows a local. It is distinct from every other anchor, and cannot leave the call
  that created it. `R` and `E` are fixed outside `f`'s
  quantifier (RFC-0303 section 4), so they cannot mention it, and a store of the reference into anything outside the
  closure is an outlives error. The lent reference is never a reference with no origin: one would outlive everything.
- **`with` and `with_var` are primitive.** They are operations of the native handler, not methods over a public borrow.
  No anchor of the language covers a cell's content: `&(inv) T` admits loans of `inv` and what it borrows, never of
  the content of cells inside it, so a value that holds `&inv` blocks no write to `'d` (RFC-0067 section 4).

```metel
let r := c.with(|p| p);                                        // error: R would be &('s) String for every 's
let g := c.with(|p| keep([p] || p.len()));                     // error: R would hold 's through the capture
let b: Box<dyn fun(): u64> := c.with(|p| Box::new([p] || p.len()));   // error: the dyn's anchor would name 'lend
c.with([&var seen] |p| seen = Some(p));                        // error: `seen` outlives the call (RFC-0303 section 5)
c.with(Recorder::<'o>::new());                                 // error: an impl for one anchor is not for every 's
c.with(|p| count_words(p));                                    // fine: passed down for the call
c.with(|p| show(p));                                           // fine: `show`'s parameter anchor is quantified per perform
```

```metel
struct Inventory<'d> { items: Cell<'d, List<Item>>, changes: Cell<'d, i64> }

fun report(inv: &Inventory) effects .{ Mutate<'inv> } {
    let n := inv.items.with(|l| l.iter().filter(|i| i.qty > 0).count());
    inv.items.set(List::new());          // fine: no lend is live
    print(n);
}
```

**What a lend excludes.** While the content is lent shared, the closure may read any cell of the domain, the lent one
included, and may write none. While it is lent exclusively, it may do neither. So the content cannot be changed or
removed under the lend, and an exclusive lend is not observed. This is checked when the program is compiled, against the
closure's **effective row**: there is no count at run time and no panic, which is what `RefCell` needs both for.

1. **A call** made in the closure counts with its effective row: its row, joined with the row each operation entry's
   interface declares for its handlers (RFC-0245 rule 7a), transitively, and with the destruction summaries of the
   values the call consumes, expanded the same way; the callee's row includes its own drops (RFC-0305). Every entry stays: `Write<'d>` is a write whatever its handler
   declares besides. A callee may drop what it was given, such as a closure it never calls, and that closure's captures.
2. **An operation** performed in the closure counts as a call with its own entry joined with the row its interface
   declares for its handlers. The handler of `tick()` below runs while `s` is lent, though the closure's row has only
   `Tick`:

   ```metel
   effect Tick { fun tick(); }                              // no declared handler row
   handle { c.with(|s| { tick(); s.len() }) } with Tick { fun tick() { c.set("new"); resume(()) } }
   // rejected: Tick declares no handler row, so the closure's effective row does not lack Write<'d>
   ```

   An interface that declares `effects .{}`, or a row without the domain's effects, may be performed in a lend.
3. **A drop** in the closure counts as a call with its destruction summary: one that may contain `Write<'d>` is a write,
   one that may contain `Read<'d>` a read, and a summary that is not known counts as both (metel-core#1674). This
   covers every drop, implicit ones included.
4. **No suspension past the handler clause.** An operation performed in the closure, directly or through a call, whose
   handler is outside the lend must be `fun` or `final ctl` (RFC-0245, control classification). A `ctl` entry in the
   closure's expanded row is rejected unless the closure handles it itself. A `ctl` handler may store its continuation
   and return; code after its `handle` then runs while the lend is suspended, in no row the lend checks. This is a
   limit of this stage, recorded as GAP-OWNERSHIP-005; "Lends across a suspension" below gives the end state. A `ctl`
   the closure handles itself may capture a continuation; that continuation's origin holds the origins of the frames
   it captured (RFC-0140 section 4), the lend's call-scoped anchor among them when a frame holds the lent reference, so
   storing it in anything chosen outside the lend, such as a captured `parked` slot, is an outlives error (RFC-0303
   section 4).

Two requirements hold whatever is performed. **Unwinding comes before release:** a continuation that is abandoned
unwinds its frames first, running the closure's drops while the lend is active (rule 3), and only then does `with` or
`with_var` release the lend, or `enter` clear its flag (section 6a, rule 2a). **A lend or entry frame is never resumed
twice:** continuations are one-shot (RFC-0245 section 6, RFC-0140 section 2, both as amended 2026-12-29), so no
continuation is resumed twice and none is `Clone`. The rule reads the body's row, never the dynamic stack: a handler
outside an entry cannot see whether the frames it captured hold one, which is how Links shipped a soundness bug until it
tracked control-flow linearity in types (Tang, Hillerström, Lindley and Morris, POPL 2024). A later class of operation
that may resume more than once must be declared on the operation, is tracked in rows like the others, and is rejected
where its handler lies outside an active lend or entry, as rule 4 rejects `ctl` across a lend. *(Before 2026-12-29: a
continuation whose frames include a `with`, `with_var`, `enter` or `try_enter` (since removed) call is not `Clone`, which RFC-0140
computed from the values live across the operation.)* Resuming a lend twice would run the rest of a `once` closure twice and end one lend twice. Resuming an entry
twice would let the first resumption clear the flag while the second still runs under the entry's brand, so a new
entry could open a second brand over the same cells and lend one of them while the second resumption writes it.

```metel
effect Log   effects .{} { fun log(s: String); }       // each declares its handlers' row (RFC-0245 rule 7a);
effect Fail  effects .{} { final ctl fun fail(e: Error); }   // without one the entry is unknown and every lend
effect Ask   effects .{} { ctl fun ask() -> i64; }          // rejects it before rule 4 is reached

c.with_var(|p| { log("push"); p.push(4) })                 // fine: resumes at once; the handler clause is in the row
c.with_var(|p| { if (p.is_empty()) { fail(Empty); } p.pop() })   // fine: never resumes; unwinding ends the lend
c.with(|l| ask() + l.len())                                // rejected (rule 4), though a handler that resumes in its
                                                           // clause would be safe; accepted once lends are loans
```

**Lends across a suspension: the end state.** The design this stage leads to, recorded so the rule above can be lifted
without breaking a program; RFC-0304 owns it. A lend becomes a loan of the cell's content in its domain, the content
loans that metel-core#2576 defers: `with` instantiates `'s` with the loan `'(c in 'd)` instead of a fresh call-scoped
anchor, so the closure's body is checked as now and only what a caller can hold changes. A continuation is a value whose origin holds the loans of the frames it captured, as
RFC-0140 section 4 already says for a captured `&var` ("the borrow is outstanding"). The ordinary conflict rule then
decides every case: a write to `'d` conflicts with a live loan of `'d` content, wherever the loan is held.

```metel
effect Pause effects .{} { ctl fun pause(); }
handle { c.with_var(|p| { pause(); p.push(4) }) }
with Pause { ctl fun pause(k) { parked.set(Some(k)); } }  // parked's origin now holds the lend of c's content
c.set(List::new());                                        // error: writes 'd while `parked` holds a loan of its content
parked.take().unwrap().resume(());                         // the lend ends when the continuation completes
c.set(List::new());                                        // fine
```

A handler that resumes or abandons inside its clause holds the continuation only there, so its loan ends there and the
`ask` example is accepted with no rule of its own. A task that suspends inside a lend holds the loan, so spawning it
where a task must hold no loans of its caller is rejected, as Rust's `tokio::spawn` rejects a future that holds a
`&mut` across `.await`. Every program rule 4 accepts is accepted here, so lifting rule 4 breaks nothing. A run-time
check (a flag set while a lend is suspended) was set aside: it is `RefCell`'s failure mode, kept at most for an opt-in
cell (open question 18). A continuation that cannot be stored (Effekt's second-class `resume`) was set aside too: it
is a third class of operation, still excludes generators and tasks, and loans make it unnecessary.

**Why reads are safe during a shared lend.** A read copies a `Copy` value out of a cell: it runs no code of the program
(the copy is the sealed native load of RFC-0206), so nothing can reach the lent content through a destructor or a
callback, and it takes no loan of the cell's storage. A copied value that is itself a reference keeps the loans it
already carried. A reference into the lent content cannot have been stored in another cell, because storing it is a write
and the lend excludes writes. Writes stay excluded because `set` drops the old value, and the destructor of that value
may reach the lent content.

**The exclusion covers the whole domain for writes.** The closure's row does not say which cells it reaches, so a write
to any cell of `'d` inside a lend of one of them is rejected:

```metel
inv.items.with(|l| for (i in l) {
    if (i.qty == 0) { inv.changes.set(inv.changes.get() + 1); }   // error: the closure writes 'd
});
let empty := inv.items.with(|l| l.iter().filter(|i| i.qty == 0).count());
inv.changes.set(inv.changes.get() + empty);                         // fine: computed in the lend, written after it
```

Code that has to change one cell while it lends another computes first and writes after the lend, uses two domains, or
keeps one of them in a private domain (section 6a). Borrows of content that are returned and recorded at a place, which
would accept the first loop, are deferred (metel-core#2576). `where E: !{ .. }` is a row bound with negative entries
(RFC-0189, RFC-0245 section 1), checked against the row expanded by RFC-0245 rule 7a.

**Brand distinctness.** A negative bound must hold for every brand a caller can supply, and two brand parameters can be
given the same brand:

```metel
fun g<'d, 'e>(a: &Cell<'d, String>, b: &Cell<'e, String>) effects .{ Mutate<'d>, Mutate<'e> } {
    a.with(|s| { b.set("x"); s.len() })     // rejected: 'e may be 'd
}

fun h() {
    with x := domain();
    let c := Cell::new("hello");
    g(&c, &c);                               // if it were accepted: set drops the String that s points to
}
```

So `E: !{ Write<'d> }` holds against an entry `Write<'e>` only when `'d` and `'e` are known to be distinct, the rule
RFC-0245 section 1 gives every argument of an entry:

1. **Opened brands are distinct** (opened by value or through `&var`, RFC-0274 section 3, rule 3) from each other and
   from every brand parameter in scope: a brand opened by `domain` (section 1), by entering a private domain (section
   6a), by a `let` (RFC-0291) or by opening an existential (RFC-0274) is fresh.
2. **Otherwise two brands may be equal,** and an entry over one counts against a negative bound over the other.
3. **Instantiation** *(2026-12-29)*. `E: !{ Write<'d> }` holds for a row `R` when every entry `Write<'b>` or
   `Mutate<'b>` of `R` has a `'b` distinct from `'d` by rules 1 and 2, and every row variable of `R` carries a bound that
   implies `!{ Write<'d> }`. It is checked where `E` is instantiated, and checked again where `'d` is, since a brand
   parameter instantiated with another may become equal to an entry's brand. Deterministic Parallel Java broke on
   effect arguments substituted without this check and fixed it by capturing each as a fresh parameter (Bocchino's
   thesis, chapter 7).

**Fresh per opening** *(rule 1a, 2026-12-29)*. An opened brand is fresh for each dynamic opening, not for each place in
the source: a `with` or `let` in a loop or a recursive function opens a new brand each time it runs. It is sound without
a run-time identity because no value whose type mentions the brand leaves the rest of the opening's block (RFC-0291
section 2, rules 3 and 4), so two openings never share a value, and no opening's extent runs twice, since continuations
are one-shot (below).

A private entry is the one opening through `&self`, and a shared opening alone is not counted distinct (RFC-0274 section
3): two entries could reach one `Private` through aliases, such as two `Rc`s. Its brand is distinct for a specific
reason, and `enter` must keep it:

- `enter` sets the flag before it opens the existential; section 6a, rule 2 makes the flag clear whenever `enter` is
  reached in checked code, and rule 2a asserts it;
- every alias of a `Private` reaches the one flag: the flag is part of the `Private` value, which aliases share, and
  `Private<S>` is never `Copy` or `Clone`;
- the packed domain is opened only by `enter`, and dropping the state holds the flag (section 6a, rule 5a). No other
  method, by `&self` or `&var self`, exposes it.

So while an entry is active, no other brand of the same backing domain is, and its brand is distinct from every brand
active at that point. An outer entry and a nested one on two different `Private` values have distinct backing domains,
and each flag guards its own.

Brands are erased and code generic over a brand is compiled once (RFC-0274 section 1), so distinctness is decided at the
signature, never at instantiation. Brands left out of parameters (section 6b, rule 1) are fresh parameters, not opened
brands, so they may be equal. A function that lends one brand while writing another opens one of them itself, or keeps
it in a private domain. A declared bound `where 'd # 'e`, proved by each caller, is deferred (metel-core#2576); it reuses RFC-0270's
disjointness over anchors read as sets. When it is introduced, a bound that cannot be proved at a call is an error, never
a warning (Deterministic Parallel Java only warned): it is proved by two different openings (rule 1) or by a bound in
scope. Nothing can tell brands apart beyond these rules: brands are parametric (RFC-0291 section 2, rule 8), so no
comptime query, implementation choice or run-time test observes whether two brands are equal.

**Destructors.** A lend excludes the writes that a destructor run inside it would perform only if destructor effects are
in the rows it checks, the closure's own drops and those of every function it calls. RFC-0305 (Destruction Effects)
gives each type a destruction row and puts a body's drops in its row, so a call's row covers its callee's local
destructors: `c.with(|s| { helper(&c); s.len() })` is rejected when a value `helper` drops writes `'d`, since `helper`'s
row then states it. **RFC-0305 is integrated before this RFC** (language owner, 2026-12-23), so this section relies on
it and has no interim rule of its own.

**Values that leave by a panic or an abort.** A value that leaves a lend other than by return, as a panic's payload or
the argument of an operation whose handler does not resume, crosses the lend's boundary as a result does: every anchor in
it, through generic and erased values too, must outlive the point that receives it (RFC-0122 section 5). The lent
reference's anchor is the lend's opened anchor, so `c.with(|p| abort_with(p))` is rejected as returning `p` is, and so
is a callback that captures `p`. Panics cannot be caught today (`runtime.md`, Panics), and a panic's payload is a
message; RFC-0014's recovery, if adopted, must keep this rule for a typed payload.

There is no guard object, so nothing here stores a reference, and it works at the first checker, B1. Exclusive access
relies on its conflict check: `&var Cell<'d, T>` gives `&var T` with no operation (section 2) only because no other
reference to the cell can be live, which B1 checks within a body and B2 everywhere. The earlier claim that this works
under B0, which checked no conflicts, did not hold for `with_var` and the operation-free accessor; B0 was dropped on
2026-12-23.

### 4. What `&T` promises

| In a computation whose row | Two reads through `&T` | A checked refinement | An opened existential | A map key's hash |
|---|---|---|---|---|
| lacks `Write<'d>` for every `'d` reachable, `.Private` (section 6a) and `.Shared` (RFC-0300) | equal | still holds | keeps its type | unchanged |
| has `Write<'d>` | may differ for places in cells of `'d` | must be checked again after an operation of `'d` | must not be opened from a cell of `'d` | the author's responsibility, as in RFC-0281 |

Since a cell can only be read through the effect, a computation without it cannot observe a change, and no marker
(RFC-0281's `Frozen`) is needed. The row already carries the information, at the precision of a domain.

Comptime evaluation (RFC-0132) has no domain from outside, so a comptime value never contains a live cell.

### 5. Fibers

A domain belongs to the fiber that runs its body. Its brand cannot cross to another fiber, because sending a value that
mentions `'d` would let the domain escape its body. So cells cause no data races, by the rule of section 1 and with no
`Sync` reasoning. Sharing across fibers is a different effect, handled by a lock or a channel (RFC-0003), and is outside this
RFC: RFC-0300 proposes it, a marker `.Shared` on every operation whose result can depend on another fiber, so that
section 4's promise covers state shared between fibers too.

### 6. State that lives for the whole program

Long-lived state, such as a GUI or objects that the Godot engine calls back into, lives in a domain opened in `main`:

```metel
fun main() {
    with app := domain();
    let ui := Ui::<'app>::new();
    run_event_loop(&ui);                      // effects .{ Mutate<'app>, .. }
}
```

Each function that changes that state declares `Mutate<'app>`, much as I/O is declared in other languages. Whether a
program-wide domain should have a shorter form, and how `static` variables (RFC-0145) and `Lazy<T>` (RFC-0199) relate to
it, are open questions 3 and 4.

### 6a. Private domains

A domain opened by a block bounds the life of its cells, and its brand appears in the type of every value that holds one
and in the row of every function that touches one. That leaves out state a value keeps to itself: a cache behind `&self`,
a memo table, a lazily computed field. In Rust such state is a private `RefCell`, and a library can add it without
changing its API. Here it would put `Parser<'d>` in the API and `Mutate<'d>` in every caller's row, and the parser could
not outlive the body that opened `'d`.

A **private domain** is a value that owns a domain and is entered to use it:

```metel
struct Memo<'d> { table: Cell<'d, Map<u32, Ast>> }
struct Parser { memo: Private<exists<'d> Memo<'d>> }   // no brand in the type

extend Parser {
    fun parse(&self, id: u32) -> Ast {                 // no effect in the row; each enter opens a fresh 'd
        if (let Some(ast) := self.memo.enter(|m, _| m.table.with(|t| t.get(id).cloned()))) { return ast; }
        let ast := compute(id);                       // outside any entry: compute may call parse
        self.memo.enter(|m, _| m.table.with_var(|t| t.insert(id, ast.clone())));
        ast
    }
}

effect Private;                                          // a marker (RFC-0245): this computation uses state that outlives it

extend<S> Private<S> {                                   // illustrative
    fun new(f: once fun<'d>(Domain<'d>): S<'d> effects .{ Write<'d> }) -> Private<S>;
    fun enter<R, ..E>(&self, f: once fun<'d>(&S<'d>, &Entered<'d>): R effects .{ Mutate<'d>, E })
        -> R effects .{ .Private, E }  where E: !{ .Private };            // rule 2
}

extend<'d> Entered<'d> {                                  // illustrative; section 6a, rule 2b
    fun release<R, ..E>(&self, f: once fun(): R effects .{ .Private, E }) -> R
        unsafe effects .{ Mutate<'d>, E }  where E: !{ Read<'d>, Write<'d>, .Private };
}
```

1. **Entering opens a fresh brand and handles its effect.** `enter` opens the packed existential (RFC-0274 section 3),
   handles `Mutate<'d>` for the call, and returns a result that does not mention `'d`. Inside, every rule of sections 2
   and 3 applies: cells, lending with `with`, and the exclusion of the whole domain while its content is lent.
2. **Entries nest only through `release`** *(2026-12-30; before, a second entry failed at run time)*. An entry's
   closure performs no `.Private`, except inside a `release` (rule 2b): `enter`'s bound `E: !{ .Private }` says so. It
   cannot enter any private domain, its own or another, directly or through a call, since a call counts with its row,
   and a call to a function or callback with no written row counts as performing every marker (RFC-0245 rule 4). A
   second entry of one value is unsound, not only surprising: opening an existential twice gives two brands (RFC-0274
   section 3, rule 3), so a nested entry would hold `Mutate<'d2>`, which the outer `with`'s exclusion of `Mutate<'d>`
   does not cover, and could change content that is lent. The checker cannot tell whether two `&Parser` reach one
   private domain, since the brand that would say so is what `Private` hides; so it rejects every entry nested outside
   `release`, and the program does not fail at run time:

   ```metel
   self.a.enter(|x, _| other.b.enter(|y, _| ..))               // error: .Private inside an entry
   let v := self.a.enter(|x, _| read(x));                       // one after the other
   other.b.enter(|y, _| apply(y, v));
   ```

   Two more rules keep it: an operation handled outside the entry must be `fun` or `final ctl`, as in a lend (section
   3, rule 4), inside `release` too, since a suspended entry would keep its flag set while other code ran; and a
   private domain's destructors may not perform `.Private` (rule 5a). An `unsafe effects` assertion (RFC-0245 section
   5) may not leave out `.Private` from a body that enters: that is the obligation a native or an unsafe block takes.
   **What rule 2 needs from the rest of the language.** A call with no written row counts as performing every marker,
   so rule 2 rejects it inside an entry, and std is full of such calls: `m.table.with(|t| t.get(id))` calls the key's
   `Hash` and `Eq`, and if their methods declare no row, `Map::get` performs `.Private` and no map can be used inside an
   entry. So rule 2 depends on two things. std's aspects and `pub` functions declare their rows, as RFC-0245 already
   asks for any aspect meant to be callable from restricted code. And an aspect whose implementations differ, such as a
   `Hash` that consults a memo, declares an associated row (RFC-0317), so `K::Effects` lacks `.Private` for ordinary
   keys and is known to have it for the rest. A library function with no written row is called inside `release`, or
   given a row; a lint suggests the row its body has.
2a. **The flag is an assertion.** `Private` keeps a flag that `enter` sets for the call and clears exactly once when it
   ends, however it ends. Under rule 2 checked code never finds it set; if unsafe code or a native breaks rule 2, the
   entry panics rather than open a second brand. It costs one test and one store per entry.
2b. **Releasing an entry around an outgoing call** *(2026-12-30)*. `e.release(f)` clears the flag while `f` runs and
   sets it again when `f` ends, however it ends. A call that may re-enter the same object, such as emitting a signal
   an engine dispatches synchronously, is made inside `release`, and the re-entry opens a fresh brand instead of
   failing:

   ```metel
   self.state.enter(|s, e| {
       s.hp.set(s.hp.get() - n);
       e.release(|| emit(Damaged));          // a handler that calls heal() enters again: allowed
       s.hp.get()                            // read again: heal() may have changed it
   })
   ```

   Two static checks make it sound. `release` performs `Mutate<'d>`, so it is rejected inside a lend of `'d`
   (section 3): no content is lent, and no lent reference is live, while another entry writes the domain. `f`'s row
   lacks `Read<'d>` and `Write<'d>`, so whatever it captures from the outer entry (its state, its cells, the token) it
   cannot use: reading or writing a cell of `'d`, or releasing again, performs one of them. The re-entry opens its own
   brand, which is distinct from `'d` (section 3, rule 1). After `f` returns, the outer entry has seen only a call that
   may have written the domain, as after any call whose row has `Mutate<'d>`. An `Entered<'d>` token cannot leave the
   entry: its type mentions the opened brand. It is the sound form of godot-rust's
   `unbind()` (merged October 2026), which releases an object's borrow for a closure and is checked only at run time.
   `release` hides `.Private` from the entry's closure, which rule 2 needs, by an asserted row (RFC-0245 section 5).
   That hides nothing from the caller: the enclosing `enter` performs `.Private` itself. Every active entry but the
   innermost is released, so `enter` never finds its flag set.
3. **A private domain is an ordinary value.** No brand appears in its type, so it can be stored, returned and kept
   for as long as its owner wants.
4. **Entering performs `.Private`.** The state of a private domain outlives each entry, so handling `Mutate<'d>` inside
   `enter` does not hide the change from later code: `peek(); bump(); peek()` can give two results while `peek` and
   `bump` have no other effect. `.Private` is a marker (RFC-0245): no handler removes it, and a function with no written
   row may perform it unseen (rule 4). It is in the row of `enter`, not of `new`, whose state is fresh. A computation whose row lacks it, as a refinement predicate's or a comptime function's must (section 4), sees
   no state that outlives it. A `Private` field is the same value for as long as it lives; what changes is the result of
   the methods that enter it, and their rows say so.
5. **Fibers.** The flag is not atomic: `Private<S>` is never `Sync`. It is `Send` when its state is: when `S<'d>`, with
   the brand set aside, is `Send`, including what the callbacks stored in it capture. A private domain that holds one
   `Rc` of a pair whose other half stays behind is not `Send`, since the two halves would change one count from two
   fibers.
5a. **Dropping a private domain's state holds the flag.** While the state of a `Private` is dropped, its flag is set as
   for an entry, and the destruction summary of the state (RFC-0305) must lack `.Private`, so no destructor enters a
   private domain, this one through an alias or another. The state is destroyed under the private brand's native handlers, as inside an entry; what its
   destructors do beyond them is the drop's destruction summary (section 3, rule 3).

6. ~~**A private domain in static storage is entered by its path.**~~ *Withdrawn 2026-12-30 by the adversarial
   review; open question 22.* It gave an entry of a static `LOGGER` the marker `.Private<LOGGER>` and forbade
   borrowing the static. But `enter` takes `&self`, a method of a static `Logger` borrows it, and a shared lazy's accessor returns a
   reference into it; an entry through such a borrow performs `.Private`, which a path entry allowed inside it, so the
   same object could be entered twice. A private domain in static storage, and a shared lazy, are entered as any other,
   performing `.Private`: a lazy global used inside another entry is used inside `release`.

Nothing is checked at run time but rule 2a's assertion: `RefCell` counts every borrow, while a private domain's entries
and the borrows inside them are checked when the program is compiled. Re-entering one value's private state, the usual
way a `RefCell` program fails, is a compile-time error, or written through `release`.

**No views yet.** A private domain's brand is opened inside `enter` and cannot leave it, and a lend's reference cannot
leave its closure (section 3), so a private domain's content is used inside an entry. A view that returns a borrow of it,
counted at run time as `RefCell` counts, is deferred with returned content borrows (metel-core#2576).

**Nested private domains.** A `Private` stored in another's state is a separate private domain with its own flag. It is
entered through `release`: `outer.enter(|o, e| e.release(|| o.inner.enter(..)))`. The inner closure cannot touch the
outer domain's cells, since `release` excludes its reads and writes; it takes what it needs as values.

**Behind a lock.** A `Mutex<Private<S>>` is how one object's private state is shared between fibers (RFC-0300 section 6).
A callback that locks the same mutex again through an `Arc` blocks before the private domain's flag is checked, as a
second lock on a Rust `Mutex` does: re-entering code uses the guard it already holds, or `try_lock`.

What this settles:

- **A shared lazy value** is a private domain written once; a mutable `static` (RFC-0145) is a private domain in static
  storage, and sharing it between fibers is the concurrency design's (open question 4). RFC-0199's `Lazy<T>` is the
  exclusive form, forced through `&var self`, and needs no private domain; a shared form, read through `&self`, is not
  designed yet. Under rule 2 it cannot run its initializer inside its own entry, since an initializer that uses
  another lazy value performs `.Private`: it computes the value outside the entry and stores it inside, as appendix
  A.2's parser does, and keeps the first value stored. An initializer that reaches its own lazy value is then a
  recursive call through state, and section 2's rule gives it `Diverge` (*A row with `.Private` reaches the brands an
  entry may have opened*). *(2026-12-30, second review round: this bullet said `Lazy<T>` (RFC-0199) is a private
  domain, which RFC-0199's `force(&var self)` does not need.)*
- **Engine callbacks** (open question 6) can keep each object's state in a private domain entered by the callback, in place
  of `Mutate<'app>` on every function. Re-entry is the main failure of every design checked at run time that the
  prior-art study surveyed; it dominates godot-rust's issue tracker (#916, #1656, #1697), and in Godot whether an
  engine notification re-enters depends on the platform. Here it is a compile-time error (rule 2): a callback that may
  re-enter, or any engine call with no written row, is made inside `release` (rule 2b), and section 6c's forms 2 and 4
  need no entry across the call at all.
- **Separate exclusion** (open question 7): code that must change one object's state while it lends another's keeps them in
  two private domains.

Considered and set aside (2026-12-19):

| Option | Why not |
|---|---|
| The value carries its own domain, `exists<'d> Memo<'d>`, opened by each method without a check | Unsound: re-entering through a callback opens a second brand and changes lent content (rule 2) |
| One program-wide domain for all such state, as Koka's global heap or Haskell's `IO` | The brand leaves the types, but `Mutate<'global>` is in nearly every row, and lending excludes all global state at once |
| Trusted encapsulation: the library handles a private domain in unsafe code and asserts its effect cannot be observed | Sound only by each library's proof (RFC-0242 section 5), the per-type proving this RFC avoids; kept for std internals at most |
| `&var self` only | Sound and simple, but a cached method cannot be called through `&T` |
| A static re-entry check: `enter` performs a coarse `Enters` effect that its closure may not have | *Adopted 2026-12-30 as rule 2.* Set aside on 2026-12-19 because it forbade calling any other object's cached method inside an entry and put an effect in the API; `release` (rule 2b) now gives the route, and `.Private` is in the API since rule 4 |
| A flag checked at run time on every entry, panicking or returning `Busy` on re-entry (the design until 2026-12-30) | Re-entry was the main failure of every such design the prior-art study surveyed; the flag stays only as rule 2a's assertion |

### 6b. Writing it short

Five rules keep brands and rows out of most code. Each reuses a rule the language has for something else.

1. **A brand left out of a parameter's type is fresh and named after the parameter**, as an anchor left out of a parameter
   is fresh (RFC-0067 section 7, rule 2) and a brand opened at a `let` is named after its binding (RFC-0291):

   ```metel
   fun press(b: &Button) effects .{ Mutate<'b> } { b.clicks.set(b.clicks.get() + 1); }
   // is fun press<'d>(b: &Button<'d>) effects .{ Mutate<'d> }
   ```

   A brand is written where two values must share a domain (`fun link<'d>(a: &Node<'d>, b: &Node<'d>)`) and in type
   declarations. A type with two brand parameters names neither after the parameter; they are written. A brand left out
   of a result is the brand of the one parameter that has one, and an error otherwise. A brand left out of a field is an
   error, except in `Private`'s argument (rule 5).
2. **Private functions infer their rows** (RFC-0245, rule 4): a function that is not `pub` and has no `effects` clause
   gets `Mutate<'b>` from its body. A `pub` function states it, so an API says what it changes.
3. **A function parameter with no row passes its row on** (RFC-0245, rule 4b): `fun for_each<T>(list: &List<T>, f:
   fun(&T))` performs whatever `f` performs. std's combinators carry no row binder, and a stateful closure passes through
   them.
4. **Row entries are told apart by their brand** (RFC-0245, rule 9): `effects .{ Mutate<'a>, Mutate<'b> }` needs no role
   labels. A row is a set: two entries over brands that may be equal are allowed, and where a caller supplies one brand
   for both they are one entry with one handler. So `fun swap(a: &Counter, b: &Counter) effects .{ Mutate<'a>,
   Mutate<'b> }` serves counters of one domain and of two. Negative bounds stay conservative (section 3): an entry over
   `'b` fails `!{ Write<'a> }` unless the brands are known to be distinct.
5. **A brand left out of `Private`'s argument is packed:** `Private<Memo>` is `Private<exists<'d> Memo<'d>>` (section 6a).
   `Private` takes a type that is missing its brand: a type constructor over one brand given as an argument. RFC-0139's
   `GcHeap<Ring>` and `Stashed<Node>` use the same convention, and these are its only uses.

A cell of a struct is also reached field by field without a closure: `&Cell<'d, Point>` projects to `&Cell<'d, i64>` for
the field `x`, so `b.pos.x.get()` reads one coordinate. This is this RFC's own operation, not RFC-0242's projection, since it gives no access to the content. It is offered
for structs and not for enums, whose variant can change under the view.

The examples of this RFC, written short:

```metel
struct Button<'d> { label: String, clicks: Cell<'d, i64> }

fun press(b: &Button) effects .{ Mutate<'b> } { b.clicks.set(b.clicks.get() + 1); }

fun notify(s: &Subject) effects .{ Mutate<'s> } {
    s.listeners.with(|ls| for (l in ls) { l(s) })     // listeners may read cells of 's; one that writes is an error
}

fun press_all(buttons: &List<Button<'d>>) { buttons.for_each(press) }   // private: row inferred; for_each passes it on

struct Parser { memo: Private<Memo> }
```

Two existing rules keep the rest short *(2026-12-30)*:

- **A row has a name through a type alias.** `type App<'d> := .{ Mutate<'d>, .Log };` is a transparent alias
  (`spec.declarations.type-aliases`), so `effects .{ App<'app> }` is the row it names. This is Koka's `st<h>` and `io`
  with no new construct, and it is the short form open question 3 asks about, short of a domain opened by `main`.
- **Inferred rows are principal.** The row inferred for a closure or a function that is not `pub` is the union of what
  its body performs; a set of entries has one least such row, so inference over sets needs no Boolean unification
  (Flix needs it because it solves for rows in more positions). A negative bound is checked, never solved for: a
  row variable is not instantiated to satisfy one.

What remains visible is what this RFC exists to show: a `pub` signature that changes shared state says so, and a type that
holds cells of a domain has its brand.

### 6c. Stored callbacks

A callback stored in a field keeps its effects: RFC-0245 rule 6 never erases an effect by storing a closure, and rule 4a
never implies an operation. So a closure that changes a cell does not fit a field typed `Box<dyn fun()>`:

```metel
struct Button { on_click: Box<dyn fun()> }
let b := Button(on_click = Box::new(|| counter.set(counter.get() + 1)));   // error: Mutate<'app> cannot be dropped
```

Rust accepts this because it does not track the change. Here the effect is kept in one of three places.

**1. In the type: a row parameter.** The general rule. The declaration writes it, as a type that stores a reference
declares `<'a>` (RFC-0067) and a type that holds cells declares `<'d>`:

```metel
struct Button<..E> { label: String, on_click: Box<dyn fun() effects .{ E }> }

fun click(b: &Button) effects .{ ..b } { (b.on_click)(); }   // pub: the button's row, named after the parameter
fun label(b: &Button) -> String { b.label.clone() }          // performs nothing; ..b is not in its row
```

- A row argument left out of a parameter's type is a fresh row parameter named after the parameter (RFC-0245 rule 4c),
  as a left-out brand is (section 6b, rule 1). It is in the function's row only where it is written, or inferred for a
  function that is not `pub`; a function that only reads the label does not perform the button's effects.
- Buttons with different rows share a list by widening: rows coerce upward (`E ⊆ F`, RFC-0245 section 3), so a button with
  the empty row is a `Button<.{ Mutate<'app> }>`.
- A row parameter's variance follows its positions, as a type parameter's does. A field `Box<dyn fun() effects .{ E }>`
  is covariant in `E`, so an owned `Button` widens. A row inside a cell, or any storage that can be written through a
  shared reference, is invariant: a `&Subject<'d, .{}>` whose listeners sit in a `Cell` cannot be widened to
  `&Subject<'d, .{ .Shared }>`, or a listener stored through the wide reference would run through the narrow one with an
  effect its row does not show.
- A `Button<.{ Mutate<'app> }>` mentions `'app` and cannot leave its domain (section 1).
- Calling a stored callback while a cell is lent needs the row to lack the domain's writes, and an abstract row is not
  known to: `s.listeners.with(|ls| ls.each(|l| (l.on_click)()))` needs a bound on the listeners' row, `where E: !{ Write<'s> }`, or a concrete row. It
  is the fact that brand distinctness (section 3) asks for, and it cannot be inferred inside a generic signature.

**2. In a parameter: the callback is given its state.** A pattern, with no rule of its own:

```metel
struct Button<S> { label: String, on_click: Box<dyn fun(&var S) effects .{}> }

fun dispatch<S>(state: &var S, b: &Button<S>) { (b.on_click)(state); }
```

The event loop owns the state and lends it exclusively to each callback. With a bounded row, `Box<dyn fun(&var S)
effects .{}>`, a callback reaches only the state it is given: there is no cell and no effect, everything is checked when
the program is compiled, and nothing fails at run time. Reaching across a tree of widgets goes through the state type. A
field with no row has the top row of markers (RFC-0245 rule 6): such a callback may capture a private domain, so calling it
inside an entry needs `release`, as in form 3. Druid and Xilem pass state this way; Elm's messages (`on_click: fun(): Msg`, state updated in
one place) are a variant.

**3. In the captured value: the callback enters a private domain.** Also a pattern:

```metel
let counter := Private::<Counter>::new(..);
let b := Button(on_click = Box::new(move || counter.enter(|c, _| c.n.set(c.n.get() + 1))));   // row: .{ .Private }
// Shared with an Rc, the closure captures the Rc's brand, and the field's function type must name it (RFC-0076).
```

`enter` handles `Mutate<'d>` inside (section 6a), so the closure's row holds only the marker `.Private`. A field whose
function type has no row admits it: a marker is never erased, and such a field has the top row of markers (RFC-0245
rule 6); a field that promises `effects .{}` does not, since the callback uses state that outlives each call. A
callback that fires another callback entering a private domain is rejected inside an entry unless the call is in
`release` (section 6a, rule 2), where a Rust program with `Rc<RefCell<..>>` panics at run time on every overlapping
borrow. Godot's Rust bindings take this shape (a
`Gd<T>` with `bind` and `bind_mut` checked at run time, re-entrant signal handlers being a known source of panics); whether
Metel's Godot integration can is open question 6.

**4. Deferred: writes queued until the outermost update ends** *(2026-12-30)*. A pattern, with no rule of its own. A
callback does not change state or emit directly; it pushes a message onto a queue that the owner of the state drains when
its own update ends, outside every entry and lend:

```metel
struct App { state: Private<World>, queue: Private<Queue<Msg>> }

fun on_damage(app: &App, n: i64) { app.queue.enter(|q, _| q.items.with_var(|l| l.push(Msg::Damage(n)))); }

fun run_frame(app: &App) {
    loop {
        let next := app.queue.enter(|q, _| q.items.with_var(|l| l.pop_front()));
        match (next) { Some(m) => app.state.enter(|w, _| apply(w, m)), None => break }
    }
}
```

The only entry a callback makes is the queue's, which runs no code it does not own. Zed's GPUI takes this shape: an `App`
owns all state, and `notify` and `emit` queue effects that are flushed at the end of the outermost update, which its
authors describe as run-to-completion semantics without re-entrancy bugs. It costs immediacy: an effect is seen after the
update that caused it, not during it. A std `Bus` may provide it later; the RFC needs no rule for it.

| Use | Form | Fails at run time |
|---|---|---|
| A library type that runs a callback it is given (an event bus, a timer) | 1, `Bus<..E>` | never |
| A tree of widgets over one application state | 2, `Widget<S>` with `fun(&var S) effects .{}` | never |
| State of one object reached by engine callbacks or signals | 3, a captured or owned `Private`, with `release` around outgoing calls (section 6a, rule 2b) | never: a nested entry outside `release` is a compile-time error |
| Engine or UI events whose handlers may cause more events | 4, a queue drained by the state's owner | never |
| A callback stored in one domain's data structure | 1 with the domain in the row, `Node<'d, .{ Mutate<'d> }>` | never |

Only form 1 puts a row parameter in a type, and a type that holds such a type declares it again, as Flix's
`Iterator[a, ef, r]` does. At use sites the row is left out (RFC-0245 rule 4c), so the cost falls on declarations, and
the hidden row parameter that would remove it was set aside below. This is recorded as accepted (2026-12-30).

Considered and set aside (2026-12-19):

| Option | Why not |
|---|---|
| A hidden row parameter on every type with a callback field | The type is generic without saying so, unlike anchors and brands, which are declared; its identity and how other types name it change silently |
| An existential row, `dyn fun() effects .{ dyn }`, with the handler found at run time | Unsound unless the handler is looked up dynamically, which is OCaml 5's unchecked effects; it breaks RFC-0245 rule 6. Its sound form, a callback packed with its handler, is form 3 |
| A default row for a function type in a field, such as `Mutate` of the type's brand | A field's meaning would depend on the type's other parameters: a local exception, not a general rule |
| One program-wide effect for all callbacks | The program-wide domain set aside in section 6a |

### 7. Not together with untracked cells

If an untracked `Cell<T>` (RFC-0281) existed beside this, any `T` could contain one, and section 4 would hold for no type
without a `Frozen` marker. So the language picks one model:

| Option | Shared mutation | `&T` without the effect | Cost |
|---|---|---|---|
| **A. Effect only** (this RFC) | `Cell<'d, T>` with `Mutate<'d>` | never changes | brand parameters and rows on stateful code |
| **B. Untracked only** (RFC-0281) | `Cell<T>`, `RefCell<T>`, `TokenCell<T, 'b>` | may change; `Frozen` to get it back | `RefCell` fails at run time; guards wait for stored references |
| **C. Both** | both | may change | the costs of both, and the guarantees of neither |

Proposed: A. `Mutex` and atomics, which exist for sharing across fibers, are not in either option and are settled with
concurrency (RFC-0003).

Adding effect tracking to untracked cells later would break every program that uses them, so the choice has to be made
before either model is implemented.

### 8. One capability, three spellings

Effekt and its core calculus System C treat an effect handler as a capability that is passed implicitly and is
second-class: it can be used, never stored or returned. That is B1's escape restriction for references. Seen that way, three drafts
describe one thing:

| View | Spelling | Draft |
|---|---|---|
| a value | a token `&var Token<'d>` passed to every function that changes a cell | RFC-0281 `TokenCell` |
| an implicit value | `context(m: Mutate<'d>)` | RFC-0113 |
| a type | `effects .{ .m: Mutate<'d> }` | RFC-0245; RFC-0140 section 11 ("the row is the type-level projection of the handler context") |

This RFC takes the third as the surface, and lets the implementation take the first: the handler of `domain` can be
a second-class capability passed down the calls, with no continuation machinery, checked by B1's escape restriction, and summarized
by the row. Whether context parameters and effect handlers become one mechanism is open question 5.

### 9. Domains as arenas

A domain can also own memory. Cells, and arena boxes with the same brand (RFC-0143 section 9.4, RFC-0143), would give a
graph of mutable objects that is owned as one unit and freed when the domain ends, as Verona's regions are. This is a
possible extension, not part of the proposal: the first version allocates cells on the global heap, and they are dropped
by ordinary ownership. The brand cannot leave the body, so nothing can use a cell once the domain ends, but a cycle of
`Rc`s through cells is not freed, as in Rust (RFC-0074); it leaks, which is safe. Freeing a domain's cells as one unit
when it ends is what this extension would add.

### 10. In Metel-Core

Core has one primitive for shared mutation: a cell, read and written only by the operations of a domain's handler, with
the domain's brand. The formal model (RFC-0241 sections 5.5 to 5.7) proves it sound once, as a handler of state over a
fresh brand, instead of once for each cell type. The type and memory safety proofs of section 5.6 of RFC-0241 then cover
shared mutation with no trusted library code.

### 11. Order

1. Generative brands (RFC-0076) and effect rows (RFC-0245) are accepted first; this RFC is reviewed beside them.
   Destruction effects (RFC-0305) are integrated before this RFC is (section 3, Destructors).
2. Decide section 7 (A or B) before RFC-0281 is accepted or any cell type is implemented.
3. The Godot integration is checked against section 6 before acceptance (open question 6).
4. Implementation follows the rewrite: the checker needs rows and brands, and the Core evaluator a native handler.

---

## Prior art

| System | Shared mutation | How it is kept in scope |
|---|---|---|
| **Haskell `ST`** | `STRef s a` | a rank-2 `runST`; no effect rows, so polymorphism over effects is clumsy |
| **Koka** | `ref<h,a>` with the effect `st<h>` | `run` discharges the effect; the closest model to this RFC |
| **Flix** | references tagged with a lexical `region` | the region's effect, inferred with Boolean unification; the closest surface |
| **Effekt, System C** | state as a second-class capability | capabilities cannot escape; the closest match to B1's escape restriction (section 8) |
| **Tofte and Talpin, MLKit** | regions for memory | region inference; section 9's arena side |
| **OCaml 5** | state through effect handlers | handlers without effect types: the run-time model without the checking |
| **Verona** | mutable regions with one entry | the region is owned and moved as one unit; entered dynamically with static isolation inside, as section 6a's private domains |
| **Rust `qcell`** (`TCell`, `LCell`) | cells checked against an owner | a run-time owner with static access, the split section 6a makes |
| **Rust** | `Cell`, `RefCell`, `Mutex` | not tracked; `&T` may change behind `UnsafeCell` (RFC-0281's model) |
| **Deterministic Parallel Java** (Bocchino, Adve et al., OOPSLA 2009, ECOOP 2011) | fields in declared regions, with read and write effects on methods | region parameters declared disjoint, `<region R1, R2 \| R1 # R2>`; effect parameters for framework callbacks, constrained not to interfere with given effects. The precedent for the deferred `'d # 'e` and for negative entries over an abstract row (`E: !{ Write<'d> }`, section 3) |
| **Reachability types** (Wei, Bao, Rompf et al., OOPSLA 2021, POPL 2024) | the set of locations a value can reach, in its type | a call requires the argument's reachable set to be disjoint from the function's, unless overlap is declared: the same fact as a lend's exclusion, mostly inferred |

The deferred bounds of section 3 have no precedent in a mainstream language. DPJ separates non-interference with a
region's writes from non-interference with its reads and writes, as negative entries over `Write<'d>` alone or over both
interfaces do here, which is why a bound saying that an abstract row mentions a brand nowhere (`'x != E`) is not
carried over (metel-core#2576).

## Interactions

- **RFC-0303 (integrated 2026-12-25).** The call-scoped anchor of a lend is stated in RFC-0303 section 4 but not in the
  spec, since the spec has no native lend, no `Cell` and no opened anchors yet. Integrating this RFC adds it to
  `spec.ownership.borrow-checking.outlives.legality-3`, as the native caller's choice, with
  `outlives.legality-1` for the flows that keep its identity: a native caller may instantiate a quantified anchor with an anchor fresh
  for the call, rigid under the quantifier and outlived by every anchor live across the call, which is an identity in
  origins through reborrows, unions, captures, packing and captured continuations (section 3, rule 4), and cannot flow
  into anything chosen outside the call. Its `c.with(|p| p)` and `c.with(|p| *p)` examples go with it.
- **RFC-0281.** Section 7 decides between them.
- **RFC-0067.** Domains are opened anchors (its section 3). No anchor covers a cell's content, which only a lend reaches
  (its section 4, section 3 here); returned content borrows, `p in 'd`, are deferred (metel-core#2576).
- **RFC-0305.** Destruction effects: a body's row includes its drops, so a lend sees a callee's local destructors;
  integrated before this RFC (section 3, Destructors).
- **RFC-0304.** Loans of cell content: the deferred returned borrows, lends as loans, continuations that carry a
  lend, views and brand disjointness (metel-core#2576).
- **RFC-0303.** Anchor-generic callable types: the lent reference of `with` and `with_var` is the closure's own, so it
  cannot leave the call (section 3).
- **RFC-0291.** `with d := domain();` opens a domain and gives its owner (section 1).
- **RFC-0076.** Brands and escape; a declared distinctness bound `'d # 'e`, if it comes (metel-core#2576), is a
  brand bound and may belong there.
- **RFC-0270.** Its disjointness `A # B` is the planned spelling of declared brand distinctness, `'d # 'e`.
- **RFC-0245.** Rows, operation entries, negative bounds; rule 4 (inferred rows of private functions), rule 4b (a
  function parameter's left-out row), rule 4c (a type's left-out row argument, section 6c), rule 6 (no erasure, section
  6c) and rule 9 with entries told apart by their brand (section 6b).
- **RFC-0242.** Library references; a cell's field view is this RFC's own operation (section 6b), not RFC-0242's projection.
- **RFC-0140.** Handlers; `domain` is one whose operations never capture a continuation.
- **RFC-0113.** Context parameters (section 8).
- **RFC-0074.** `Rc<Cell<'d, T>>` for shared ownership of a cell.
- **RFC-0145, RFC-0199.** Mutable statics and `Lazy<T>` (open questions 3 and 4; section 6a).
- **RFC-0274.** Private domains pack a domain in an existential and open it on entry (section 6a).
- **RFC-0202, RFC-0274, RFC-0132.** What section 4 gives back.
- **RFC-0003.** Fibers (section 5).
- **RFC-0300.** The `.Shared` marker for state shared between fibers (section 5).
- **RFC-0289, RFC-0143.** Domains as arenas (section 9).
- **RFC-0241.** One primitive in Core (section 10).
- **RFC-0159.** Uses "region" for lifetimes; hence "domain" here.

## Alternatives considered

1. **RFC-0281's untracked cells.** Familiar from Rust, and available without effect rows. Section 7.
2. **Both models.** Section 7, option C.
3. **Tokens only, passed by hand** (RFC-0281 `TokenCell`). Static, with no effect system; every function that changes a
   cell takes a token parameter. Section 8 makes this the implementation, with the row as the surface.
4. **Tokens through context parameters** (RFC-0113). Removes the hand-passing of alternative 3. It is the same capability
   without the row, so code without the context still cannot be shown to be free of changes in its type.
5. **One heap effect without brands**, as `IO` in Haskell. Simple, and no brand parameters; but nothing can be discharged
   locally, and section 3's exclusion covers all state at once.
6. **Fields marked as changeable** (RFC-0281 alternative 2), checked at run time as Swift checks exclusive access to class
   properties. Short, and the cost is hidden in the field.

## Open questions

1. Section 7: effect only (A), or untracked cells (B)?
2. ~~Is `domain 'd { }` a new block, or a `brand 'd { }` block with a handler installed by a library function?~~
   Answered 2026-12-20: neither. `domain` is a library function written with RFC-0291's `with d := domain();`, and `d` is
   the owner of the domain, whose cells are read, written and lent under `'d` (section 1).
3. Does a program-wide domain get a short form, and does `main` open one? *(2026-12-30: a row is named by a type alias,
   section 6b; whether `main` opens a domain remains open.)*
4. How do mutable statics (RFC-0145) and `Lazy<T>` (RFC-0199) fit: a program-wide domain, or their own effects? Section
   6a proposes private domains for both.
5. Do context parameters (RFC-0113) and second-class capability handlers become one mechanism (section 8)?
6. Can the Godot integration live with `Mutate<'app>` on every callback, or does it need a different boundary? Section
   6a offers one private domain per engine object, and section 6c stores engine callbacks in the forms it allows.
   *(2026-12-30: re-entry is the expected failure, not a residue; section 6a's rule 2b and section 6c's form 4 are
   the mitigations, to be tested on the Godot integration.)*
7. Is the whole-domain exclusion of section 3 fine-grained enough, or are sub-domains needed? Section 6a's private
   domains give one exclusion per value.
8. Can brand parameters on stateful types be inferred where they are not written, as RFC-0076's brand inference suggests? Section
   6b rule 1 proposes it for parameters and results, not fields.
9. **Private domains.** ~~Is a failed re-entry a panic by default, with `try_enter` beside it, or must every entry handle
   `Busy`?~~ Answered 2026-12-30: re-entry is rejected when the program is compiled (section 6a, rule 2), and
   `try_enter` and `Busy` are removed. How is the packed type written without `Private<exists<'d> S<'d>>` each time: an alias, or a type constructor
   over a brand? Does `Private` need a `Sync` form with an atomic flag, or is that the concurrency design's?
10. **Reading and writing.** Is `new` a write, or a third effect a shared lend allows? Is `Read<'d>` worth naming in
   signatures, or only in the bounds of `with`, with `Mutate<'d>` written everywhere else?
11. ~~**Brand distinctness.**~~ Deferred 2026-12-23 (language owner) with returned borrows (metel-core#2576): opened
   brands are distinct and other brand parameters may be equal (section 3). Planned spelling `'d # 'e` (RFC-0270). Earlier
   question: is `where 'd != 'e` the spelling, and does it belong to RFC-0076 as a brand bound in general?
   Is a type with two brand parameters given a distinctness bound in its declaration, or only in functions?
12. **Stored callbacks.** Is a row argument left out of a result's type an error, the empty row, or the row of the one
   parameter that has one (as RFC-0067 elides a result's anchor)? Does form 2 need std support, such as a widget aspect
   over a state type?
13. ~~**Returned borrows.**~~ Deferred 2026-12-23 (language owner), metel-core#2576; content is lent only (section 3).
   Earlier question: is an exclusive reference whose exclusivity comes from the loan in the domain, beside a shared loan
   of `self`, the right reading of `&var(self in 'd) T`, or does it need an anchor form of its own? Does a function that is not `pub` take
   the place of a returned borrow from its body (`&(self.items, 'd)`), where elision gives the whole of `self`?
14. **Brands of constructors** (appendix A, finding 1). Is a brand that only a result or a row determines resolved by type,
   as RFC-0289 resolves a contextual allocator: the one domain handled in scope, and an error naming both when there are
   two?
15. ~~**Constructing a private domain** (finding 2).~~ Adopted 2026-12-20 in section 6a:
   `Private::new(f: once fun<'d>(Domain<'d>): S<'d> effects .{ Write<'d> })`, which opens the brand and packs the result.
   The `Domain<'d>` parameter was added 2026-12-23, since a quantified brand must appear in a parameter (RFC-0303).
16. ~~**Repeated row entries** (finding 5). Is a row a set, so that `.{ Mutate<'d>, E }` with `Mutate<'d>` in `E` has one
   entry, and RFC-0245 rule 9 limits handlers rather than mentions?~~ Answered 2026-12-20: yes (section 6b, rule 4;
   RFC-0245 rule 9).
17. **Writes under a lend** (section 3). A lend excludes every write to the domain, because the closure's row does not
   say which cells it reaches. Should effects name places (`Write<'d>[self.changes]`), as Rust's view types
   would name the fields a method uses? That is a new kind of row entry and footprint checking in every function, and
   Rust has not settled it either; recorded as future work.
18. **A cell counted at run time.** Should a domain offer an opt-in `Counted<'d, T>`, read and written through
   `Read<'d>` and `Write<'d>` so that `&T` keeps its promise, whose borrows are counted at run time instead of taking a
   loan under `'d`? It would accept `audit_in_lend` (appendix A.3) and fail as `RefCell` does, for the cells declared that way.
    *(2026-12-30: `with_vars`, section 3, covers several cells written together; this question remains for a read of
    one cell during a write of another.)*
19. **The `.Private` marker.** Is it named `.Private`, after the type, or for what it means (`.State`, `.Persist`)? A memo
   table whose method is pure in its results performs it all the same; does std offer a trusted form that asserts a
   private domain's results do not depend on its state, as an unsafe obligation (RFC-0026)?
20. ~~**Termination through cells.**~~ Answered 2026-12-29 (language owner): Koka's rule. Reading a cell whose content
    may mention its own domain adds `Diverge` (section 2, RFC-0245 section 7). Earlier question: if a row without
    `Diverge` promises termination, a closure stored in a cell that reads the cell and calls its content loops with no
    recursive call in the source (Landin's knot); which rule does Metel adopt?
21. **A marker per state type.** Rule 2 rejects every entry nested outside `release`, because two references of one
    type may reach one private domain. A marker that names the state type, `.Private<Memo>`, would let entries of
    different state types nest, and rows, being transitive, would still catch a cycle through another type. A `pub` row
    would then name a private state type. Is that worth it, and how is the state type hidden? Under it, `release` may
    hide only its own entry's `.Private<T>`: a randomized model of these rules (2026-12-30) found that a `release`
    hiding every marker lets `f0` enter a `U`, call `f4`, which enters a `V` and inside `release` enters the `U` again,
    with no marker left to show it. Under rule 2's single marker the enclosing `enter` restores what `release` hides.
22. **A marker per place.** Section 6a's rule 6 (withdrawn) tried to tell a static's entries from all others by its
    path, and failed because the static is borrowed: by `enter`'s receiver, by its methods, by a shared lazy's
    accessor. The candidate is a marker indexed by the receiver's anchor, `fun enter(&('a) self, ..) effects .{
    .Private<'a> }`, with anchors told apart as brands are (section 3), and two anchor parameters possibly equal. It
    needs an anchor for each static, which RFC-0277 leaves to the stored-references work. It would let a lazy global be used inside another entry, and make a cycle between `Lazy`
    initializers (the re-entrant `Once` of Qin et al., PLDI 2020) a compile-time error. Is it worth a marker that a
    `pub` row must state in terms of its parameters' anchors?
23. **A continuation stored in an entry's own state.** A `ctl` handled inside an entry may store its continuation in a
    cell of the entry's domain; a later entry, with a fresh brand, could take it out and resume frames that ran under
    the old brand. The continuation's origin holds the anchors of the frames it captured, including the entry call's
    (section 3; RFC-0140 section 4), so storing it in a cell that outlives the call should be an outlives error
    (RFC-0303 section 4). Is that enough, and should section 6a say so?

## Appendix A: worked examples (2026-12-20)

Four programs written in full and checked by hand against sections 1 to 6c, RFC-0245 and RFC-0067, before the decision of
section 7. Each lists what it was checked against, what Rust does with the same program, and what it found. Nothing here
has been run: there is no implementation.

### A.1 A button

```metel
pub struct Button<'d> { label: String, clicks: Cell<'d, i64> }

extend<'d> Button<'d> {
    pub fun new(label: String) -> Button<'d> effects .{ Write<'d> } {
        Button(label = label, clicks = Cell::new(0))
    }
    pub fun press(&self) effects .{ Mutate<'d> } { self.clicks.set(self.clicks.get() + 1); }
    pub fun clicks(&self) -> i64 effects .{ Read<'d> } { self.clicks.get() }
}

fun main() {
    with d := domain();
    let ok := Button::new("ok");                 // 'd: see finding 1
    let cancel := Button::new("cancel");
    ok.press();
    ok.press();
    cancel.press();
    print(ok.clicks() + cancel.clicks());
}
```

Checked:

- `Cell::new` is an operation of `Write<'d>` (section 2), so `new` states `Write<'d>`; `press` reads and writes; `clicks`
  only reads. Each is `pub`, so each states its row (section 6b, rule 2).
- The rest of `main`'s block is the body of `domain` (section 1), which handles `Mutate<'d>`; `main`'s own row has none of
  it.
- No lend is live across a call, so section 3 is never asked.

Rust writes the same with `Cell<i64>` and no row. **Finding 1.** In `Button::new("ok")` nothing determines `'d`: it is
in the result and the row, not in an argument. Section 6's `Ui::<'app>::new()` writes it out. Proposed: a brand that only
a row or a result determines is resolved **by type, never by depth**, as RFC-0289 resolves a contextual allocator: if one
domain is handled in scope it is that domain, and if two are it is an error that names both, fixed with `::<'d>`.

### A.2 A parser with a private cache

```metel
struct Memo<'d> { table: Cell<'d, Map<u32, Ast>> }
pub struct Parser { source: String, memo: Private<Memo> }

extend Parser {
    pub fun new(source: String) -> Parser {
        Parser(source = source, memo = Private::new(|_| Memo(table = Cell::new(Map::new()))))  // finding 2
    }

    pub fun parse(&self, id: u32) -> Ast {
        if (let Some(ast) := self.memo.enter(|m, _| m.table.with(|t| t.get(id).cloned()))) { return ast; }
        let ast := self.compute(id);             // may call parse: outside any entry
        self.memo.enter(|m, _| m.table.with_var(|t| t.insert(id, ast.clone())));
        ast
    }
}
```

Checked:

- `Private<Memo>` is `Private<exists<'d> Memo<'d>>` (section 6b, rule 5). Neither `Parser` nor `parse` mentions a brand or
  a row (section 6a, rules 1 and 3).
- Each `enter` opens a fresh brand and returns `Option<Ast>` or `()`, which mention none (rule 1). Inside, each lend
  ends with its `with` or `with_var` call (section 3).
- `compute` runs between the two entries, so a recursive `parse` enters again only after the first entry has returned.
  Neither entry's closure performs `.Private` (rule 2). Calling `compute` inside the first entry would be rejected,
  since `compute` may call `parse`; inside `release` it would be accepted, but could not use the table.
- `parse` performs `.Private` (section 6a, rule 4). They are `pub` with no written row, so they are
  unrestricted for markers and the marker costs nothing here; a refinement predicate could not call them.

Rust writes it with `RefCell<HashMap<..>>`, and a recursive parser that holds `borrow_mut()` across `compute` panics the
same way. **Finding 2.** Section 6a has no constructor. Adopted: `Private::new(f: once fun<'d>(Domain<'d>): S<'d> effects .{
Write<'d> }) -> Private<S>`, which opens the brand, runs `f` with `Write<'d>` handled, and packs the result. The
callback takes the domain's owner, as `domain`'s body does, so its quantified brand appears in a parameter (RFC-0303
section 1); `fun<'d>(): S<'d>` would choose `'d` from the result only. **Finding 3.**
Section 6a's own example called `compute` inside the entry, so a recursive parser panicked; it is corrected to this form.
The closure makes the extent of an entry visible, which is where the mistake shows; the discipline is Rust's (end the
borrow before the call).

### A.3 An inventory lent through callbacks

```metel
pub struct Inventory<'d> { items: Cell<'d, List<Item>>, changes: Cell<'d, i64> }

extend<'d> Inventory<'d> {
    pub fun each_item<..E>(&self, f: fun(&Item) effects .{ E }) effects .{ Read<'d>, E }
    where E: !{ Write<'d> } {
        self.items.with(|l| for (i in l) { f(i); })
    }

    pub fun add(&self, item: Item) effects .{ Mutate<'d> } {
        self.items.with_var(|l| l.push(item));
        self.changes.set(self.changes.get() + 1);
    }

    pub fun restock(&self) effects .{ Mutate<'d> } {
        let low := self.items.with(|l| l.iter().filter(|i| i.qty < 5).map(|i| i.id).collect::<List<_>>());
        for (id in low) { self.add(Item::order(id)); }
    }

    pub fun audit(&self) effects .{ Mutate<'d> } {
        let empty := self.items.with(|l| l.iter().filter(|i| i.qty == 0).count());
        self.changes.set(self.changes.get() + empty);                      // after the lend
    }

    pub fun audit_in_lend(&self) effects .{ Mutate<'d> } {
        self.items.with(|l| for (i in l) {
            if (i.qty == 0) { self.changes.set(self.changes.get() + 1); }   // error: the closure writes 'd
        })
    }
}
```

Checked:

- `each_item` lends the list to `f` for one call per element; `f`'s parameter is anchor-generic (RFC-0303), so it cannot
  keep an item, and the bound keeps `f` from writing the domain while the list is lent.
- `add`: the exclusive lend ends with `with_var`, so the write to `changes` that follows is outside any lend.
- `restock`: the lend ends at `collect`; `add` is then called outside it. A loop over `l` that called `add` inside the
  closure would put `Write<'d>` in its row: an error.
- `audit` counts inside the lend and writes after it. `audit_in_lend` writes `changes` inside the lend of `items`: the
  closure's row has `Write<'d>`, so it is rejected, though the two cells are different fields.

Rust: `audit_in_lend` compiles with a `Cell<i64>` counter beside a `RefCell<Vec<Item>>`, and a call to `add` inside the
loop compiles and panics at run time (`borrow_mut` while borrowed); here both are compile errors. **Finding 4.** The
granularity of section 3 shows up in ordinary code: a loop over one field that updates a counter in another. The fix is
to compute in the lend and write after it, as `audit` does. Returned borrows recorded at a place would accept
`audit_in_lend` and are deferred (metel-core#2576); open questions 17 and 18 hold the other ways further.

### A.4 A subject with listeners

```metel
pub struct Subject<'d, ..E> { listeners: Cell<'d, List<Box<dyn fun(&Event) effects .{ E }>>> }

extend<'d, ..E> Subject<'d, E> {
    pub fun subscribe(&self, f: Box<dyn fun(&Event) effects .{ E }>) effects .{ Mutate<'d> } {
        self.listeners.with_var(|l| l.push(f));
    }

    pub fun notify(&self, e: &Event) effects .{ Mutate<'d>, E } {       // finding 5
        let ls := self.listeners.take();         // out of the cell: no borrow is live while listeners run
        for (l in ls.iter()) { l(e); }           // a listener may subscribe, or notify again
        let added := self.listeners.replace(ls);
        self.listeners.with_var(|l| l.extend(added));
    }

    pub fun notify_lent(&self, e: &Event) effects .{ Mutate<'d>, E } {
        self.listeners.with(|ls| for (l in ls) { l(e); })   // error unless E: !{ Write<'d> }
    }
}

fun main() {
    with d := domain();
    let s := Subject::new();
    let count := Rc::new(Cell::new(0));          // finding 6
    let c := count.clone();
    s.subscribe(Box::new(move |e| c.set(c.get() + 1)));
    s.notify(&Event::Click);
    print(count.get());
}
```

Checked:

- The stored callbacks keep their row in the type (section 6c, form 1). In `main`, `E` is `.{ Mutate<'d> }`, from the
  closure's inferred row.
- `notify` takes the list out, so calling a listener is a call with no lend live; a listener that subscribes
  writes `'d`, which is allowed. A nested `notify` sees only the listeners subscribed since the outer one took the list,
  and the outer one keeps them when it puts its list back. If a listener panics, `ls` is dropped while it unwinds and the
  taken listeners are lost; a `notify` that must keep them restores the list in cleanup that runs on unwind.
- `notify_lent` calls listeners inside a lend, whose closure must lack `Write<'d>` (section 3); `E` is abstract, so it is
  rejected unless the signature states `where E: !{ Write<'d> }`, which `main`'s listener does not satisfy.

Rust: the lent form compiles and panics only when a listener subscribes during `notify`; the take-out form is the usual
fix in both. **Finding 5.** `notify`'s row is `.{ Mutate<'d>, E }`, and in `main` `E` contains `Mutate<'d>`. RFC-0245
rule 9 allows one entry per interface, and nothing says whether this row is legal. Proposed: rows are sets, so an entry
that appears in `E` and beside it is one entry; rule 9 limits handlers, not mentions. **Finding 6.** A stored callback
that captures a local must own it: under B1 a reference cannot be stored, so `count` is an `Rc`. Once stored references
are checked, `Subject` would take an anchor (`Subject<'a, 'd, E>`, RFC-0067 section 7, rule 4), as Rust writes
`Box<dyn Fn() + 'a>`. This is the same cost Rust has, and not particular to this RFC.

### A.5 A widget tree (2026-12-30)

```metel
pub struct Widget { state: Private<Layout>, children: List<Rc<Widget>> }
struct Layout<'d> { width: Cell<'d, i64>, size: Cell<'d, i64> }

extend Widget {
    pub fun layout(&self, available: i64) -> i64 effects .{ .Private } {
        self.state.enter(|s, e| {
            s.width.set(available);
            let sizes := e.release(|| self.children.map(|c| c.layout(available)));   // children enter their own state
            let total := sizes.sum();
            s.size.set(total);
            total
        })
    }
}
```

Checked:

- `c.layout` performs `.Private`, so calling it in the entry's closure outside `release` is rejected (section 6a,
  rule 2): a child is a `Widget` too, and a child list that contains `self` through an `Rc` cycle would re-enter it.
  Inside `release` the call is accepted, and a cycle re-enters `self.state` with its flag clear, opening a fresh brand.
- The `release` closure captures `self` and `available`, which do not mention the entry's brand, and does not touch
  `s`. `List::map` and `sum` declare rows that lack `.Private`, apart from what the closure performs (section 6a, rule 2,
  *What rule 2 needs*); `map` passes the closure's row on (section 6b, rule 3).
- `s.width.set` comes before `release` and `s.size.set` after it. A child that reads the parent's state, through an
  `Rc` back to it, sees `width` set and `size` not yet.

Rust: `RefCell<Layout>` with a `borrow_mut()` held across the children panics only when the tree has a cycle, and
compiles either way. **Finding 9.** The read, release, write shape is required here even where Rust's program would
never fail, because the checker cannot see that the tree is acyclic. A per-state-type marker (open question 21) does
not help: parent and children have one state type.

### What the examples show

| Finding | Kind | Where it goes |
|---|---|---|
| 1. A brand only the result or row determines | missing rule | open question 14: resolution by type, one handled domain |
| 2. No constructor for `Private` | missing rule | adopted in section 6a (`Private::new`) |
| 3. Section 6a's example re-entered on recursion | error in this RFC | corrected in section 6a |
| 4. A lend of one field blocks writing another | cost of section 3 | compute in the lend, write after it; returned borrows deferred (metel-core#2576), open questions 17 and 18 |
| 5. A row with an entry both written and in `E` | missing rule in RFC-0245 | adopted: rows are sets (section 6b, RFC-0245 rule 9) |
| 6. Stored callbacks own what they capture | same as Rust | none |
| 7. Changing every node of a graph while iterating over the node list *(2026-12-30)* | cost of section 3 | the A.4 pattern: copy the node handles out of the cell, then loop with no lend live; GhostCell has the same limit |
| 8. A type that holds a callback type declares its row again *(2026-12-30)* | cost of section 6c, form 1 | accepted; uses leave it out (RFC-0245 rule 4c) |
| 9. A parent cannot call a child of its own state type while it holds its entry (A.5) *(2026-12-30)* | cost of section 6a, rule 2 | read, release around the children, write; a per-type marker does not help (open question 21) |

None of the four programs needs `unsafe`, a run-time borrow count, or a construct the RFC does not have. Three needed a
rule that was not written when they were (findings 1, 2 and 5); 2 and 5 are adopted, and 1 is open question 14, with a
proposed rule that reuses one the language already has. The
cost against Rust that remains is a write to the domain inside a lend, and annotations: `<'d>` on three of the four types, `<..E>` on one, and a
row on each `pub` method.

---

## Appendix B: what a soundness proof needs (2026-12-30)

Section 4's promise is relational: a computation whose row lacks `Write<'d>` cannot observe a change to `'d`, and
refinements and map-key hashes keep holding. Progress and preservation for a calculus with `Cell<'d, T>` would not
establish it. The one comparable mechanized result, for `runST`, used a step-indexed logical relation in Iris (Timany
et al., POPL 2018; Jacobs et al., OOPSLA 2022). GhostCell's proof needed three changes to RustBelt: a freshness guarantee
for new lifetimes, a syntactic and antisymmetric inclusion, and a weaker lifetime-equalization rule. From those and
from Koka's and Deterministic Parallel Java's proofs, a proof of this RFC needs six components:

1. **A ghost name per opened brand**, holding a token for the domain; a fraction of the token stands for a live lend.
2. **Freshness per dynamic opening** (section 3, rule 1a): each `domain()`, entry and `let` opening allocates a new name.
3. **Syntactic brand equality**: two brands are equal only when they are the same name, never by a semantic argument
   (section 2, *Invariant in the brand*; RFC-0291 rule 8).
4. **A semantic reading of negative bounds**: `E: !{ Write<'d> }` means a computation of row `E` never needs the full
   token of any name that may equal `'d` (section 3, rules 1 to 3).
5. **A handler logic for one-shot resumption** (RFC-0245 section 6): a captured continuation owns the tokens its
   frames hold, and resuming it once returns them.
6. **An invariant for `Private`'s flag**, in the style of RustBelt's `RefCell` and `Mutex`: while the flag is clear the
   invariant owns the packed domain's token, and `enter` and `release` (section 6a, rule 2b) move it in and out. With
   rule 2 static, the proof also shows that a closure whose row lacks `.Private` never reaches `enter`, so the flag's
   test (rule 2a) never fails in checked code. For
   `release` the outer entry gives its whole token back to the invariant, which it can because no lend is live, and
   takes it back when `f` ends; a re-entry meanwhile takes it under its own brand.

Every mechanized precedent found is in Rocq with Iris. Whether Metel's proof uses them or Lean 4 (RFC-0241) is open;
the study found no Lean 4 counterpart for these components.

---

## Decision

**Outcome:** *(pending)*
