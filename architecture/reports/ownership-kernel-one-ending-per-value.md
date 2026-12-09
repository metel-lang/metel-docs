---
title: "One ending per value: a smaller kernel for ownership, linearity, Drop and panic"
date: '2026-12-08'
status: report
relates: rfc-0071, rfc-0089, rfc-0194, rfc-0206, rfc-0213, rfc-0243, rfc-0260, rfc-0261
---

# One ending per value: a smaller kernel for ownership, linearity, Drop and panic

> **Adopted (2026-12-08, language owner):** K1 to K5 with R1 (no `dismantle` marker) and R2 (partial moves as deferred
> openings), in metel-docs#874: RFC-0089 section 2.5, RFC-0260 section 1 (which absorbed RFC-0261), RFC-0071 section 5.
> R3 and R4 are not adopted yet; R4 is tracked as the lint metel-core#2413. Section 1 below describes the design before
> adoption.
>
> **Naming (2026-12-08):** `Drop` becomes `Deinit` (`deinit(&var self)`) and `drop(x)` becomes `discard(x)`
> (metel-core#2414). This report keeps the old spelling.

This report reads the design as it stands after metel-docs#874 (2026-12-08) and asks whether fewer, more general rules
give the same guarantees. It proposed a kernel of five rules. Adopting it would remove the `Abandon` aspect, the
`default` super-aspect entry of RFC-0213, the `Linear`/`Drop` exclusion, the conditional-`Drop` workaround of D13 and the
special call rule for `abandon`, and would merge RFC-0260 section 1 with RFC-0261.

## 1. The design today, counted

After #874 the ownership story uses these separate rules:

1. Classes: `copy`, affine, `linear`; `Discard` computed; `Copy` implies `Discard`; a `Drop` type is `Discard`.
2. `Copy` excludes `Drop` (#1782).
3. `Linear` excludes `Drop` (RFC-0089 section 2).
4. A `Drop` impl must prove its target `Discard`, so a generic wrapper writes `extend<T: Discard> Logged<T>: Drop` and
   `Logged<Tx>` has no destructor (D13).
5. Implicit drops on normal edges need `Discard` (RFC-0089 section 2.3).
6. A panic unwinds and ends every live value (RFC-0071 section 5).
7. Linear values end at a panic with `abandon`, a second per-type ending (RFC-0089 section 2.5).
8. `Linear: default Abandon`, a third kind of super-aspect entry (RFC-0213 amendment).
9. A written `Abandon` covers the full generic form, applies only to linear instances, and `drop` wins for `Discard`
   instances.
10. `abandon` is callable only inside an `abandon` body, so a custom one can end its fields the default way.
11. A type owning linear values through raw memory writes both a conditional `Drop` and an `Abandon`.
12. Ending by a pattern is a representation-row operation; an opaque linear type is ended only by its own `self`
    methods (RFC-0260 section 1).
13. A `Drop` type is dismantled only by a `dismantle self` method of its defining module, which suppresses its `drop`
    (RFC-0261).

Rules 7 to 11 exist because a linear value has no implicit ending, so a second one was added for panics. Rules 3 and 4
exist because `Drop` was read as "may be dropped". Rules 12 and 13 are two answers to one question: who may take a
value apart without running its ending.

## 2. The proposed kernel

**K1. Every value ends exactly once.** It ends by being *opened* (an owning pattern that takes it apart) or by its
*implicit ending*. Moving it into a call, a field or a return transfers it; it does not end it. Copying creates a new
value with its own ending (trivial for `Copy`).

**K2. Every type has exactly one implicit ending:** its `Drop::drop`, if it has one, then the implicit endings of its
fields (of the captures of a closure, of the components of a tuple or record). This is Rust's drop glue. `Drop` may be
written for any type that is not `Copy`, linear and generic included.

**K3. Two capabilities say where implicit things may happen on normal paths.** `Copy`: implicit duplication. `Discard`:
implicit ending on a normal edge (scope end, `break`, `return`, `?`, overwrite, `drop(x)`). `Copy` implies `Discard`.
A `linear` type is one declared not `Discard`. `Drop` no longer implies `Discard`: it customizes the ending, it does not
permit it.

**K4. On an abnormal edge every live value ends implicitly, whatever its capabilities.** An abnormal edge is a panic
unwinding through a frame, and later a handler abandoning a continuation. (The unwinding rules decided in #874 are
unchanged: order, temporaries, nested panics continue, each value ends once.)

**K5. Opening needs the representation row, and a guarded type's opening needs to be its own.** An owning pattern needs
every field visible (RFC-0243). A *guarded* type, one with its own `Drop` or a linear one with a field that is not
public, may be opened only on `self` in one of its own by-value methods in its defining module. Opening suppresses the
type's own `drop`; bound fields move, skipped fields end implicitly (on a normal edge, so they must be `Discard`).

`Copy` excludes `Drop` remains, now as a consequence of K1 and K2: a copy is a second value, so a destructor would run
once per copy.

## 3. What the kernel does to each piece

| Today | With the kernel |
|---|---|
| `Abandon` aspect, provided field-wise, written per type | gone: a linear type's `Drop` is its failure ending, and with no `Drop` its fields end (K2) |
| `default` super-aspect entry (RFC-0213 amendment) | not needed; the amendment can be withdrawn |
| `Linear` excludes `Drop` | gone: on a linear type `drop` can only run on an abnormal edge, because K3 forbids every normal one |
| D13: `Drop` impls prove `T: Discard`; `Logged<Tx>` has no destructor | gone: `extend<T> Logged<T>: Drop` for every `T`; for `Logged<Tx>` it runs only at a panic |
| `abandon` callable only inside `abandon` | gone: after `drop(&var self)` the fields end by their own endings, which is the "default way" |
| raw-memory container writes `Drop` and `Abandon` | one `Drop` for every `T`, as in Rust |
| a written `Abandon` must cover the full generic form; `drop` wins for `Discard` instances | gone: there is one ending |
| RFC-0260 section 1 and RFC-0261 | one rule, K5 |
| `dismantle self` marker | optional (section 5) |

The guarantees are the same. Normal paths are checked statically and a linear value must be opened by its own methods
or transferred. The panic path ends everything once, in the decided order. The author still chooses the failure ending,
now by writing `Drop` on a linear type instead of `Abandon`.

```metel
linear struct Tx { conn: Conn }
extend Tx {
    pub fun commit(self) -> Result<(), DbError> { let Tx { conn } := self; conn.commit_now() }   // opening (K5)
    pub fun rollback(self) -> Result<(), DbError> { let Tx { conn } := self; conn.rollback_now() }
}
extend Tx: Drop {                       // runs only if a panic ends a live Tx (K3, K4)
    fun drop(&var self) { let _ := self.conn.rollback_in_place(); }
}                                       // then conn ends with its own drop (K2)

linear struct Parcel<T> { contents: T }
extend<T> Parcel<T>: Drop {             // no Discard bound needed
    fun drop(&var self) { log("parcel lost"); }
}                                       // contents then ends by its own ending, linear or not
```

## 4. Costs and risks

- **`drop` takes `&var self`.** An `abandon(self)` could call a consuming terminal operation (`self.rollback()`). A
  `drop` cannot, so a type exposes the work through a `&var` helper (`rollback_in_place`) shared by its terminal
  operation and its `drop`. Rust has the same shape. Changing `drop` to a by-value receiver, as Mojo's `__deinit__(deinit
  self)` and Hylo's `deinit` do, would remove the cost, but RFC-0147's narrowed receivers (`&var self: Self.{ .fd }`)
  are built on `&var`. I would keep `&var`.
- **Reading `Drop` on a linear type.** A reader may expect `drop` to run at scope end. The diagnostic and the docs say
  "`Tx` is linear: its `drop` runs only when a panic ends it". K3 makes this a consequence, not a special case.
- **D5 changes.** "A `Drop` type is `Discard`" becomes "a type is `Discard` by its class, whether or not it has `Drop`".
  RFC-0089 section 2.2's table and the decision register change.
- **#874 rewrites.** RFC-0089 section 2.5 shrinks to a paragraph, the RFC-0213 amendment is withdrawn, RFC-0260 section 1
  and RFC-0261 merge. The spec rule `drop-order.dynamics-3` already says the right thing.

## 5. Optional refinements

**R1. Drop the `dismantle self` marker** (RFC-0261). Under K5 the opening of a guarded type is already confined to its
own by-value methods, and the pattern on `self` is the visible suppression point. The register (D13) says the marker
replaced a "vaguer own-methods boundary"; K5's boundary is precise (receiver only, by-value, defining module, the
pattern in the method body). Swift (`discard self`) and Mojo (`deinit self`) keep a marker, and Mojo's single marker
covers both destructors and named terminal operations. Either one marker for every guarded type, or none: two rules
for one question is the thing to avoid. Given the 2026-12-08 decision against a keyword for linear types, I would drop
it.

**R2. Partial moves as deferred openings.** D11 (partial moves need `Discard`) and the stage rule "no partial move out
of a type with `Drop` until narrowed receivers" are one rule under K2 and K5: a residual ends by its remaining fields'
endings, so it may be formed only where that ending is allowed on a normal edge (`Discard`) and skips no `drop` (no own
`Drop`, or a narrowed receiver, RFC-0147, whose row is still present).

**R3. `Linear` as a name for `!Discard`.** For every concrete type, linear means not `Discard`; a bare `T` is unknown.
Two names for one fact. Keep the keyword, and treat the aspect `Linear` as the positive spelling of `!Discard` while
negative bounds are deferred (RFC-0089 resolution 10). Low priority.

**R4. Use the effect system to warn about silent failure endings.** Rust's must-move discussions conclude that strict
linearity does not survive unwinding except in functions that cannot unwind (Matsakis, "Unwind considered harmful?").
Metel has the tool for this: `NoPanic` (#2163). A lint can flag a linear value with no `Drop` (so its failure ending is
silent) that is live across a call that may panic. It addresses the laundering concern of #874 (H1) without a rule.

## 6. Prior art

- **Rust**: one ending (drop glue), `Drop` customizes it, unwinding runs it. Leaking is safe, so Rust is affine; the
  2026 project goal on guaranteed destructors adds a `Forget` trait. Destructuring a `Drop` type is forbidden (E0509).
  [Immobile types and guaranteed destructors](https://rust-lang.github.io/rust-project-goals/2026/move-trait.html)
- **Rust linear-type proposals**: unwinding is the main obstacle, and the recurring conclusions are "unwinding drops the
  value anyway" or "linear only where nothing unwinds". [Pre-RFC: linear type modifier](https://internals.rust-lang.org/t/pre-rfc-linear-type-modifier/1225) ·
  [Unwind considered harmful?](https://dotat.at/:/LQV6Z) · [Linearity and Control](https://blog.yoshuawuyts.com/linearity-and-control/)
- **Mojo**: a type opts out of `Deinitable` to require explicit destruction; named deinitializers and the destructor share
  the `deinit self` convention; fields are destroyed automatically inside them; implicitly destructible fields are
  cleaned up during unwinding of a `raises`, and explicitly destroyed fields must be disposed of before raising.
  [Requiring explicit destruction](https://mojolang.org/nightly/docs/manual/lifecycle/explicit-destroy/) ·
  [Automatic destruction](https://mojolang.org/docs/manual/lifecycle/death/) ·
  [Linear types in Vale and Mojo (LLVM 2024)](https://llvm.org/devmtg/2024-10/slides/techtalk/Ovadia-LinearTypes-in-Vale-and-Mojo.pdf)
- **Swift**: one `deinit`; `discard self` in a consuming method suppresses it, restricted to the type's implementation.
  (See explicit-destructor-suppression-prior-art.md.)
- **Move**: abilities `copy`, `drop`, `store`, `key`; unpacking belongs to the defining module. K3 is Move's `copy` and
  `drop` abilities. (See linear-terminal-operations-prior-art.md.)
- **Austral and Vale**: linear values are destructured where the declaration is visible; Vale's higher RAII lets the
  author choose several endings. (Same report.)

## 7. Recommendation

Adopt K1 to K5 before #874 merges, with R1 and R2. The kernel keeps every decision taken on 2026-12-08 about behaviour
(unwinding, nested panics, who may end a value, laundering, raw memory) and removes the mechanism that was added only
because linear types had no implicit ending. R3 and R4 can follow.

## Further prior art (2026-12-09)

A second reading of the research, and what it changed in metel-docs#874:

- **Tang, Hillerström, Lindley, Morris, "Soundly Handling Linearity" (POPL 2024).** Links let a multi-shot handler
  resume a continuation that captured a linear channel. Their fix, control-flow linearity, declares per operation how
  often its continuation may resume. Adopted in RFC-0089 section 2.5 ("Control flow and effects"); RFC-0140's
  `k.clone().resume(v)` is withdrawn, because a continuation's type does not say what it captured.
- **Congard, Munch-Maccagnoni, Douence, "Linear Effects, Exceptions, and Resource Safety" (2025).** Gives each type a
  default destruction action that runs when an exception unwinds, which is this kernel's rule 2; exception payloads
  hold no resources. Their destructors cannot fail and they do not treat nested exceptions, which Metel does. Their
  proof shape (unwinding ends the context in reverse; invariant on the resource list) is the template for RFC-0089's
  soundness argument. A panic's payload is now `Discard`.
- **Mojo** (`not Deinitable`, named endings taking `deinit self`). A named ending consumes the value whether it returns
  or raises; the automatic `__deinit__` cannot raise, may move fields out, and the rest are destroyed. Recorded as an
  open proposal: `deinit` takes `self` by value. The custom diagnostic message became the rule that the
  live-linear-value error lists the type's terminal operations.
- **Vale, Higher RAII.** Explicit, parameterised endings; for panics, one option is a private `drop` callable only by
  unwinding, which is this model's failure ending.
- **Matsakis, "Unwind considered harmful?"; Gankra, "The Pain Of Real Linear Types in Rust"; withoutboats, "Ownership"
  and "Changing the rules of Rust".** Moving out of a `&mut` place leaves a hole a panic can expose: RFC-0071 section 5
  now permits only atomic `replace` and `swap` in safe std. Leaks through `Rc` cycles and the scoped-task trilemma are
  answered by the owner rule; `?Leak`-style bounds are avoided by computed classes. They favour aborting on a panic in
  a destructor; Metel continues and ends the fields instead.
- **Borretti, "Linear Types and Exceptions"; Tweag, "On linear types and exceptions".** Linear types with throw/catch
  need either affine types with destructors or a split between bugs and recoverable errors. Metel splits errors
  (`Result` against panic) and gives linear types a failure ending, so it keeps both.

Amended the same day after discussion:

- **Continuation classes, not per-operation declarations.** A continuation's exact captures cannot be in its type,
  but its class can: each function's effect row records the class of the values it keeps live across each
  operation, and the handled computation's type gives `k` that class. `k.clone()` is legal where it is `Clone`. This
  replaces the per-operation resumption declaration, which remains only as an optional contract.
- **Unsafe code under unwinding** (RFC-0071 section 5): a linear `OnUnwind` guard as the idiom, `!Panic` bounds on
  callbacks once #2163 lands, panic injection in the interpreter's test mode, poisoning for shared state, and
  `abort_on_unwind` blocks only inside `unsafe`.
