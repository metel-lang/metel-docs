---
title: "One ending per value: the ownership kernel for linearity, Deinit and panic"
date: '2026-12-08'
updated: '2026-12-09'
status: report
relates: rfc-0003, rfc-0014, rfc-0071, rfc-0089, rfc-0140, rfc-0147, rfc-0194, rfc-0206, rfc-0213, rfc-0243, rfc-0260, rfc-0261
---

# One ending per value: the ownership kernel for linearity, Deinit and panic

> **Status.** Adopted 2026-12-08 by the language owner and refined on 2026-12-09 through four adversarial reviews and a
> survey of prior research, all in metel-docs#874. Written into RFC-0283 (panic unwinding, amending RFC-0071), RFC-0089 section 2.5 and RFC-0260
> section 1, RFC-0261 (destructor suppression), with amendments to RFC-0140, RFC-0014 and RFC-0003.
>
> **Spelling.** This report uses the decided names and receiver: the aspect `Deinit` with `fun deinit(self)`, taking
> the value by value (decided 2026-12-09), and `discard(x)` for the explicit early ending. The interpreter, the spec
> and the implemented RFCs keep `Drop`, `drop(&var self)` and `drop(x)` until the rename lands (metel-core#2414). "Drop" remains the ordinary verb in prose, and Rust's `Drop` keeps its name.

Metel's ownership story had grown a rule for each case: linear types had no implicit ending, so panics needed a second
per-type ending; `Deinit` was read as "may be dropped", so it excluded linearity; two mechanisms decided who may take a
value apart. This report replaces them with five rules that apply to every type, and records what was decided on top
of them.

## 1. The guarantee

> In safe code, every linear value ends exactly once, through an ending its type's author defines, unless the process
> ends or the computation never finishes first. On every normal path the program ends it explicitly with one of the
> type's own operations (checked statically). When a panic leaves its frame, it ends with the type's failure ending.

What a panic costs is explicitness (the runtime inserts the ending) and the caller's choice among endings, not the
ending itself. Strict linearity, with no implicit ending at all, holds only where nothing can unwind: under abort, or in
code that cannot panic.

## 2. The kernel

**K1. Every value ends exactly once.** It ends by being *opened* (an owning pattern that takes it apart) or by its
*implicit ending*. Moving it into a call, a field or a return transfers it; it does not end it. Copying creates a new
value with its own ending (trivial for `Copy`).

**K2. Every type has exactly one implicit ending:** its `deinit`, if it has one, then the implicit endings of its fields
(of a closure's captures, of a tuple's or record's components, of an enum's payload). This is Rust's drop glue.
`Deinit` may be written for any type that is not `Copy`, linear and generic included.

**K3. Two capabilities say where implicit things may happen on normal paths.** `Copy`: implicit duplication. `Discard`:
implicit ending on a normal edge (scope end, `break`, `return`, `?`, overwrite, `discard(x)`). `Copy` implies
`Discard`. A `linear` type is one that is not `Discard`. `Deinit` does not imply `Discard`: it customizes the ending, it
does not permit it.

**K4. On an abnormal edge every live value ends implicitly, whatever its capabilities.** An abnormal edge is a panic
unwinding through a frame, or a handler abandoning a continuation.

**K5. Opening needs the representation row, and a guarded type's opening must be its own.** An owning pattern needs
every field visible (RFC-0243). A *guarded* type, one with its own `Deinit` or a linear one with a field that is not
public, is opened only on `self` in one of its own by-value methods in its defining module: its *terminal operations*.
Opening suppresses the type's own `deinit`; bound fields move, skipped fields end implicitly and so must be `Discard`.

Two refinements were adopted with the kernel:

- **R1. No `dismantle` marker.** The pattern on `self` in the type's own method is the visible suppression point;
  RFC-0261 (destructor suppression) states the rule for `Deinit` types, RFC-0260 section 1 for linear ones.
- **R2. Partial moves are deferred openings.** A residual forms only where its ending may run on a normal edge
  (`Discard`) and it skips no `deinit`: the type has no own `Deinit`, or a narrowed receiver (RFC-0147) whose row is
  still present.

`Copy` still excludes `Deinit`, now as a consequence of K1 and K2: a copy is a second value, so a destructor would run
once per copy. It is the only exclusion.

```metel
linear struct Tx { conn: Conn }
extend Tx {
    pub fun commit(self) -> Result<(), DbError> { let Tx { conn } := self; conn.commit_now() }   // opening (K5)
    pub fun rollback(self) -> Result<(), DbError> { let Tx { conn } := self; conn.rollback_now() }
}
extend Tx: Deinit {                     // the failure ending: runs only if a panic ends a live Tx (K3, K4)
    fun deinit(self) { let Tx { conn } := self; let _ := conn.rollback_now(); }
}                                       // deinit owns the value, so it ends conn by its normal ending

linear struct Parcel<T> { contents: T }
extend<T> Parcel<T>: Deinit {           // no Discard bound
    fun deinit(self) { log("parcel lost"); }
}                                       // contents, not taken, then ends by its own ending, linear or not

linear struct Receipt { id: i64, amount: i64 }   // no Deinit: a panic ends it silently
```

## 3. What the kernel replaced

| Before | With the kernel |
|---|---|
| `Abandon` aspect, provided field-wise, written per type | gone: a linear type's `Deinit` is its failure ending, and with none its fields end (K2) |
| `default` super-aspect entry (RFC-0213 amendment) | withdrawn |
| `Linear` excludes `Deinit` | gone: on a linear type `deinit` can only run on an abnormal edge, because K3 forbids every normal one |
| D13: `Deinit` impls prove `T: Discard`; `Logged<Tx>` had no destructor | gone: `extend<T> Logged<T>: Deinit` for every `T`; for `Logged<Tx>` it runs only at a panic |
| `abandon` callable only inside `abandon` | gone: after `deinit` the fields end by their own endings |
| a raw-memory container wrote a conditional `Deinit` and an `Abandon` | one `Deinit` for every `T`, as in Rust |
| RFC-0260 section 1 and RFC-0261 (`dismantle self`) | one rule, K5, with no marker (RFC-0261 for `Deinit` types, RFC-0260 for linear ones) |
| D11 and the stage rule on partial moves out of `Deinit` types | one rule, R2 |
| D5: a `Deinit` type is `Discard` | a type is `Discard` by its class, whether or not it has `Deinit` |

## 4. Panic and unwinding (RFC-0283)

A panic is a non-resumable effect, and it unwinds whether or not it is handled.

- **Order.** Innermost frame first. In each frame, completed temporaries and the evaluated fields of a value under
  construction end first, in reverse evaluation order, then bindings in reverse declaration order. Then the process
  exits with a non-zero status.
- **Move points.** A value moved into an argument or a field initializer moves when that operand is evaluated, and
  ends once, as a temporary.
- **Assignment evaluates first.** In `x = make()` the right-hand side is evaluated before the old value ends; if the
  old value's ending panics, the new value is still stored and unwinding ends it as `x`.
- **At most once.** A value is marked ended before its `deinit` runs.
- **Fields always end.** If `deinit` panics, the value's fields still end.
- **Nested panics continue.** A panic in a `deinit` during unwinding unwinds that call, ends the value's fields, and
  the outer unwinding continues. The first panic is reported with the later ones attached, so no type can make other
  code's panic fatal and a handler always receives control.
- **State is released.** Unwinding releases mutating closures' in-call flags and, once borrows are checked, loans.
- **Payloads.** A panic's payload is `Discard`, so a handler never receives an obligation from an unwound frame.
- **Laundering is accepted.** A handled panic ends values through their author's failure endings. A `deinit` body must
  not abort or `exit`.
- **The process ends instead** at a native boundary (after the Metel frames below it unwind), on an explicit abort, on
  stack overflow and on allocation failure in the runtime. Those are not paths of the program, and a live linear value
  there is not an error.
- **Placement.** Unwinding lands in the v0.17.0 Drop stage with metel-core#261; the compiled-kernel experiment aborts,
  as a recorded deviation.

## 5. Owners (RFC-0089 section 2.5)

- An owner that **shares** a `T` or **never ends** it requires `T: Discard`: shared ownership (an `Rc<Tx>` would split
  one obligation among its clones, end it implicitly at the last one, or leak it in a cycle) and owned statics.
- An owner that **ends** its contents (a container, a channel, native storage) either requires `T: Discard` or is
  itself not `Discard` when `T` is not, as `List` is with `Discard(List<T>) = Discard(T)`. `List<T>`'s `Deinit` stays
  unconditional; for `List<Tx>` it runs only when a panic ends the list. `clear` and other dropping methods require
  `T: Discard`.
- Owned `dyn` objects need `T: Discard`.

Because safe code cannot leak a linear value, a linear guard can rely on being ended, so a scoped-thread guard that
joins its threads can soundly lend them borrowed data. (A detached fiber's panic ends the process, RFC-0003.)

## 6. Closures, effects and continuations

- **Linear closures** must be called exactly once on every normal path. Unwinding does not call them; it ends their
  captures. A panic-path action belongs in a captured value's `Deinit` (RFC-0194's `Reply`). An erased linear callable
  carries its ending in its runtime representation.
- **A continuation's class is computed from what it captures.** Its exact captures cannot be part of its type, because
  the stack between a perform site and its handler is known only at run time. Its class can: each function's effect
  row records the class of the values it keeps live across each operation (references, receivers and calls in progress
  included), and the handled computation's type gives `k` that class.

```metel
fun search() -> i64 / Choose {                 // nothing live across `choose`: k is Copy
    if (Choose::choose()) { 1 } else { 2 }
}
fun transfer(tx: Tx) -> i64 / Choose {         // `tx` live across `choose`: k is linear
    let pick := Choose::choose();
    tx.commit().yolo();
    if (pick) { 1 } else { 2 }
}
handle search() { Choose::choose() => k.clone().resume(true) + k.resume(false) }      // ok
handle transfer(t) { Choose::choose() => k.clone().resume(true) + k.resume(false) }   // error: k is linear
```

- `k.clone()` needs `k: Clone`. A linear continuation is resumed once or abandoned with an explicit operation, which
  unwinds its frames (K4); a panic during that unwinding follows the nested-panic rule and is raised in the handler.
- Public signatures state the class and private functions infer it; it is part of the public interface and is
  computed per instance in generic code. Effect-row variables carry a capability bound.
- A handler clause runs once per operation performed, so it may borrow a captured linear value but not consume it.

## 7. Unsafe code under unwinding (RFC-0283 section 1)

Unsafe code must keep memory valid at every point where a panic can occur, including inside the endings it calls. The
obligation cannot be removed while panics unwind, so the language makes it local, checked and testable:

- **A linear guard.** Std's `OnUnwind` holds the state its repair needs; the checker requires `disarm` on every normal
  path, and unwinding runs the repair on every panic path.

```metel
pub linear struct OnUnwind<S, F> { state: S, repair: F }
extend<S, F: fun(&var S)> OnUnwind<S, F>: Deinit {
    fun deinit(self) { (self.repair)(&var self.state); }   // then state and repair end
}
extend<S: Discard, F: Discard> OnUnwind<S, F> {
    pub fun disarm(self) { let OnUnwind { state, repair } := self; }
}

unsafe {
    var guard := OnUnwind(state = 0, repair = [ptr] |done: &var i64| { set_len(ptr, *done); });
    for (i in 0..n) {
        f(read(ptr, i));                       // f panics: the guard sets the length to the elements done
        guard.state += 1;
    }
    guard.disarm();
}
```

- **`!Panic` bounds** on callbacks, once `NoPanic` exists (metel-core#2163).
- **Panic injection** in the interpreter's test mode, at explicit panics, arithmetic and bounds checks, and calls whose
  effect row includes `Panic`.
- **Poisoning** for locks and other shared state.
- **No empty place across user code.** Safe std offers only atomic `replace` and `swap` on a `&var` place.
- **`abort_on_unwind { … }`**, only inside `unsafe`, never around code its author does not control.

## 8. Costs and open points

- **`deinit` takes `self` by value** (decided 2026-12-09, RFC-0284, lands with #2414). As in Mojo, `deinit` owns the value: it
  may open `self` and end a linear field by its normal ending, so no `&var` helper (`rollback_in_place`) is needed;
  the fields it does not take end after the body; a panic in it ends the fields by ordinary unwinding; RFC-0147's
  narrowed receivers become by-value residuals (`self: Self.{ .fd }`). The receiver is a mutable binding; `self` is
  only opened or borrowed, never moved whole; `deinit` is not callable by name, so object safety needs no exception.
  This reverses the 2026-08-27 revision to `&var self` (metel-docs#50), whose reasons were a missing rationale, the
  object-safety exception and "a destructor never needs ownership"; a failure ending that ends linear fields does.
  Cost: the signature departs from Rust's.

```metel
extend Session: Deinit {
    fun deinit(self) {
        let Session { tx, log } := self;
        tx.rollback().yolo();              // a linear field ended by its normal ending
    }                                      // `log` ends with its own implicit ending
}
```

- **Reading `Deinit` on a linear type.** A reader may expect `deinit` to run at scope end. The diagnostic says "`Tx` is
  linear: its `deinit` runs only when a panic ends it", and the error for a live linear value lists the terminal
  operations visible at the error site.
- **Open late.** Opening suppresses the type's `deinit`, which is its failure ending, so a terminal operation does its
  fallible work through `&var self` and opens last. A lint flags a call that may panic after the opening.
- **Open option: openings bind lazily** (RFC-0261 section 1.4, not decided). Inside a terminal operation, a field bound
  by opening `self` would move out of `self` only at its first by-value use, so `deinit` keeps covering the value
  until then, through the existing residual and narrowed-dispatch rules. It would replace "open late" and its lint
  with a guarantee.
- **Not adopted:** `Linear` as a plain alias for `!Discard` (R3), and a blessed abort for linear values.
- **Lints** (metel-core#2413): a linear value with no `Deinit` live across a call that may panic (R4, needs `NoPanic`),
  a panic after opening, and `abort` or `exit` in a `deinit`.

## 9. Prior art

| Source | What it does | What Metel takes | Where Metel differs |
|---|---|---|---|
| Rust | Drop glue; `Drop` customizes it; E0509 forbids destructuring a `Drop` type; `mem::forget` is safe; a panic during unwinding aborts | K2, fields ending after a panicking `deinit`, safe-code-only guarantees for raw memory | owners that share or never end a value require `Discard`; a `Deinit` type is opened by its own methods; nested panics continue |
| Congard, Munch-Maccagnoni, Douence (2025) | each type gets a default destruction action that runs when an exception unwinds; payloads hold no resources | K2 as the resolution of linearity and unwinding; `Discard` payloads; the proof shape | destructors may panic; nested panics; authority and owner rules |
| Tang, Hillerström, Lindley, Morris (POPL 2024) | a multi-shot handler duplicated a captured linear channel; control-flow linearity fixes it | nothing linear is resumed twice; handler clauses as reusable closures | the class is computed from captures, not declared per operation |
| Mojo | `not Deinitable` types end through named methods taking `deinit self`; fields are destroyed after; named endings may raise | the name `Deinit`; automatic field endings; the open by-value `deinit` | no receiver convention; a failure ending for linear types |
| Swift | `discard self` in the type's own consuming method suppresses `deinit` | a visible suppression point in the type's own method; discard late | the pattern on `self` is the suppression point |
| Move | abilities `copy`, `drop`, `store`, `key`; unpacking belongs to the defining module; abort reverts | K3 and K5 | Metel unwinds, so linear types need a failure ending |
| Austral | strict linearity; panics abort | static checks on every normal path | Metel keeps unwinding |
| Vale | higher RAII: explicit, parameterised endings; a private unwinding-only `drop` is one option for panics | endings that take arguments and return results; the failure ending | the failure ending is the type's one `Deinit` |
| ATS, Linear Haskell | linear types with exceptions; unwinding can skip consumption; resource release left to libraries | the lesson that the exceptional path needs a rule | K4 |
| C++; Java, Python | destructors during unwinding, `std::terminate` on a nested throw; suppressed and chained exceptions | unwinding order; the first panic reported with later ones attached | nested panics continue |
| Matsakis; Gankra; withoutboats | unwinding undermines must-move types; holes left by moving out of `&mut`; leaks through `Rc`; `?Leak` bounds | the hole rule, the owner rule, computed classes instead of `?Leak` | Metel keeps unwinding and bounds its cost |

Sources:
[Rust: immobile types and guaranteed destructors](https://rust-lang.github.io/rust-project-goals/2026/move-trait.html) ·
[Pre-RFC: linear type modifier](https://internals.rust-lang.org/t/pre-rfc-linear-type-modifier/1225) ·
[Matsakis, Unwind considered harmful?](https://smallcultfollowing.com/babysteps/blog/2024/05/02/unwind-considered-harmful/) ·
[Gankra, The Pain Of Real Linear Types in Rust](https://faultlore.com/blah/linear-rust/) ·
[withoutboats, Ownership](https://without.boats/blog/ownership/) ·
[withoutboats, Changing the rules of Rust](https://without.boats/blog/changing-the-rules-of-rust/) ·
[Congard, Munch-Maccagnoni, Douence, Linear Effects, Exceptions, and Resource Safety](https://arxiv.org/abs/2510.23517) ·
[Tang, Hillerström, Lindley, Morris, Soundly Handling Linearity](https://arxiv.org/abs/2307.09383) ·
[Mojo: requiring explicit destruction](https://mojolang.org/docs/manual/lifecycle/explicit-destroy/) ·
[Mojo: death of a value](https://mojolang.org/docs/manual/lifecycle/death/) ·
[Vale, Higher RAII](https://verdagon.dev/blog/higher-raii-7drl) ·
[Borretti, Linear Types and Exceptions](https://borretti.me/article/linear-types-exceptions) ·
[Tweag, On linear types and exceptions](https://tweag.io/blog/2020-02-19-linear-type-exception) ·
[Linearity and Control](https://blog.yoshuawuyts.com/linearity-and-control/).
Swift and Move are covered in explicit-destructor-suppression-prior-art.md and linear-terminal-operations-prior-art.md.

## 10. Tracking

- metel-docs#874: the RFC and spec texts. metel-core#2412: the roadmap's Drop stage.
- metel-core#2414: the rename to `Deinit` and `discard` (RFC-0284), first task of the v0.17.0 Drop stage.
- metel-core#2413: lints. metel-core#2163: `NoPanic`. metel-core#2122: panic handlers and unwind safety.
- metel-core#1782 and #1835: the two decisions this work settled; to close when #874 merges.
