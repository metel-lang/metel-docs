---
id: rfc-0143
title: "Allocator Storage Resources and Custody-Aware Typed Allocation"
date: '2026-08-26'
updated: '2026-12-15'
status: draft
tracking: 'https://github.com/metel-lang/metel-core/issues/850'
bucket: extended
---

> **Proposed replacement, 2026-11-18.** This text replaces the previous design of RFC-0143 under the **same RFC number**. The replacement is a proposal for review, not a claim that the existing accepted allocator RFCs have already been superseded or that any new syntax has been implemented. In particular, the change from allocator-selected `T@a` handles to storage-resource allocation is deliberate, not a mechanical rewrite.
>
> **Compatibility with RFC-0242.** This RFC assumes the *proposed revised* RFC-0242 ownership/custody/access model: target-bound access witnesses, storage validity domains, first-class custodians, and checked revocation. The GitHub version of RFC-0242 may still contain its older exploratory text; the two replacements must be reviewed together. RFC-0241 is the proposed formal validation vehicle.
>
> **Syntax convention.** Ordinary examples follow Metel 0.16.0 `develop` conventions where possible: `fun`, `struct`, `extend`, `&T`, `&var T`, `let`/`var ... :=`, and assignment with `=`. Storage parameters `@s`, brands `'b`, explicit borrow regions `&r`, `depends valid(@s)`, `revokes @s`, `unsafe aspect`, and the library APIs here are **proposed extensions**. Comments labeled *schematic* describe semantic contracts, not compiler-accepted declarations. The planned `[T]` unsized payload and `&[T]` / `&var [T]` views are likewise proposed changes to current collection semantics.

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Direction for the rewrite (language owner, 2026-12-15).** Typed owners in an allocator are one `Box<T, A>`, not a
> family of handle types: the `ArenaBox`, `Unique<T, A::Block, @s>` and `alloc_box` forms below are superseded, as is
> `@s` itself (metel-core#2116; brands and origins, RFC-0159). The rewrite specifies, as its section 9.4 (moved from RFC-0289 section 10.1) sets out:
> the allocator type `A` carries any brand and origin (`ArenaRef<'b>`); allocation (`Alloc`) is separate from freeing
> (`Dealloc`), and a box stores only the free capability, zero-sized for the global heap and arenas; an elided `A` in a
> parameter means any allocator (RFC-0293); the constructing allocator is resolved from scope, decided with effects; and
> allocation failure is handled where the allocator is installed, with no `try_` forms. Sections 7 (custody and
> revocation), 8 (allocator families) and 6 (runtime-sized buffers) carry over in substance.

## Summary

An **allocator** provides *storage*, not an initialized value and not a universal kind of owning or shared pointer. This RFC replaces the allocator-selected-handle foundation with three composable layers:

1. **`Alloc<@s>`:** a trusted storage-acquisition interface tied to an instance-level storage identity `@s`.
2. **`RawStorage<@s>`:** an affine, provenance-preserving resource representing a particular allocation of uninitialized storage, including the authority and protocol needed to retire or release it.
3. **Typed ownership layers:** library-defined `Unique`, `Box`, `ArenaBox`, `OwnedBuffer`, `Rc`, and other abstractions that initialize and own or retain particular objects using the raw storage substrate where appropriate.

Storage validity, object liveness, location stability, and access permission remain **distinct** as defined by RFC-0242. A storage identity `@s` names a rigid domain and can appear in validity dependencies; it is not a borrow, a pointer, an allocator value, or exclusive access authority. Borrow regions `&r` govern access duration; brands `'b` identify generative authority domains.

The baseline `Alloc` contract promises **non-invalidating allocation**: acquiring another block cannot invalidate an already live block or relocate a live object. An allocator that cannot uphold this contract may expose a different, specialized interface, but must not implement `Alloc` dishonestly. An optional reallocation facility can be defined separately; it requires exclusive ownership of the affected block and preserves object/initialization obligations.

This RFC defines the *semantic interface*, an initial proposed surface, and soundness requirements. It does **not** settle the low-level unsafe syntax, owning-existential capsules, a general dynamic-layout language, or moving-GC implementation details. It does specify enough raw runtime-sized allocation capability to address the missing buffer primitive identified by RFC-0133.

The key rule is:

> **Allocation grants control of storage, not ownership of an initialized `T`.** Creating `T` in that storage, moving it, destroying it, sharing it, and accessing it are separately checked operations.

---

## Motivation

### 1. The old allocator interface conflates responsibilities

RFC-0063 introduced allocation-tagged `@a T` and `@a expr`. RFC-0143 revised this to `T@a` and `place a expr`, where the allocator selects the resulting handle family. This accounts for the fact that GC and ordinary unique ownership have different pointer semantics, but still makes a single allocation operation responsible for allocator choice, storage identity, object construction, and ownership policy.

In the revised RFC-0242 model, these responsibilities can be separated. The same heap storage facility can support a unique `Box<T>` or a reference-counted `Rc<T>`. An arena can return an affine per-allocation owner even though the arena—not the owner—eventually reclaims its backing chunks. A GC heap can provide traced handles without pretending they are ordinary affine storage blocks.

### 2. A raw pointer is too weak an allocation result

A traditional `allocate(layout) -> RawPtr` API leaves independently important facts outside the type system: which allocator created the block, who may free it, whether it is already initialized, whether two returned blocks overlap, and whether a later allocation could relocate it.

RFC-0242 already provides machinery for representing such authority. The allocation result should be a **resource**, not an unrestricted integer address or freely forged pointer. Unsafe implementations establish its invariants; safe code may transfer the resource into higher-level ownership types.

### 3. An allocator may outlive individual objects

An arena can own backing memory while an `ArenaBox<T, @s>` owns one initialized object inside that memory. Destruction of the object need not return bytes to the arena immediately. Conversely, reclamation of arena memory must not run before live dependent objects and direct references are safely discharged.

A single shared storage dependency must not act like an exclusive loan of the whole arena: new allocations and simultaneous exclusive borrows of distinct objects must remain possible.

### 4. Runtime-sized buffers are a foundational need

RFC-0133 documents that neither `[T; N]` (compile-time fixed size) nor the existing borrowed `[T]` view can provide the storage for a Metel-authored growable `List<T>`. An allocator must support allocating a checked runtime size and alignment. The higher-level buffer tracks how many elements are actually initialized.

---

## 1. Scope, decisions, and non-goals

This RFC proposes the following decisions:

- An allocation interface operates on **raw blocks** identified by storage domain `@s`.
- Its result is an **affine, provenance-preserving `RawStorage` resource**, never an ordinary `T` and never a freely copyable raw pointer.
- New allocations are non-invalidating for all live blocks and objects reachable from them.
- A block carries a usable **reclamation/retirement capability**, even when physical release is deferred.
- Safe typed construction and initialization are built above the raw interface.
- Object destruction and storage release are distinct obligations.
- Resizing is an optional capability, not an obligation of `Alloc`.
- An allocator does not select a universal owning-pointer family; high-level allocating APIs may select handles independently.
- `@s` denotes storage identity in generics and validity contracts; **`T@a` is not the foundational allocation type**.

Non-goals for this replacement include: a mandatory `place` keyword; complete generic associated-type machinery for arbitrary typed placement; a composable dynamic-layout definition language; general user-defined unsized types; a particular GC tracing/root-discovery algorithm; full ABI or calling-convention guarantees; and automatic support for self-referential owning structs without an appropriate custody-capsule mechanism.

The proposed base interface is intentionally about **stable allocated storage**. A moving collector or another manager with different guarantees need not implement it for its movable objects.

---

## 2. Storage identities, lifetimes, and brands

### 2.1 Three different roles

| Notation | Meaning | Primary rule |
| --- | --- | --- |
| `@s` | Rigid storage/resource identity | Storage-dependent values require `valid(@s)` |
| `&r` | Borrow duration / access relationship | Loans may be shortened and must not conflict |
| `'b` | Rigid generative authority brand | Brand equality does not itself establish access or liveness |

A storage identity names the *resource domain*, not an individual object within it. Two blocks allocated in `@s` may be disjoint, but the fact that they share `@s` alone does not prove disjointness; the allocation contract does.

This proposal uses `@s` in generic positions (e.g. `BumpArena<@s>`, `ArenaBox<T, @s>`), without the older `<storage s>` spelling. Brand parameters are consistently `<'b>` / `Token<'b>`, never `<brand 'b>`.

### 2.2 Introduction and generativity

A new independent arena may introduce a fresh storage identity. An inferred identity is not just the allocator's *type*: two instances of `BumpArena` can have distinct `@s` values despite identical runtime types.

```text
// Proposed generative API; storage binders are inferred.
BumpArena::scoped(|arena| {
    var arena := arena;
    let a := arena.alloc_box(10)?;
    use_value(&a);
});
```

The scoped constructor introduces a fresh identity whose dependent values cannot escape unless a sound owning existential/custody package transfers the underlying storage resource with them. A storage identity is erased at runtime when its representation is not otherwise required.

### 2.3 Storage validity is not an access loan

```text
struct ArenaBox<T, @s>
    depends valid(@s)
{
    allocation: OwnedAllocation<T, @s>,
}
```

`depends valid(@s)` means that a live `ArenaBox<T, @s>` requires the backing storage domain to remain valid. It does not establish that the allocation contains an initialized `T`, does not assert that the address is stable by itself, and does not borrow the arena exclusively. Those other facts follow from the `OwnedAllocation` contract and the access operations.

The compiler may infer propagated dependencies from fields; explicit declarations on public/opaque types must be verified, not treated as declarations that fabricate the validity of `@s`.

---

## 3. `Alloc`: the base storage interface

### 3.1 Proposed declaration

```text
// Proposed language surface; not valid in v0.16.0.
unsafe aspect Alloc<@s> {
    type Error;
    type Block: RawStorage<@s>;

    fun allocate(
        &var self,
        layout: Layout
    ) -> Result<Self::Block, Self::Error>;
}
```

An `unsafe aspect` is a proposed way to mark a contract whose implementations must uphold invariants the compiler cannot infer solely from ordinary method bodies. **Calls to a sound implementation can be safe**, even if the implementation requires trusted or unsafe operations. The precise `unsafe` syntax remains a dependency on RFC-0026; this proposal does not claim it is implemented.

The `@s` parameter is the storage identity bound to a real allocator/custodian instance, not permission to allocate by naming a region. The compiler must reject an implementation or call that purports to manufacture a block in an unrelated `@s` without the required establishment authority.

`Layout` represents a **checked** byte size and alignment for a block. It is distinct from the deferred *composable dynamic-layout definition* facility: runtime-sized contiguous buffers need only checked `Layout::array<T>(count)`-like computations, not a general user-defined unsized layout calculus.

### 3.2 Normative allocation contract

For any successful `allocate(layout)` call:

1. **Fresh logical allocation:** the result denotes a new allocation identity. For nonzero usable extents, it does not overlap any independently live allocation returned under incompatible exclusive authority. Zero-sized allocations still have distinct logical identities; raw address equality alone is never an aliasing proof.
2. **Sufficient storage:** the usable extent has the requested size and alignment, or a stronger compatible extent, with integer overflow and unsupported layouts reported as errors.
3. **Uninitialized state:** the block does not assert that any `T` object is initialized. Safe typed reads require a separate initialization proof.
4. **Stable extent:** while the block is valid, unrelated calls to `allocate` cannot relocate it, overwrite its live contents, revoke its validity, or silently change its usable layout.
5. **Provenance:** the block carries allocation origin and the authority to establish access to its actual extent. It cannot be arbitrarily created, duplicated, or rebound to another block by safe code.
6. **Custody:** the block's validity dependencies remain satisfied for as long as safe operations can use it. If it depends on `@s`, reclamation of `@s` is forbidden until those dependencies are discharged.
7. **Reclamation:** the block carries or securely delegates a usable release/retirement protocol. Releasing the block once must never double-free; releasing it must not require reconstructing an exclusive borrow of an allocator currently inaccessible through ordinary borrowing.
8. **Failure atomicity:** on allocation error, no ownership or destruction obligation is silently lost and no invalid block is returned. The allocator state may have changed (e.g. reserved capacity) only if its public contract permits it without invalidating other blocks.

For standard heaps, the release protocol may return storage to the heap immediately. For bump arenas, release may mark a logical slot retired while physical memory is reclaimed only on epoch reset or arena destruction. Per-block retirement **need not** mean per-block reclamation.

The `&var self` receiver allows allocator bookkeeping to change. It does not confer authority to invalidate other live blocks, which have independent resource guarantees. An implementation that uses movable backing buffers must use indirection or chunking sufficient to honor the non-invalidating rule.

### 3.3 Why stable allocation is mandatory

```text
var a := arena.alloc_box(10)?;
var b := arena.alloc_box(20)?;

let x := a.borrow_mut();
let y := b.borrow_mut(); // Allowed: independently owned targets.
```

If allocating `b` could move or destroy `a`, the returned handles could not be independent without additional borrowing or relocation protocols. The contract therefore rules out a `Vec`-like moving backing buffer behind a naive implementation of `Alloc`. Such a manager must either stabilize allocations or expose a different, narrower capability.

---

## 4. `RawStorage`: an affine block with a release protocol

### 4.1 Contract, not merely a pointer

A block is a first-class affine resource with an unforgeable target identity. A conceptual interface is:

```text
// Explanatory contract, not a final aspect signature.
unsafe aspect RawStorage<@s> {
    // Properties supplied to trusted typed-construction operations:
    // - allocation identity, extent, alignment, provenance
    // - domain validity dependency (where applicable)
    // - exclusive authority over uninitialized bytes
    // - release/retirement capability

    fun layout(&self) -> Layout;
    fun release(self);
}
```

An ordinary safe `RawStorage` implementation cannot create these guarantees by returning a pointer. Establishing the initial block or a verified sub-block partition is a trusted operation whose preconditions are explicit in RFC-0242 and the future unsafe primitives layer.

`RawStorage` may be a **sealed/proof-carrying** capability rather than an unrestricted user-implementable aspect in the first implementation. The RFC requires its semantics, not that arbitrary library code can immediately implement it safely.

### 4.2 Drop and release

The resource must have exactly one *logical owner* of the release authority at a time. It is affine under RFC-0071: copying or using it after a move is forbidden; it can be consumed by `release` or transferred into a typed owner. An uninitialized block can be safely retired on ordinary destruction according to its implementation's release protocol.

Affine abandonment may leak physical storage if the language permits suppressing cleanup, but it may not create a dangling safe reference or cause a double release. A stronger linear obligation is appropriate only if a particular allocator needs mandatory discharge; this RFC does not impose linearity on every raw block. RFC-0089 remains the owner of the general linear-type mechanism.

The **release ticket** can be represented by the block itself, a stable allocator control object, a retained allocator reference with its own valid custody protocol, or another implementation-specific resource. The public type need not expose which. What is required is that safe `Unique`/`OwnedBuffer` destruction can finish without acquiring an invalid or conflicting `&var` borrow of a separately held allocator.

### 4.3 Partition and merging

A trusted operation may split a raw block into nonoverlapping sub-block capabilities; it must conserve allocation extent, exclusivity, and reclamation authority. A partition must not let each child independently free the entire parent allocation. A shared parent release ticket, join requirement, or equivalent accounting is necessary.

Ordinary safe code may not manufacture a sub-block by constructing a new address and length. Range checks alone do not prove provenance or independent release authority.

---

## 5. Typed initialization and ownership

### 5.1 Separate storage from initialized objects

The transition from raw storage to `T` ownership has distinct proof obligations:

```text
RawStorage block
    -- checked layout + move-in + initialization -->
Initialized T at target o
    -- ownership transfer + cleanup protocol -->
Unique<T, Block, @s>
```

The trusted initialization primitive must prove that the block fits `T`, that alignment is valid, that the destination is available and not already initialized, and that the constructed object has unique logical ownership. It must transfer the block's release authority to the resulting owner. Safe code cannot reinterpret uninitialized bytes as a `T`.

A schematic library result is:

```text
struct Unique<T, B, @s>
    depends valid(@s)
{
    // Opaque: initialized T, exclusive ownership witness,
    // backing resource B, and its release protocol.
}
```

The type is illustrative. In particular, `Unique` cannot expose a movable `B` field while an initialized `T` still occupies it, and it must preserve any extra liveness/relocation constraints of `T`. Where the domain is self-owned or globally valid, `@s` can be hidden behind an opaque public owner rather than being exposed on every `Box<T>`.

### 5.2 A generic safe allocation helper

```text
// Schematic API; generic associated type and error details are proposed.
fun allocate_unique<T, A: Alloc<@s>, @s>(
    allocator: &var A,
    value: T
) -> Result<Unique<T, A::Block, @s>, (A::Error, T)>;
```

The error returns `value` if no initialized owner could be established. This makes the failure contract explicit even for types whose value cannot simply be discarded. An implementation may expose a convenience overload that drops `value` on failure only when such destruction/discard is permitted.

Typical implementation sequence:

1. Compute a checked `Layout::of<T>()` and allocate a raw block.
2. If allocation fails, return `(error, value)` without consuming its value ownership.
3. Move `value` into the block through the restricted initialization primitive.
4. Transfer the initialized object's ownership and block's release ticket to `Unique`.
5. On any intermediate failure or exceptional exit, recover or correctly destroy the value and retire the block exactly once; never expose a partially constructed `T` as fully initialized.

The initial API supports sized `T`. Unsized payloads such as `[T]` require a separately specified initialization builder with runtime element count, not a general dynamic-layout language.

### 5.3 Borrowing and extraction

```text
extend<T, B, @s> Unique<T, B, @s> {
    fun borrow(&self) -> &T;
    fun borrow_mut(&var self) -> &var T;
}
```

Borrowing derives access to the specific initialized target, not to the entire allocator. It must be prohibited when the target has been moved or destroyed and must carry the validity dependencies of its backing block.

Consuming a unique owner may move out the object only if the handle can finish the backing storage's retirement and preserve `T`'s destruction/movement obligations. Extraction is explicit (consistent with RFC-0066 as amended by RFC-0185), and **not** inferred from argument or expected return types. The exact integration of dereference syntax with the generalized access API is owned jointly by RFC-0242 and a later extraction-specific revision.

```text
// Conceptual, where the unique owner supports extraction.
let value: Node := *owner;
```

A bulk allocator without per-object tracking can still support move-out where no destructor or initialization obligation would be lost. If it cannot safely support a particular `T`, the handle simply does not provide extraction for that `T`. The **handle protocol**, not the allocator's name, determines availability.

### 5.4 Destruction order and panic/failure safety

For a fully initialized owner, destruction must end all incompatible live access, run the object's destructor **once if required**, mark the storage no longer containing a live `T`, and then retire/release the block. These responsibilities may be implemented via trusted capsule machinery; ordinary field drop order alone is insufficient when parts of the representation can move out independently.

A destructor that fails must not lead to a second destructor invocation or to a safe reference to reclaimed memory. The precise unwind/abort policy is a language-wide decision. This RFC requires the storage/initialization state machine to be safe under whichever policy Metel adopts.

---

## 6. Runtime-sized buffers and optional reallocation

### 6.1 `OwnedBuffer<T>` is not `[T]`

A growable buffer owns a raw allocation with capacity `c` and an initialized prefix of length `n`, where `0 <= n <= c`. It must track ownership of the `n` initialized elements and of the raw capacity separately:

```text
struct OwnedBuffer<T, @s>
    depends valid(@s)
{
    // Opaque: raw block, length, capacity,
    // initialization state, and reclamation ticket.
}
```

`OwnedBuffer` may expose an `&[T]` view over the **initialized prefix only**, or an `&var [T]` view under exclusive borrow. It must not expose uninitialized capacity as a safe `[T]`.

The first implementation need only support checked runtime byte layouts such as `Layout::array<T>(capacity)`. General user-defined unsized type layouts are deferred.

### 6.2 Growth works without reallocating the old block

A generic `List<T>` can grow by acquiring a larger block, moving each initialized element when allowed, transferring each element's destruction obligation, retiring the old block, and replacing the buffer. It may not do this while existing references or pinning contracts forbid relocation.

```text
// Illustrative surface, with no allocator-specific compiler rule.
var list := ArenaList::new(&var arena)?;
list.push(10)?;
list.push(20)?;
let view: &[i64] := list.as_slice();
```

The borrow checker prohibits a conflicting mutating `push` while `view` remains live. A specialized stable-buffer abstraction may offer a more permissive API only if it can establish the required per-target stability contract.

### 6.3 `Reallocate` is optional

Not every allocator can or should resize an allocation. A distinct optional capability may offer `grow`/`shrink` without becoming part of the base `Alloc` requirement.

The raw form must be restricted to an **uninitialized** block or to a verified state in which no initialized value/borrow is invalidated. A higher-level typed `OwnedBuffer` must separately preserve or move initialized elements and respect pinning; `memcpy` of arbitrary initialized `T` is not automatically valid.

A fallible consuming resize must either return the original usable block on failure or specify another equally safe ownership-preserving failure result. It may not silently lose the only reclamation ticket or leave a caller holding an invalidated block.


### 6.4 What dropping owned storage uses (proposed 2026-12-24)

Drop checking decides which anchors a drop uses (`spec.ownership.borrow-checking.liveness.legality-2`, RFC-0122
section 2). A type with a `deinit` already gets conservative checking: it uses every anchor in its type, since its body
is not read. A storage type must free memory, so it has release code. Its fields describe raw capacity, not owned `T`
values, so the checker could not follow them either. Today `liveness.legality-4` therefore lists types and trusts each
one: global-heap `Box<T>`, `List<T>`'s global-heap buffer, and `Rc` and `Arc` by RFC-0074. Storage in any other
allocator is a type whose destruction is not known. This section replaces the list with one rule over two primitives.

**The free capability.** A storage owner holds no allocator, only the capability to free its block (RFC-0289 section
10.1). In this section `A` is the type of that capability, the `Dealloc` side, which may be zero-sized.
`ArenaRef<'a>` still carries `'a` in its type. The **release** of a block is the call of `A`'s `Dealloc::dealloc`
followed by dropping the capability itself.

**The rule: a primitive drops as a struct would** (decided 2026-12-24, open question 12). An owning storage primitive is
a std type that holds values of `T` in a block released through `A`. It drops as if it were a struct of the values of
`T` it holds initialized and its capability `A`, with one cleanup step between the two: after the values are dropped,
it calls `A::dealloc` once on the block, and then the capability is dropped. It uses no other anchor:

```metel
// how OwnedBuffer<T, A> reads for drop checking; not real code, since the initialized prefix has a dynamic length
struct OwnedBuffer<T, A> { values: [T; len], cap: A }   // values in index order, then cap.dealloc(block), then cap
```

So what a drop uses and performs comes from rules that already exist, and the rule needs no concept of its own:

- **Anchors:** those of the values, by their own rules, and every anchor in `A`'s type. The last comes from the release
  call, not from dropping the field: `dealloc` receives the capability, as any call uses what its arguments carry. So a
  capability whose own drop is trivial but whose `dealloc` reads a borrowed pool still keeps that pool borrowed.
- **Destruction row:** `T::Effects`, `dealloc`'s declared row `A::Release` (section 6.5, item 3) and `A::Effects`
  (RFC-0305 clauses 2 and 3). So a lease whose own drop writes a cell domain counts.
- **Panic:** whether that call or those drops can panic (RFC-0245 section 8).
- **Custody:** the block's `valid(@s)` and epoch dependencies (section 7) are part of the owner's type (section 11.1),
  and must hold through the release call, as sections 7.2 and 7.3 require of every release. A borrowed arena's `'a` is in
  `A`'s type, so the call's use of `A` keeps it; no part of the rule is needed for custody beyond that.

A generic `A` supplies `dealloc`'s row through its `Dealloc` bound, as `A::Release`, and its own destruction row as
`A::Effects` (section 6.5, item 3). So `fun dispose(x: Box<i64>)`, whose
`A` is elided (RFC-0293), keeps the inferred capability's anchors, row and custody through the drop.

There are two kinds of primitive:

1. **Raw-storage owners (this RFC).** `OwnedBuffer<T, A>` owns the initialized prefix of a block. `Owned<T, A>` is its
   single-value form. Each owns exactly the values it holds initialized.
2. **Counted storage (RFC-0074 section 2a).** A strong handle owns its `T` and is taken to be the handle that releases
   it. A weak handle owns no `T` and reads as a struct of the capability alone. Both keep `T`'s anchors in their type, so an
   `upgrade` or any other use still checks them.

**What is trusted, and on every exit.** The rule is stated once. What is trusted is that each primitive meets it: the
type's native implementation does on drop what the struct reading says and nothing else. Section 12, invariant H, lists
these contracts as proof obligations. For a raw-storage owner:

- each initialized value is dropped exactly once, in index order;
- after that, the block is released once, by one call of `A::dealloc`, and the capability is dropped;
- nothing else of `T` is read, and nothing borrowed outside `T`'s values and `A` is touched.

If the first element's drop panics, the remaining elements are still dropped and the block still released once,
under section 5.4's policy. No exit drops an element twice or releases the block twice. No body is checked and nothing
is inferred, so changing a primitive's implementation never changes what callers may do.

**What is safe to call.** Checked allocation, move-in and the length-preserving operations (`push`, `pop`, `insert`,
`remove`; sections 5.1 to 5.3) are safe, since they keep the initialized prefix exact. These are unsafe (RFC-0026), and
their caller must prove layout, initialization and the matching release ticket:

- adopting a raw block;
- setting the length;
- assuming that slots are initialized.

A view such as `&[T]` keeps the owner's anchors and custody. Forgetting an owner or leaking a value is safe: a value
that is never dropped uses no anchor afterwards, and every later access through a leaked reference still checks its
origins, custody included, so a leaked arena value cannot outlive the arena.

**Everything else is checked by its fields.** The std storage types are structs over the primitives, with no
`deinit` of their own, so clause 3 of `liveness.legality-2` decides their drop and they need no facts of their own:

```metel
struct Box<T, A := Global> { target: Owned<T, A> }        // RFC-0289; OwnsTarget still gives *b its place rules
struct List<T, A := Global> { buf: OwnedBuffer<T, A> }    // RFC-0124
struct Rc<T, A := Global> { h: Strong<T, A, NonAtomic> }   // RFC-0074 section 2a
struct Weak<T, A := Global> { h: WeakRef<T, A, NonAtomic> }
```

Clause 3's enum rule is unchanged: an enum unions its variants, except one constructed as a known variant on the path.

**A partially moved box.** `*b` is the value `b.target` holds. After a partial move (RFC-0289 sections 3 and 4), the
`Owned` holds the residual of `T`. Its drop uses, and its row performs, what dropping that residual uses and performs,
by `spec.ownership.drop-dispatch-against-a-narrowed-residual.dynamics-1`: a narrowed `deinit` that still runs counts the
anchors of the fields its receiver keeps. Neither the whole `T` nor only the fields still initialized is used.

The allocator decides the rest:

- **The global heap** has a zero-sized capability with no anchors, a `.{}` row, and a release that cannot panic. So
  `List<&String>` drops only `&String`s, using no anchor, and today's facts follow.
- **A borrowed arena**, `ArenaRef<'a>`, adds `'a`. So `List<i64, ArenaRef<'a>>` uses `'a` when dropped: the arena can't
  be reset while the list is live, which a per-type fact with an empty drop-use set would have allowed (RFC-0124 open
  question 8).
- **A generic `A`** contributes its bound's summary. Storage in another allocator is no longer a type whose destruction
  is not known (open question 10).

A user container built on these types, such as a ring buffer over `OwnedBuffer<T, A>`, gets the same precise checking
with no trust, as long as it has no `deinit` that mentions `T`. A type that releases a resource keeps its `deinit` on a
field that doesn't mention the elements, as RFC-0122 section 2 says, or takes a projection receiver that names only
such fields (RFC-0147 section 5). A type whose own `deinit` must drop `T`, such as
an intrusive list or a custom count, is checked conservatively. The unsafe promise of metel-core#2574 would narrow that
checking, and must name which `T`s the container owns.

**What this does not cover.** These are trusted contracts of their own RFCs, not instances of this rule:

- `String`'s host destructor (RFC-0249 section 3);
- a channel's runtime-owned queue (RFC-0003);
- the collected heap (RFC-0139).

Open question 11 lists what this section leaves to other RFCs.

**Diagnostics (non-normative).** Errors name the allocator as the reason and never the model: no "primitive" or
"struct reading". The global heap never appears, since its capability has no anchors and an empty row.

```
error: `arena` is reset while `xs` is still live
  note: dropping `xs` (List<i64, ArenaRef<'a>>) uses 'a through its allocator, at the end of the scope
  help: drop `xs` first: `discard(xs)`
error: `effects .{}`, but dropping `b` performs Mutate<'d> through Guard's deinit and its allocator's release
```

**What changes on integration.** One change replaces the old rules together:

- `liveness.legality-4` states the rule and names the primitives, instead of listing `Box`, `List`, `Rc` and `Arc`.
- Clause 1 of `liveness.legality-2` applies to the primitives only. The unknown-destruction fallback for storage in
  other allocators is removed, so `fun release(x: Box<Guard<'d>, ArenaRef<'a>>) {}` is decided by the rule.
- RFC-0122 section 2's list becomes the rule.
- RFC-0305's clause 1 takes the release row from the struct reading, `dealloc`'s row and `A::Effects`, with RFC-0074's `.Shared` for atomic counts. It
  needs no per-type release rows.

`OwnsTarget` (RFC-0289 section 2a) stays separate: it gives `*b` its place rules, and drop checking doesn't use it.

### 6.5 Mitigations (2026-12-24)

> **Items 1 and 2 are decided (language owner, 2026-12-24); item 3 follows RFC-0305 open question 1's `Discard`
> direction, which is still under discussion there.** Item 3's written-row rule is decided (RFC-0305 open question 7).
> None of them changes section 6.4's rule. Each one lowers a cost of it. Open question 12 records the decisions.

**1. A narrowed `deinit` counts only the fields it receives (decided 2026-12-24, RFC-0147 section 5, metel-docs#953).**
Dropping a type whose `deinit` takes a projection receiver, `fun deinit(self: Self.{ .name })`, uses the anchors in the
named fields' types, joined with what dropping the other fields uses, instead of every anchor in the type (RFC-0122
section 2). The row-tail receiver keeps the whole-type rule. RFC-0147 section 5 states the rule, why it is checked and
not trusted, and its examples. A type whose `deinit` must reach `T`, such as an intrusive list or a custom count,
still needs metel-core#2574's unsafe promise.

**2. Allocator elision follows anchor elision (decided 2026-12-24, section 9.4, rule 3).**

- **Same as before:** an elided `A` in a parameter means any allocator, and in a field or type definition the global
  heap.
- **Decided:**
  - a `let` annotation infers its allocator, as RFC-0067 rule 1 infers anchors in a body:
    `let b: Box<i64> := bump(Box::new_in(1, &arena));` is an arena box;
  - a method's elided result allocator, and one in its `effects` clause, is the receiver's, as anchor rule 3 picks the
    receiver.
- **Different on purpose:**
  - inputs with distinct allocator types and no receiver are an error, with no union, since an allocator is one type;
  - an elided allocator is instantiated, not erased.
- **A diagnostic for storing an any-allocator value** in a field that elides `A`:
  ```metel
  struct Holder { b: Box<i64> }                         // global heap
  fun stash(x: Box<i64>) -> Holder { Holder { b: x } }
  // error: `x` may come from any allocator; `Holder.b` holds a global-heap box
  //   help: take `x: Box<i64, Global>`, or make the struct generic: struct Holder<A := Global> { b: Box<i64, A> }
  ```
  This changes no rule. It is what rule 3 already implies, said at the place where the cost appears. It is not part of
  the decision above, and is proposed as a diagnostic.

**3. Naming destruction in a row, and a bound for quiet release.** These follow the direction RFC-0305 open question 1
has under discussion: destruction rows as an associated row of the existing `Discard` lang item, `row Effects`, with no
`drops` keyword. This RFC writes `T::Effects` for the destruction row of `T` and `A::Effects` for the free capability's.

- **In a written row,** a projection is used bare, as an RFC-0208 row binder is:
  ```metel
  fun log_and_drop<T: Discard>(x: T, m: &String) effects .{ .Log, T::Effects } { log(m); }
  ```
  A written row is complete (RFC-0305 open question 7, decided 2026-12-24), so it lists what dropping its inputs
  performs. A parameter whose type elides an allocator needs no name: an elided allocator in the row follows the
  result-elision rule (section 9.4, rule 3), and a projection on a concrete type is written unqualified when
  it is unambiguous:
  ```metel
  fun dispose(b: Box<Guard<'d>>) effects .{ Box<Guard<'d>>::Effects } {}   // Mutate<'d>, and b's allocator's release
  fun close(g: Guard<'d>) effects .{ Mutate<'d> } {}                       // a concrete row may also be written out
  fun dispose(b: Box<Guard<'d>>) effects .{} {}
  // error: dropping `b` performs Mutate<'d> and its allocator's release; list them, or `Box<Guard<'d>>::Effects`
  ```
- **`Quiet`, a bound for "dropping performs nothing".** It is a std alias, not a new aspect:
  `aspect Quiet = Discard<Effects = ..{}>` (RFC-0039, which must allow a binding in an alias). "And cannot panic" is part
  of it only if RFC-0245 section 8 tracks panic as a label (RFC-0305 open question 6).
- **`dealloc`'s row is an associated row of `Dealloc`** (adversarial review, 2026-12-24; associated rows are drafted as RFC-0317, 2026-12-30). RFC-0245 section 5 gives a
  generic call the aspect's one declared row, so `A: Dealloc` alone cannot say that a given capability's `dealloc` is
  quiet. `Dealloc` declares it the way `Discard` declares `Effects`:
  ```metel
  aspect Dealloc { row Release; fun dealloc(&self, block: RawBlock) effects .{ Self::Release }; }
  ```
  An implementation binds `Release` to its own row, as any implementation of an associated item does. The name differs
  from `Effects` so that a capability bounded by both aspects has no ambiguous projection.
- **A quiet free capability** bounds both rows: `A: Dealloc<Release = ..{}> + Quiet`. `Global`, `ArenaRef<'a>` and
  lock-free pools satisfy it; a free capability whose `dealloc` logs, or a lease whose drop writes a domain, does not.
  std may name the pair, `aspect QuietDealloc = Dealloc<Release = ..{}> + Quiet` (RFC-0039).
  ```metel
  fun dispose<A: QuietDealloc>(b: Box<i64, A>) effects .{} {}          // accepted
  fun dispose<A: Dealloc + Quiet>(b: Box<i64, A>) effects .{} {}
  // error: dropping `b` performs A::Release, which `A: Dealloc + Quiet` does not bound
  //   help: bound `A: QuietDealloc`, or list `Box<i64, A>::Effects` in the row
  fun forward<A: Dealloc>(b: Box<i64, A>) effects .{ Box<i64, A>::Effects } {}   // accepted: passes the release on
  ```
  `fun release<A: QuietDealloc>(x: Arc<i64, A>) effects .{} {}` is accepted only when the release and the payload's
  drop also cannot panic (RFC-0074 section 2a). While panic is ambient (RFC-0245 section 8, position A), an empty row
  does not say that, and the example needs separate no-panic evidence (RFC-0305 open question 6).
  The two forms answer different needs. `QuietDealloc` takes the allocator out of a row and accepts fewer allocators. A
  row that names the box's `Effects` accepts every allocator and passes its release on to the caller.

---

### 6.6 A `Box<[T]>` of a run-time length (moved from RFC-0289 section 6, 2026-12-26)

RFC-0289 gives `Box<[T]>` from a fixed array only (`Box<[T; N]>` to `Box<[T]>`); a run-time length needs allocation of
a checked layout, which is this RFC's. A consuming conversion from `List<T>` (an `OwnedBuffer<T>`) or a native builder
must say:

- the layout, `Layout::array<T>(len)`, checked for overflow, and the zero-length and zero-sized cases (RFC-0289 section 9);
- cleanup when making the elements fails part way: the initialized prefix is dropped and the block released;
- how release recovers the original layout when the buffer's capacity exceeds its length (shrink first, or keep the
  capacity in the release capability);
- that the slice metadata counts the initialized elements only, so every element of the box is initialized.

## 7. Custody, reclamation, and revocation

### 7.1 Domain validity and block custody

A block backed by an externally owned arena may depend on its storage identity:

```text
struct ArenaBlock<@s>
    depends valid(@s)
{
    // Opaque affine raw storage and release ticket.
}
```

`valid(@s)` is a domain-level guarantee, not evidence that any particular slot is initialized. Allocation establishes a fresh block target and distinct exclusive authority to that block; typed initialization establishes the object target's liveness.

The associated custodian must ensure that `@s` is valid for as long as any safe dependent handle or reference can be used. This can be statically enforced through RFC-0242's dependencies and checked revocation, or through a trusted runtime custody protocol with equivalent strength.

### 7.2 Revocation is a checked operation

```text
// Schematic effect signature.
fun dispose<@s>(arena: BumpArena<@s>) revokes @s;
```

The `revokes @s` clause is an effect declaration, **not** revocation authority. The compiler must verify the operation's authorization and detect outstanding dependencies across function calls, moves, generic interfaces, and implicit destructor execution.

A move of the allocator custodian into a function that might destroy it is subject to the same obligations as an explicit `dispose`. Merely hiding teardown in another function must not bypass the rule.

### 7.3 Resettable arenas use epochs

A reset need not invalidate the arena's backing *capacity* forever; it invalidates the objects allocated during the current epoch. Model the two identities separately:

```text
// Conceptual identities, not a finalized public API.
struct BumpArena<@s, @e> {
    // @s: backing storage domain
    // @e: current allocation epoch
}

struct ArenaBox<T, @s, @e>
    depends valid(@s), valid(@e)
{
    // ...
}
```

`reset` is allowed only when objects and references depending on the old epoch have been safely discharged, and creates a fresh epoch identity `@e2`. A reset that retains the same physical addresses **must not** allow stale handles to become valid again (the ABA problem). The epoch transition and generativity syntax remain to be defined; a plain `&var self` receiver is not enough to justify invalidating unrelated live handles.

### 7.4 Dropping the allocator is not necessarily dropping all its objects

For an externally owned arena, a live `ArenaBox` prevents destruction of the domain until the box and any dependent references are no longer usable. Destroying an `ArenaBox` normally destroys or transfers its `T` and retires its slot; it need not free the arena chunk immediately.

If an arena internally owns all its objects, it may use a different library type with an `ArenaKey<T>`-like non-owning lookup handle. Such keys must not yield unchecked long-lived references that outlive a reset; access may instead require an epoch check and a scoped guard. This is a separate ownership protocol, not a different implementation of the same `ArenaBox` contract.

---

## 8. Concrete allocator families

### 8.1 Heap allocation

A global or local heap can implement `Alloc` by returning blocks with individually usable release tickets. Its `Box<T>` and `Rc<T>` facilities are higher-level abstractions over these blocks:

```text
let a := Box::new(Node { value = 10 });
let b := Rc::new(Node { value = 20 });
let c := b.share();
```

The `Box<T>` and `Rc<T>` examples need not expose `@s` publicly when ownership of their allocation is internally self-sustaining. For `Rc`, each strong handle retains the underlying object; arbitrary copying of an affine release ticket is not permitted. Shared ownership is implemented by a trusted accounting protocol, not by duplicating the raw block.

### 8.2 Bump arena

```text
// Proposed API; error handling elided in the scoped closure for clarity.
BumpArena::scoped(|arena| {
    var arena := arena;
    var a := arena.alloc_box(10)?;
    var b := arena.alloc_box(20)?;

    let x := a.borrow_mut();
    let y := b.borrow_mut();

    // x and y are compatible because the object targets differ.
});
```

Each handle depends on the arena's storage domain, but allocation need not borrow the whole arena for the lifetime of each handle. The arena must maintain stable addresses of its live blocks.

### 8.3 Pool and slab allocators

A pool can implement `Alloc` if it grants an exclusive, stable block resource for each live slot and does not reuse a slot until its prior logical ownership and references have ended. Slot indices alone are not sufficient to establish provenance; generation counters, affine slot ownership, or equivalent invariants are required.

### 8.4 Automatic allocation policy

`AutoAlloc` may remain a useful high-level library/compiler policy, but it must not erase observable guarantees: it cannot move allocations while direct references remain valid, weaken the storage dependency model, or violate `Send`/`Sync` constraints. It need not be a magical subtype of every allocator. Whether it implements `Alloc` as an ordinary allocator or is expressed as a separate compiler strategy is deferred.

### 8.5 Tracing garbage collection

A moving GC need not implement `Alloc<@s>` for ordinary movable objects, because `RawStorage` promises stable live block locations. It can implement `Alloc` for **pinned/immovable** allocations if it actually provides those guarantees, or it can use raw allocation internally and expose a higher-level `GcHeap::alloc<T>` operation returning GC-managed handles.

```text
// Proposed high-level managed API, not an Alloc method.
let node := gc.alloc(Node { value = 42 });

gc.with_ref(node, |value| {
    println(value.value);
});
```

GC roots maintain reachability, pin/guard protocols establish location stability for direct references, and access witnesses govern shared or exclusive access. `valid(@s)` alone does not keep an individual GC object alive. RFC-0139 retains responsibility for complete root discovery, cross-arena edges, affine contents and finalization, and concurrency guarantees.

---

## 9. Allocator parameters and generic APIs

### 9.1 Storage polymorphism is not allocator-type polymorphism

An allocator value `A: Alloc<@s>` grants an operation capability, while `@s` names the storage whose validity a handle depends upon. A function that only forwards a storage-dependent value needs `@s` but does not need to receive an allocator value:

```text
fun forward<T, @s>(value: ArenaBox<T, @s>) -> ArenaBox<T, @s> {
    value
}
```

A function that allocates needs an actual allocator capability:

```text
fun build<T, A: Alloc<@s>, @s>(
    allocator: &var A,
    value: T
) -> Result<Unique<T, A::Block, @s>, (A::Error, T)> {
    allocate_unique(allocator, value)
}
```

The syntax linking `A` to `@s` needs an elaboration rule, but the **semantic distinction is normative**: an identity cannot be used as a replacement for the runtime allocator resource.

### 9.2 No universal `T@a` placement projection

The common result of an allocation request is `A::Block`, not a compiler-selected `T@a` smart pointer. Typed owners are explicitly named by the library API:

```text
let node := arena.alloc_box(Node { value = 42 });
let shared := Rc::new(Node { value = 42 });
```

Generic allocation-constructor aspects (such as `Allocate<T>`) and an optional `place` syntax may be layered on top. They are not required to define `Alloc`, and they cannot fabricate valid ownership by choosing a convenient return type. Any associated handle must implement the RFC-0242 custody and access-establishment obligations.

### 9.3 Elision and context parameters

Ordinary borrow elision remains the responsibility of RFC-0067 and RFC-0122 as revised for RFC-0242. Allocator-value omission, implicit placement, or type-directed context selection is a separate ergonomics question, potentially related to RFC-0113. In the initial foundation, allocator selection is explicit and never silently switches between multiple candidates.

---

### 9.4 The allocator parameter of `Box` (moved from RFC-0289 section 10.1, 2026-12-26)

> **Direction set 2026-12-15 (language owner).** `Box<T>` is specified by RFC-0289 for the global heap. The allocator parameter
> below is the planned extension. It was not part of RFC-0289's acceptance, and RFC-0289 must not rule it out. This RFC's
> rewrite specifies it, and it replaces that RFC's family of handle types (`ArenaBox`, `Unique<T, Block, @s>`).

The extension is `Box<T, A>`. **`Box<T>` as RFC-0289 specifies it is the elided form of `Box<T, A>`**. The design avoids the problems that have kept Rust's `Box<T, A>` and `Vec<T, A>` unstable since 2016:

| Rust's problem | Cause | Metel's answer |
|---|---|---|
| Generic code splits: `fn f<T>(b: Box<T>)` takes only `Box<T, Global>`, and libraries rarely add `A` | A default type parameter means "the default" in every position | Elision means "any allocator" in parameters (rule 3) |
| `new` and `new_in` for every constructor | Defaults never guide inference | The constructing allocator is resolved from scope (rule 4) |
| A box of a borrowed arena (`Box<T, &Bump>`) is two words and carries a lifetime; the compiler's assumption that a box is one pointer broke | The box stores the whole allocator, because drop needs it | Only the free capability is stored, and for the global heap and arenas it is zero-sized (rule 2) |
| `try_new`, `try_reserve` and the rest beside every allocating function | Failure is a property of each call | Failure is decided where the allocator is installed (rule 5) |
| An unsafe `Allocator` trait whose promises (memory valid while the allocator is moved, `leak` with a borrowed allocator) each needed a soundness argument | Validity of allocations is not a type | Validity is an origin; the borrow rule enforces it (rule 6) |
| A proposal that grew to inline storage ("Storage") | One type asked to cover every placement | `Box` stays a heap pointer (rule 7) |

**1. The anchor goes inside `A`.** An arena's allocator type is a zero-sized `ArenaRef<'a>` whose anchor is a shared
borrow of the arena (RFC-0067): a loan, which keeps the arena from being reset or dropped while the box lives. An arena
whose boxes must also be told apart from another arena's adds its brand, an identity that holds no loan (RFC-0291,
RFC-0242 section 4). `Box` has no anchor slot of its own: a separate one would give every global-heap box an unused slot,
and `A` holds an anchor the way any type holding a reference does.

**2. Allocating and freeing are separate, and only freeing is stored.** A destructor runs with no context to read
(RFC-0289 section 4), so a box stores what it needs to free its allocation, and nothing else:

```metel
pub aspect Dealloc {                     // what a box stores: its allocation's free
    fun dealloc(&self, block: RawBlock);
}
pub aspect Alloc {                       // what constructs a box; resolved from scope (rule 4)
    type Free: Dealloc;
    fun alloc(&var self, layout: Layout) -> RawBlock;
    fun free_handle(&self) -> Self::Free;
}
```

`Global` and `ArenaRef<'a>` are zero-sized, and an arena's `dealloc` does nothing until the arena is reset. Both boxes are
one pointer. Only an allocator that frees each object through a handle (a pool, a slab) makes its boxes wider, and its
type says so. That a struct of one pointer and zero-sized fields is one pointer is a general layout rule (#2515), not a
rule for `Box`. The aspect declarations are illustrative; RFC-0143 owns them.

**3. Elision means "any allocator", following origin elision.** In a signature, a `Box<T>` with `A` left out is:

| Where | Meaning |
|---|---|
| a parameter | a fresh inferred parameter `A`, determined by the argument (RFC-0293) |
| the result, and an `effects` clause | the receiver's allocator, when the function has a receiver whose type has one; otherwise the input's allocator type when every input `Box` and allocator parameter has the same one; the global heap when no input has one; an error asking for `A` when inputs have different allocator types |
| a field, a type definition | the global heap |
| a `let` annotation | inferred from the initializer, or from the first assignment when there is none, as every unwritten part of a body's types is |
| an impl header, `extend<T> Box<T>` | every `A` |

So `fun len<T>(b: &Box<List<T>>) -> u64` accepts a box from any allocator with no annotation, and std does not repeat
`A: Dealloc` on every impl. The cost is more instantiations of generic code, which Metel already accepts for types.
**Decided 2026-12-24 (language owner), following anchor elision where an allocator allows it:**

- **An `effects` clause is an output, like the result** (with RFC-0305 open question 7): an elided allocator written in
  a function's `effects` clause, as in `effects .{ Box<Guard<'d>>::Effects }`, follows the result rule.
- **The receiver decides a method's result**, as RFC-0067 rule 3 decides its anchors.
  `fun take_from(&var self, other: List<T>) -> List<T>` returns `self`'s allocator. A wrong choice is a type error in
  the body, never a released loan, so the rule is always safe.
- **A `let` annotation infers its allocator**, as RFC-0067 rule 1 infers every anchor in a body.
  `let b: Box<i64> := bump(Box::new_in(1, &arena))` is an arena box. A field and a `let` then read `Box<i64>`
  differently, as they already do for anchors (RFC-0067 rules 4 and 1).
- **Two differences stay, on purpose.**
  - **No union:** when the inputs have distinct allocator types and there is no receiver, an elided result allocator
    is an error. Inputs that share one written `A`, as in `fun keep<A: Dealloc>(a: Box<i64, A>, b: Box<i64, A>) -> Box<i64>`,
    give the result that `A`. RFC-0067 rule 3a takes
    the union of anchors for an existential, but an allocator is one type, and two types have no union.
  - **Instantiation:** an elided allocator is a type parameter, so generic code is instantiated for each allocator,
    while an elided anchor is erased. Merging identical instantiations, which the zero-sized global-heap and arena
    capabilities make common, is the implementation's concern.
- **Each parameter's elided allocator is its own.** `fun both(a: Box<i64>, b: Box<i64>) -> Box<i64>` is an error that
  asks for one `A` to be written for both.
Elision of type parameters is new: RFC-0293 needs to state it, and RFC-0067 states the same rules for anchors (its
section 7; the global heap in a field is its rule 4, an allocator that borrows from nothing), and RFC-0248's default
parameter *values* are a different feature.

**4. The constructing allocator is resolved from scope.** `Box::new(v)` takes its `A: Alloc` as a resolved parameter
(RFC-0293 section 6): the one installed allocator in scope whose type fits, or the global heap when none is installed.
Opening an arena installs it:

```metel
Arena::with(|arena| {                         // installs `ArenaRef<'(arena)>` for this scope
    let root := Box::new(Node(value = 1));    // Box<Node, ArenaRef<'(arena)>>
    walk(&root);                              // `walk` takes any `Box<Node>` (rule 3)
});
```

Resolution is by type, never by depth. Brands make two arenas two types, so an expected type that names one, such as
`Box<Node, ArenaRef<'(outer)>>`, chooses it. When two installed allocators fit and nothing names one, as for `Box::new(v)`
inside two nested `Arena::with` scopes, the call is an error that lists both, and the program names the allocator in the
expected type or passes it explicitly. The innermost allocator does not win: an arena scope added around existing code
would silently change where every allocation inside it goes (RFC-0113, which records that the refused RFC-0065 tried
that rule and reverted it). The mechanism is RFC-0113's context parameters or an effect handler (RFC-0140, RFC-0245); it should be decided together with
effects, so that where memory comes from has one mechanism.

**5. Running out of memory is decided where the allocator is installed.** The installed allocator chooses what a failed
allocation does: panic (the global heap's default, RFC-0289 section 8), abort, or end the installing scope with an error, which a
`try` block turns into a `Result` for the whole computation. There are no `try_` forms of allocating functions. This
needs the effect design to let an allocator end a scope.

**6. Validity is an origin.** Resetting or dropping an arena needs `&var arena`, which by the ordinary borrow rule
conflicts with every live `ArenaRef<'(arena)>` anchor, so it is rejected while any box of the arena lives, including a
box whose target was moved out and that still releases through the arena (section 6.4). No box outlives its arena or
survives a reset, and `Box::into_own` returns an owning reference bounded by `A`'s origin (below). Forgetting an arena box is harmless, since its free does nothing. This is the argument RFC-0139's
garbage-collected arenas use.

**7. `Box` stays a heap pointer.** Inline storage (a small box held in place, owned `dyn A` inline when small, RFC-0274 section 8
rule 8, option D) is a type of its own over RFC-0143's storage, not a parameter of `Box`.

*Note (2026-12-29, language owner).* Allocation as an effect, the marker label (RFC-0245 open question 7) and the
mechanism of rules 4 and 5 (an `Alloc<A>` operation effect, whose handlers are allocators, or RFC-0113's context
parameters), is decided in metel-core#2622. Under the effect, rule 3 gains a source for an elided result allocator,
the function's `Alloc<A>` row entry; rule 4's resolution by type is the selection of a row entry by type, with no
shadowing; and rule 5 is a handler ending its scope. Rules 1, 2, 6 and 7 do not change: release keeps the row of
sections 6.4 and 6.5 but needs no handler, since a destructor runs wherever the value is dropped.

What this needs before it can be specified:

- anchors (RFC-0067, #2557), for `ArenaRef<'a>`;
- elision of type parameters in RFC-0293's terms (rule 3);
- allocation as an effect or as resolved parameters, decided with effects (rules 4 and 5);
- RFC-0143's rewrite, for `Alloc`, `Dealloc` and the allocator families.

**Review notes (moved with the section, 2026-12-26, RFC-0289 adversarial review).**

- **Not every program survives adding `A`.** With each parameter's elided allocator its own (rule 3),
  `fun pick(a: Box<i64>, b: Box<i64>) -> Box<i64> { a }`, valid while `Box` has only the global heap, becomes an error
  asking for one `A`. The parameter therefore needs a migration, written `A` or a tool, which this section owes before
  it is specified.
- **Giving the storage to the allocator: `Box::into_own`** *(added 2026-12-26, for RFC-0301 section 6 option C)*.
  `Box::into_own(b: Box<T, A>) -> &own T` consumes the box without releasing its storage; ownership of the value passes
  to the returned owning reference, whose anchors are `A`'s. For `ArenaRef<'(arena)>` the result is `&own(arena) T`,
  and the storage is reclaimed by the arena's reset, which the reference's loan keeps from happening while it lives. For
  `Global` the reference borrows from nothing and the storage is never freed, as Rust's `Box::leak`, but the value is
  still dropped by the reference (RFC-0301 section 8). For a pool or slab, the block stays allocated until the pool
  itself is dropped or reset. It replaces the `Box::leak` this section planned, and no allocator marker decides it: an
  earlier draft's `ReleasesNothing` was dropped the same day.
- **Reset needs no live box.** Rule 6 as revised: a reset while a box, or an owning reference from `into_own`, lives is
  an error, not an end to its anchor.
- **Unsizing keeps the allocator** *(moved from RFC-0289 section 6)*. `extend<T: ~Sized, A: Dealloc> Box<T, A>:
  CoerceUnsized;`. The target is `T`, wherever it stands among the parameters. The conversion keeps `A`, the release
  capability and every other field, as well as the address, provenance and anchors, so `Box<[T; N], A>` converts to
  `Box<[T], A>` by the unsizing conversion of the spec (`spec.types.sized.unsizing.legality-1`), at its positions. A
  wider box, one whose release capability is a handle (rule 2), stays wider. Release reads the element count from the
  metadata to recover the layout it frees, `Layout::array<T>(len)`, a length of zero included, which is why a
  run-time-length box (section 6.6) records its length exactly and never its capacity.

**Where this section goes past shipped precedent.** No language ships an allocator parameter that is also an anchor, with
elision making it generic. Rust's `Box<T, A = Global>` (`allocator_api`) has been unstable since 2016, for the reasons in
this section's table; Rust's arena boxes (`bumpalo`'s `Box<'a, T>`, `typed-arena`) are a separate handle type per arena,
the option set aside in RFC-0289 alternative 10; Zig and Odin pass or install allocators but check no ownership. Each answer in
this section's table is untested in any language, and review should test them before they are specified:

- **Elision as "any allocator".** That generic code over a left-out `A` does not split, that its extra instantiations are
  acceptable, and that a result's left-out `A` is always determined: the one input allocator, or an error when inputs
have different allocator types (`fun choose(a: Box<i64>, b: Box<i64>) -> Box<i64>` with two generic allocators asks for
`A` to be written). RFC-0067 section 7 rule 3 is the analogous rule for anchors; it chooses origins, not allocator types.
- **The anchor inside `A`.** That an `ArenaRef<'a>` holding the arena's borrow gives the same guarantees as a box with its
  own anchor slot: no box outlives a reset, and a branded arena's boxes are never mixed with another's (RFC-0242
  section 4).
- **Storing only the free capability.** That one pointer is enough for the global heap and arenas, and that the layout
  rule behind it (#2515) holds for every zero-sized allocator.
- **Allocators resolved from scope.** That the mechanism (RFC-0113, RFC-0140, RFC-0245) resolves the constructing
  allocator without ambiguity, and that failure handled where an allocator is installed (rule 5) composes with effects.

## 10. Struct-owned allocators and owning custody capsules

The useful motivation from RFC-0068 survives: a parser can own an arena and nodes allocated within it. The following *naive* declaration is not automatically sound merely because fields have a favorable drop order:

```text
// NOT sufficient under ordinary freely movable/partially movable structs.
struct Parser<@s> {
    arena: BumpArena<@s>,
    nodes: List<ArenaBox<AstNode, @s>>,
}
```

The implementation must control generativity and escape of `@s`, prevent premature movement or destruction of the custodian, and disallow partial moves that would expose dependent handles after arena teardown.

The intended abstraction is an **opaque owned custody package**, conceptually:

```text
Parser = exists @s . {
    arena: BumpArena<@s>,
    nodes: List<ArenaBox<AstNode, @s>>
}
```

The package transfers storage and dependent values together, enforces correct teardown, and exposes safe methods without leaking the hidden identity. Ordinary callers still write `Parser::new(source)`.

An implementation-ready mechanism for dependent owning packages is a **blocking prerequisite** for claiming that arbitrary struct-owned allocators are safe. This RFC does not pretend that synthesized field drop order alone solves self-dependency, partial moves, or pinning.

---

## 11. Well-formedness, variance, and concurrency

### 11.1 Dependency preservation

If a value's type contains handles depending on `@s`, transferring, storing, or returning that value must preserve the dependency. A wrapper cannot erase it merely by omitting an explicit `depends valid(@s)` clause. A generic function must be checked against a signature that exposes the necessary dependency/effect information; it cannot rely on checking particular later instantiations to repair an unsound abstract body.

A value containing a dependent handle cannot be placed in storage whose custodian might be revoked first, unless the owning package proves that destruction/movement order and escape rules preserve validity. Storage identity equality is rigid; a handle in `@a` is not interchangeable with one in unrelated `@b` without an authorized transfer that creates a new valid allocation or custody arrangement.

### 11.2 Variance

Rigid storage identities should not be treated as ordinary borrow lifetimes merely because both are represented by region indices internally. Storage identity is not generally covariant by time shortening. Variance of a container in `T`, `@s`, or an authority parameter depends on the representation and operations it supports and must be justified independently.

### 11.3 `Send` and `Sync`

Neither `Alloc<@s>` nor `RawStorage<@s>` automatically implies `Send` or `Sync`. Crossing a thread or fiber boundary depends on the block's ownership protocol, the custodian's thread-safety, `T`'s own requirements once initialized, and the synchronization of release and shared-access operations. A local arena's storage identity cannot be smuggled across threads merely by hiding it behind an opaque block.

---

## 12. Metel-Core model and soundness obligations

RFC-0241 should model at least:

- A set of storage domains `S`, a set of allocation identities `B`, and a set of initialized object identities `O`.
- A backing relation `backedBy(b, s)` and an optional object-occupancy relation `occupies(o, b, range)`.
- Per-allocation extent, alignment, provenance, initialization state, and exclusive release authority.
- `valid(s)` and (where needed) epoch validity; checked revocation effects.
- Ownership of initialized objects separately from ownership of raw allocations.
- Live access witnesses, loan compatibility, and location-stability obligations.

The following are required invariants, not claims of proved theorems:

**A. Nonoverlap and authority conservation.** Independently live allocations with nonzero usable bytes cannot confer exclusive authority to overlapping bytes. Partition and transfer operations conserve the ability to release the parent exactly once.

**B. No fabrication.** Safe code cannot manufacture `RawStorage` from arbitrary bytes, forge an allocation identity, claim an initialized `T` from uninitialized storage, or grant an exclusive access witness without authorization.

**C. Custody preservation.** For every live safe block or object whose usability depends on `@s`, `valid(@s)` holds. A transition revoking `@s` is rejected unless the necessary dependents have been safely discharged or transferred to an independent valid custodian.

**D. Stable direct references.** If `&r T` or `&r var T` is live, the target remains initialized, its location remains stable during `r`, and access conflicts are prevented. A live borrow is not invalidated by an unrelated allocation, resize, teardown, or GC operation.

**E. Destruction accounting.** A `T` destructor runs at most once for one initialized object, and every required destructor obligation is discharged or transferred before the corresponding storage is reused or released. Skipping cleanup is not permission to reaccess invalid storage.

**F. Failure safety.** Any allocation, initialization, or resizing failure leaves the program in a valid state with no duplicated authority and no fabricated initialized object.

**G. Generic and destructor effects.** Revocation performed through an implicit destructor, a generic wrapper, or a called function is subject to the same checks as an explicit `revokes @s` operation. Dependency and effect abstraction must be sound under separate compilation.

**H. Storage primitives meet the drop rule (section 6.4).** Each primitive behaves on drop as its struct reading says.
These are the only trusted facts among the drop checker's storage rules; other std types with native destructors carry
their own contracts. Each is a proof obligation, on every exit, a panic in an element's drop included:

| Primitive | Obligation |
|---|---|
| `Owned<T, A>`, `OwnedBuffer<T, A>` | each initialized value is dropped exactly once, in index order, then the block is released once by `A::dealloc` and the capability dropped |
| the same | nothing borrowed outside `T`'s values and `A` is touched, and nothing outside `T::Effects`, `dealloc`'s row and `A::Effects` is performed |
| the same | the unsafe operations (adopting a block, setting the length, assuming slots initialized) keep the above only under their stated preconditions |
| `Counted<T, A, C>` (RFC-0074 section 2a) | the strong handle that brings the strong count to zero drops the `T` once; the strong handles hold one weak count, given up only after that drop |
| the same | the handle that brings the weak count to zero releases the allocation once; a count update touches only its own header; count overflow aborts |
| the same, `Atomic` | the `T`'s drop follows every other strong handle's last use, and the release follows the drop and every weak handle's last use (release decrements, acquire before the drop or release) |
| the same, `Atomic`, `try_unwrap` | a successful claim acquires before touching the `T`, so it sees every other strong handle's writes; the `T` is either dropped or moved out, exactly once; giving up the implicit weak count is a release decrement that publishes that, and only the final weak decrement reclaims, after an acquire (RFC-0074 sections 2.5 and 3.2) |

The formal model proves each primitive as a trusted operation (RFC-0241 sections 5.4 and 5.6; whether in Lean 4 or
Rocq+Iris is not decided), separately from verifying library bodies built on it. Until then an implementation may check
them at run time in a debug mode, detecting a double drop, a double release, an initialized prefix that is not exact,
or a count overflow. That is not required by this RFC.

The raw implementation of an allocator is an explicit trust boundary. The compiler can check safe derivations from legitimate block and object capabilities, but it cannot deduce the nonoverlap or allocator-implementation invariants from arbitrary unsafe machine code. The unsafe contract and its verification obligations must therefore remain visible.

---

## 13. Worked acceptance and rejection tests

These programs describe the **intended future type-system behavior**, not behavior currently implemented in 0.16.0. For brevity, error handling is omitted where it does not affect the property under test.

### 13.1 Independent arena allocations: accept

```text
var a := arena.alloc_box(10)?;
var b := arena.alloc_box(20)?;
let x := a.borrow_mut();
let y := b.borrow_mut();
*x = 11;
*y = 21;
```

Two distinct affine allocation owners yield disjoint exclusive target permissions, even though both depend on `@s`.

### 13.2 Allocate while a different object is borrowed: accept

```text
var a := arena.alloc_box(10)?;
let x := a.borrow();
let b := arena.alloc_box(20)?;
println(*x);
```

The arena can allocate without invalidating `a`; the shared borrow does not borrow the arena object itself for its entire duration.

### 13.3 Revoke storage with a live dependent: reject

```text
let a := arena.alloc_box(10)?;
arena.dispose(); // Error: a depends on valid(@s).
println(a.borrow());
```

The rejection must also occur if `dispose()` is hidden in a helper, a generic function, or a destructor.

### 13.4 Two owners for one raw block: reject

```text
let raw := arena.allocate(Layout::of<i64>())?;
let first := core::init_owned(raw, 10);
let second := core::init_owned(raw, 20); // Error: raw moved/consumed.
```

### 13.5 Read raw storage as initialized `T`: reject

```text
let raw := arena.allocate(Layout::of<i64>())?;
let x: &i64 := raw.borrow(); // Error: no initialized i64 exists.
```

### 13.6 Relocate while a view is live: reject

```text
var values := List::new();
values.push(10);
let view: &[i64] := values.as_slice();
values.push(20); // Error while view remains live, even if spare capacity exists.
println(view[0]);
```

### 13.7 Attempt to reset an occupied arena epoch: reject

```text
let a := arena.alloc_box(10)?;
arena.reset(); // Error: current epoch has a live dependent.
```

### 13.8 Reallocate uninitialized block, preserving failure ownership: accept

```text
// Schematic optional operation; error returns the original block.
let raw := arena.allocate(Layout::array<u8>(64)?)?;
let resized := try_resize(raw, Layout::array<u8>(128)?)?;
```

An implementation must document how the original block is returned or retained if `try_resize` fails.

### 13.9 Rooted GC access: accept only under guard

```text
let root := gc.root(gc.alloc(Node { value = 1 }));
gc.with_ref(root, |node| {
    println(node.value);
});
// Returning node by direct reference outside the guard is rejected.
```

These cases should become small Metel-Core preservation and rejection obligations before implementation decisions are treated as settled.

---

## 14. Interaction with existing RFCs and supersession

Six earlier allocator RFCs have been refused. Their rows below describe which ideas this draft carries forward. The proposed changes to active RFCs require acceptance and reconciliation of the affected text.

| RFC | Relationship to this replacement |
| --- | --- |
| **RFC-0063 — Allocator Handles** (`6-refused`) | **First-class allocators and storage.** Retains first-class allocators and instance-level identity; replaces `@a T` / `@a expr` as a universal pointer/placement foundation with `Alloc<@s>` returning affine raw blocks. |
| **RFC-0065 — Allocator and Lifetime Ergonomics** (`6-refused`) | **Elision.** Drops automatic `@`-allocation/tag elision; retains ordinary borrow/lifetime-elision questions for RFC-0067/0122 and defers optional allocator-context inference. |
| **RFC-0066 — Allocated Value Extraction** (`6-refused`) | **Revised and narrowed.** Preserves explicit extraction and double-drop constraints but makes move-out conditional on a handle's ownership/reclamation protocol, not on a universal allocator pointer category. Aligns with RFC-0185. |
| **RFC-0068 — Struct-Owned Allocators** (`6-refused`) | **Struct ownership through custody.** Retains the use case, but makes safe owning-custody packages an explicit prerequisite; ordinary drop order alone is not a sufficient proof. |
| **RFC-0073 — AutoAlloc** (`6-refused`) | **Recast as an optional allocation policy.** Compiler selection must not weaken stability, validity, extraction, or concurrency guarantees. |
| **RFC-0077 — Allocator Generics** (`6-refused`) | **Allocator generic parameters.** Separates `A: Alloc<@s>` (runtime capability and policy) from bare `@s` (storage identity), and requires independently justified variance/dependency well-formedness. |
| **RFC-0141 — Aspect Objects: Explicit Allocator Placement** (`2-accepted`) | **Proposed supersession of `@[r] dyn Aspect` placement syntax.** Explicit allocation is preserved through an owning library handle and existing object metadata/vtable requirements from RFC-0008. |
| **RFC-0143 — previous text** (`1-under-review`) | **Direct replacement.** Removes `T@a`, `place a expr`, allocator-selected `Handle<T>` as foundational features; retains and strengthens the raw runtime-buffer substrate identified there. |
| **RFC-0242 — Library-Defined References and Generalized Place Access** (`0-draft`) | **Foundational prerequisite.** Supplies storage validity dependencies, checked revocation, target-bound ownership/access witnesses, and custodian contracts. The *revised* RFC-0242 is intended; reconcile if its repository version differs. |
| **RFC-0241 — Metel-Core** (`0-draft`) | **Validation companion.** Formalizes preservation, access, custody, and release invariants before implementation. |
| **RFC-0159 — Abstract Regions and a Dedicated Identity Channel** (`1-under-review`) | **Compatible intended substrate, new syntax decision.** Storage identities use `@s`, borrow regions use `&r`, brands use `'b`; they may share an internal region-index representation, but not semantics. |
| **RFC-0076 — Brand Types** (`1-under-review`) | **Orthogonal.** Keeps generative brands `'b` for authority/gating; brands do not prove storage liveness or allocation disjointness by themselves. |
| **RFC-0067 — Lifetime Anchors** and **RFC-0122 — Borrow Checking** (`1-under-review`) | **Generalized by RFC-0242.** Preserve sound reference lifetime/exclusivity goals; dependent storage validity is not an exclusive borrow of an allocator, and returned access keeps the relevant loan/custody requirements. |
| **RFC-0071 — Ownership and Move Semantics** (`3-integrated`) and **RFC-0089 — Linear Types** (`2-accepted`) | **Foundational.** Raw blocks are affine by default; mandatory release/discharge is an optional stronger obligation governed by linearity. Initialization and partial moves must preserve object/drop state. |
| **RFC-0026 — Unsafe Blocks** (`0-draft`) | **Implementation prerequisite.** Defines or coordinates the trusted `unsafe` vocabulary and how allocators may establish raw block resources. |
| **RFC-0133 — From-Metel List: Runtime-Sized Buffer Gap** (`0-draft`) | **Directly addressed at the design level.** Adds checked runtime-sized raw allocation and initialization-state requirements; does not claim that the evaluator implements them yet. |
| **RFC-0053 — Fixed-Size Arrays**, **RFC-0054 — List**, **RFC-0124 — Sequence Types**, **RFC-0126 — Borrowed View**, **RFC-0171 — Prefix Array Syntax**, and **RFC-0172 — Sized/Unsized Kinds** | **Collection integration.** Fixed-size `[T; N]` remains owned. The revised RFC-0242 proposes `[T]` as an unsized payload and explicit `&[T]` / `&var [T]` borrowing, a substantive revision to the currently implemented bare `[T]` view semantics. `OwnedBuffer` supplies raw dynamic backing for `List`. |
| **RFC-0139 — Garbage-Collected Allocators** (`1-under-review`) | **Reframed, not resolved.** GC can use raw allocation internally but is not forced to expose `Alloc` for movable objects. Root completeness, finalization of affine contents, cross-arena edges, and concurrency remain independent blockers. |
| **RFC-0008 — Aspect Objects** and **RFC-0185 — Remove Type-Directed Dereference** | **Preserved behavior.** Vtable/object-safety semantics remain separate from storage policy; implicit extraction is not reintroduced. |
| **RFC-0113 — Context Parameters**, **RFC-0082 — Associated Types**, **RFC-0093/0095 — Metadata/Comptime Syntax** | **Adjacent design dependencies.** This RFC does not commit to context-driven allocator omission, unrestricted generic associated handle families, or restoring prefix `@` metadata at the expense of `@s` storage identities. |

Existing RFCs **retain their actual statuses** while this replacement is reviewed. After acceptance, affected documents, reference spec, registry/indices, and tracking issues must be updated through the RFC process; this file alone is not a silent status transition.

---

## 15. Alternatives considered

1. **`Alloc` returns `RawPtr`.** Small interface, but raw pointers erase provenance, unique release authority, and typed initialization guarantees that higher-level safe abstractions would otherwise have to rebuild manually. Rejected as the safe foundation; raw pointers may still exist within unsafe implementations.
2. **`Alloc` selects `Handle<T>`.** Closest to the previous RFC-0143 and RFC-0139. Convenient for `place`, but makes ownership and GC policies part of the low-level allocator contract. Rejected as the foundation; a typed high-level layer can still expose associated handle types where useful.
3. **Make `allocate<T>` mandatory.** Couples storage acquisition to object initialization and excludes raw runtime-sized buffers; a poor fit for `List` and custom containers. Rejected.
4. **Make `Reallocate` mandatory.** Forces a capability some arenas/pools cannot provide and complicates stabilization and pinning. Rejected; resizing is optional.
5. **Treat every allocation as a long-lived mutable borrow of its allocator.** Prevents bulk teardown but also blocks independent allocations and can conflate distinct object targets. Rejected in favor of validity dependencies plus allocation-local access authority.
6. **Let GC weaken `RawStorage` stability.** Would make arbitrary direct references unsound unless every client understood collector relocation. Rejected; moving GC uses a different managed-object protocol or pinned blocks.
7. **Require an arbitrary user-defined layout language now.** Not necessary for checked contiguous buffers. Rejected for this RFC; composable dynamic layouts remain a future extension.

---

## 16. Risks and open questions

The architectural boundary is proposed as settled **within this replacement**, but these questions require answers before implementation or acceptance that claims a complete safe library protocol:

1. **Trusted block-establishment vocabulary.** Exactly which unsafe/compiler primitives establish a `RawStorage` implementation, provenance, disjointness, and release authority? Should `RawStorage` be sealed initially?
2. **Release-ticket representation.** How is an independent block's reclamation capability encoded, especially when the allocator requires internal synchronized mutation? Is ordinary `Drop` sufficient or is an explicit linear retirement token necessary for certain allocators?
3. **Generativity and owning packages.** How do allocator constructors create a fresh `@s` and how do opaque owners package their own arena with values depending on that identity? Which moves and field projections must be forbidden?
4. **Generic checking and effects.** How are `revokes @s`, implicit destructors, field-wise dependencies, and abstract generic functions represented so that separate compilation cannot hide invalidation?
5. **Initialization under failure and partial construction.** What is the minimal typed builder protocol, including cleanup for linear or non-discardable elements and behavior under panics/effects?
6. **API surface and ergonomics.** Is `unsafe aspect` the right surface for `Alloc`? Should `RawStorage` be a sealed marker plus intrinsics? Is optional `place` justified by real generic APIs once typed constructors are usable?
7. **Zero-sized and over-aligned allocations.** Define address/provenance equality, allocation identity, and rejected/unsupported layouts precisely.
8. **Reallocation and pinning.** Which optional resize contracts preserve or return the old block on failure, and what generic movability constraints are needed for typed buffer growth?
9. **Concurrency and GC.** Precisely which block and custodian protocols permit `Send`/`Sync`, and how do collectors establish root/guard stability independently of the raw allocator foundation?

10. **Drop checking (added 2026-12-23).** Drop checking trusts global-heap `Box<T>` and `List<T>`'s buffer to use only
    what dropping their elements uses (`spec.ownership.borrow-checking.liveness.legality-4`, RFC-0122); storage in any
    other allocator is a type whose destruction is not known until this RFC states its fact. Proposed in section 6.4:
    one rule over the storage primitives. Dropping `Owned<T, A>` or `OwnedBuffer<T, A>` uses what dropping its `T`s
    uses plus every anchor in `A`, also where `A` is inferred. `Box`, `List` and user containers built on these
    primitives are checked by their fields, and code built directly on `RawStorage` gets no trusted fact.

11. **Left to other RFCs by section 6.4 (adversarial review, 2026-12-24).**
    - **Unsized payloads** (RFC-0172 section 3b for the length metadata, RFC-0289 section 6 for the release contract of
      an owning pointer): `Owned<[T], A>`'s metadata carries the length, which both the element drops and the release
      use.
    - **Erasure** (RFC-0274 sections 6 and 8, RFC-0305 clause 7 and section 4): packing a `Box<T, A>` into
      `Box<Dyn<P>, A>` keeps the concrete destructor, the layout, the payload's anchors and drop bound, and `A` with
      its `dealloc` row. A conversion cannot shed them, so a boxed `Guard<'d>` whose drop performs `Mutate<'d>` fails a
      markers-only pack.
    - **The collected heap** (RFC-0139 sections 4 and 5): whether a manual `Trace` implementation is restricted
      transitively, so that a destructor cannot read a neighbour that was already swept, independently of rows.

12. **Decided (language owner, 2026-12-24): section 6.4's model and section 6.5's mitigations.**
    - ~~**The size of the model.**~~ Decided 2026-12-24:
      - section 6.4 states the rule as a struct reading, "a primitive drops as a struct of its initialized values and
        its capability, then calls `A::dealloc` once", so the four-part "release summary" is no longer a term of its
        own;
      - errors name the allocator and never the model, and the global heap never appears (a non-normative note in
        section 6.4);
      - the trusted contracts are one list of proof obligations under invariant H, with debug run-time checks
        allowed but not required.
    - ~~**Naming destruction in a written row.**~~ Decided 2026-12-24: the `drops(x)` value form is withdrawn in favour
      of RFC-0305's `Discard` direction (`T::Effects`), written rows are complete (RFC-0305 open question 7), an elided
      allocator in an `effects` clause follows the result-elision rule, and a projection on a concrete type is written
      unqualified when unambiguous (`Box<Guard<'d>>::Effects`, section 6.5 item 3).
    - ~~**Allocator elision compared with anchor elision.**~~ Decided 2026-12-24 (section 9.4, rule 3):
      allocators follow anchors where an allocator allows it, and differ where being a type requires.
      - **Follows anchors:** a `let` annotation infers its allocator, and a method's result and `effects` clause take
        the receiver's.
      - **Differs on purpose:** with inputs of distinct allocator types and no receiver the result is an error, with no union; and an elided
        allocator is instantiated, not erased.

These are not an excuse to reopen the architectural split. They are the concrete obligations needed to make that split safe and implementable.

---

## 17. Suggested implementation and verification sequence

1. **Formal model:** add storage blocks, allocation identities, initialization state, release authority, validity domains, and revocation to RFC-0241's Metel-Core stages.
2. **Minimal trusted primitives:** specify and validate block acquisition/retirement and one-element initialization, first with a built-in heap implementation.
3. **Safe unique ownership:** build and test `Unique<T, B, @s>` (or an equivalent opaque owner) with independent borrowing and correct destruction/extraction.
4. **Arena instance identity:** introduce generative `@s`, `depends valid(@s)`, and checked revocation; verify that independent arena blocks can be allocated and borrowed simultaneously.
5. **Runtime-sized buffer:** add checked array layout arithmetic, initialized-prefix tracking, and `OwnedBuffer<T>` with basic allocate-and-move growth.
6. **Optional capabilities:** prototype `Reallocate`, pool allocation, and higher-level typed-allocating aspects without changing the base `Alloc` contract.
7. **Owning capsules and GC integration:** address externally dependent structures and moving collectors only after their respective safety protocols are explicit.
8. **Reconcile the RFC corpus:** update affected accepted RFCs, reference specifications, and examples only after substantive review and proof/prototype gates pass.

Each stage should include rejecting tests from section 13, not just success-path examples. A successful tree-walking evaluator run does not substitute for static ownership and lifetime enforcement.

---

## References

- [RFC-0242 — Library-Defined References and Generalized Place Access](../0-draft/rfc-0242-library-defined-references-and-generalized-place-access.md) — proposed revised custody/validity/access model.
- [RFC-0241 — Metel-Core](../1-under-review/rfc-0241-metel-core-a-formal-semantic-foundation-for-metel.md) — formal semantic foundation.
- [RFC-0063 — Allocator Handles](../6-refused/rfc-0063-allocator-handles.md).
- [RFC-0065 — Allocator and Lifetime Ergonomics](../6-refused/rfc-0065-allocator-ergonomics.md).
- [RFC-0066 — Allocated Value Extraction](../6-refused/rfc-0066-allocated-value-extraction.md).
- [RFC-0068 — Struct-Owned Allocators](../6-refused/rfc-0068-struct-owned-allocators.md).
- [RFC-0073 — AutoAlloc](../6-refused/rfc-0073-auto-alloc.md).
- [RFC-0077 — Allocator Generics](../6-refused/rfc-0077-allocator-generics.md).
- [RFC-0141 — Aspect Objects: Explicit Allocator Placement](../6-refused/rfc-0141-aspect-objects-explicit-allocator-placement.md).
- [RFC-0139 — Garbage-Collected Allocators](rfc-0139-garbage-collected-allocators-and-allocator-determined-pointer-types.md).
- [RFC-0159 — Abstract Regions and a Dedicated Identity Channel](rfc-0159-abstract-regions-and-a-dedicated-identity-channel.md).
- [RFC-0133 — From-Metel List: the Runtime-Sized Buffer Gap](../5-superseded/rfc-0133-from-metel-list-the-runtime-sized-buffer-gap.md).
- [RFC-0172 — Sized and Unsized Kinds](../0-draft/rfc-0172-sized-and-unsized-kinds-and-a-generalized-unsizing-coercion.md).
- [RFC-0124 — Sequence Types](rfc-0124-sequence-types-fixed-arrays-slices-and-the-growable-list.md).
- [RFC-0122 — Borrow Checking](rfc-0122-borrow-checking.md).
- [RFC-0067 — Lifetime Anchors](rfc-0067-lifetime-anchors.md).
- [RFC-0076 — Brand Types](rfc-0076-rc-brands.md).
- [RFC-0026 — Unsafe Blocks](rfc-0026-unsafe-blocks.md).
- [RFC-0071 — Ownership and Move Semantics](../3-integrated/rfc-0071-ownership-and-move-semantics.md).
- [RFC-0089 — Linear Types](../1-under-review/rfc-0089-linear-types.md).
- [RFC-0185 — Remove Type-Directed Dereference](../4-implemented/rfc-0185-remove-type-directed-dereference.md).

---

## Decision

**Outcome:** *(pending)*

**Target:** *(to be set through the RFC process)*

**Acceptance preconditions:** Explicit agreement with the revised RFC-0242 semantics; a sound trusted `RawStorage` establishment/release contract; a checked story for `@s` generativity and revocation (including generic destructors); proof/prototype results for independent arena allocations and runtime-sized initialization; and a reviewed migration/supersession plan for the accepted allocator cluster.
