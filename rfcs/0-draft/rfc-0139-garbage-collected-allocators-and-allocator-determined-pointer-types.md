---
id: rfc-0139
title: "Garbage-Collected Arenas"
date: '2026-08-24'
status: draft
tracking: 'https://github.com/metel-lang/metel-core/issues/831'
updated: '2026-12-18'
bucket: extended
---

## Summary

A program can keep values in a **garbage-collected arena**. A value in an arena is reached through `Gc<&'g, T>`, a handle
that is `Copy`, has no owner, and needs no `Rc`/`Weak` discipline: cycles are collected. The arena's brand `'g` is opened
by the binding that makes it (RFC-0291), so every type that can hold a handle says which arena it belongs to.

```metel
struct Node<brand 'g> {
    value: i64,
    next: Cell<Option<Gc<&'g, Node<'g>>>>,          // shared mutation: RFC-0281 or RFC-0290 (#2518)
}

fun main() {
    var heap := GcArena::new();                     // GcArena<'heap>
    let ring := heap.root(make_ring(&heap, 1000));       // Root<'heap, Node<'heap>>
    for (let _ in 0..100) {
        step(&var heap, &ring);
        heap.collect();                             // accepted: no live value holds a bare 'heap handle
    }
}

fun make_ring<brand 'g>(heap: &GcArena<'g>, n: i64) -> Gc<&'g, Node<'g>> {
    let first := heap.alloc(Node(value = 0, next = Cell::new(None)));
    var last := first;
    for (let i in 1..n) {
        let node := heap.alloc(Node(value = i, next = Cell::new(None)));
        last.next.set(Some(node));
        last = node;
    }
    last.next.set(Some(first));                     // a cycle: nothing special to write
    first
}
```

The rule that makes this sound without a stack scan:

> **A collection happens only where no live value exposes the arena's brand.** Only a function that receives exclusive
> access to an arena (`&var GcArena<'g>`) can collect, and at every call that passes such access, no other argument and no
> value live after the call may expose `'g`. Handles that must survive a collection are registered as roots
> (`Root<'g, T>`). Allocation takes the arena shared, so it never collects.

Since no handle exists outside the arena's objects and its registered roots when the collector runs, the collector finds
every root without stack maps, can move objects, and needs no write barrier. Cross-arena edges are rejected by the type
of what an arena can hold, so each arena is collected on its own. A destructor of a collected value runs when the value is
swept, under a bound that keeps it from reaching other collected values.

This replaces the 2026-08-24 draft, which made the collector a case of `Alloc` with an allocator-chosen pointer type
`Alloc::Pointer<T>` producing `@a T` or `Gc<T>`. `@a T` and `@s` were refused on 2026-11-20 (metel-core#2116), and that
draft's four soundness blockers (roots, cross-arena edges, finalization, concurrency) each have an answer below. All
syntax is illustrative. Nothing here is accepted or implemented.

---

## Motivation

Some data is a graph: a doubly linked list, a tree with parent links, an observer list, a scene graph, the objects of an
interpreter or a game world. Single ownership cannot express it. `Rc` and `Weak` (RFC-0074) can, but the programmer has to
decide which edges own and which are back edges, and one wrong choice leaks the cycle with nothing to catch it. A tracing
collector decides reachability itself, so the program writes the graph as it is.

The language owner wants garbage collection as a supported feature (2026-12-15), with these properties, taken from the
original goal of this RFC:

1. **Local arenas**, several live at once, each collected on its own ("subset collection").
2. **Manual collection** at a point the program chooses, and collection without a call in each loop where that is wanted.
3. **No ownership bookkeeping** for collected values: a handle is copied freely.
4. **Sound** under the same safety promise as the rest of the language, and provable in the formal model (RFC-0241).

The hard part of every collector in a language with references is finding the roots: every handle held in a local, a
temporary, a register, a closure or a suspended computation at the moment of collection. Mainstream runtimes do it with
compiler-emitted stack maps (Go, the JVM, OCaml) or by scanning the stack conservatively (Boehm). Both need a runtime and
a code generator that Metel does not have, and neither fits the interpreter or the Core evaluator. Brands give Metel a
third way: the type system already knows which values can hold a handle of an arena, so it can rule out live handles at
the points where collection happens.

---

## Proposal

### 1. Arenas and handles

```metel
fun GcArena::new() -> exists<brand 'g> GcArena<'g>;

extend<brand 'g> GcArena<'g> {
    fun alloc<T: Trace<'g>>(&self, value: T) -> Gc<&'g, T>;
    fun root<T: Trace<'g>>(&self, handle: Gc<&'g, T>) -> Root<'g, T>;
    fun collect(&var self);
    fun collect_if_due(&var self);         // collects when allocation since the last collection passes a threshold
}
```

- **The brand comes from the binding.** `var heap := GcArena::new();` opens a fresh brand `'heap` (RFC-0291 section 2). Two
  arenas always have two brands, so a handle of one is never taken for a handle of the other.
- **`Gc<&'g, T>` is `Copy`.** It is one pointer, has no destructor and no count, and is not tracked by the move check.
  Copying it creates no obligation, which is the "relief from ownership tracking" this RFC set out to give.
- **Reading goes through the handle.** `Gc<&'g, T>` dereferences to `T` like a box (RFC-0289 section 2, RFC-0110): `n.value`,
  `n.next.get()`. A reference obtained through a handle carries `'g` in its origin (section 2, "Exposing").
- **Moving out is not possible.** Other handles may reach the same value. A collected value is changed only through the
  shared-mutation types (section 6).
- **`alloc` takes `&self`.** Allocation updates the arena's bookkeeping through interior state, but it never collects:
  a shared borrow of the arena cannot collect, so the program decides where collection happens, and code that only
  builds a graph takes `&GcArena<'g>`.

### 2. Where collection may happen

**Exposing.** A type **exposes** `'g` when a value of it can hold a bare handle of arena `'g` or a reference into it. It is
computed from the type's contents, like an automatic aspect:

- `Gc<&'g, T>` exposes `'g`. A reference whose origin includes a handle of `'g` exposes `'g`, whatever its type: `&n.value`
  is an `&i64` that exposes `'g`.
- `GcArena<'g>` and `Root<'g, T>` do not expose `'g`; nor does any type that does not mention `'g`.
- A struct, enum, record, tuple or array exposes `'g` when one of its fields does, after substitution. So
  `struct World<brand 'g> { heap: GcArena<'g>, player: Root<'g, Player<'g>> }` does not expose `'g`, and a `List<Gc<&'g, T>>`
  does.
- A type parameter, an existential (`Dyn<A>`, RFC-0274) and a function type expose `'g` when what they hide may. A closure
  that captures an exposing value exposes `'g`, and a function type or existential whose interface does not mention `'g`
  cannot hold a `'g` value at all. This is the same rule RFC-0291 needs to keep a brand from leaving its block, and it is
  listed there as an interaction.
- A nominal type from another module whose fields are not visible exposes `'g` if it mentions `'g`, unless it declares
  otherwise.

**Rule.** A call **passes exclusive access** to arena `'g` when one of its arguments is `&var` of, or owns, a value that
contains a `GcArena<'g>`: `&var heap`, `heap` by value, `&var world` for the `World` above, or a closure that captured one
of these. At such a call:

1. no other argument may expose `'g`, because the callee may collect before it uses them, and
2. no value that is live after the call may expose `'g`, counting values whose destructor will still run (drop-liveness).

Only a function that receives exclusive access can call `collect`, so every collection happens inside a chain of calls
that were each checked by this rule. That makes the check hold by induction up the call stack: no frame between the arena's
binding and the collection holds an exposing value that it will use again. No effect annotation is needed; the parameter
type is the annotation.

```metel
fun step<brand 'g>(heap: &var GcArena<'g>, ring: &Root<'g, Node<'g>>) {
    let n := ring.get();                      // Gc<&'g, Node<'g>>
    rotate(&heap, n);                         // fine: a shared borrow of the arena cannot collect
    heap.collect_if_due();                    // fine: `n` is not used after this call
    // println(n.value);                      // would make the call above an error: `n` exposes 'g and is still live
}
```

Liveness is the borrow checker's, so a handle in a local that is not used again does not block a call. The arena and its
roots are reached through values that do not expose `'g`, so a program that keeps its long-lived state in roots can collect
wherever it holds `&var` to the arena.

**This is the borrow rule.** With anchors (RFC-0067, RFC-0122, RFC-0159), the rule needs no checker of its own. The brand
`'g` is an identity and holds no loan; `Gc<&'g, T>` holds a **loan under the brand** (RFC-0067 section 2): a loan of the
`GcArena<'g>` the brand was opened for. An exclusive borrow of a `GcArena<'g>` conflicts with every live loan under `'g`,
and `collect` takes the arena exclusively. A live handle, a reference obtained through one (`&n.value` is a
`Ref<&'g, i64>`), a value that stores either, and a closure or existential that hides one carry `&'g` by RFC-0067's
anchor flow, so "exposes `'g`" is "its anchors include `&'g`". Handles inside the arena's objects are storage the arena
owns, not live loans of it (RFC-0067, section 2, rule 4), which is what lets handles point at each other; `Root` and
`GcArena` carry `'g` without `&` and hold no loan. The rule is stated directly above so that it can be checked before origins exist, under the
second-class references of the first release (B0, #1349), where it is a fact local to each function.

### 3. Roots

A handle that must survive a collection is registered:

```metel
let ring: Root<'heap, Node<'heap>> := heap.root(first);
heap.collect();                       // fine: a Root does not expose 'heap
let first := ring.get();              // Gc<&'heap, Node<'heap>> again
```

- `Root<'g, T>` holds an entry in the arena's root table. It is `Clone` (another entry), not `Copy`, and its destructor
  removes the entry.
- `ring.get()` reads the entry. After a moving collection the entry holds the new address, so roots stay valid when objects
  move.
- A `Root` may be stored anywhere, including in non-collected data and in another arena's objects (section 4). It keeps
  its target alive until it is dropped. Cycles through roots are not collected, which is the one place where the program
  has to think about edges, and it is visible in the types.

### 4. What an arena can hold: `Trace<'g>`

```metel
aspect Trace<brand 'g> {
    fun trace(&self, tracer: &var Tracer<'g>);
}
```

- **Derived.** `Trace<'g>` is derived for structs, enums, records, tuples and arrays whose fields implement it
  (`derives Trace`, or by the same rule as `Copy`, which is open question 2). std implements it for `Gc<&'g, T>` (visits the
  edge), for `Cell`, `Option`, `List`, `Box`, `Root` (no edge: a root is already in the table) and for every type that does
  not expose `'g` (no edges).
- **One arena per edge.** `Gc<&'h, T>: Trace<'g>` only when `'h` is `'g`. An object of arena `'g` cannot hold a bare handle of
  another arena. So no edge enters an arena from outside except through its root table, and collecting `'g` looks at
  `'g`'s objects and roots only. This is the first policy of the earlier draft's section 7 ("reject cross-arena handles"),
  enforced by a bound instead of a check at each store. An edge to another arena is a `Root<'h, T>`.
- **Discardable.** `T: Trace<'g>` needs `T: Discard` (RFC-0089): an unreachable value is dropped without anyone consuming
  it, so a linear value cannot be in an arena.

### 5. Destructors of collected values

A swept value is dropped, and its destructor runs. Two cases:

| The value's type | Its destructor | Rule |
|---|---|---|
| does not expose `'g` (a `String`, a `Box<T>`, a file) | runs when the value is swept | allowed: it cannot reach another collected value |
| exposes `'g` | could read a handle to a value swept in the same cycle | not allowed: `derives Trace` is refused for a type that exposes `'g` and has its own `deinit` |

So a `Node<'g>` holding a `String` frees the string when the node is swept, and a node type cannot have a `deinit` that walks
its neighbours. This is the bound the earlier draft asked for (section 8 there), and it is stated with the brand rather
than with a new aspect.

Sweeping happens inside `collect`, at a point the program chose, so a destructor never runs in the middle of unrelated
code. The order of destructors within one collection is unspecified. A destructor that panics during a collection is
open question 5.

Resources whose release must happen at a known time (a lock, a file that another process waits for) should not be put in a
collected value; that is advice, not a rule, because the destructor still runs and nothing is unsound.

### 6. Changing collected values

A collected value is shared, so it changes only through the shared-mutation types the language chooses (#2518):

- **With RFC-0281 (untracked cells)**, a field is `Cell<T>` or `RefCell<T>`, as in the examples.
- **With RFC-0290 (mutation as an effect)**, the arena's brand can also be the mutation domain: `Cell<'g, T>` and the effect
  `Mutate<'g>`. RFC-0290 section 9 already names this ("domains as arenas").

Neither choice changes the collection rule. Because collection only happens where no handle is live outside the heap, the
first collector needs no write barrier at all. An incremental collector would need one, and both models give it one place
to sit: the cell's write operation (RFC-0281 section 5, or the `Mutate<'g>` handler under RFC-0290).

### 7. Fibers and the whole program

- **An arena stays on its fiber.** A value that exposes `'g` cannot cross to another fiber, as a mutation domain cannot
  (RFC-0290 section 5). `GcArena<'g>` and `Root<'g, T>` are neither `Send` nor `Sync`. Sending a whole arena, with every
  handle inside it, is possible in principle, since nothing outside it points in except roots; that is open question 6.
- **There is no process-wide collected heap.** The earlier draft's `GlobalGc` needed a concurrency contract no one has
  written. A program that wants one heap for everything opens an arena in `main` and passes it down, as RFC-0290 section 6
  does for state that lives for the whole program. Whether that should have a shorter form is open question 3.

### 8. Representation

- `Gc<&'g, T>` is one pointer to an object with a header: a mark bit and the `trace` and drop functions of its type.
- `GcArena<'g>` owns its chunks, its root table and its allocation counter. Dropping the arena drops every value in it, in
  unspecified order, under the destructor rule of section 5, then frees the chunks. The drop is a call that passes the
  arena by value, so section 2's rule applies to it: no exposing value is live when an arena is dropped.
- The first collector is non-moving mark and sweep. Because no handle lives outside the heap and the root table at a
  collection, a moving or compacting collector is allowed by the rules as written; nothing in the language promises that
  an object keeps its address across `collect`.

### 9. In Metel-Core

Core needs one new typing fact and no new runtime primitive beyond allocation: the collection rule of section 2 is a
check over liveness and types at calls that take an arena exclusively. In the formal model (RFC-0241 sections 5.5 to 5.7)
an arena is an invariant over a brand: the arena owns a heap of objects whose edges stay within the brand, exposing values
hold read permissions into that heap, and `&var GcArena<'g>` with no exposing value live is exactly full ownership of it,
which is what reclaiming unreachable objects needs. The proof of the collector is about the arena's own data structure and
is done once.

### 10. Order

1. Brand existentials and opening at `let` (RFC-0291), and the brand-hiding rule of section 2, which RFC-0291
   needs anyway.
2. Decide #2518 (shared mutation), which fixes how section 6 is written.
3. Review this RFC with RFC-0242's anchors (section 2 here is a brand anchor whose invalidation is a collection).
4. Implementation follows the rewrite: a non-moving collector in the Core evaluator first.

---

## Alternatives considered

The design space has two axes: how roots are found, and how unreachable values are reclaimed.

### Finding roots

| Option | How | For | Against |
|---|---|---|---|
| **A. No live handles at collection** (proposed) | The type checker rejects collection where a value exposing the brand is live; survivors are registered `Root`s | No stack maps, no stack scan, no runtime support; works in an interpreter; allows moving; small proof | Collection only at points the program chooses; long computations that hold many handles must root them or split their work |
| **B. Collection between sessions** (Rust's `gc-arena`, used by the `piccolo` Lua VM) | All work happens inside `arena.mutate(|root| ..)`, whose handles cannot leave the closure; collection happens between calls | Same guarantees as A, proven in practice | Every use is inside a closure; the program's state must hang off one root object |
| **C. Counted roots** (Rust's `gc` crate) | A handle outside the heap counts as a root; it is unrooted when stored in a collected value | Handles anywhere, collection anywhere | Handles are `Clone`, not `Copy`; a count on each handle outside the heap; storing must unroot |
| **D. Precise stack maps** (Go, the JVM, OCaml, .NET) | The compiler records which slots hold handles at each safepoint | Collection anywhere, handles `Copy`, unbranded `Gc<T>` | Needs a compiler back end and a runtime; every frame pays; foreign calls and suspended effects complicate it; not available to an interpreter |
| **E. Conservative scanning** (Boehm) | Any word that looks like a pointer is a root | No compiler support | Not precise, cannot move, defeated by hidden pointers; not provable |

A is B without the closure: RFC-0291's binding-opened brands and the liveness the move check already computes do what
`gc-arena`'s higher-ranked lifetime does. A program that prefers B can write it with A's pieces (`with` over a function
that gives the root and collects afterwards). D is the option that makes collection invisible; it stays possible later as
a second kind of arena once a compiled back end exists (open question 7), and A's rules would not change for it.

### Reclaiming

| Option | How | For | Against |
|---|---|---|---|
| **Tracing arenas** (proposed) | Mark from roots, sweep the rest | Collects cycles; handles are `Copy`; subset collection is per arena | Destructors of swept values run at collection, not at last use |
| **Counting with a cycle collector** (Nim's ORC, Python, Swift's ARC without one) | Each handle counts; a trial-deletion pass finds dead cycles | Destruction at last use for acyclic data; no roots problem (counts are the roots); move semantics remove most count updates, as Nim and Perceus (Koka) show | Handles are `Clone`; a count update on each copy; cycle detection still needs `Trace`; this is an extension of `Rc` (RFC-0074), not a separate kind of memory |
| **Regions freed as a whole** (Verona, RFC-0290 section 9) | An arena frees everything at its end, with no collection | Cheapest; no tracing | Garbage inside a long-lived region is never reclaimed |

The cycle collector is a strong complement rather than a competitor: `Rc<T: Trace>` with a cycle collector would give
deterministic destruction plus cycle reclamation for data that is mostly a tree. It belongs to RFC-0074 and is open
question 8. Verona's regions show the three can share one model: a region chooses how its memory is managed, and the brand
marks what belongs to it.

### The earlier draft's `Alloc::Pointer<T>`

Making the collector an allocator whose `@a expr` produces `Gc<T>` needed `@a T`, which was refused, plus generic and
defaulted associated types that RFC-0082 declined. Its tags proved that arenas were distinct but not that one held no
handle into another, which is why its subset collection was blocked. Brands and the `Trace<'g>` bound give both.

---

## Prior art

- **`gc-arena`** (Rust, kyren): branded `Gc<'gc, T>`, `Collect` trait with derive, collection only outside `mutate`,
  `#[collect(no_drop)]` for types whose drop could reach handles. The direct model for sections 1 to 5.
- **`gc`** (Rust, Manishearth): counted roots and `Trace` derive (option C).
- **Go, the JVM, OCaml**: precise collection with stack maps (option D).
- **Nim ORC, CPython, Bacon and Rajan's trial deletion**: counting with cycle collection.
- **Koka's Perceus**: precise counting with reuse, which shows how much counting move semantics can remove.
- **Project Verona**: regions with a memory-management strategy each, entered through one isolated reference.
- **Pony's ORCA**: collection per actor, the model for open question 6.

---

## Interactions

- **RFC-0291.** Brand existentials, opening at `let`, and `with`. The brand-hiding rule of section 2 ("Exposing") is a rule
  RFC-0291 needs for its own brands.
- **RFC-0242.** Anchors: dependents hold loans of their anchor, and a brand is an invariant origin. A collected arena is
  a brand anchor whose invalidation reclaims only unreachable values.
- **RFC-0067, RFC-0122, RFC-0159.** Origins: with them, section 2 is the ordinary borrow rule.
- **RFC-0274.** Existentials and function types must expose the brands they hide (section 2).
- **RFC-0281, RFC-0290 (#2518).** How collected values change (section 6).
- **RFC-0289.** `Box<T>` inside a collected value is dropped when the value is swept; dereferencing works the same way.
- **RFC-0089.** `Trace<'g>` needs `Discard`.
- **RFC-0074.** `Rc` with a cycle collector (open question 8).
- **RFC-0143.** Arenas that are not collected, and raw storage. A collecting arena is one of its typed layers, not a case
  of `Alloc`.
- **RFC-0003.** Arenas do not cross fibers (section 7).
- **B0 (#1349).** Before origins exist, section 2's rule is checked directly; references obtained through a handle are
  then lexical, which keeps it local to a function.

---

## Open questions

1. **Spelling.** `GcArena` and `Gc`, or `Heap` and `Ref`.
2. **Deriving `Trace`.** Automatic like `Copy` for every type whose fields trace, or written (`derives Trace`).
3. **One arena for the whole program.** A shorter form than opening one in `main` and passing it down, shared with RFC-0290
   open question 3.
4. **Collection without a call.** `collect_if_due` still has to be called. A loop could be marked as a collection point,
   or a `with` over the arena could collect when its body returns. Option D removes the call entirely.
5. **Panics in destructors during collection.** Abort, or finish the sweep and then propagate (RFC-0283).
6. **Sending a whole arena** to another fiber, as Verona and Pony do, once nothing outside it holds a bare handle.
7. **A precise, collect-anywhere kind of arena** (option D) for compiled code, with the same handle types.
8. **Cycle collection for `Rc`** (RFC-0074), as a separate RFC.
9. **Weak handles** to collected values (a cache that does not keep its entries alive).

---

## Decision

**Outcome:** *(pending)*
