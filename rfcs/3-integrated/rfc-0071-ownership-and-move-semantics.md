---
id: rfc-0071
title: "Ownership and Move Semantics"
date: '2026-06-28'
status: integrated
updated: '2026-12-08'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/795'
impl_status: in-progress
coverage:
  "1": { spec: "spec.ownership.values-move-by-default.legality-1" }
  "2": { spec: "spec.ownership.copy.legality-1" }
  "3": { spec: "spec.ownership.drop.legality-1" }
  "4": { spec: "spec.ownership.copy-and-drop-are-mutually-exclusive.legality-1" }
  "5": { kind: untestable, reason: "Destructor invocation and drop order are not implemented yet; non-empty Drop bodies are intentionally rejected until implementation issue #261 is complete." }
  "6": { kind: untestable, reason: "The explicit drop function depends on destructor invocation, which is not implemented yet (issue #261)." }
  "7": { spec: "spec.ownership.partial-moves.legality-1" }
  "7.1": { spec: "spec.ownership.references-and-moves.legality-1" }
  "8": { spec: "spec.types.arrays.legality-1" }
  "9a": { spec: "spec.ownership.partial-moves.which-constructs-support-partial-moves.legality-1" }
  "9b": { kind: untestable, reason: "This is an internal architectural requirement for a reusable future borrow-checking place abstraction, not language behavior." }
  "9c": { kind: untestable, reason: "This section is implementation-tracking process content only." }
---

> **Amendment (2026-12-08, language owner, metel-core#2414): `Drop` is renamed `Deinit`.** The aspect is spelled
> `Deinit` and its method `deinit(self)` (by value, decided 2026-12-09, RFC-0089 section 2.5); the explicit early ending
> `drop(x)` is spelled `discard(x)`, matching the
> `Discard` capability. A type's ending code runs at every ending of a value, including when a panic ends a linear
> value that is never dropped on a normal path (RFC-0089 section 2.5), so the old name read as a contradiction.
> "Drop" stays the verb in prose (drop order, drop flags). The text keeps the old spelling until the rename lands
> in the compiler at the start of the Drop and partial moves stage, when the spec and the current RFCs are respelled
> together.

> **Status — accepted.** Establishes the foundational ownership model for Metel
> values. Required by RFC-0063 (Allocator Handles) and all downstream allocator RFCs, which
> depend on affine ownership as a given.

> **Refreshed 2026-07-24, before integration — this RFC had gone stale in place.** Accepted
> 2026-06-28 and never touched since, it missed every subsequent corpus-wide change because
> nothing was working on it. Four kinds of drift, all corrected, none semantic:
>
> | was | now | why |
> |---|---|---|
> | "the `Copy` trait" | "the `Copy` aspect" | Metel has aspects; "trait" is not the language's word |
> | `extend Point: Copy {}` | `extend Point: Copy;` | RFC-0098 (`4-implemented`), plus v0.10.0's bodyless form |
> | `@[r] T` | `@a T` | RFC-0063's allocator syntax |
> | "the region system", RFC-0063 "(Region Handles)" | the allocator system | the region cluster is **`6-refused`** (RFC-0025/0028/0056/0069/0087); RFC-0063/0066/0068 were renamed 2026-07-10 |
>
> **The last row is the substantive one.** §8 described this RFC's interaction with a
> subsystem that has since been refused outright and replaced. The claims themselves survive
> — affine ownership is what makes allocator lifetimes sound, exactly as it made region
> lifetimes sound — but they were stated about a system that no longer exists.
>
> **Worth recording as a process observation, not just a diff.** RFC-0063, RFC-0066 and
> RFC-0068 were all renamed in the 2026-07-10 sweep. RFC-0071 sits in the same cluster and
> was missed, because it was `2-accepted` with no open work against it — the one state in
> the lifecycle where nobody has a reason to open the file. It is the most-depended-on
> document in the corpus and it spent a month describing a refused subsystem.

> **Cross-checked 2026-07-24 against the records cluster, which did not exist when this RFC
> was accepted.** Four interactions; three are clean and the fourth is a real gap.
>
> **§7 versus RFC-0117 (Row Narrowing) — consistent, and worth saying so.** §7 states a
> partially-moved value "may not be used as a whole"; RFC-0117 states that a partially-moved
> *record* narrows to a first-class value of a narrower type. These read as contradictory and
> are not: a struct has no row to narrow *to*, so §7's rule is what remains when row
> machinery is absent. The tier system is doing the work.
>
> **§7's `Drop` ban versus RFC-0116 §3 — clean by construction.** §7 forbids partially moving
> a `Drop` type. RFC-0116 §3 forbids custom `Drop` on a record entirely. So a record is never
> `Drop`, and RFC-0117's narrowing can never collide with §7's ban.
>
> **§7 versus RFC-0114 (Construct) — no conflict, but §7 is silent where RFC-0114 speaks.**
> §7 covers moving *out*; it says nothing about reassembly, because a partially-moved struct
> simply stays unusable. RFC-0114 §3 governs the inverse for records (completing a row fires
> `construct`). Neither contradicts the other; the silence is the design.
>
> **§2 versus RFC-0116 §3 — a real gap: no anonymous record can ever be `Copy`.** §2 makes
> `Copy` an opt-in aspect declared with `extend T: Copy;`. RFC-0096's auto-impl list is a
> closed set of exactly three — `Send`, `Sync`, `Linear` — and `Copy` is not in it, so it must
> be declared. RFC-0116 §3 bans non-local aspect impls for records, and `Copy` is
> standard-library. **Therefore every record is affine and must be moved**, including
> `.{ .x: i64, .y: i64 }`, which is precisely the shape a reader would expect to be freely
> copyable.
>
> This is the same class of problem as records not being `Display`, and it bites harder in one
> place: RFC-0121's width-subtyping rule requires every silently-dropped field to be `Copy`,
> so a dropped field that is *itself* a record could never satisfy it. Both need RFC-0123's
> field-wise constraints. Recorded in RFC-0116 and RFC-0123 as well; **not** a blocker for
> this RFC, which is correct as written — `Copy` being declared rather than derived is
> deliberate.
>
> **Resolved (2026-11-15, metel-core#1783).** RFC-0123's field-wise constraints are implemented, so an
> anonymous record is `Copy` when its fields are, through the row impl in `std::core`; a tuple is such a row
> (RFC-0151). The gap above no longer exists. Section 2 below states what is true now.

> **Status — integrated 2026-07-24, targeting v0.12.0.** §1–§7 are merged into
> `public/reference/spec/` as a **new page**, `spec/ownership.md` — the spec had no home for
> ownership at all, and `Copy`/`Drop` appeared in it only as bounds inside coherence
> examples, never defined. Added to the Contents table between Type System and Declarations.
> Four one-line availability markers.
>
> **Integration found two contradictions in the spec's own front matter, both from the
> language having moved on without it:**
>
> - **`spec.md` listed a core design principle reading "Safe memory by default — reference
>   counting, no ownership semantics required."** That is the direct negation of this RFC.
>   It described v0.7-era Metel accurately and has been false-in-intent since this RFC was
>   accepted on 2026-06-28. Replaced with affine ownership, carrying a marker stating that
>   the interpreter still copies everything until v0.12.0.
> - **`spec.md`'s frontmatter said `version: v0.7.0`**, four releases stale. Now v0.11.0.
>   The two are related: that block had not been revisited since v0.7, which is why the
>   principle survived.
>
> **Sibling cross-checks are in §9a** and were done before this pass — three clean
> interactions with the records cluster and one real gap (no record can ever be `Copy`).
> Nothing in the spec merge changed them.
>
> **What the page deliberately does not claim.** Its closing section states that ownership
> answers "how many owners" and `Copy` answers "may this be duplicated", and that neither
> answers "what is borrowed right now" — with an explicit note that nothing here prevents
> two `&var T` to the same place. That is RFC-0122's rule and is not in this release; saying
> so on the page is better than letting a reader infer exclusivity from the word "exclusive"
> two pages away.

> **Status — integrated (2026-07-24).** New spec page ownership.md covering sections 1-7; four availability markers; Contents table updated. Found and fixed two spec contradictions: the 'reference counting, no ownership semantics required' design principle, and a v0.7.0 version stamp. Tracked as #290-#262; #579 (move checking) is canonical.

> **Revised 2026-08-27: `Drop::drop` takes `self: &var Self`, not `self` by
> value.** §3's declaration and worked example updated from `fun drop(self)` to
> `fun drop(&var self)`. No behavior change for a shipped program — destructor
> invocation itself is still unimplemented (#261).

> **Revised again 2026-12-09 (metel-docs#874): `deinit` takes `self` by value.** The
> destructor owns the value it ends, may open it, and is not callable by name; the
> reasons and the reversal of the revision above are in RFC-0089 section 2.5. It lands
> with the rename (metel-core#2414); the examples in this RFC keep `drop(&var self)`
> until then.

## Summary

Metel values are **affine by default**: a non-`Copy` value has exactly one owner at any
point in time. Moving a value transfers ownership to a new binding; the source becomes
invalid. This RFC specifies:

1. move semantics as the default for all struct and enum values;
2. `Copy` as an opt-in aspect for types that may be bitwise duplicated;
3. `Drop` as an opt-in aspect for types with destructor logic;
4. the mutual exclusion of `Copy` and `Drop`;
5. drop order within a scope;
6. explicit drop and partial moves.

---

## Motivation

Affine ownership is the foundation of Metel's memory safety model. The allocator system
(RFC-0063 and downstream) relies on allocator-tagged pointers being affine — if `@a T` could
be copied freely, the entire lifetime and disjointness analysis would be unsound. The borrow
checker's single-owner invariant, the `T: !Drop` constraint on scoped move-out (RFC-0066),
and the drop ordering that makes struct-owned arenas safe (RFC-0068) all assume that values
move rather than copy by default.

This RFC makes that assumption explicit and normative.

---

## 1. Values move by default

When a value of a non-`Copy` type is assigned, passed as an argument, or returned, it is
**moved**: ownership transfers from the source to the destination. After a move, the source
binding is invalid and may not be used.

```metel
let x := Node { val = 1 };
let y := x;          // x is moved into y; x is now invalid
process(y);         // y is moved into process; y is now invalid
```

The compiler enforces this statically. A use of an invalidated binding is a compile error:

```
error: use of moved value `x`
  --> ...
   | let y = x;   // x moved here
   | …
   | let z = x;   // error: x is no longer valid
```

Move semantics apply to **every non-`Copy` value** by default. Primitive types and types
implementing `Copy` are excluded (§2).

*(Wording widened 2026-07-24. This previously read "all struct and enum values", which was
exhaustive when written and no longer is — it excludes records, tuples and arrays by
omission. See §9a.)*

---

## 2. The `Copy` aspect

A type implementing `Copy` is **bitwise-copyable**: whenever it appears in a value
position, a copy of its bits is made and the original remains valid. No ownership transfer
occurs.

```metel
let x: i64 := 42;
let y := x;   // copy — x is still valid
let z := x;   // copy again — x is still valid
```

`Copy` is opt-in for named types and decided by its parts for the built-in structural kinds.
There is one predicate, "is this type `Copy`", and both move checking and `T: Copy` bound
satisfaction ask it. A second answer anywhere (a special case in either consumer) is a bug.

| Type | `Copy` when | Source |
|---|---|---|
| Primitive numeric types, `boolean`, `Char`, `()` | always | declared in `stdlib/` |
| `struct`, `enum`, named `record` | granted in the declaration (`copy struct P`, `struct P derives Copy`, `copy record P`), and every field or payload is `Copy`; `extend T: Copy;` is an error | declared; fields checked |
| Tuple, anonymous record | every element or field is `Copy`: a tuple is a row, and the row impl in `std::core` grants it (RFC-0151, RFC-0123) | structural |
| Fixed-size array `[T; N]` | every element is `Copy` | structural |
| `&T` | always | structural |
| `&var T` | never: an exclusive reference stays unique | structural |
| `[T]` (borrowed view, RFC-0126) | always | structural |
| Function type, closure | its use multiplicity is `many` (RFC-0134): no moved-in capture and not a written `once`; a *written* function type is move-only (RFC-0166) | structural |
| `Option<T>`, `Result<T, E>` | when their arguments are `Copy`: std declares `derives Copy via T`, and `via T + E` (metel-core#2009) | declared |
| every other std enum | only if std declares it | declared |

The structural kinds are listed because they cannot be declared: a tuple, an array and an
anonymous record have no declaration to carry `extend`. Where each lives in the implementation
is not part of this contract; today the row impl answers tuples and anonymous records, the aspect
resolver answers arrays and references, and the primitives are in `stdlib/`. Relocating the remaining
structural rows into std is the Copy migration theme (arrays: #1811; function types: #893, #894), which
waits on comptime.

> **In force (2026-11-10; reconciled 2026-11-15, metel-core#1783).** The table above and its two rules, **one
> predicate** ("is this type `Copy`", asked by move checking and by `T: Copy` bound satisfaction alike) and
> **declared for named types, structural for the built-in structural kinds**, were proposed on 2026-11-02
> (#1780, #1781) and are now the contract. `Copy` keeps its name and its sealed meaning (a representation copy
> that runs no user code); it is granted only in the declaration, with the exact per-instantiation condition
> (every field `Copy`, not `Drop`, not `Linear`), and it brings a provided `Clone` that cannot be written for a
> `Copy` type: RFC-0206 (accepted 2026-11-05, integrated 2026-11-10), RFC-0207, RFC-0212 and RFC-0213
> (implemented), RFC-0211 (implemented). The classes are the lattice of RFC-0089. The spec's `Copy` section
> (`ownership.md`) is the normative text.
>
> Differences from the text this section replaced: anonymous records and tuples are `Copy` when their parts are;
> `()` is `Copy` in a bound and under move checking (#1784, fixed); a named `record` is declared like a
> `struct`, not structural; `extend X: Copy;` is an error (T0045) with a fix-it into the declaration, not a
> deprecated form. The one-predicate rule is true in the implementation: move checking's `is_copy` no longer
> answers function types and closures directly, and both consumers ask the aspect resolver (metel-core#739,
> 2026-11-15).

- **Do not write `extend<T: Copy> [T]: Copy;`.** The borrowed view is `Copy` structurally; a
  second declaration would be a second answer.

Structs and enums are not `Copy` unless explicitly declared. A type may be declared `Copy`
only if all its fields (for structs) or all payload types (for enum variants) are `Copy`;
the compiler enforces this structurally:

```metel
copy struct Point { x: f64, y: f64 }          // valid — f64 is Copy

copy struct Node { val: i64, next: @a Node }  // compile error — @a Node is not Copy
```

*(Examples rewritten 2026-11-15. They were written `extend Point: Copy;`, which is an error since RFC-0206.)*

---

## 3. The `Drop` aspect

A type implementing `Drop` declares destructor logic that runs when its last owner is
dropped — either by going out of scope or by an explicit `drop` call (§6).

```metel
struct Handle { fd: u64 }

extend Handle: Drop {
    fun drop(&var self) {
        close_fd(self.fd);
    }
}

{
    let h = Handle { fd = open("file.txt") };
    use_handle(&h);
}   // h goes out of scope; Handle::drop runs automatically
```

`Drop` is opt-in. Types without a `Drop` impl are reclaimed by recursively dropping their
fields, with no user-defined logic.

---

## 4. `Copy` and `Drop` are mutually exclusive

A type may not implement both `Copy` and `Drop`. The combination is unsound: if a `Copy`
type could be duplicated freely, the destructor would run once per copy, potentially
releasing the same resource multiple times.

```metel
copy struct Handle { fd: u64 }                // compile error (T0015) once Handle also implements Drop
extend Handle: Drop { fun drop(&var self) { close_fd(self.fd); } }
```

The negative bound `T: !Drop` (RFC-0066) is satisfied by any type with no `Drop` impl.
All `Copy` types satisfy `T: !Drop` by this mutual exclusion rule — `Copy` implies `!Drop`.

> **Decision (2026-12-08, metel-core#1782): the exclusion holds, and it does not depend on destructors running.**
>
> - A `Copy` value is duplicated at any use, and each duplicate is a value of its own that goes out of scope on its own. A
>   destructor runs once per owner at the end of its scope, so a `Copy` type with `Drop` would release one resource once per
>   duplicate. Eliding the copy at the last use removes one duplicate, not the others.
> - It is part of what `Copy` means. RFC-0206 grants `Copy` only to a type whose fields are all `Copy` and that is neither `Drop` nor
>   `Linear`, so a `Copy` type cannot be given a destructor without ceasing to be `Copy`.
> - Inert `Drop` does not weaken it. The rule is about types, it is implemented, and the corpus fixtures that exercise it declare
>   `Drop` with an empty body for that reason. When destructors run, it is what keeps the number of runs at one.
> - Keeping it is the compatible choice: relaxing it later breaks no program, and tightening it later would.
> - RFC-0162 (superseded) raised relaxing it if a soundness argument held. None is known, and RFC-0206, which delivered that RFC's
>   direction, kept the exclusion.

---

## 5. Drop order

> **Coverage: untestable** (see frontmatter). Destructor invocation is not implemented yet.

Within a scope, values are dropped in **reverse declaration order** — the last-declared
value is dropped first:

```metel
{
    let a = A::new();   // dropped third
    let b = B::new();   // dropped second
    let c = C::new();   // dropped first
}   // c drops, then b, then a
```

Struct fields are dropped in **declaration order** — first field first. This is symmetric
with construction order and allows later fields to safely depend on earlier ones at init
time without requiring reverse cleanup logic.

```metel
struct Conn {
    socket: Socket,   // dropped first
    buffer: Buffer,   // dropped second
}
```

For structs that own an allocator (`struct Parser(@a: BumpAlloc)`, RFC-0068), the struct's
fields are dropped before the owned arena is freed. This ensures that any `@a T` pointers
stored as fields
are unreachable before the bulk free, preventing use-after-free at the drop site.

**Drops at a panic (decided 2026-12-08, metel-core#1835): a panic unwinds, whether or not it is handled.**

> **Not yet in the specification.** The rules of this part and the 2026-12-08/09 amendments below are design
> decisions recorded here for the integrated RFC's subject, but they reach `reference/spec/` only through review:
> they are integrated together with RFC-0089, whose section "Specification changes on integration" lists the spec
> text they change. Until then the spec states the current rules (a panic ends the process).

- A panic prints its message, then unwinds: every value still live in the frames it leaves is ended as at a scope exit,
  innermost frame first and in reverse declaration order within each frame. Every value ends with its implicit
  ending: `drop` if its type has one, then its fields. A linear value is no exception; its `Drop`, if any, is its
  failure ending (RFC-0089 section 2.5). After the outermost frame the process exits with a non-zero status.
- **Temporaries and values under construction.** A temporary whose evaluation has completed, and the fields already
  evaluated of a value being constructed (a struct or enum literal, a tuple, an array, a derived `clone`), are live.
  At a panic they end first, in reverse evaluation order, then the frame's bindings. In `f(make_a(), make_b())` a panic
  in `make_b` ends the result of `make_a`; in `S(a = x(), b = boom())` it ends the value of `x()`.
- **A move happens where the operand is evaluated.** In `f(a, make_b())` and `S(a = a, b = boom())`, `a` moves into
  its argument slot or field when that operand is evaluated: it becomes a completed temporary, and the binding `a` no
  longer owns it. A panic in `make_b` or `boom` ends it once, as a temporary.
- **Each value ends at most once.** A value is marked ended before its `drop` runs.
- **The fields end even if `drop` panics.** A value's implicit ending is its `drop` and then its fields. If `drop`
  panics, at a scope exit or during unwinding, the value's fields still end, as part of the unwinding that the panic
  starts or continues. A linear field therefore ends exactly once even when its owner's `drop` fails. With `drop`
  taking `self` by value (RFC-0089 section 2.5) this is ordinary unwinding of `drop`'s frame, which owns the fields.
- A panic is a non-resumable effect (RFC-0014, metel-core#2122). When it can be handled, the handler receives control
  after the frames it abandons have been unwound in the same way. A panic that nothing handles is the default handler at
  the top, so both cases run the same destructors.
- **A panic while unwinding does not abort (decided 2026-12-08).** A panic raised by a `drop` during
  unwinding unwinds that call's own frames, which own the value's remaining fields, so they end (above), and the
  outer unwinding then
  continues with the next value. The handler, or the default handler, receives the original panic, with the later
  panics attached and printed (`panic while unwinding (in <Tx as Drop>::drop): …`). So no type can make another code's panic
  fatal, and a handler always receives control.
- **Unwinding releases what the frames held.** The in-call flag of a mutating closure call (RFC-0153) and, once
  borrows are checked, the loans of the frames it leaves are released, so a handler that recovers sees no false
  reentrancy or borrow conflict.
- **Abandoning a continuation is explicit.** A one-shot continuation is a linear value (RFC-0194), so a handler that
  does not resume it must end it with an explicit operation (RFC-0140's design, for example `discontinue(k)`); that
  operation unwinds the continuation's frames as above. Not resuming it without that operation is the ordinary error
  for an unconsumed linear value.
- **A native frame.** A panic never crosses a native boundary (RFC-0014): a panic that reaches a native frame, as in a
  Metel callback called from native code, ends the process there, after the Metel frames below it have been unwound.
- Ending the process without a scope exit (an explicit abort, a native boundary, the operating system) is not a path
  of the program, and a linear value left at that point is not an error. **Stack overflow** and allocation failure in
  the runtime itself end the process this way, as in Rust: unwinding needs stack and memory to run endings, and
  neither is left.
- **Assignment evaluates first (decided 2026-12-09).** In `x = make()` and `p.f = make()`, the right-hand side is
  evaluated completely before the old value ends, so a panic in `make` leaves `x` holding its old value, which the
  frame's unwinding ends once. If the old value's ending panics, the new value is still stored, and unwinding ends it
  as `x`. So a place is never empty while user code runs, which is the language's own instance of the rule below.
- **No empty place across user code.** Safe std offers only atomic `replace` and `swap` on a `&var` place. A native
  that leaves a place moved-out while it calls user code (an `update(&var x, f)`) must restore it before any panic
  can leave, or end the process if one does, as Rust's `take_mut` does; otherwise unwinding would end the moved-out
  value twice or not at all.
- **A panic's payload is `Discard`** (RFC-0089 section 2.5): a handler never receives an obligation from an unwound
  frame.
- **Unsafe code** (RFC-0026, when it exists) must leave its memory valid at every point where a panic can occur,
  including inside the `drop` calls it makes during unwinding. A container that drops its elements must
  still release the rest when one of them panics. If a compiled backend cannot unwind while another unwinding is in
  progress, its RFC must revisit this decision explicitly.
- **Making that obligation checkable (decided 2026-12-09).** It cannot be removed while panics unwind, so the language
  makes it local, checked and testable:
  - **A linear guard is the idiom.** Std provides `OnUnwind`, a linear type whose `Deinit` runs a repair and whose
    `disarm` ends it on the normal path. Unlike a Rust scope guard, it cannot be forgotten or left armed: the checker
    requires `disarm` on every normal path, and unwinding runs the repair on every panic path. The guard holds the
    state the repair needs, and the code updates it as it goes: a repair that captured the progress by copy when the
    guard was made would repair with a stale value.

    ```metel
    pub linear struct OnUnwind<S, F> { state: S, repair: F }
    extend<S, F: fun(&var S)> OnUnwind<S, F>: Deinit {
        fun deinit(self) { (self.repair)(&var self.state); }   // then `state` and `repair` end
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
        guard.disarm();                            // required on every normal path
    }
    ```
  - **`!Panic` bounds.** Once `NoPanic` exists (metel-core#2163), unsafe generic code can require a callback that cannot
    panic (`less: fun(&T, &T) -> bool / !Panic`) instead of guarding it. Each API chooses: guard, or reject in the
    type.
  - **Panic injection.** The interpreter's test mode can force a panic at each panic point in turn and check
    invariants (a value ended twice or never, an invalid length). The points it enumerates are explicit panics,
    arithmetic and bounds checks, and calls whose effect row includes `Panic`; stack overflow and allocation failure
    end the process instead (below).
  - **Poisoning.** Std's locks and other shared-state types mark their data poisoned when a panic leaves while it is
    held, so later users see the failure instead of torn state.
  - **`abort_on_unwind { … }`, only inside `unsafe`.** A block whose state cannot be repaired ends the process if a
    panic leaves it. This is not the abort rejected for linear types: that made every panic meeting a *type* fatal;
    this is one block of unsafe code, chosen by its author, visible in review and lintable. It must not make a
    caller's panic fatal either: std never wraps code it does not control in it, and a lint flags a block that calls a
    generic or erased callable without a `!Panic` bound. Such an API guards the callback or requires `!Panic`.

*Why unwind.* Cleanup does not depend on whether a handler exists, which a library cannot know, and recovery later
needs the same mechanism. *Why continue after a nested panic.* An abort would let any `drop` on the stack
make every panic unrecoverable and skip all other cleanup, a non-local decision taken by a type the panicking code
does not know. Rust and C++ abort largely because of how their unwinders work; Java and Python keep the first exception
and attach the later ones. A program that needs a specific action at a failure uses `Result` and `?` (RFC-0182), or a
type whose `drop` performs it.

---

## 6. Explicit drop

> **Coverage: untestable** (see frontmatter). Explicit dropping depends on unimplemented destructor invocation.

A value may be dropped before the end of its scope with the free function `drop`:

```metel
let handle := Handle { fd = open("file.txt") };
use_handle(&handle);
drop(handle);   // destructor runs here; handle is invalid from this point
```

`drop` takes ownership of its argument. The compiler treats the binding as moved-out after
the call; any subsequent use is a compile error.

---

## 7. Partial moves

Moving out of a struct field leaves the containing value **partially moved**. A partially
moved value may not be used as a whole; only the remaining un-moved fields may be accessed:

```metel
let p = Pair { a = String { … }, b = 42i64 };
let s = p.a;   // p.a moved out; p is partially moved
let n = p.b;   // p.b moved out; p is now fully consumed
// p itself cannot be used as a whole at any point after the first partial move
```

A struct implementing `Drop` may not be partially moved — the destructor requires access
to the complete value. The compiler rejects partial moves of `Drop` types:

```metel
let h := Handle { fd = open("file.txt"), tag = 1u64 };
let fd := h.fd;   // compile error — Handle implements Drop; partial move not allowed
```

> **Planned to be relaxed (RFC-0137, `2-accepted` as of 2026-08-27 — briefly
> `2-accepted` on 2026-08-25 too, reverted the same day, then re-accepted; not yet
> integrated or implemented).** RFC-0137
> (Nominal Types as Branded Rows) supersedes this unconditional ban *in design* with
> row-bounded `Drop` dispatch — a struct's own row makes it possible to check whether a
> given residual still has every field a specific `Drop` impl actually reads, rather
> than rejecting every partial move outright. This is a design supersession only: the
> rule above is what `--move-check` enforces today, and continues to enforce
> unconditionally, until RFC-0137's own row-bounded mechanism is actually built.

### 7.1 Moving out of a reference

*Added 2026-08-01 (metel-core#602).* A reference — `&T` or `&var T` — only ever grants
**access** to the value it points at; it never grants ownership of it. Consequently, a
non-`Copy` value reached through any reference cannot be moved out of it. This is the
reference analogue of §7's own rule — partial moves are banned because a `Drop` type needs
its whole value intact; moving out of a reference is banned because *no* type's value can
be given up when this scope only borrows it.

```metel
aspect Consume { fun eat(self) -> String; }

fun main() {
    let b := Handle { fd = open("file.txt") };
    let r := &b;
    let taken := r.eat();   // compile error — `eat` takes `self` by value,
                           // but `r` only borrows `b`
}
```

**Enforced scope, as of #602 and #648.** `--move-check` enforces this rule at the
method-receiver position — calling a by-value `self` method through a reference — and,
as of #648, at every other position a value can be moved from: general assignment
(`let x: B = *r;`), by-value argument passing (`f(*r)`), and a plain field read through a
reference receiver with no explicit `*` at all (`self.field` inside a `&self` method,
`r.field` for any reference-typed `r`). All of these share one mechanism
(`illegal_move_kind`'s per-projection walk, banning the step that reads across a
reference boundary), so the rule applies uniformly regardless of how the reference is
reached: the receiver's own binding (`r.eat()`), a field or tuple element of reference
type (`pair.0.eat()`), an explicit dereference (`(*r).eat()`), a type parameter
instantiated to a reference (`fun twice<T: Consume>(x: &T)`), or an *interior*
reference-typed field crossed via auto-deref (`outer.inner.payload.eat()` where
`inner: &Middle`). `&self` and `&var self` methods are unaffected when they only ever
*read* through the receiver — those already take it by reference, so no ownership
transfer is being asked for. A `Copy` pointee is also unaffected — reading a copy back
out through a reference is exactly what `Copy` permits (RFC-0067a §3a).

**A related gap, deliberately not covered by #648, is now closed separately**:
RFC-0067a's own §3a `T: Copy` gate on read-copy positions — `let x: T = r;`, binding a
reference directly to a differently-typed local with no field/index/deref projection at
all — was structurally distinct from everything #648 fixed (`illegal_move_kind`'s
per-projection walk never runs for a zero-projection place, so it couldn't reach this
case) and stayed unenforced after #648 landed. Fixed by
[metel-core#649](https://github.com/metel-lang/metel-core/issues/649), as a hard,
always-on type error (`T0024`) in the typechecker itself rather than under
`--move-check` — see RFC-0067a §3a.

---

## 8. Interaction with the allocator system

Allocator-tagged pointers (`@a T`) are non-`Copy` by construction — they carry an allocation
that must have a single owner at all times. Affine ownership is the mechanism that makes
allocator lifetime guarantees sound:

- Because `@a T` is affine, any allocator-tagged value always has exactly one live owner.
  This is what allows the interpreter's uniform allocator to provide deterministic drop
  semantics equivalent to the compiled allocator system.
- The `T: !Drop` bound in RFC-0066 §2.2 requires the definitions of `Drop` and the
  negative bound mechanism established in §3–4 of this RFC.
- The drop ordering in §5 directly determines the order in which arena-allocated fields
  become unreachable before `drop(r)` reclaims the arena's backing memory.

---

## 9c. Implementation tracking

> **Coverage: untestable** (see frontmatter). This is issue-tracking content, not fixture-observable behavior.

*Filed 2026-07-24, against milestone `v0.12.0`.* Four issues rather than the one per RFC
`AGENTS.md` prescribes — a deliberate exception, because this RFC is seven sections of
essentially unbuilt work with a real dependency order between the pieces:

| issue | sections | depends on |
|---|---|---|
| [#578](https://github.com/metel-lang/metel-core/issues/578) — `Copy` and `Drop` aspects | §2, §3, §4, §9 q3 | — |
| [#579](https://github.com/metel-lang/metel-core/issues/579) — move checking | §1 | #578 |
| [#261](https://github.com/metel-lang/metel-core/issues/261) — drop order and explicit drop | §5, §6 | #578, #579 |
| [#262](https://github.com/metel-lang/metel-core/issues/262) — partial moves | §7, §9a | #579 |

**§9b's place-abstraction requirement is stated in #579**, which is where it constrains the
design. **§9a's rules for tuples, arrays and enum payloads are in #262.** #262 is also the
one v0.13.0 depends on — RFC-0117 is built on field-granularity partial-move tracking, so
descoping it pushes RFC-0119 and the blog's short-term commitment out another release.

> **Release gate: #578 must not ship without #261.** *(Recorded 2026-07-25.)* #578 declares
> the `Drop` aspect and enforces its eligibility rules, but destructor *invocation* is #261.
> Between them, `extend Handle: Drop { fun drop(self) { … } }` compiles and the destructor
> **never runs** — a feature that looks functional and silently does nothing, which is the
> failure mode this project has already hit twice elsewhere.
>
> This is acceptable only because both issues target **v0.12.0**, so the gap exists on
> `develop` and never in a release. **If #261 slips out of v0.12.0, #578 must gain a
> rejection for `Drop` impls before release** rather than shipping them inert. The same does
> not apply to `Copy`: declaring it changes no runtime behaviour either way, since the
> evaluator already duplicates every value — its observable effect is that `T: Copy` bounds
> begin to resolve.
>
> **Gate fired 2026-07-31.** #261 moved to v0.13.0 along with the rest of the ownership
> block (#262, #267, #268, #269, #271, #273), while #578 had already shipped in v0.12.0.
> The conditional above is therefore live, and its remedy — rejecting `Drop` impls before
> release rather than shipping them inert — is tracked as
> [#601](https://github.com/metel-lang/metel-core/issues/601), milestoned v0.12.0.
>
> **Discharged 2026-07-31 (#601), by a narrower rejection than this section's wording.**
> What is rejected is a `drop` **body**, not a `Drop` impl. Declaring
> `extend T: Drop { fun drop(self) {} }` remains legal.
>
> The reason is that "ship `Drop` inert" conflates two things this section does not
> separate. Destructor *invocation* is missing, and a body that would clean up and never
> runs is exactly the silent-no-op failure this gate exists to prevent. But everything
> `Drop` means at the *type* level is implemented and correct today — the `Copy`/`Drop`
> exclusion (§4), `T: Drop` and `T: !Drop` bounds, the anonymous-record ban, and §7's
> refusal to partially move a `Drop` value. None of those depend on the destructor running,
> and a blanket rejection would delete all of them, along with the twelve corpus fixtures
> that exercise them — every one of which declares `Drop` with an empty body precisely
> because it wants the type-level effect and not a destructor.
>
> So the rule is: an empty body claims nothing that is not delivered; a body with
> statements in it does. The restriction lifts with #261.

---

## 9b. Implementation requirement inherited from RFC-0122

> **Coverage: untestable** (see frontmatter). This is an internal reusable-place architecture requirement.

*Added 2026-07-24, from answering RFC-0122's open question 3.*

Move checking (this RFC) and borrow checking (RFC-0122) are **two analyses over one shared
place abstraction** — Rust's structure, where initialization/move tracking and borrow tracking
are separate dataflow analyses over a shared place-and-move-path representation.

**The requirement that follows, and it is the only thing RFC-0122 asks of this RFC:**

> The place abstraction — whatever represents `x`, `x.f`, `x.f.g` and "reached through a
> dynamic index" — must be a **standalone, reusable component with no move-specific
> assumptions baked in.**

Given that, this RFC ships in v0.12.0 and borrow checking adds a second analysis over the
same places in a later release, with no rework. If places are instead folded into
move-specific state, the borrow checker has to rebuild them, and the two will disagree about
partial moves — which §7's field-granularity tracking makes observable immediately.

**Related, and already consistent:** RFC-0122 resolved its granularity question to *per-field
for statically-named fields, whole-value through a dynamic index* — which is exactly §7's
field granularity plus §9a's array-element ban, arrived at independently. The two documents
agree without either being amended to fit the other.

---

## 9a. Completeness audit against constructs added since acceptance

*Added 2026-07-24 during integration review.* This RFC was accepted 2026-06-28, when structs
and enums were the only aggregates. Six constructs it does not cover, with proposed
resolutions where precedent is unambiguous.

**1. Are `&T` and `&var T` themselves `Copy`? — was unspecified anywhere, and was the one blocking gap.**
Nothing in this RFC, RFC-0067a, or the rest of the corpus states it. RFC-0067a §205 defers
its `T: Copy` gate to "RFC-0071's affine/Copy model," and this RFC never mentions references,
so the two documents point at each other. The consequence if `&T` is affine:

```metel
let r := &x;
f(r);
g(r);        // error — r was moved into f?
```

Shared borrows would be single-use, which is unusable. **Resolved 2026-07-24: `&T` is `Copy`; `&var T` is
not** — Rust's rule, and near-universal. An exclusive reference must stay unique, so it moves
or reborrows; a shared reference has no such obligation. See §9 question 3.

**2. Moving out of an array element — no rule, and it is the case static tracking cannot
handle.** §7 tracks partial moves "at field granularity". `xs[0]` has no field; the index may
be dynamic, so which element is gone is not a static fact. **Resolved: banned outright.**
Rust reaches the same conclusion for the same reason.

**3. Partial moves out of a tuple — no rule.** §7 is written entirely in terms of struct
fields, but v0.11.0 shipped tuple element assignment (`t.0 = v`), so `let a = t.0;` is
writable today. **Resolved: identical to struct fields** — tuple elements are positional
fields and are statically named, so the machinery applies unchanged.

**4. Moving a payload out of an enum variant — no rule.** §1 says move semantics apply to
enums; §7's partial-move rules never mention them. **Resolved: matching a variant and moving
its payload consumes the enum wholly**, not partially — there is no "rest of the value" to
retain, since the other variants were never inhabited.

**5. Closure capture — resolved 2026-07-24; the rule already existed and this RFC had not
caught up.** The spec states capture is **by value**, and by-value capture of a non-`Copy`
type under affine ownership is a **move**. No design was needed — only noticing that
`functions.md` had already decided it, and correcting its word "cloned" to match. See §9
question 4.

> **Items 2, 3 and 4 read "Proposed" until 2026-07-26, and that was stale rather than
> undecided.** All three were adopted normatively when this RFC was integrated — they are the
> `array elements` / `tuple elements` / `enum payloads` rows of the partial-move table in
> `public/reference/spec/ownership/index.md`, written in the same commit that moved this RFC to
> `3-integrated`. The audit text was simply never updated to match the spec it fed. Marked
> resolved here so the two documents agree; no decision changed, and per PROCESS.md the spec
> was already the normative statement of all three.

**6. Records.** Not a gap in substance — RFC-0117 owns narrowing on partial move, and this
RFC correctly says nothing about it. Only §1's scope sentence needed widening, done above.

---

## 9. Unresolved questions

**First-class variant types (RFC-0210, deferred 2026-11-26).** Decide destructor
dispatch for a value statically typed as an enum variant, including whether and how an
enclosing enum's `Drop` applies before and after widening. Reconcile variant-specific
implementations, partial moves and residuals (RFC-0150), narrowed destructors
(RFC-0147 / RFC-0148), linearity, failure and control-flow exits. This records an open
design dependency and does not change this RFC's integrated ownership rules.

**Variant Copy and Clone (RFC-0210, deferred 2026-11-26).** Decide whether a variant
type may have `Copy` or `Clone` independently of its enclosing enum, and how grants,
derivations, widening, partial moves and destructor obligations interact. Coordinate
with RFC-0206; this question does not amend the integrated Copy/Clone rules.

1. **`Copy` declaration syntax — resolved, then superseded.** `Copy` was declared via
   `extend T: Copy;`, with a derive-like shorthand left for when the derived aspects system was designed.
   **Superseded (2026-11-10, RFC-0206 and RFC-0207):** `Copy` is granted in the declaration, `copy struct P` or
   `struct P derives Copy`, and `extend T: Copy;` is an error.

2. **Partial moves and pattern matching — resolved.** Pattern destructuring may
   simultaneously move out of multiple fields, subject to the same rules as sequential
   partial moves: the compiler tracks moved fields at field granularity, `Drop` types may
   not be partially destructured, and a partially destructured value may not be used as a
   whole. Whether individual pattern bindings may borrow rather than move a field (a `ref`
   binding modifier or equivalent) is deferred to the pattern syntax RFC.
3. ~~Are `&T` and `&var T` themselves `Copy`?~~ **Resolved 2026-07-24: `&T` is `Copy`;
   `&var T` is not.** A shared reference carries no obligation — duplicating one grants no
   capability the holder did not already have, and if it were affine a shared borrow would be
   single-use, which is unusable. An exclusive reference must stay unique to *be* exclusive,
   so it moves or reborrows. This is Rust's rule and it is near-universal.

   Recorded here because the gap was circular: RFC-0067a defers its `T: Copy` gate to "this
   RFC's affine/Copy model", and this RFC did not mention references at all. **RFC-0067a's
   own gate is a separate question and is unaffected** — that gate is about reading a
   *referent* of type `T` through a reference, which still requires `T: Copy`. `&T` being
   `Copy` is about duplicating the *reference*.

   **Important qualifier, so this resolution is not over-read: `&var T: !Copy` is necessary
   for exclusivity and nowhere near sufficient.** It prevents *duplicating* an exclusive
   reference:

   ```metel
   let a = &var x;
   let b = a;         // a is moved — no duplication
   ```

   It does nothing about *independent creation*:

   ```metel
   let a = &var x;
   let b = &var x;    // two exclusive references to x — this RFC forbids nothing here
   ```

   The second case needs a checker tracking *what is currently borrowed*, which is neither
   ownership nor `Copy`-ness and is therefore outside this RFC entirely. **The rule that
   makes `&var` actually exclusive — any number of `&T`, or exactly one `&var T`, never
   both — is stated nowhere in the corpus**; it is now RFC-0122's headline. Recorded here
   because "exclusive references are not `Copy`" reads like a guarantee of uniqueness and is
   not one.
4. ~~Closure capture semantics are unspecified.~~ **Resolved 2026-07-24 — the spec already
   settled it and this RFC had not caught up.** `public/reference/spec/functions/index.md` states
   that "closures capture variables from their enclosing scope **by value**." Under affine
   ownership, by-value capture of a non-`Copy` type is a **move**: the closure takes
   ownership and the enclosing binding is invalid afterwards. Cloning it instead is precisely
   what affine ownership forbids.

   **The spec's wording needed one correction, not its rule.** It said a captured variable is
   "*cloned* into the closure environment", which is accurate for the current
   everything-clones interpreter and wrong once this RFC is enforced. Now "copied", with a
   `Planned for v0.12.0` marker stating the move rule for non-`Copy` captures.
   RFC-0050 (Closure Capture Lists, `4-implemented` as of 2026-09-02) may later add explicit
   capture modes; it is not needed for the default, which follows from by-value capture plus
   affine ownership.

5. ~~Does passing an exclusive reference consume it?~~ **Resolved 2026-07-26 — an interim
   rule, deliberately narrower than RFC-0122's eventual one.** Question 3 above says an
   exclusive reference "moves *or reborrows*" and then specifies only the move. That gap
   became load-bearing the moment `&var T: !Copy` was implemented (#578): with move checking
   (#579), every use of an exclusive reference is a move, and this — which compiles today —
   would stop compiling:

   ```metel
   let r = &var c;
   bump(r);
   bump(r);         // `r` was moved into the previous call
   ```

   That is the same failure §9a question 1 used to decide `&T` must be `Copy`: *"shared
   borrows would be single-use, which is unusable."* The argument transfers to `&var`, and
   the mechanism that answers it is reborrowing — which is **RFC-0122's scope**, and
   RFC-0122 is `0-draft` and deliberately out of v0.12.0.

   **The rule, confined to argument position:**

   > Passing a `&var T` value as an argument to a parameter of type `&var T` **reborrows**
   > it: the reference is borrowed through for the duration of the call, and the original
   > binding remains usable afterwards. **Every other use moves**, including `let q = p;`,
   > returning a reference, storing one in a struct, and capturing one in a closure.

   **The boundary is set by question 3's own example, not chosen freely.** That example
   requires `let b = a;` to move — *"`a` is moved — no duplication"* — so any rule broad
   enough to cover plain binding would contradict a resolution already taken. Argument
   position is what is left, and it is exactly what the failing case needs.

   **Why an interim rule rather than pulling RFC-0122 forward.** Its own question 3 resolved
   that move and borrow checking split safely across releases given §9b, and concluded *"the
   argument for pulling this RFC into v0.12.0 falls away."* Pulling it in would mean three
   lifecycle transitions, an integration cross-check against the thirteen RFCs that reference
   borrow checking, and two unsettled questions (lexical vs. non-lexical; whether any of it
   is observable while the evaluator deep-clones) — to obtain one bullet of it. The narrow
   rule is a strict subset of what RFC-0122 will specify, so it is subsumed rather than
   contradicted when that lands.

   **What this does not do, stated so the rule is not over-read.** A reborrow's *duration* is
   not tracked, because tracking it is borrow checking. In v0.12.0 the rule does exactly one
   thing: it stops move checking from consuming the reference. Two `&var T` to one place
   remain unrejected, as §9 question 3 already records — no guarantee is gained here, and
   none is lost.

---

## Question held for this RFC

Calling a `once` callable object consumes it statically (RFC-0232 section 4). When a reusable value held in it is
destroyed, at the call or at scope exit, is not settled (GAP-FUNCTIONS-010).

---

## References

- RFC-0024 (Linear Types, superseded) — prior exploration of linear/affine ownership in
  Metel; this RFC is the settled formulation of the same core idea.
- RFC-0049 (Linear Function Type System, superseded by RFC-0194) — function-level linearity constraints;
  orthogonal to but compatible with the value-level move semantics specified here.
- RFC-0063 (Allocator Handles) — depends on affine ownership of `@a T`; §2 states the
  non-`Copy` property of allocator-tagged pointers without grounding it in a prior RFC.
- RFC-0066 (Allocated Value Extraction) — the `T: !Drop` bound is founded on §3–4 of
  this RFC.
- RFC-0068 (Struct-Owned Allocators) — drop ordering in §5 of this RFC governs when
  struct fields become unreachable relative to arena freeing.
- RFC-0137 (Nominal Types as Branded Rows, `2-accepted` 2026-08-27 — reverted from
  `2-accepted` 2026-08-25, same day, then re-accepted; added 2026-08-25) — supersedes
  §7's unconditional partial-move-with-`Drop` ban *in design* with row-bounded dispatch;
  not yet reflected in `--move-check`'s actual enforcement, see §7's own callout.
