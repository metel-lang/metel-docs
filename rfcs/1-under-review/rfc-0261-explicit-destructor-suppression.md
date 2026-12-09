---
id: rfc-0261
title: "Explicit Destructor Suppression"
date: '2026-11-30'
status: under-review
updated: '2026-12-09'
tracking: 'https://github.com/metel-lang/metel-core/issues/2242'
bucket: core
---

> **Status — under review (2026-11-30).** Reopen D13 for review as a standalone destructor-suppression RFC.

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Status — superseded (2026-12-08).** Merged into RFC-0260 section 1 (2026-12-08): a type with its own Drop is opened only by its own self methods, with no dismantle marker.
> *(Reverted 2026-12-09: the adopted design replaced this RFC's marker rather than covering its subject, and folding it
> into an RFC about linear types lost its scope and several of its rules. It is restored below.)*

> **Status — under review (2026-12-09).** Restored as the home of destructor suppression, rewritten for the design adopted on 2026-12-08 (no dismantle marker); RFC-0260 keeps terminal operations for linear types

> **Decision (2026-12-08, language owner; restored here 2026-12-09).** A type with its own `Drop` impl is taken apart
> only by an owning pattern on `self` in one of its own by-value methods in its defining module, and that pattern
> suppresses its `drop`. There is no `dismantle` marker: the pattern on `self` is the explicit suppression point
> (kernel rule K5 and refinement R1, `architecture/reports/ownership-kernel-one-ending-per-value.md`). RFC-0260
> applies the same rule to linear types with a non-public field.

## Summary

A wrapper with a destructor can expose an operation that transfers its contents while suppressing its own cleanup.
`OwnedFd::into_raw_fd()` hands the caller an open descriptor that the wrapper's destructor would otherwise close;
`Logged<T>::into_inner()` returns the wrapped value without logging its loss. This RFC says who may do that, how it
is written, and what it suppresses.

## 1. Destructor suppression (decided 2026-12-08)

**Opening suppresses the destructor.** Taking a value apart with an owning pattern (opening it) moves its fields out,
so its own `drop` does not run. For a type with its own `Drop` impl, opening is therefore reserved to the type's
author:

- **Where.** A type with its own `Drop` impl is opened only on `self`, in a method that takes `self` by value and is
  declared in the module that defines the type: in an `extend T { … }` block, or in an impl of an aspect for `T`
  there. These are the methods that may suppress the destructor.
- **What it suppresses.** Only the type's own `drop`. Bound fields move and are then subject to the ordinary rules;
  fields skipped with `..` or `_` end with their own implicit endings when the pattern commits, so they must be
  `Discard`. Nested fields keep their own destructors: a field that is itself a `Drop` type still runs its `drop`
  when it ends.
- **The pattern is the suppression point.** No marker is written on the receiver. Callers use ordinary method syntax.

```metel
pub struct OwnedFd { fd: i64 }
extend OwnedFd: Drop {
    fun drop(self) { sys_close(self.fd); }
}
extend OwnedFd {
    pub fun into_raw_fd(self) -> i64 {
        let OwnedFd { fd } := self;      // opened: `drop` does not run, the caller owns the descriptor
        fd
    }
}

fun keep(f: OwnedFd) -> i64 { f.into_raw_fd() }
fun close(f: OwnedFd) { }              // `f` ends here with its destructor: the descriptor is closed
```

### 1.1 Who may not suppress

- **Only the receiver.** Inside such a method, other values of the type are ended by calling their methods; otherwise
  any method taking `self` could suppress the destructor of every value it is given.
- **Not a borrowed receiver**: `&self` and `&var self` own nothing to take apart.
- **Not an aspect's default method.** It is written by the aspect's author, not the type's, even when it runs for the
  type. An impl of an aspect *for the type* in its defining module qualifies; this is a change from this RFC's
  earlier text, which excluded aspect impl methods, so that an author can implement `Dismantle` (RFC-0260 section 2)
  for a type with a destructor.
- **Not a blanket impl** (`extend<U: X> U: Y`), which is not an impl for the type, and not outside the defining
  module.
- **Not a closure** defined in the method body: the pattern must be in the method body itself.
- **Not `drop` itself.** Inside `drop`, the type's own destructor is already suppressed, so opening `self` there only
  takes the fields (RFC-0089 section 2.5, `drop` takes `self` by value).

### 1.2 The intact value keeps its destructor

A value passed whole to an ordinary consuming function, stored, returned or moved keeps its destructor: suppression
happens only at an opening in one of the methods above. Outside those methods a type with its own `Drop` impl is
never destructured and never used in a record spread, and it is partially moved only as RFC-0147's narrowed receivers
allow (rejected until that stage lands).

### 1.3 Conditional destructors

Whether a type is subject to this rule is decided by its declaration: a type with any `Drop` impl, conditional ones
included, is restricted for every instance. An instance for which a conditional impl does not apply has no destructor
to suppress, and its author's methods open it as before.

```metel
struct Logged<T> { value: T }
extend<T> Logged<T>: Drop {
    fun drop(self) { log("gone"); }
}
extend<T> Logged<T> {
    pub fun into_inner(self) -> T {
        let Logged { value } := self;    // the log line is suppressed; `value` moves to the caller
        value
    }
}
```

`into_inner` works for every `T`, linear or not. The destructor needs no `T: Discard` bound (RFC-0089 section 2.2,
amended 2026-12-08); for a linear `T`, `Logged<T>` is linear and its `drop` runs only when a panic ends it.

### 1.4 Panics after an opening

The opening suppresses the type's own `drop`, which for a linear type is also its failure ending (RFC-0089 section
2.5). A panic after the opening ends the bound fields with their own endings, but not with the type's: in a
`commit` that runs `let Tx { conn } := self;` and then a `conn.commit_now()` that panics, `Conn`'s `drop` runs and
`Tx`'s rollback does not.

- **Current rule: open late.** A method does its fallible work through `&var self` and opens last. A lint flags a call
  that may panic after the opening (metel-core#2413).
- **Open option: openings bind lazily (proposed 2026-12-09, not decided).** The rule above relies on the author.
  Instead, `let Tx { conn } := self` would not move `conn` out of `self` yet: it binds `conn` as a path into `self`,
  and the move happens at `conn`'s first by-value use. Until then `self` is whole, so a panic ends it with its own
  `drop` by the ordinary rule. After the move it is a residual, and narrowed dispatch (RFC-0137 section 5, RFC-0147)
  with the residual rule (RFC-0089 section 2.5) decides what runs.

  ```metel
  extend Tx {
      pub fun commit(self) -> Result<(), DbError> {
          let Tx { conn } := self;    // binds lazily: `self` is still whole
          conn.validate();            // panics: Tx's drop (the rollback) runs on the whole Tx
          conn.commit_now()           // `conn` moves here: from now on Conn's own ending covers it
      }
  }
  ```

  - The failure ending stays in force exactly while its inputs are in the frame, with no annotation and no dependence
    on `NoPanic`; "open late" and its lint become unnecessary.
  - A borrow or a mutation of a bound field does not move it; a nested opening of a field counts as its move. On a
    normal return the opening suppresses `drop` as today, and fields still bound end by the ordinary rules.
  - It reuses drop flags, residuals and narrowed dispatch, so it adds a rule rather than a mechanism. Its cost, that
    pattern bindings in these methods behave differently from elsewhere, disappears if every pattern binds lazily,
    which is unobservable outside these methods because only types with their own `drop` are affected; residuals left
    by a pattern would then be exempt from RFC-0089's residual rule, since no one can use them on a normal path.
  - Alternatives considered: reassembling the value at a panic (the same behaviour, with a new runtime step); a
    failure clause per operation (`} on unwind { conn => … }`), which could later be added as an optional override; a
    static rule that, once `NoPanic` exists, rejects a call that may panic after the opening unless it is covered
    (heavy annotation); requiring these methods to be `!Panic` (too strong); aborting (rejected on 2026-12-08: no type
    may make other code's panic fatal).

## 2. Interactions

- **RFC-0071 and RFC-0283** own scope-exit destruction, field cleanup and unwinding; RFC-0283 section 3 gives `drop`
  its by-value receiver and the `Deinit` name (metel-core#2414).
- **RFC-0089** no longer requires a `Drop` target to be `Discard` (section 2.2, amended 2026-12-08); a linear type's
  `drop` is its failure ending (section 2.5).
- **RFC-0260** applies the same opening rule to declared linear types with a non-public field, whether or not they
  have a destructor, and defines `Dismantle`. A type may be subject to both; the rule is the same.
- **RFC-0137 and RFC-0211** distinguish this suppression from destructor dispatch on residuals: an opening is not a
  residual, and dispatch never runs for it.
- **RFC-0147 and RFC-0146 section 7** decide which residuals can dispatch a destructor, and so which partial moves out
  of a `Drop` type are allowed outside these methods.
- **RFC-0243**: opening needs the representation row, so it is legal only where every field is visible.

## 3. Integration

When this RFC is integrated, RFC-0211 (implemented) section 1 item 5 replaces "the total destructuring of a marked
dismantling method (RFC-0261 section 1)" with "the total destructuring of `self` in one of the type's own by-value
methods (RFC-0261 section 1)", and the spec's ownership pages drop the marker as RFC-0089 section 2.5 ("Specification
changes on integration") lists.

## 4. History and alternatives

- **The `dismantle self` marker** (D13, accepted in RFC-0089 on 2026-11-07, then this RFC's text): a receiver marker on
  the methods allowed to suppress. It made the suppression point part of the signature. It was replaced on 2026-12-08
  because the restriction to the type's own by-value methods in its defining module already confines suppression
  precisely, the owning pattern on `self` is itself visible, and the language decided the same day against a keyword
  for terminal operations of linear types: two rules for one question was the thing to avoid. Swift (`discard self`)
  and Mojo (`deinit self`) keep a marker.
- **Forbidding destructuring of `Drop` types entirely** (Rust's E0509), with an unsafe escape (`ManuallyDrop`,
  `mem::forget`): no safe way to hand out the contents.
- **Module-wide authority**: any function in the defining module may open the value. A helper could bypass the type's
  API, and the suppressing operations would not be discoverable from the type.

[Prior-art survey and exit-path examples](https://github.com/metel-lang/metel-docs/blob/main/architecture/reports/explicit-destructor-suppression-prior-art.md)

## Decision

**Outcome:** Section 1, without the open option in section 1.4, decided by the language owner on 2026-12-08 (as part
of RFC-0089 section 2.5's kernel) and restored here on 2026-12-09. Section 1.4's lazy binding is open.
