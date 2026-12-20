---
id: rfc-0290
title: "Shared Mutation as an Effect"
date: '2026-12-14'
status: under-review
bucket: core
updated: '2026-12-20'
tracking: 'https://github.com/metel-lang/metel-core/issues/2518'
---

> **Status — under review (2026-12-15).** scheduled into v0.18.0 (gap analysis, language owner 2026-12-15). Section 6a
> (private domains) added 2026-12-19; brands respelled `#d` (RFC-0291). The same day: reading split from writing
> (sections 2 and 3), and the shorter forms of section 6b; brand distinctness for negative bounds (section 3); stored callbacks (section 6c). On 2026-12-20: domains opened with
> RFC-0291's `with d := domain();`, borrows of a cell's content returned as loans under the domain's brand (section 3,
> RFC-0067), and views of a private domain (section 6a).

## Summary

A value that is shared and still changes lives in a **mutation domain**. A domain is named by a generative brand `#d`
(RFC-0076). Its cells have the type `Cell<#d, T>`. Reading or writing a cell is an operation of the effect `Mutate<#d>`,
so it appears in the effect row of every function that does it (RFC-0245). `with d := domain();` (RFC-0291) opens the
brand, gives its owner `d`, handles the effect for the rest of the block, and keeps every cell of `#d` inside it.

```metel
struct Button<#d> { label: String, clicks: Cell<#d, i64> }

fun press<#d>(b: &Button<#d>) effects .{ .m: Mutate<#d> } {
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
fun domain<R, ..E>(body: once fun<#d>(Domain<#d>): R effects .{ Mutate<#d>, ..E }) -> R effects .{ ..E };

with d := domain();
// #d is a fresh brand, distinct from every other (RFC-0076 freshness and rigidity)
// the rest of the block may perform Mutate<#d>; domain handles it
```

- A domain is opened by the library function `domain`, written with RFC-0291's `with`: the rest of the block is the body,
  it may perform `Mutate<#d>`, and the row of the call does not contain it. There is no `domain` block of its own.
- **`d: Domain<#d>` is the domain's owner.** A loan under `#d` (RFC-0067, "Loans under a brand") is a loan of `d`, and
  reading and writing cells of `#d` are uses of it (section 3). `Domain<#d>` holds no data and is never copied.
- The brand cannot escape. The body's result may not mention `#d`, so no cell of the domain leaves it. This is the
  rigidity and escape rule of RFC-0076, applied to the result type.
- A function may take a domain as a brand parameter, `fun press<#d>(..)`, and declare `Mutate<#d>` in its row. A
  caller with that effect in scope satisfies it.
- Domains nest. An inner domain's cells and an outer domain's cells have different brands and are never confused.

The word "region" is avoided: RFC-0159 uses it for lifetimes.

### 2. Cells and the effect

```metel
effect Read<#d> {
    fun get<T: Copy>(cell: &Cell<#d, T>) -> T;
}
effect Write<#d> {
    fun new<T>(value: T) -> Cell<#d, T>;
    fun replace<T>(cell: &Cell<#d, T>, value: T) -> T;
}
// Mutate<#d> is both: the row entries Read<#d> and Write<#d>, which most signatures write
```

- **Reading and writing are two effects.** A `get` is a load of a `Copy` value: it runs no code of the program and gives
  out no reference. A `replace` or `set` changes a cell and can drop a value, whose destructor runs code. Section 3 uses
  the difference. `new` is a write: it changes nothing that exists, but keeping it with writes is the conservative
  choice (open question 10).

- **Operations return once.** Each is classified `fun` (RFC-0245 section 6): it never captures a continuation. The
  handler of `domain` is native, so a `get` is a load and a `replace` a store. The cost is in checking, not at run time.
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

Reading a whole `T` needs `T: Copy`. A larger value is borrowed, and the borrow is a reference with a loan under the
domain's brand (RFC-0067, "Loans under a brand"):

```metel
extend<#d, T> Cell<#d, T> {
    fun borrow(&self) -> Ref<&(self, #d), T> effects .{ Read<#d> };
    fun borrow_var(&self) -> RefVar<&(self, #d), T> effects .{ Mutate<#d> };
}
```

The loan of `self` keeps the cell where it is. The loan under `#d` is a loan of the domain's owner (section 1), and
RFC-0067's rule 6 makes the effects over a brand uses of its owner: an operation of `Write<#d>`, or a call whose row has
it, is an exclusive use; one of `Read<#d>` is a shared use. So the borrow checker, with its non-lexical extents, rejects:

- a write to any cell of `#d` while a `Ref` from `borrow` is live;
- a read or a write of any cell of `#d` while a `RefVar` from `borrow_var` is live.

A `RefVar` anchored to `&(self, #d)` is exclusive through the loan under `#d`, which `borrow_var` takes exclusively; the
loan of `self` is shared. A borrow can be returned, and chained:

```metel
struct Inventory<#d> { items: Cell<#d, List<Item>> }

extend<#d> Inventory<#d> {
    fun items(&self) -> Ref<&(self, #d), List<Item>> effects .{ Read<#d> } { self.items.borrow() }
}

fun report(inv: &Inventory) effects .{ Mutate<#inv> } {
    let n := inv.items().iter().filter(|i| i.qty > 0).count();
    let it := inv.items();
    inv.items.set(List::new());          // error: a write to #inv while `it` is live
    print(it.len());
}
```

**The whole domain.** A live borrow blocks writes to every cell of the domain, not only its own, because writing another
cell can drop the value that owns the borrowed one:

```metel
let it := inv.items();
holder.set(None);        // holder: Cell<#d, Option<Rc<Inventory<#d>>>> may hold the last Rc to inv
```

Rust's `Ref` blocks only its own `RefCell`, and accepts this program until the two borrows overlap at run time. Here
code that holds a borrow of one cell while it writes another reorders the two, uses two domains, or keeps one of them in
a private domain (section 6a).

**Lending is a borrow.** `with` and `with_var` lend the content to a closure, and follow from the borrows:

```metel
extend<#d, T> Cell<#d, T> {
    fun with<R, ..E>(&self, f: fun(&T): R effects .{ ..E }) -> R
        effects .{ Read<#d>, ..E }  where E lacks Write<#d>
    { let v := self.borrow(); f(&v) }
    fun with_var<R, ..E>(&self, f: fun(&var T): R effects .{ ..E }) -> R
        effects .{ Mutate<#d>, ..E }  where E lacks Read<#d>, E lacks Write<#d>
    { let v := self.borrow_var(); f(&var v) }
}
```

Calling `f` while `v` is live is a use of `#d` as far as `f`'s row says, and `f`'s row is abstract, so the call needs the
negative bound. The bound is not a rule of its own: it is what rule 6 asks of any call made while a loan under `#d` is
live. While the content is lent shared, the closure may read any cell of the domain, the lent one included, and may write
none. While it is lent exclusively, the closure may do neither. So the content cannot be changed or removed under the
borrow, and an exclusive borrow is not observed. This is checked when the program is compiled: there is no count at run
time and no panic, which is what `RefCell` needs both for.

**Why reads are safe during a shared lend.** A read copies a `Copy` value out of a cell: it runs no code of the program, so
nothing can reach the lent content through a destructor or a callback, and it gives out no reference, so nothing can
keep a view of another cell past the lend. A reference into the lent content cannot have been stored in another cell,
because storing it is a write and the lend excludes writes. Writes stay excluded because `set` drops the old value, and
the destructor of that value may reach the lent content.

The exclusion still covers the whole domain for writes. Code that has to change one cell while it lends another uses two
domains, or two private domains (section 6a). The `where E lacks ..` form is a negative row bound (RFC-0245 section 1
allows negative entries in bounds).

**Brand distinctness.** A negative bound must hold for every brand a caller can supply, and two brand parameters can be
given the same brand:

```metel
fun g<#d, #e>(a: &Cell<#d, String>, b: &Cell<#e, String>) effects .{ Mutate<#d>, Mutate<#e> } {
    a.with(|s| { b.set("x"); s.len() })     // rejected: #e may be #d
}

fun h() {
    with x := domain();
    let c := Cell::new("hello");
    g(&c, &c);                               // if it were accepted: set drops the String that s points to
}
```

So `E lacks Write<#d>` holds against an entry `Write<#e>` only when `#d` and `#e` are known to be distinct:

1. **Opened brands are distinct** from each other and from every brand parameter in scope: a brand opened by `domain`
   (section 1), by entering a private domain (section 6a), by a `let` (RFC-0291) or by opening an existential (RFC-0274) is
   fresh.
2. **A declared bound** `where #d != #e` makes two brand parameters distinct inside the function, and a caller must
   prove it at each call, by rule 1 or by a bound of its own. A call `g(&c, &c)` with one brand for both fails the bound.
3. **Otherwise two brands may be equal,** and an entry over one counts against a negative bound over the other.

Brands are erased and code generic over a brand is compiled once (RFC-0274 section 1), so distinctness is decided at the
signature, never at instantiation. Brands left out of parameters (section 6b, rule 1) are fresh parameters, not opened
brands: they may be equal, and a function that lends one while writing another declares the bound in full.

**Destructors.** A lend excludes the writes that a destructor run inside it would perform only if destructor effects are
in the closure's row. RFC-0245 section 10 leaves the per-type destruction-effect summary to metel-core#1674, and until it
exists rows cover explicit calls only. Until then no drop may happen while a loan under `#d` is live unless the value's
destructor is known to perform no `Write<#d>`: in a closure passed to `with` or `with_var`, or in code that holds a borrow.

There is no guard object, so nothing here stores a reference, and it works under B0.

### 4. What `&T` promises

| In a computation whose row | Two reads through `&T` | A checked refinement | An opened existential | A map key's hash |
|---|---|---|---|---|
| lacks `Write<#d>` for every `#d` reachable | equal | still holds | keeps its type | unchanged |
| has `Write<#d>` | may differ for places in cells of `#d` | must be checked again after an operation of `#d` | must not be opened from a cell of `#d` | the author's responsibility, as in RFC-0281 |

Since a cell can only be read through the effect, a computation without it cannot observe a change, and no marker
(RFC-0281's `Frozen`) is needed. The row already carries the information, at the precision of a domain.

Comptime evaluation (RFC-0132) has no domain from outside, so a comptime value never contains a live cell.

### 5. Fibers

A domain belongs to the fiber that runs its body. Its brand cannot cross to another fiber, because sending a value that
mentions `#d` would let the domain escape its body. So cells cause no data races, by the rule of section 1 and with no
`Sync` reasoning. Sharing across fibers is a different effect, handled by a lock or a channel (RFC-0003), and is outside this
RFC.

### 6. State that lives for the whole program

Long-lived state, such as a GUI or objects that the Godot engine calls back into, lives in a domain opened in `main`:

```metel
fun main() {
    with app := domain();
    let ui := Ui::<#app>::new();
    run_event_loop(&ui);                      // effects .{ Mutate<#app>, .. }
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
not outlive the body that opened `#d`.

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

**Views.** A private domain's brand is opened inside `enter` and cannot leave it, so a borrow of its content cannot be
returned by section 3. A view is the form that can, checked at run time:

```metel
extend<S> Private<S> {
    fun view<R>(&self, f: once fun<#d>(&S<#d>) -> Ref<&#d, R>) -> View<&self, R>;   // R may not mention #d
}

extend Parser {
    fun table(&self) -> View<&self, Map<u32, Ast>> { self.memo.view(|m| m.table.borrow()) }
}
```

6. **A view counts readers.** `view` turns the flag of rule 2 into a count of live views. Another `view` is allowed; an
   `enter` while a view is live panics, and `try_enter` returns `Busy`. Dropping the `View` releases it.
7. **Inside `view` only reads happen.** `f` runs with `Read<#d>` handled and `Write<#d>` absent, so the content it
   borrows is not changed while the domain is open, and once it closes nothing can write until the count is zero.
8. **A forgotten view is safe.** It leaves the private domain busy for good, as a leaked `Ref` leaves a `RefCell`.

This is `RefCell`'s model, at the level of a private domain, which is already the form checked at run time.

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

### 6b. Writing it short

Five rules keep brands and rows out of most code. Each reuses a rule the language has for something else.

1. **A brand left out of a parameter's type is fresh and named after the parameter**, as an anchor left out of a parameter
   is fresh (RFC-0067 section 4, rule 2) and a brand opened at a `let` is named after its binding (RFC-0291):

   ```metel
   fun press(b: &Button) effects .{ Mutate<#b> } { b.clicks.set(b.clicks.get() + 1); }
   // is fun press<#d>(b: &Button<#d>) effects .{ Mutate<#d> }
   ```

   A brand is written where two values must share a domain (`fun link<#d>(a: &Node<#d>, b: &Node<#d>)`) and in type
   declarations. A type with two brand parameters names neither after the parameter; they are written. A brand left out
   of a result is the brand of the one parameter that has one, and an error otherwise. A brand left out of a field is an
   error, except in `Private`'s argument (rule 5).
2. **Private functions infer their rows** (RFC-0245, rule 4): a function that is not `pub` and has no `effects` clause
   gets `Mutate<#b>` from its body. A `pub` function states it, so an API says what it changes.
3. **A function parameter with no row passes its row on** (RFC-0245, rule 4b): `fun for_each<T>(list: &List<T>, f:
   fun(&T))` performs whatever `f` performs. std's combinators carry no `..E`, and a stateful closure passes through
   them.
4. **Row entries are told apart by their brand** (RFC-0245, rule 9): `effects .{ Mutate<#a>, Mutate<#b> }` needs no role
   labels when `#a` and `#b` are distinct by section 3's rules; two brand parameters without `where #a != #b` take one
   entry, `Mutate<#a>`, and a second entry over a brand that may be equal is an error.
5. **A brand left out of `Private`'s argument is packed:** `Private<Memo>` is `Private<exists<#d> Memo<#d>>` (section 6a).
   `Private` takes a type that is missing its brand, the one place where a type constructor over a brand is an argument.

A cell of a struct is also reached field by field without a closure: `&Cell<#d, Point>` projects to `&Cell<#d, i64>` for
the field `x`, so `b.pos.x.get()` reads one coordinate. This is RFC-0242's `Project` (section 1a) for cells. It is offered
for structs and not for enums, whose variant can change under the view.

The examples of this RFC, written short:

```metel
struct Button<#d> { label: String, clicks: Cell<#d, i64> }

fun press(b: &Button) effects .{ Mutate<#b> } { b.clicks.set(b.clicks.get() + 1); }

fun notify(s: &Subject) effects .{ Mutate<#s> } {
    s.listeners.with(|ls| for (l in ls) { l(s) })     // listeners may read cells of #s; one that writes is an error
}

fun press_all(buttons: &List<Button<#d>>) { buttons.for_each(press) }   // private: row inferred; for_each passes it on

struct Parser { memo: Private<Memo> }
```

What remains visible is what this RFC exists to show: a `pub` signature that changes shared state says so, and a type that
holds cells of a domain has its brand.

### 6c. Stored callbacks

A callback stored in a field keeps its effects: RFC-0245 rule 6 never erases an effect by storing a closure, and rule 4a
never implies an operation. So a closure that changes a cell does not fit a field typed `Box<dyn fun()>`:

```metel
struct Button { on_click: Box<dyn fun()> }
let b := Button(on_click = Box::new(|| counter.set(counter.get() + 1)));   // error: Mutate<#app> cannot be dropped
```

Rust accepts this because it does not track the change. Here the effect is kept in one of three places.

**1. In the type: a row parameter.** The general rule. The declaration writes it, as a type that stores a reference
declares `<&a>` (RFC-0067) and a type that holds cells declares `<#d>`:

```metel
struct Button<..E> { label: String, on_click: Box<dyn fun() effects .{ ..E }> }

fun click(b: &Button) effects .{ ..b } { (b.on_click)(); }   // pub: the button's row, named after the parameter
fun label(b: &Button) -> String { b.label.clone() }          // performs nothing; ..b is not in its row
```

- A row argument left out of a parameter's type is a fresh row parameter named after the parameter (RFC-0245 rule 4c),
  as a left-out brand is (section 6b, rule 1). It is in the function's row only where it is written, or inferred for a
  function that is not `pub`; a function that only reads the label does not perform the button's effects.
- Buttons with different rows share a list by widening: rows coerce upward (`E ⊆ F`, RFC-0245 section 3), so a button with
  the empty row is a `Button<.{ Mutate<#app> }>`.
- A `Button<.{ Mutate<#app> }>` mentions `#app` and cannot leave its domain (section 1).
- Calling a stored callback while a cell is lent needs the row to lack the domain's writes, and an abstract row is not
  known to: `s.listeners.with(|ls| ls.each(|l| (l.on_click)()))` needs `where ..l lacks Write<#s>` or a concrete row. It
  is the fact that brand distinctness (section 3) asks for, and it cannot be inferred inside a generic signature.

**2. In a parameter: the callback is given its state.** A pattern, with no rule of its own:

```metel
struct Button<S> { label: String, on_click: Box<dyn fun(&var S)> }

fun dispatch<S>(state: &var S, b: &Button<S>) { (b.on_click)(state); }
```

The event loop owns the state and lends it exclusively to each callback. There is no cell and no effect, everything is
checked when the program is compiled, and nothing fails at run time. A callback reaches only the state it is given;
reaching across a tree of widgets goes through the state type. Druid and Xilem pass state this way; Elm's messages
(`on_click: fun(): Msg`, state updated in one place) are a variant.

**3. In the captured value: the callback enters a private domain.** Also a pattern:

```metel
let counter := Rc::new(Private::<Counter>::new(..));
let b := Button(on_click = Box::new(move || counter.enter(|c| c.n.set(c.n.get() + 1))));   // row: empty
```

`enter` handles `Mutate<#d>` inside (section 6a), so the closure's row is empty and it fits a field with no row. A
callback that fires another callback entering the same private domain fails at run time, as a Rust program with
`Rc<RefCell<..>>` does on every overlapping borrow and not only on re-entry. Godot's Rust bindings take this shape (a
`Gd<T>` with `bind` and `bind_mut` checked at run time, re-entrant signal handlers being a known source of panics); whether
Metel's Godot integration can is open question 6.

| Use | Form | Fails at run time |
|---|---|---|
| A library type that runs a callback it is given (an event bus, a timer) | 1, `Bus<..E>` | never |
| A tree of widgets over one application state | 2, `Widget<S>` with `fun(&var S)` | never |
| State of one object reached by engine callbacks or signals | 3, a captured or owned `Private` | on re-entry of one object |
| A callback stored in one domain's data structure | 1 with the domain in the row, `Node<#d, .{ Mutate<#d> }>` | never |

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

This RFC takes the third as the surface, and lets the implementation take the first: the handler of `domain` can be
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
- **RFC-0067.** Loans under a brand, and its rule 6 (effects over a brand are uses of its owner), make borrows of a cell's
  content returnable (section 3).
- **RFC-0291.** `with d := domain();` opens a domain and gives its owner (section 1).
- **RFC-0076.** Brands and escape; the distinctness bound `#d != #e` (section 3) is a brand bound and may
  belong there.
- **RFC-0245.** Rows, operation entries, negative bounds; rule 4 (inferred rows of private functions), rule 4b (a
  function parameter's left-out row), rule 4c (a type's left-out row argument, section 6c), rule 6 (no erasure, section
  6c) and rule 9 with entries told apart by their brand (section 6b).
- **RFC-0242.** `Project` gives field views of cells (section 6b).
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
2. ~~Is `domain #d { }` a new block, or a `brand #d { }` block with a handler installed by a library function?~~
   Answered 2026-12-20: neither. `domain` is a library function written with RFC-0291's `with d := domain();`, and `d` is
   the owner of loans under `#d` (section 1).
3. Does a program-wide domain get a short form, and does `main` open one?
4. How do mutable statics (RFC-0145) and `Lazy<T>` (RFC-0199) fit: a program-wide domain, or their own effects? Section
   6a proposes private domains for both.
5. Do context parameters (RFC-0113) and second-class capability handlers become one mechanism (section 8)?
6. Can the Godot integration live with `Mutate<#app>` on every callback, or does it need a different boundary? Section
   6a offers one private domain per engine object, and section 6c stores engine callbacks in the forms it allows.
7. Is the whole-domain exclusion of section 3 fine-grained enough, or are sub-domains needed? Section 6a's private
   domains give one exclusion per value.
8. Can brand parameters on stateful types be inferred where they are not written, as RFC-0076's brand inference suggests? Section
   6b rule 1 proposes it for parameters and results, not fields.
9. **Private domains.** Is a failed re-entry a panic by default, with `try_enter` beside it, or must every entry handle
   `Busy`? How is the packed type written without `Private<exists<#d> S<#d>>` each time: an alias, or a type constructor
   over a brand? Does `Private` need a `Sync` form with an atomic flag, or is that the concurrency design's?
10. **Reading and writing.** Is `new` a write, or a third effect a shared lend allows? Is `Read<#d>` worth naming in
   signatures, or only in the bounds of `with`, with `Mutate<#d>` written everywhere else?
11. **Brand distinctness.** Is `where #d != #e` the spelling, and does it belong to RFC-0076 as a brand bound in general?
   Is a type with two brand parameters given a distinctness bound in its declaration, or only in functions?
12. **Stored callbacks.** Is a row argument left out of a result's type an error, the empty row, or the row of the one
   parameter that has one (as RFC-0067 elides a result's anchor)? Does form 2 need std support, such as a widget aspect
   over a state type?
13. **Returned borrows.** Can a live borrow block only the writes that could reach its cell, instead of the whole domain
   (section 3), where a write's target and its destructor provably cannot reach the owner? Is a `RefVar` whose exclusivity
   comes from a loan under a brand, beside a shared loan of `self`, the right reading of `&(self, #d)`, or does it need an
   anchor form of its own?

## Decision

**Outcome:** *(pending)*
