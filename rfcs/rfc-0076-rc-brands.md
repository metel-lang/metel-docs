---
id: rfc-0076
title: "Generative Brands and Their Applications"
date: '2026-06-29'
status: draft
tracking: 'https://github.com/metel-lang/metel-core/issues/849'
updated: '2026-12-22'
bucket: core
---

> **Draft basis.** Depends on RFC-0063 (Allocator Handles), RFC-0071 (Ownership and
> Move Semantics), RFC-0072 (Negative Bounds). Introduces brands as a general
> language feature: phantom type parameters that carry unforgeable allocation-site
> identity. `Rc` and `Arc` (RFC-0074) using brands for precise alias analysis is one
> application among several. Scheduling moved the RFC to under review on 2026-08-27;
> these dependencies and unresolved questions still block acceptance.

> **Drift audit — 2026-07-21.** Fixed mechanically: RFC-0063's title (`Region Handles` →
> `Allocator Handles`), its retired `@[r] T` bracket syntax (then `@a T`, itself refused since; the owning pointer is now `Box<T, A>`,
> RFC-0289 and RFC-0143 section 9.4, metel-core#2517), and the
> `BumpRegion`/`AutoRegion` type names (now `BumpAlloc`/`AutoAlloc`). Flagged but *not*
> fixed: the "Why regions do not need explicit brands" section rests on RFC-0063's
> abandoned triple-duty premise and needs re-derivation (see the note there). Added:
> Unresolved Question on binding-site brands, raised while asking whether `&T` could become
> `Ref<T, 'b>`.

> **Status — under review (2026-08-27).** Scheduled for v0.20.0 identity-substrate work under metel-core#849

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Narrowed 2026-12-21 to generative brands (language owner, metel-core#2116).** What a brand is (its kind, freshness,
> rigidity, introduction, non-escape) moved to RFC-0067 section 3 and RFC-0291; this RFC keeps the primitive brand block
> and what brands are for. It no longer depends on RFC-0063 (refused). Its "Why regions do not need explicit brands"
> argument is removed with it: arenas take a loan, and a brand only where identity matters (RFC-0242 section 4).

> **Respelled 2026-12-21** for RFC-0067's merged anchors (language owner): brands are anchors opened at a binding,
> written `'b` and declared `<'b>`; they hold no loans (RFC-0067 section 3). `borrow_mut` names the token in its result's
> anchor, so the token stays borrowed while the result is live.

## Summary

A **generative brand** is an identity that a type carries and that no other value shares: two `Rc<Node, 'b>` handles
with the same brand reach one cell, and handles with different brands reach different cells. This RFC is about what
brands are *for*: alias analysis for shared pointers, arena identity, capability tokens, token-gated access, typestate
and handler identity (section *Applications*).

What a brand *is* is no longer specified here (narrowed 2026-12-21, metel-core#2116):

| Question | Owner |
|---|---|
| The kind: one concept with lifetimes, an anchor that holds no loans, written `'b` | RFC-0067 section 3 |
| Freshness and rigidity: an opened anchor is a rigid placeholder, distinct from every other | RFC-0067 section 3, rules 1 and 2 |
| Introduction: opening an `exists<'b> ..` at `let`, and `with b := ..;` for a callback that receives `'b` | RFC-0291 |
| Non-escape and hiding: a pack hides an anchor only where it was minted or opened by value | RFC-0067 section 3, rule 4; RFC-0274 |
| Distinctness as a bound, `where 'a # 'b` (RFC-0270's disjointness) | deferred, metel-core#2576 |

Brands carry no run-time data and are erased.

---

## Motivation

Several designs need to tell apart values of one structural type by identity:

- `Rc<T, 'b>` and `Rc<T, 'c>` are pointers to different cells. Without brands no type says "does not alias this cell".
- Two arenas opened in one function allocate into different storage. Their boxes must not be mixed where identity
  matters (RFC-0242 section 4).
- A capability token for one resource must not open another.

Lifetimes alone do not give this: a loan says how long something is borrowed, not which owner it is. RFC-0067 makes the
two one concept, and an anchor opened at a binding, holding no loans, is the identity.

---

## How the applications use brands

- **Fresh per construction.** A constructor returns a package, `fun Rc::new(v: T) -> exists<'b> Rc<T, 'b>`, and `let`
  opens it with a fresh brand (RFC-0291). Two `Rc::new` calls give two brands. No allocation-site mechanism of its own
  is needed.
- **Kept by derivation.** `fun clone(&self) -> Rc<T, 'b>` returns the receiver's brand, so a clone is known to alias.
  Whether a brand is fresh or kept is read from the signature (an `exists` result, or a brand of an input), never
  inferred from a body.
- **The primitive.** `brand 'b { .. }` opens a fresh `'b` for the block, and `with_brand(once fun<'b>(PhantomBrand<'b>)
  -> R)` is its function form; `PhantomBrand<'b>` is a zero-sized std value that carries a brand and nothing else.
  RFC-0291's openings at `let` and `with t := with_brand();` mean these (its section 7), and ordinary code writes those.
  The applications below use the block where the scope of a brand is the point.
- **Elided where written code does not need it.** `let a := Rc::new(n);` needs no annotation; a brand appears in
  signatures that relate two values and in error messages that need it. Where a stateful type's brand parameter may be
  left out is RFC-0290 open question 8.

---

## Applications

### Shared pointer alias analysis (RFC-0074)

`Rc<T, 'b>` and `Arc<T, 'b>` carry a brand identifying their backing cell. Clone
preserves the brand. `NotCapturing<Rc<T, 'b>>` becomes a precise alias exclusion: it
excludes same-brand bindings (aliases of the same cell) and allows different-brand
bindings (independent cells).

```metel
let a := Rc::new(Node { val = 1 });   // a: Rc<Node, 'a>
let b := a.clone();                   // b: Rc<Node, 'a> — same cell
let c := Rc::new(Node { val = 2 });   // c: Rc<Node, 'c> — different cell

// NotCapturing<Rc<Node, 'a>> excludes b (same brand), allows c (different brand)
// Future: RcToken<'a> gates exclusive write access to the 'a cell (RFC-0074 §6.1)
// Present: a.get_mut() returns None because b is a live alias
```

Different brands mean different cells only because a brand cannot be re-packed while another value mentions it
(RFC-0067 section 3, rule 4) and because brands opened through a shared reference are not counted as distinct (RFC-0274
section 3, rule 3). Without those rules a clone packed as `exists<'b> Rc<T, 'b>` and reopened would carry a second name
for the same cell.

### Arena identity

A plain `Arena`'s boxes hold a loan of the arena (`Box<T, ArenaRef<'(arena)>>`, RFC-0143 section 9.4), which keeps it
from being reset while they live, and boxes of two arenas can be mixed. Boxes that must also be told apart from another
arena's come from a separate type, `BrandedArena<'b>`, which carries a brand opened when it is made (RFC-0242 section 4
and open question 4, RFC-0291):

```metel
let arena1 := BrandedArena::new();                  // exists<'b> BrandedArena<'b>, opened as 'arena1
let arena2 := BrandedArena::new();                  // a second fresh brand, 'arena2
let x := arena1.alloc(Node(val = 1));               // identity 'arena1, a loan of `arena1`
let y := arena2.alloc(Node(val = 2));
arena1.get(&x);                                     // fine
// arena1.get(&y);                                  // error: 'arena2 is not 'arena1
```

Its design, and whether std or a library provides it, belong with the arena types (RFC-0143).

### Capability tokens

A brand on a capability type creates an unforgeable token that cannot be confused with
other capability tokens of the same structural type:

```metel
struct FileCapability<'b> {
    fd: I32,
    _brand: PhantomBrand<'b>,
}

// Two file capabilities have different brands — cannot be mixed accidentally
brand 'f1 { let log_cap: FileCapability<'f1> = open_file("log.txt"); ... }
brand 'f2 { let data_cap: FileCapability<'f2> = open_file("data.bin"); ... }
```

### Token-gated access

A brand token held uniquely proves exclusive access to all resources carrying the
same brand. The pattern has three components:

- A **token** `Token<'b>` — a non-`Copy`, non-`Clone` struct; holds no data, only
  the brand. Its linearity means exactly one live binding exists at any time.
- **Cells** — resource holders of any kind, each parameterised by `'b`.
- **`&var Token<'b>`** — the access key. The borrow checker ensures only one
  `&var token` exists at a time, granting exclusive access to all same-brand cells.
  No runtime check. Soundness is ordinary `&var` exclusivity.

The three components are separate values. Cells may be freely aliased via `Rc<_>` or
shared via `Arc<_>`; the token is the one value that cannot be aliased. Access to cell
data requires passing the token borrow — and that borrow is the proof.

This pattern generalises the GhostCell design (Yanovski et al., 2021) to any resource
that needs scoped, exclusive, identity-specific access. Three concrete instantiations
follow.

#### RC memory — `RcToken<'b>`

```metel
struct RcToken<'b> { _brand: PhantomBrand<'b> }
struct RcCell<'b, T> { value: T, _brand: PhantomBrand<'b> }

extend<'b, T> RcCell<'b, T> {
    fun borrow_mut(&self, token: &var RcToken<'b>) -> &var(self, token) T {      // the token stays borrowed
        &var self.value
    }
}

brand 'b {
    let token = RcToken::<'b>::new();
    let cell_a: Rc<RcCell<'b, I32>, 'b> = Rc::new(RcCell { value = 0, _brand = PhantomBrand });
    let alias_a = cell_a.clone();   // multiple RC owners — fine

    cell_a.borrow_mut(&var token).value = 42;
    // alias_a is still live; soundness from &var token, not from RC count
}
```

`RcToken<'b>` is the future direction for static exclusive mutable access to
`Rc<T, 'b>` cells, as described in RFC-0074 §6.1. It does not require proving
the RC count is one; it requires holding the token exclusively.

#### Effect handlers — `HandlerToken<'b, E>`

An effect handler with mutable state has the same aliasing problem as an RC cell:
multiple call sites may reference the same handler concurrently. A `HandlerToken`
separates the permission from the handler state:

```metel
struct HandlerToken<'b, E> { _brand: PhantomBrand<'b> }
struct HandlerCell<'b, E, S> { state: S, _brand: PhantomBrand<'b> }

extend<'b> HandlerCell<'b, Logger, List<String>> {
    fun record(self: &HandlerCell<'b, Logger, List<String>>, msg: String,
               _token: &var HandlerToken<'b, Logger>) {
        self.state.push(msg);
    }
}

brand 'h {
    let token = HandlerToken::<'h, Logger>::new();
    let handler: Rc<HandlerCell<'h, Logger, List<String>>, 'h> =
        Rc::new(HandlerCell { state = List::new(), _brand = PhantomBrand });

    // Explicit dispatch to this specific handler:
    handler.record("first message", &var token);
    handler.record("second message", &var token);

    // handler.state contains ["first message", "second message"]
}
```

`&var HandlerToken<'h, Logger>` is the proof that no other caller is currently
accessing handler `'h`'s state. Non-reentrant handlers become statically
non-reentrant: attempting to call `handler.record` while already holding `&var token`
is a borrow error. See §Algebraic effects for how this integrates with `perform` dispatch.

#### Structured concurrency — `JoinToken<'b>`

A fork produces a `JoinToken<'b>` that must be consumed at the join point. The token
is linear — it cannot be dropped without joining:

```metel
struct JoinToken<'b, T> { _brand: PhantomBrand<'b> }

fun fork<'b, T, F>(f: F) -> JoinToken<'b, T>
    where F: CallOnce<.{}, T> + Send

fun join<'b, T>(token: JoinToken<'b, T>) -> T

brand 'fiber {
    let join_token: JoinToken<'fiber, I32> = fork::<'fiber>(|| heavy_computation());
    do_other_work();
    let result: I32 = join(join_token);   // consumes token; waits for fiber
}
// brand 'fiber is gone; no dangling fiber handle
```

The brand `'fiber` ensures a join token can only be paired with the fork that produced
it — you cannot accidentally join the wrong fiber when multiple forks are in scope with
different brands. The linearity of `JoinToken<'b, T>` makes fiber abandonment a compile
error: the only way to consume the token is to join. This gives structured concurrency
the same static guarantee that scoped regions give to allocation.

This is a forward-looking application. Full specification is contingent on RFC-0064
(Fork-Join Parallelism).

#### The general shape

All three instantiations follow the same structure:

| Resource | Token | Cells | `&var token` grants |
|---|---|---|---|
| RC-aliased memory | `RcToken<'b>` | `Rc<T, 'b>` | Exclusive write to all `'b` cells |
| Effect handler state | `HandlerToken<'b, E>` | `HandlerCell<'b, E, S>` | Exclusive write to handler state |
| Concurrent fiber | `JoinToken<'b, T>` | Fiber-local values | Join and collect result |

In every case: the token is unique, the cells are freely shareable, and `&var token`
is the access key enforced entirely by the existing borrow checker.

### Typestate

Plain typestate uses phantom type parameters to track which state an object is in:

```metel
struct File<State> { fd: I32 }
struct Open {}
struct Closed {}

fun read(f: &File<Open>) -> Bytes { ... }
fun close(f: File<Open>) -> File<Closed> { ... }
```

This answers "what state is this object in?" but not "which object is this?" — two
open files have identical type `File<Open>` and are interchangeable where the type
system is concerned.

Brands answer the identity question. Adding a brand parameter gives each instance a
unique type that persists through state transitions:

```metel
struct File<'b, State> { fd: I32, _brand: PhantomBrand<'b> }

fun open<'b>(path: &String) -> File<'b, Open>
fun read<'b>(f: &File<'b, Open>) -> Bytes
fun close<'b>(f: File<'b, Open>) -> File<'b, Closed>
//                                               ^^
//                       same brand — provably the same file in a new state
```

Two open files are now `File<'f1, Open>` and `File<'f2, Open>` — different types.
A cursor, lock guard, or read buffer that was opened against a specific file can carry
that file's brand, making it a type error to use it with a different file even in the
same state. Typestate expresses *what*; brands express *which*.

#### Brand-indexed state machines

Brands compose naturally with state transition functions that involve multiple objects.
A mutex and its guard can share a brand, proving at compile time that the guard belongs
to the mutex that issued it:

```metel
struct Mutex<'b, T> { ... }
struct MutexGuard<'b, T> { ... }   // same brand as the Mutex it locked

extend<'b, T> Mutex<'b, T> {
    fun lock(&self) -> MutexGuard<'b, T> { ... }
}

// MutexGuard<'m1, T> cannot be used to unlock Mutex<'m2, T>
```

No runtime ID comparison needed — the type system enforces guard–mutex pairing.

### Algebraic effects

Brands address two distinct problems in algebraic effect systems.

#### Handler identity and static dispatch

When effect handlers are nested, the runtime must determine which handler handles each
effect operation. In the evidence-passing model (RFC report: `algebraic-effects-and-memory-model.md`),
each handler is threaded as a hidden parameter — the brand on a handler instance makes
each nesting level a distinct type, so dispatch is resolved at the type level rather
than by lexical search at runtime:

```metel
brand 'h1 {
    handle<Fail<'h1>> {               // outer handler — brand 'h1
        brand 'h2 {
            handle<Fail<'h2>> {       // inner handler — brand 'h2
                perform Fail<'h2>::throw("inner");   // type directs to 'h2
                perform Fail<'h1>::throw("outer");   // type directs to 'h1
            }
        }
    }
}
```

Without brands, two nested handlers of the same effect type are structurally identical
and the runtime must inspect the handler stack to find the right one. With brands, the
type of the `perform` expression encodes which handler to use — O(1) dispatch with no
stack search.

#### Handler state exclusivity via `HandlerToken`

When a handler carries mutable state — accumulating results, tracking budgets — the
token-gated access pattern from §Token-gated access applies directly. A
`HandlerToken<'h, E>` is the proof of exclusive access to handler `'h`'s state; the
`perform` desugaring passes this token to the handler cell, which requires `&var token`
to mutate its state. Non-reentrant handlers (handlers that must not be called while
already running) become statically non-reentrant: re-entrant calls would require a
second `&var HandlerToken<'h, E>`, which the borrow checker rejects.

Stateless handlers (those that only read or that produce fresh values on each invocation)
need only `&HandlerToken<'h, E>` — shared read access, which supports multiple concurrent
`perform` calls at the same handler.

#### Capability-based effects

The two main approaches to effect tracking in Metel's design space — effect marker
aspects (`^IO`) and capability objects (an `IO` struct passed explicitly) — converge
when the capability carries a brand.

A branded capability is an unforgeable, instance-specific effect permission. It cannot
be fabricated inside a sandbox (brands are not constructible without a brand block);
it cannot be confused with a capability for a different effect context; and it can be
threaded implicitly using the `given`/`using` mechanism from the capability-objects
report:

```metel
struct IO<'io> { _brand: PhantomBrand<'io> }

fun println<'io>(given cap: IO<'io>, s: String) { ... }

// A sandboxed function receives no IO<'_> in its scope — cannot perform IO
// A function in the normal context receives IO<'main> implicitly
```

The brand `'io` identifies the specific IO context. Two separate IO contexts — a test
harness that captures output and the real standard output — have different brands and
are type-incompatible even though both are `IO<_>`. The effect annotation `^IO` is
replaced by the presence or absence of an `IO<'io>` in scope; the brand makes that
presence context-specific and unforgeable.

#### The unifying pattern

Typestate, algebraic effects, token-gated access, and brands all address the same
underlying need: the type system must distinguish values that are structurally identical
but semantically distinct — the same file in different states, the same effect type in
different handler scopes, the same capability type in different permission contexts.
Brands provide the identity dimension; the token pattern provides the exclusive-access
dimension.

| Mechanism | Tracks *what* | Tracks *which* | Exclusive access |
|---|---|---|---|
| Typestate (phantom state) | Yes | No | No |
| Effect annotations (`^IO`) | Yes | No | No |
| Capability objects | Partial | No | Via `&var cap` |
| Brands alone | No | Yes | No |
| Brands + typestate | Yes | Yes | No |
| Brands + capabilities | Yes | Yes | Via `&var cap` |
| Brands + token-gated access | No | Yes | Yes — `&var token` over all `'b` cells |
| Brands + typestate + token | Yes | Yes | Yes |

The combinations compose without new primitives:
- **Brands + typestate**: linear state machines where identity is preserved across
  transitions (`File<'f, Open>` → `File<'f, Closed>`, same file, different state).
- **Brands + capabilities**: effect systems where each handler instance is type-distinct
  and unforgeable.
- **Brands + token-gated access**: exclusive mutable access to arbitrarily-aliased cells
  — RC nodes, handler state, or fiber results — without runtime checks.

---

## Alternatives considered

### Targeting only `Rc` and `Arc`

An earlier draft of this RFC added brands only to `Rc` and `Arc`. The same mechanism
is useful for arenas, capabilities, and interior mutability patterns — limiting it to
shared pointers would require re-inventing the same machinery for each use case.

### Nominal newtype wrappers

The capability and arena examples can be approximated today using distinct newtype
structs:

```metel
struct LogCapability { fd: I32 }
struct DataCapability { fd: I32 }
```

This works for a fixed number of known types but does not scale to dynamic contexts
where the number of distinct identities is not known at definition time (e.g., an
arbitrary number of open files, or two arenas created in the same generic function).

### Singleton types

A singleton type `Singleton<N: const I32>` distinguishes values by a compile-time
constant. This covers some use cases but requires a constant to exist — it cannot
express "fresh per allocation site" without a global counter, and does not integrate
naturally with the lifetime/borrow system.

---

## Unresolved questions

1. ~~**Brand introduction mechanism.**~~ Answered 2026-12-21: RFC-0291's openings at `let` and `with`, which mean
   the brand block of section *How the applications use brands*; the rank-2 binder is the callback's own `<'b>`. The
   `brand` block and `forall<'b>` require
   the language to support rank-2 polymorphism. Whether this is the right mechanism,
   or whether fresh brands can be introduced via a simpler rule (e.g., each binding of
   a brand-parameterised type gets a fresh brand from the compiler), is unresolved.
   Deferred.

2. **Brand kind.** Brands and region lifetime tags are both phantom type parameters
   but represent different things. Whether they share a syntactic kind or are
   distinguished (`brand 'b` vs. `'r` for lifetimes) is a surface design question.
   Answered 2026-12-18 that they are different kinds, and revised 2026-12-21 (language owner): they are one kind
   (RFC-0067). A brand is an anchor opened at a binding, written `'b`, which holds no loans; a borrow's anchor is a
   place or an anchor parameter, `&(items) T`, `&('a) T`.

3. ~~**Brand inference at function boundaries.**~~ Answered 2026-12-21: it is read from the signature, an `exists`
   result being fresh and an input's brand being kept, and never inferred from a body. The rule for inferring whether a brand
   parameter is existential (fresh per call) or propagating (shared with input) must be
   specified precisely, especially for recursive functions and trait objects. Deferred.

4. ~~**Binding-site brands — required if references are ever branded**~~ Closed 2026-12-21: references are not
   branded. Their anchors are places and loans (RFC-0067 sections 2 and 4), which is what this question found brands could
   not give. **Binding-site brands — required if references are ever branded** (raised 2026-07-21
   while asking whether `&T` could become `Ref<T, 'b>`; recorded here, not proposed).
   Neither introduction mechanism in this RFC fits references. Allocation-site brands are
   fresh **per construction site**, and for a reference the construction site is the `&`
   expression — so `&x` written twice would mint two *different* brands for the same
   storage, making two references to one variable type-incompatible. That is backwards:
   reference identity has to be minted where the *storage* is created (the binding) and
   then **inherited** by every `&` of it. Call it a binding-site or storage-site brand;
   it is a third mechanism, not an application of the two here.

   Two further findings from the same discussion, both relevant to whether this is worth
   building. First, **brands would give provenance, not cell identity** — this RFC's own
   framing is "unforgeable *allocation-site* identity," so `&q.x` and `&q.y` share an
   allocation and would share a brand. Branded references therefore would *not* answer the
   "should two references be equal only when pointing at the same variable" question
   (metel-core#259, deliberately open). Second, **ergonomics is the gating constraint**:
   `Ref<T, 'b>` on the language's most-used type needs near-total brand elision — Rust's
   lifetime elision exists for exactly this — and that is the same verbosity objection
   already raised against the allocator annotations in RFC-0065. Establish elision before
   committing, not after.

   Note also that this whole direction is blocked on a representation change: `&T` is a
   structural `Type::Reference(Box<Type>)` with exactly one slot, so no brand parameter can
   be added to it at all until references become nominal. Not proposed here either.

5. **`RcToken<'b>` and `Arc<'b>` across fiber boundaries.** `RcToken<'b>`
   grants exclusive access to all `Rc<T, 'b>` cells within a single fiber. When
   `Arc<T, 'b>` clones are distributed across fibers, the brand correctly identifies
   them as aliases, but a single `RcToken<'b>` cannot be the access key — it would
   need to coordinate across fiber boundaries. Whether this requires a distinct
   `SharedToken<'b>` with lock-like semantics, or whether `Arc<'b>` simply does not
   participate in token-gated access and remains runtime-only (`get_mut`), is unresolved.
   Deferred to the concurrency RFC cluster (RFC-0064).

6. **Brand equality across modules.** *(Answered 2026-12-21: a library returns `exists<'b> Rc<T, 'b>`, which the
   caller opens with a fresh brand, distinct from every other except that two openings through shared references are
   not counted as distinct, RFC-0274 section 3, rule 3.)* If a library returns `Rc<T, 'b>` from an
   opaque function, the caller cannot inspect the brand's origin. Whether opaque brands
   from library functions are treated as always-distinct or sometimes-equal requires a
   visibility rule. Deferred.

---

## References

- RFC-0063 (Allocator Handles, refused) — `@a T` allocator-owned value types, replaced by `Box<T, A>` (RFC-0289,
  RFC-0143 section 9.4); an arena's identity is a brand in its allocator, `ArenaRef<'b>`. Note this
  RFC was rewritten 2026-07-05 from the original "Region Handles" draft, splitting the
  allocator from the lifetime anchor (RFC-0067); the `@[r] T` bracket syntax this RFC
  previously cited no longer exists. `Rc` and `Arc` are library structs, not allocators
  (RFC-0074).
- RFC-0071 (Ownership and Move Semantics) — `Clone`; clone-preserving brands make the
  alias relationship visible in the type.
- RFC-0072 (Negative Bounds) — `NotCapturing<T>`; with brands, this bound becomes a
  precise alias exclusion for `Rc<T, 'b>`.
- RFC-0074 (Shared Pointers — Rc and Arc) — `Rc<T, 'b>`, `Arc<T, 'b>` as library
  smart pointer structs with brand parameters; the RC alias analysis application of brands.
- Report: `algebraic-effects-and-memory-model.md` — evidence-passing model for
  algebraic effects; brands on handler instances enable O(1) type-directed dispatch.
- Report: `capability-objects.md` — capability-based effect model; branded capabilities
  make effect contexts type-distinct and unforgeable.
- GhostCell (Yanovski et al., 2021) — demonstrates that phantom brand types enable
  safe interior mutability without runtime cost; directly inspires the GhostCell
  application in §Applications.
- Haskell `ST` monad — the original rank-2 brand introduction (`runST`) that ensures
  brands cannot escape their introduction scope.
- RFC-0064 (Fork-Join Parallelism) — `JoinToken<'b>` structured concurrency application
  (§Token-gated access) is contingent on this RFC being accepted.
- Report: `shared-ownership-survey-2026-06-29` — survey of Ante, Rust RC APIs, Pony
  reference capabilities, and GhostCell/qcell; establishes that `RcToken<'b>` is the
  correct future direction for static exclusive access to `Rc<T, 'b>` (RFC-0074 §6.1).
