---
id: rfc-0139
title: "Garbage-Collected Arenas"
date: '2026-08-24'
status: draft
tracking: 'https://github.com/metel-lang/metel-core/issues/831'
updated: '2026-12-21'
bucket: extended
---

> **Redesigned 2026-12-21** (language owner) with RFC-0067's merged anchors. The text of 2026-12-18 let a program collect
> wherever it held `&var` access to the arena, and rejected collection where a value that *exposes* the arena's brand was
> live. "Exposes" was a property computed from a type's contents, the role that RFC-0067 no longer has: an opened anchor
> holds no loans, and every anchor in a live value's type is live. Collection now happens between mutation blocks, as in
> Rust's `gc-arena`: handles exist only inside `with m := heap.mutate();`, and `collect` runs outside it. The earlier
> design is alternative A below.

## Summary

A program can keep values in a **garbage-collected heap**. A value in a heap is reached through `Gc<'g, T>`, a handle that
is `Copy`, has no owner, and needs no `Rc`/`Weak` discipline: cycles are collected. Handles exist only inside a **mutation
block**, which opens a fresh anchor `'g` for its duration; collection happens between blocks, where no handle can exist.

```metel
struct Node<'g> {
    value: i64,
    next: Cell<'g, Option<Gc<'g, Node<'g>>>>,         // RFC-0290's cells, in the heap's domain
}
struct Ring<'g> { head: Cell<'g, Option<Gc<'g, Node<'g>>>> }

fun main() {
    let heap := GcHeap::<Ring>::new(fun<'g>(m: &Mutation<'g>) -> Ring<'g> { Ring(head = Cell::new(None)) });
    {
        with m := heap.mutate();                        // opens 'g for the rest of the block
        make_ring(&m, m.root(), 1000);
    }
    for (let _ in 0..100) {
        {
            with m := heap.mutate();
            step(&m, m.root());
            // heap.collect();                          // error: `heap` is borrowed by `mutate` for the whole block
        }
        heap.collect();                                 // fine: no Gc<'g, _> outlives its block
    }
}

fun make_ring<'g>(m: &Mutation<'g>, ring: &Ring<'g>, n: i64) effects .{ Mutate<'g> } {
    let first := m.alloc(Node(value = 0, next = Cell::new(None)));    // Gc<'g, Node<'g>>
    var last := first;
    for (let i in 1..n) {
        let node := m.alloc(Node(value = i, next = Cell::new(None)));
        last.next.replace(Some(node));
        last = node;
    }
    last.next.replace(Some(first));                     // a cycle: nothing special to write
    ring.head.replace(Some(first));
}
```

The rule that makes this sound without a stack scan:

> **A handle never outlives the mutation block it was made in.** `mutate` borrows the heap for the whole block and opens a
> fresh anchor `'g`, which no value may carry out of the block (RFC-0291's escape rule). `collect` takes the heap
> exclusively, so it cannot run inside a block, and outside every block no handle exists. Long-lived state hangs off the
> heap's **root**, which the heap traces.

Since no handle exists outside the heap's objects when the collector runs, the collector finds every root without stack
maps, can move objects, and needs no write barrier. Cross-heap edges are rejected by the type of what a heap can hold, so
each heap is collected on its own. A destructor of a collected value runs when the value is swept, under a bound that keeps
it from reaching other collected values.

This replaces the 2026-08-24 draft, which made the collector a case of `Alloc` with an allocator-chosen pointer type
`Alloc::Pointer<T>` producing `@a T` or `Gc<T>`, and the 2026-12-18 text, which collected wherever `&var` access was held
(alternative A). All syntax is illustrative. Nothing here is accepted or implemented.

---

## Motivation

Some data is a graph: a doubly linked list, a tree with parent links, an observer list, a scene graph, the objects of an
interpreter or a game world. Single ownership cannot express it. `Rc` and `Weak` (RFC-0074) can, but the programmer has to
decide which edges own and which are back edges, and one wrong choice leaks the cycle with nothing to catch it. A tracing
collector decides reachability itself, so the program writes the graph as it is.

The language owner wants garbage collection as a supported feature (2026-12-15), with these properties, taken from the
original goal of this RFC:

1. **Local heaps**, several live at once, each collected on its own ("subset collection").
2. **Manual collection** at a point the program chooses, and collection without a call in each loop where that is wanted.
3. **No ownership bookkeeping** for collected values: a handle is copied freely.
4. **Sound** under the same safety promise as the rest of the language, and provable in the formal model (RFC-0241).

The hard part of every collector in a language with references is finding the roots: every handle held in a local, a
temporary, a register, a closure or a suspended computation at the moment of collection. Mainstream runtimes do it with
compiler-emitted stack maps (Go, the JVM, OCaml) or by scanning the stack conservatively (Boehm). Both need a runtime and
a code generator that Metel does not have, and neither fits the interpreter or the Core evaluator. An opened anchor gives
Metel a third way, proven by Rust's `gc-arena`: a handle carries the anchor of the block it was made in, the anchor cannot
leave that block, and collection happens outside every block.

---

## Proposal

### 1. Heaps, mutation blocks and handles

```metel
extend<R> GcHeap<R> {                                   // R: the root type, with its anchor left out
    fun new(init: once fun<'g>(&Mutation<'g>) -> R<'g> effects .{ Mutate<'g> }) -> GcHeap<R>;
    fun mutate<T, ..E>(&self, body: once fun<'g>(Mutation<'g>) -> T effects .{ Mutate<'g>, ..E }) -> T effects .{ ..E };
    fun collect(&var self);
    fun collect_if_due(&var self);         // collects when allocation since the last collection passes a threshold
}

extend<'g> Mutation<'g> {
    fun alloc<T: Trace<'g>>(&self, value: T) -> Gc<'g, T>;
    fun root(&self) -> &(self) R<'g>;
}
```

- **The root type leaves its anchor out.** `GcHeap<Ring>` takes `Ring` without its anchor parameter, as RFC-0290 section
  6b, rule 5 writes `Private<Memo>`: the heap stores `exists<'g> Ring<'g>`, and each block sees it at the block's own
  `'g`. No higher-kinded parameter is written.
- **A block is `with m := heap.mutate();`** (RFC-0291 section 4): the rest of the enclosing block is `mutate`'s body. The
  body is generic over `'g`, so every block opens a fresh `'g`, and its result `T` may not mention `'g`, so no handle
  leaves it. `mutate` takes `&self` for the whole call, so `collect(&var self)` inside the block is a borrow conflict.
- **The block is also a mutation domain.** `mutate` handles `Mutate<'g>` for its body, as `domain()` does (RFC-0290
  section 1), so a collected value's fields are RFC-0290 cells, `Cell<'g, T>`, and borrowing their content is
  `&(p in 'g) T` (RFC-0067 section 4).
- **`Gc<'g, T>` is `Copy`.** It is one pointer, has no destructor and no count, and is not tracked by the move check.
  Copying it creates no obligation, which is the "relief from ownership tracking" this RFC set out to give. It holds no
  loan: `'g` is an opened anchor (RFC-0067 section 3), so a live handle blocks nothing inside its block.
- **Reading goes through the handle.** `Gc<'g, T>` dereferences to `T` like a box (RFC-0289 section 2, RFC-0110):
  `n.value`, `n.next.get()`.
- **Moving out is not possible.** Other handles may reach the same value. A collected value is changed only through its
  cells.
- **Allocation never collects.** `alloc` takes the block's `Mutation` shared; collection needs the heap exclusively,
  which no code inside a block has.

### 2. Why collection is safe

Three facts, each a rule the language has already:

1. **No handle outside a block.** A `Gc<'g, T>`, a reference through one, a value that stores either, and a closure or
   existential that hides one mention `'g`, and nothing that mentions `'g` leaves the block that opened it (RFC-0291
   section 2, rule 3; RFC-0274: an existential may hide only an opened anchor, and `mutate`'s result is outside the
   body's binder).
2. **No block during a collection.** `mutate` holds a shared borrow of the heap for the whole body; `collect` needs an
   exclusive one (RFC-0122).
3. **Every object outside the root is reachable only through handles.** So at `collect`, the root is the only root.

No exposure analysis, no stack scan, and no rule of the collector's own: the check is the borrow checker's and the escape
rule's. Under the second-class references of the first release (B0, #1349) it holds as written, since `with` bodies are
the B0 form of a guard.

```metel
fun step<'g>(m: &Mutation<'g>, ring: &Ring<'g>) effects .{ Mutate<'g> } {
    let n := ring.head.get().unwrap();         // Gc<'g, Node<'g>>
    rotate(m, ring, n);
}
```

**What it costs.** A program collects between blocks, not in the middle of one. A long computation that holds many
handles splits its work into blocks and keeps what must survive in the root (or in stashed roots, section 3).

### 3. Roots

The root is the heap's long-lived state: the heap traces it, and every block reaches it through `m.root()`. A handle that
must survive into a later block without hanging off the root is **stashed**:

```metel
extend<'g> Mutation<'g> {
    fun stash<T: Trace<'g>>(&self, handle: Gc<'g, T>) -> Stashed<T>;      // T with its anchor left out
    fun fetch<T>(&self, s: &Stashed<T>) -> Gc<'g, T<'g>>;
}
```

- `Stashed<T>` holds an entry in the heap's root table. It does not mention `'g`, so it may leave the block and be stored
  anywhere. It is `Clone` (another entry), not `Copy`, and its destructor removes the entry.
- `fetch` reads the entry in a later block, at that block's anchor. After a moving collection the entry holds the new
  address, so stashed roots stay valid when objects move.
- A stashed root keeps its target alive until it is dropped. Cycles through stashed roots are not collected, which is the
  one place where the program has to think about edges, and it is visible in the types.
- A `Stashed<T>` names its heap at run time: `fetch` of a root stashed in another heap panics. Open question 9 asks
  whether a heap anchor that outlives the blocks should make this a type error.

### 4. What a heap can hold: `Trace<'g>`

```metel
aspect Trace<'g> {
    fun trace(&self, tracer: &var Tracer<'g>);
}
```

- **Derived.** `Trace<'g>` is derived for structs, enums, records, tuples and arrays whose fields implement it (`derives
  Trace`, or by the same rule as `Copy`, which is open question 2). std implements it for `Gc<'g, T>` (visits the edge),
  for `Cell<'g, T>`, `Option`, `List`, `Box`, `Stashed` (no edge: a stashed root is already in the table) and for every
  type that does not mention `'g` (no edges).
- **One heap per edge.** `Gc<'h, T>: Trace<'g>` only when `'h` is `'g`. An object of heap `'g` cannot hold a handle of
  another heap's block. So no edge enters a heap from outside except through its root table, and collecting a heap looks at
  its own objects and roots only. An edge to another heap is a `Stashed<T>` of that heap.
- **Discardable.** `T: Trace<'g>` needs `T: Discard` (RFC-0089): an unreachable value is dropped without anyone consuming
  it, so a linear value cannot be in a heap.

### 5. Destructors of collected values

A swept value is dropped, and its destructor runs. Two cases:

| The value's type | Its destructor | Rule |
|---|---|---|
| does not mention `'g` (a `String`, a `Box<T>`, a file) | runs when the value is swept | allowed: it cannot reach another collected value |
| mentions `'g` | could read a handle to a value swept in the same cycle | not allowed: `derives Trace` is refused for a type that mentions `'g` and has its own `deinit` |

So a `Node<'g>` holding a `String` frees the string when the node is swept, and a node type cannot have a `deinit` that
walks its neighbours. This is `gc-arena`'s `#[collect(no_drop)]`, stated with the anchor rather than a new aspect.

Sweeping happens inside `collect`, at a point the program chose, so a destructor never runs in the middle of unrelated
code. The order of destructors within one collection is unspecified. A destructor that panics during a collection is
open question 5.

### 6. Changing collected values

Shared mutation is RFC-0290's (metel-core#2518, option A): a block is a mutation domain, a field that changes is a
`Cell<'g, T>`, and writing it performs `Write<'g>`, handled by `mutate`. Because collection only happens where no handle
exists, the first collector needs no write barrier. An incremental collector would need one, and it has one place to sit:
the handler of `Write<'g>` that `mutate` installs.

### 7. Fibers and the whole program

- **A heap stays on its fiber.** `GcHeap<R>` is neither `Send` nor `Sync` in the first version. Sending a whole heap
  between blocks is possible in principle, since no handle exists outside it then; that is open question 6.
- **There is no process-wide collected heap.** A program that wants one heap for everything makes one in `main` and
  passes it down, as RFC-0290 section 6 does for state that lives for the whole program. Whether that should have a
  shorter form is open question 3.

### 8. Representation

- `Gc<'g, T>` is one pointer to an object with a header: a mark bit and the `trace` and drop functions of its type.
- `GcHeap<R>` owns its chunks, its root, its root table and its allocation counter. Dropping the heap drops every value
  in it, in unspecified order, under the destructor rule of section 5, then frees the chunks. Dropping it needs it by
  value, so no block is running.
- The first collector is non-moving mark and sweep. Because no handle exists outside the heap and the root table at a
  collection, a moving or compacting collector is allowed by the rules as written; nothing in the language promises that
  an object keeps its address across `collect`.

### 9. In Metel-Core

Core needs no new typing fact: the rules of section 2 are the escape rule of opened anchors and the borrow rule. In the
formal model (RFC-0241 sections 5.5 to 5.7) a heap is an invariant over its objects; a block holds a shared fraction of it
under a fresh anchor, and `&var GcHeap<R>` with no block running is full ownership of it, which is what reclaiming
unreachable objects needs. The proof of the collector is about the heap's own data structure and is done once.

### 10. Order

1. Opened anchors and `with` (RFC-0067, RFC-0291), and RFC-0290's domains, which a block reuses.
2. Review this RFC with RFC-0242's anchors.
3. Implementation follows the rewrite: a non-moving collector in the Core evaluator first.

---

## Alternatives considered

The design space has two axes: how roots are found, and how unreachable values are reclaimed.

### Finding roots

| Option | How | For | Against |
|---|---|---|---|
| **A. No live exposing value at collection** (the 2026-12-18 text) | Collect wherever `&var` access to the heap is held; reject a call that passes it while a value that *exposes* the brand is live | Collection at any point outside a live handle; no blocks | "Exposes" is a role computed from a type's contents: RFC-0067 dropped it (2026-12-21) as unsound for types on raw pointers without marker fields and as letting private fields decide a public property |
| **B. Collection between blocks** (proposed; Rust's `gc-arena`, used by the `piccolo` Lua VM) | Handles exist inside `with m := heap.mutate();`, whose anchor cannot leave it; collection happens between blocks | No stack maps, no stack scan, no runtime support; works in an interpreter; allows moving; the borrow checker and escape rule do the work | The program's long-lived state hangs off one root or stashed roots; collection only between blocks |
| **C. Counted roots** (Rust's `gc` crate) | A handle outside the heap counts as a root; it is unrooted when stored in a collected value | Handles anywhere, collection anywhere | Handles are `Clone`, not `Copy`; a count on each handle outside the heap; storing must unroot |
| **D. Precise stack maps** (Go, the JVM, OCaml, .NET) | The compiler records which slots hold handles at each safepoint | Collection anywhere, handles `Copy`, unbranded `Gc<T>` | Needs a compiler back end and a runtime; every frame pays; foreign calls and suspended effects complicate it; not available to an interpreter |
| **E. Conservative scanning** (Boehm) | Any word that looks like a pointer is a root | No compiler support | Not precise, cannot move, defeated by hidden pointers; not provable |

B in Metel needs no closure (`with` takes the rest of the block) and no higher-kinded root (the root type leaves its anchor
out, as `Private<Memo>` does). D stays possible later as a second kind of heap once a compiled back end exists (open
question 7).

### Reclaiming

| Option | How | For | Against |
|---|---|---|---|
| **Tracing heaps** (proposed) | Mark from roots, sweep the rest | Collects cycles; handles are `Copy`; subset collection is per heap | Destructors of swept values run at collection, not at last use |
| **Counting with a cycle collector** (Nim's ORC, Python, Swift's ARC without one) | Each handle counts; a trial-deletion pass finds dead cycles | Destruction at last use for acyclic data; no roots problem; move semantics remove most count updates, as Nim and Perceus (Koka) show | Handles are `Clone`; a count update on each copy; cycle detection still needs `Trace`; this is an extension of `Rc` (RFC-0074), not a separate kind of memory |
| **Regions freed as a whole** (Verona, RFC-0290 section 9) | A region frees everything at its end, with no collection | Cheapest; no tracing | Garbage inside a long-lived region is never reclaimed |

The cycle collector is a strong complement rather than a competitor: `Rc<T: Trace>` with a cycle collector would give
deterministic destruction plus cycle reclamation for data that is mostly a tree. It belongs to RFC-0074 and is open
question 8.

### The earlier draft's `Alloc::Pointer<T>`

Making the collector an allocator whose `@a expr` produces `Gc<T>` needed `@a T`, which was refused, plus generic and
defaulted associated types that RFC-0082 declined. Its tags proved that arenas were distinct but not that one held no
handle into another, which is why its subset collection was blocked. Opened anchors and the `Trace<'g>` bound give both.

---

## Prior art

- **`gc-arena`** (Rust, kyren): branded `Gc<'gc, T>`, `Collect` trait with derive, collection only outside `mutate`,
  `DynamicRootSet` for stashed roots, `#[collect(no_drop)]` for types whose drop could reach handles. The direct model for
  this RFC.
- **`gc`** (Rust, Manishearth): counted roots and `Trace` derive (option C).
- **Go, the JVM, OCaml**: precise collection with stack maps (option D).
- **Nim ORC, CPython, Bacon and Rajan's trial deletion**: counting with cycle collection.
- **Koka's Perceus**: precise counting with reuse, which shows how much counting move semantics can remove.
- **Project Verona**: regions with a memory-management strategy each, entered through one isolated reference.
- **Pony's ORCA**: collection per actor, the model for open question 6.

---

## Interactions

- **RFC-0067.** Handles carry an opened anchor, which holds no loans (its section 3); cell content is `p in 'g`.
- **RFC-0291.** `with` and the escape rule of opened anchors.
- **RFC-0290.** A mutation block is a domain: cells and `Mutate<'g>` (section 6); the root type leaves its anchor out as
  `Private<Memo>` does (its section 6b, rule 5).
- **RFC-0242.** Anchors: a heap's dependents are confined to a block rather than holding loans.
- **RFC-0122, RFC-0159.** Borrowing of the heap by `mutate` and `collect`.
- **RFC-0274.** Existentials may hide only opened anchors; the heap's stored root is one.
- **RFC-0289.** `Box<T>` inside a collected value is dropped when the value is swept; dereferencing works the same way.
- **RFC-0089.** `Trace<'g>` needs `Discard`.
- **RFC-0074.** `Rc` with a cycle collector (open question 8).
- **RFC-0143.** Arenas that are not collected, and raw storage. A collecting heap is one of its typed layers, not a case
  of `Alloc`.
- **RFC-0003.** Heaps do not cross fibers (section 7).

---

## Open questions

1. **Spelling.** `GcHeap`, `Gc` and `mutate`, or `GcArena`, `Ref` and `enter`.
2. **Deriving `Trace`.** Automatic like `Copy` for every type whose fields trace, or written (`derives Trace`).
3. **One heap for the whole program.** A shorter form than making one in `main` and passing it down, shared with RFC-0290
   open question 3.
4. **Collection without a call.** `collect_if_due` still has to be called. A `mutate_then_collect` that collects when its
   block ends, or a loop marked as a collection point. Option D removes the call entirely.
5. **Panics in destructors during collection.** Abort, or finish the sweep and then propagate (RFC-0283).
6. **Sending a whole heap** to another fiber between blocks, as Verona and Pony do.
7. **A precise, collect-anywhere kind of heap** (option D) for compiled code, with the same handle types.
8. **Cycle collection for `Rc`** (RFC-0074), as a separate RFC.
9. **Stashed roots of another heap.** Whether `Stashed<T>` should carry an anchor of its heap that outlives the blocks,
   so that fetching it from another heap is a type error rather than a panic.
10. **Weak handles** to collected values (a cache that does not keep its entries alive).

---

## Decision

**Outcome:** *(pending)*
