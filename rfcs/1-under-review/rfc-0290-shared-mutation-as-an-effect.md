---
id: rfc-0290
title: "Shared Mutation as an Effect"
date: '2026-12-14'
status: under-review
bucket: core
updated: '2026-12-19'
tracking: 'https://github.com/metel-lang/metel-core/issues/2518'
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15). Section 6a
> (private domains) added 2026-12-19; brands respelled `#d` (RFC-0291).

## Summary

A value that is shared and still changes lives in a **mutation domain**. A domain is named by a generative brand `#d`
(RFC-0076). Its cells have the type `Cell<#d, T>`. Reading or writing a cell is an operation of the effect `Mutate<#d>`,
so it appears in the effect row of every function that does it (RFC-0245). A `domain #d { .. }` block introduces the brand,
handles the effect, and keeps every cell of `#d` inside it.

```metel
struct Button<#d> { label: String, clicks: Cell<#d, i64> }

fun press<#d>(b: &Button<#d>) effects .{ .m: Mutate<#d> } {
    b.clicks.set(b.clicks.get() + 1);
}

fun total() -> i64 effects .{} {
    domain #d {
        let b := Button(label = "ok", clicks = Cell::new(0));
        press(&b);
        press(&b);
        b.clicks.get()
    }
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
2. **`RefCell` does not fit B0.** Its `borrow` returns a guard that holds a reference, and B0 never stores a reference. And
   its failure is at run time: a second borrow while the first is open panics.
3. **Metel already plans effect rows.** RFC-0245 makes a function's effects part of its type, with polymorphism over rows.
   Tracking mutation there costs little extra machinery. The effect row already says "this code reads files"; it can also say
   "this code changes shared state".
4. **The formal model wants one primitive.** RustBelt proves `Cell`, `RefCell` and `Mutex` sound one by one, each with
   its own semantic argument. A heap effect handled by a scoped handler is a single construction that region-and-effect
   calculi have studied for thirty years (Tofte and Talpin; Koka; Flix), and Iris has proofs of state behind handlers.

---

## Proposal

### 1. Domains

```metel
domain #d {
    // #d is a fresh brand, distinct from every other (RFC-0076 freshness and rigidity)
    // the block handles Mutate<#d>
}
```

- A `domain` block is a brand block (RFC-0076) that also handles `Mutate<#d>`. Its body may perform `Mutate<#d>`, and the
  block's own row does not contain it.
- The brand cannot escape. The result of the block may not mention `#d`, so no cell of the domain leaves it. This is the
  rigidity and escape rule of RFC-0076, applied to the result type.
- A function may take a domain as a brand parameter, `fun press<#d>(..)`, and declare `Mutate<#d>` in its row. A
  caller with that effect in scope satisfies it.
- Domains nest. An inner domain's cells and an outer domain's cells have different brands and are never confused.

The word "region" is avoided: RFC-0159 uses it for lifetimes.

### 2. Cells and the effect

```metel
effect Mutate<#d> {
    fun new<T>(value: T) -> Cell<#d, T>;
    fun get<T: Copy>(cell: &Cell<#d, T>) -> T;
    fun replace<T>(cell: &Cell<#d, T>, value: T) -> T;
}
```

- **Operations return once.** Each is classified `fun` (RFC-0245 section 6): it never captures a continuation. The
  `domain` block's handler is native, so a `get` is a load and a `replace` a store. The cost is in checking, not at run time.
- **Methods.** `Cell::new(v)`, `c.get()`, `c.set(v)` and `c.replace(v)` are the operations above, written as methods.
  `set` is `replace` with the old value dropped after the new one is in place, because the old value's destructor may reach
  the same cell. `take` exists where `T` has a default.
- **A cell is an ordinary value.** `Cell<#d, T>` can be stored in fields, lists and boxes, and moved. It is not a
  reference, so B0 does not restrict it. It is never `Copy` and never `Clone`: copying a cell would give two cells, which
  is never what sharing means. Sharing is `&Cell<#d, T>`, or `Rc<Cell<#d, T>>` for shared ownership.
- **Exclusive access needs no effect.** `&var Cell<#d, T>` gives `&var T` with no operation, since nothing else can
  reach the cell.
- **Linear values** are exchanged with `replace`, and the result must be consumed. `set` needs `T` to be discardable.

### 3. Borrowing the content

Reading a whole `T` needs `T: Copy`. A larger value is reached by lending it to a closure:

```metel
extend<#d, T> Cell<#d, T> {
    fun with<R, ..E>(&self, f: fun(&T): R effects .{ ..E }) -> R
        effects .{ .m: Mutate<#d>, ..E }  where E lacks Mutate<#d>;
    fun with_var<R, ..E>(&self, f: fun(&var T): R effects .{ ..E }) -> R
        effects .{ .m: Mutate<#d>, ..E }  where E lacks Mutate<#d>;
}
```

The closure's row may not contain `Mutate<#d>`. So while the content is lent, no code can reach any cell of the same domain,
and the content cannot be changed or removed under the borrow. This is checked when the program is compiled: there is
no count at run time and no panic, which is what `RefCell` needs both for.

The exclusion covers the whole domain. Code that has to change one cell while it holds another uses two domains. The
`where E lacks ..` form is a negative row bound (RFC-0245 section 1 allows negative entries in bounds).

There is no guard object, so nothing here stores a reference, and it works under B0.

### 4. What `&T` promises

| In a computation whose row | Two reads through `&T` | A checked refinement | An opened existential | A map key's hash |
|---|---|---|---|---|
| lacks `Mutate<#d>` for every `#d` reachable | equal | still holds | keeps its type | unchanged |
| has `Mutate<#d>` | may differ for places in cells of `#d` | must be checked again after an operation of `#d` | must not be opened from a cell of `#d` | the author's responsibility, as in RFC-0281 |

Since a cell can only be read through the effect, a computation without it cannot observe a change, and no marker
(RFC-0281's `Frozen`) is needed. The row already carries the information, at the precision of a domain.

Comptime evaluation (RFC-0132) has no domain from outside, so a comptime value never contains a live cell.

### 5. Fibers

A domain belongs to the fiber that runs its block. Its brand cannot cross to another fiber, because sending a value that
mentions `#d` would let the domain escape its block. So cells cause no data races, by the rule of section 1 and with no
`Sync` reasoning. Sharing across fibers is a different effect, handled by a lock or a channel (RFC-0003), and is outside this
RFC.

### 6. State that lives for the whole program

Long-lived state, such as a GUI or objects that the Godot engine calls back into, lives in a domain opened in `main`:

```metel
fun main() {
    domain #app {
        let ui := Ui::<#app>::new();
        run_event_loop(&ui);                  // effects .{ .m: Mutate<#app>, .. }
    }
}
```

Each function that changes that state declares `Mutate<#app>`, much as I/O is declared in other languages. Whether a
program-wide domain should have a shorter form, and how `static` variables (RFC-0145) and `Lazy<T>` (RFC-0199) relate to
it, are open questions 3 and 4.

### 6a. Private domains

A domain opened by a block bounds the life of its cells, and its brand appears in the type of every value that holds one
and in the row of every function that touches one. That leaves out state a value keeps to itself: a cache behind `&self`,
a memo table, a lazily computed field. In Rust such state is a private `RefCell`, and a library can add it without
changing its API. Here it would put `Parser<#d>` in the API and `Mutate<#d>` in every caller's row, and the parser could
not outlive the block that opened `#d`.

A **private domain** is a value that owns a domain and is entered to use it:

```metel
struct Memo<#d> { table: Cell<#d, Map<u32, Ast>> }
struct Parser { memo: Private<exists<#d> Memo<#d>> }   // no brand in the type

extend Parser {
    fun parse(&self, id: u32) -> Ast {                 // no effect in the row
        self.memo.enter(|m| {                          // a fresh #d; Mutate<#d> handled inside
            if (let Some(ast) := m.table.with(|t| t.get(id).cloned())) { return ast; }
            let ast := compute(id);
            m.table.with_var(|t| t.insert(id, ast.clone()));
            ast
        })
    }
}

extend<S> Private<S> {                                   // illustrative
    fun enter<R, ..E>(&self, f: once fun<#d>(&S<#d>): R effects .{ .m: Mutate<#d>, ..E }) -> R effects .{ ..E };
    fun try_enter<R, ..E>(&self, f: once fun<#d>(&S<#d>): R effects .{ .m: Mutate<#d>, ..E })
        -> Result<R, Busy> effects .{ ..E };
}
```

1. **Entering opens a fresh brand and handles its effect.** `enter` opens the packed existential (RFC-0274 section 3),
   handles `Mutate<#d>` for the call, and returns a result that does not mention `#d`. Inside, every rule of sections 2
   and 3 applies: cells, lending with `with`, and the exclusion of the whole domain while its content is lent.
2. **A second entry while one is active fails at run time.** `Private` holds a flag that `enter` sets for the duration
   of the call. A nested `enter` on the same value panics; `try_enter` returns `Busy`. The check is needed: opening an
   existential twice gives two brands (RFC-0274 section 3, rule 3), so a nested entry would hold `Mutate<#d2>`, which the
   outer `with`'s exclusion of `Mutate<#d>` does not cover, and could change content that is lent.
3. **A private domain is an ordinary value.** No brand appears in its type, so it can be stored, returned and kept
   for as long as its owner wants.
4. **`&T` keeps its promise for fields.** A `Private` field is the same value for as long as it lives, and its content is
   reached only through `enter`. A method called through `&Parser` can give different results, as any method with side
   effects can; no field of `Parser` changes.
5. **Fibers.** The flag is not atomic: `Private<S>` is `Send` and not `Sync`, as a domain is (section 5).

The run-time check is per entry, not per borrow: `RefCell` counts every borrow, while a private domain checks once and
the borrows inside are checked when the program is compiled. A program fails only when it re-enters one value's private
state, which is also the usual way a `RefCell` program fails.

What this settles:

- **`Lazy<T>` (RFC-0199)** is a private domain written once; a mutable `static` (RFC-0145) is a private domain in static
  storage, and sharing it between fibers is the concurrency design's (open question 4).
- **Engine callbacks** (open question 6) can keep each object's state in a private domain entered by the callback, in place
  of `Mutate<#app>` on every function; only a callback that re-enters the same object fails.
- **Separate exclusion** (open question 7): code that must change one object's state while it lends another's keeps them in
  two private domains.

Considered and set aside (2026-12-19):

| Option | Why not |
|---|---|
| The value carries its own domain, `exists<#d> Memo<#d>`, opened by each method without a check | Unsound: re-entering through a callback opens a second brand and changes lent content (rule 2) |
| One program-wide domain for all such state, as Koka's global heap or Haskell's `IO` | The brand leaves the types, but `Mutate<#global>` is in nearly every row, and lending excludes all global state at once |
| Trusted encapsulation: the library handles a private domain in unsafe code and asserts its effect cannot be observed | Sound only by each library's proof (RFC-0242 section 5), the per-type proving this RFC avoids; kept for std internals at most |
| `&var self` only | Sound and simple, but a cached method cannot be called through `&T` |
| A static re-entry check: `enter` performs a coarse `Enters` effect that its closure may not have | Forbids calling any other object's cached method inside an entry, and puts an effect back in the API |

### 7. Not together with untracked cells

If an untracked `Cell<T>` (RFC-0281) existed beside this, any `T` could contain one, and section 4 would hold for no type
without a `Frozen` marker. So the language picks one model:

| Option | Shared mutation | `&T` without the effect | Cost |
|---|---|---|---|
| **A. Effect only** (this RFC) | `Cell<#d, T>` with `Mutate<#d>` | never changes | brand parameters and rows on stateful code |
| **B. Untracked only** (RFC-0281) | `Cell<T>`, `RefCell<T>`, `TokenCell<T, #b>` | may change; `Frozen` to get it back | `RefCell` fails at run time; guards wait for stored references |
| **C. Both** | both | may change | the costs of both, and the guarantees of neither |

Proposed: A. `Mutex` and atomics, which exist for sharing across fibers, are not in either option and are settled with
concurrency (RFC-0003).

Adding effect tracking to untracked cells later would break every program that uses them, so the choice has to be made
before either model is implemented.

### 8. One capability, three spellings

Effekt and its core calculus System C treat an effect handler as a capability that is passed implicitly and is
second-class: it can be used, never stored or returned. That is B0's rule for references. Seen that way, three drafts
describe one thing:

| View | Spelling | Draft |
|---|---|---|
| a value | a token `&var Token<#d>` passed to every function that changes a cell | RFC-0281 `TokenCell` |
| an implicit value | `context(m: Mutate<#d>)` | RFC-0113 |
| a type | `effects .{ .m: Mutate<#d> }` | RFC-0245; RFC-0140 section 11 ("the row is the type-level projection of the handler context") |

This RFC takes the third as the surface, and lets the implementation take the first: the `domain` block's handler can be
a second-class capability passed down the calls, with no continuation machinery, checked by the B0 rules, and summarized
by the row. Whether context parameters and effect handlers become one mechanism is open question 5.

### 9. Domains as arenas

A domain can also own memory. Cells, and arena boxes with the same brand (RFC-0289 section 10.1, RFC-0143), would give a
graph of mutable objects that is owned as one unit and freed when the domain ends, as Verona's regions are. This is a
possible extension, not part of the proposal: the first version allocates cells on the global heap and drops them when the
domain ends.

### 10. In Metel-Core

Core has one primitive for shared mutation: a cell, read and written only by the operations of a domain's handler, with
the domain's brand. The formal model (RFC-0241 sections 5.5 to 5.7) proves it sound once, as a handler of state over a
fresh brand, instead of once for each cell type. The type and memory safety proofs of section 5.6 of RFC-0241 then cover
shared mutation with no trusted library code.

### 11. Order

1. Generative brands (RFC-0076) and effect rows (RFC-0245) are accepted first; this RFC is reviewed beside them.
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
| **Effekt, System C** | state as a second-class capability | capabilities cannot escape; the closest match to B0 (section 8) |
| **Tofte and Talpin, MLKit** | regions for memory | region inference; section 9's arena side |
| **OCaml 5** | state through effect handlers | handlers without effect types: the run-time model without the checking |
| **Verona** | mutable regions with one entry | the region is owned and moved as one unit; entered dynamically with static isolation inside, as section 6a's private domains |
| **Rust `qcell`** (`TCell`, `LCell`) | cells checked against an owner | a run-time owner with static access, the split section 6a makes |
| **Rust** | `Cell`, `RefCell`, `Mutex` | not tracked; `&T` may change behind `UnsafeCell` (RFC-0281's model) |

## Interactions

- **RFC-0281.** Section 7 decides between them.
- **RFC-0076.** Brands, brand blocks and escape.
- **RFC-0245.** Rows, operation entries, negative bounds; rule 9 allows one entry per interface, so two domains need two
  roles (`.a: Mutate<#d1>, .b: Mutate<#d2>`), the relaxation RFC-0245 already anticipates.
- **RFC-0140.** Handlers; `domain` is one whose operations never capture a continuation.
- **RFC-0113.** Context parameters (section 8).
- **RFC-0074.** `Rc<Cell<#d, T>>` for shared ownership of a cell.
- **RFC-0145, RFC-0199.** Mutable statics and `Lazy<T>` (open questions 3 and 4; section 6a).
- **RFC-0274.** Private domains pack a domain in an existential and open it on entry (section 6a).
- **RFC-0202, RFC-0274, RFC-0132.** What section 4 gives back.
- **RFC-0003.** Fibers (section 5).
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
2. Is `domain #d { }` a new block, or a `brand #d { }` block with a handler installed by a library function?
3. Does a program-wide domain get a short form, and does `main` open one?
4. How do mutable statics (RFC-0145) and `Lazy<T>` (RFC-0199) fit: a program-wide domain, or their own effects? Section
   6a proposes private domains for both.
5. Do context parameters (RFC-0113) and second-class capability handlers become one mechanism (section 8)?
6. Can the Godot integration live with `Mutate<#app>` on every callback, or does it need a different boundary? Section
   6a offers one private domain per engine object.
7. Is the whole-domain exclusion of section 3 fine-grained enough, or are sub-domains needed? Section 6a's private
   domains give one exclusion per value.
8. Can brand parameters on stateful types be inferred where they are not written, as RFC-0076's brand inference suggests?
9. **Private domains.** Is a failed re-entry a panic by default, with `try_enter` beside it, or must every entry handle
   `Busy`? How is the packed type written without `Private<exists<#d> S<#d>>` each time: an alias, or a type constructor
   over a brand? Does `Private` need a `Sync` form with an atomic flag, or is that the concurrency design's?

## Decision

**Outcome:** *(pending)*
