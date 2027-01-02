---
id: rfc-0202
title: "Predicates and Refinement Types"
date: '2026-11-01'
status: draft
updated: '2026-12-04'
tracking: 'https://github.com/metel-lang/metel-core/issues/2098'
bucket: extended
---

> **Rewritten 2026-11-14.** This RFC was "Refinement and Smart-Constructor Types": a nominal type with a checked constructor for a
> value predicate. It now also covers predicates over the labels of a row, which two other drafts need (RFC-0151 section 5a, RFC-0125
> Option A), as the same mechanism. A separate draft for row predicates was folded in and withdrawn before it was merged. The
> original design is sections 2 and 6.

> **Status — under review (2026-11-19).** Given a design-settlement tracker (2026-11-19, #2098); unmilestoned

> **Status — draft (2026-12-04).** It waits. An RFC is under review only while it is being settled (PROCESS.md).

> **Added 2026-12-27, from RFC-0277's discussion of text (open question 4).** Section 2a: an option to name a refinement
> under its base type, `text.utf8`, and what an unsized base needs, a borrowed `try_from` and `get`. Both are proposals;
> nothing in sections 1 to 6 changes. *(Revised the same day.)* Text is one family, `text`, `text.os`, `text.utf8` with
> `str` an alias of `text.utf8`, as the direction (section 2a); default refinements are recorded as the close second
> (section 2b). *(Language owner, the same day.)* Section 2c records the proposed direction for value subjects:
> refinements as aspects about values, a refined type as its base plus facts on a place, spelled with a dot, and
> predicates as functions whose effect row is empty and total; it would replace section 2's sealed types.

## Summary

A **predicate** is a pure, total, compile-time-evaluable expression over a **subject**. One mechanism covers two kinds of subject,
and one rule decides what a predicate becomes:

> **If the subject is known at compile time, the predicate is checked and is a bound. If it is known only at run time, the
> predicate is carried by a sealed type with a checked entry.**

```metel
type Percent := i64 satisfying (0 <= self && self <= 100);              // subject: a value, known at run time: a sealed type
aspect Dense satisfying (integer_labels_are_a_prefix(self));            // subject: a row, a type: a bound
aspect Tuple: Dense satisfying (closed(self) && no_identifier_labels(self));
```

- **A value subject** gives a distinct nominal type, entered only through a checked construction (`Percent::try_from`), with
  literals checked at compile time. The nominal wrapper is not a choice of style: the property cannot be recomputed from the type,
  so the type has to carry it.
- **A type subject**, a row, gives an aspect granted by inspecting the row's labels (`R: Tuple`, `R: !Tuple`, impls over it). The
  property can always be recomputed from the type, so nothing is wrapped and the row stays the same type: every record operation
  applies to it unchanged.

Both share one predicate language, one set of comptime restrictions (RFC-0132), one diagnostic shape, and one account of what
follows from what. Reasoning about predicates is by construction and by logic, with no solver; a solver is a named extension
point, and nothing here rules it out (section 5). It is a design draft. Nothing here is accepted.

---

## Motivation

### Values: smart constructors by hand

A smart constructor today is a one-field struct whose field is private:

```metel
pub struct Percent { value: i64 }
extend Percent {
    pub fun new(v: i64) -> Result<Percent, String> { ... }
}
```

The invariant is invisible to the compiler and to readers (it is buried in a function body), every such type repeats the
boilerplate, literals pay a run-time check, and the usual accessors (`unwrap`, ordering, arithmetic) are rewritten by hand.

### Rows: a statement with no spelling

Two designs in review need "the integer labels of this row are dense":

- **RFC-0151 section 5a** names the property, `Tuple`, a derived fact used to print `(A, B)` and to choose a dense layout, and leaves
  open whether a program can write it.
- **RFC-0125, Option A** writes positional operations (`cons`, `tail`, `append`, `zip`) as comptime functions over a row that carries
  it. A call's argument list is a mixed row (`.{ .0, .1, .x }`), so it needs the weaker "the integer labels are dense" (`Dense`),
  so that a shift leaves `.x` alone.

Row bounds (RFC-0118, RFC-0189) cannot say it: they state presence, absence and type of *named* labels, and "the integer labels form
a gap-free prefix" quantifies over an unbounded set. RFC-0123's `R: A` ranges over a row's field *types*, not its label set.

### Why one mechanism

Both ask a compile-time-evaluable predicate whether a subject is acceptable. They differ only in what the compiler knows about the
subject. Treating them separately would mean two predicate languages, two sets of comptime restrictions, two diagnostics, and a
user-declared row predicate (which the row side wants) that is a second `satisfying` beside the first.

| Case | Subject | Known | Result |
|---|---|---|---|
| `Percent`, `Port` | an `i64` value | at run time | a sealed type, `try_from` |
| a literal `8080` where a `Port` is wanted | an `i64` value | at compile time | checked, then coerced to `Port` |
| `Tuple`, `Dense` | a row | always, at compile time | a bound; nothing wrapped |
| `NonEmpty<T>` (`self.len() > 0`) | a value of `T[]` | at run time | a sealed type |
| `struct Config: satisfying Positive` | a type, checked at the declaration | at compile time | section 6 |

---

## Design

### 1. Predicates

`satisfying` is a contextual keyword. `self` in the predicate is the subject. The predicate must be a **pure, total,
compile-time-evaluable expression** (RFC-0132's `comptime fun` restrictions apply): no effects, and no panic, overflow or division by
zero (RFC-0142), so evaluation always yields `true` or `false`. A predicate that fails to evaluate is a compile error, never
`false`. (`where` is not used: it already introduces aspect and row bounds.)

**Obligations are goals.** A check "subject `s` satisfies `P`" is recorded as a goal, and the compiler **discharges** it to one of
three answers: *Proved*, *Refuted* or *Unknown*. Today the discharger is evaluation, for a subject known at compile time, together
with the logical rules of section 4. *Unknown* is an error whose note says what could not be established. A stronger discharger can
turn some *Unknown* into *Proved* without changing what any predicate means (section 5).

### 2. Value subjects: sealed types

```metel
type Name := Base satisfying (predicate);
```

A distinct nominal type (like a newtype, RFC-0200) whose only way in is a *checked* construction. The predicate is evaluated once, at
construction; afterwards the type is the proof. Literals are checked at compile time through comptime evaluation (RFC-0132).

**Generated surface**

```metel
Percent::try_from(n: i64) -> Result<Percent, RefineError>   // run-time check
Percent::unchecked(n: i64) -> Percent                         // unsafe-marked; see below
p.get() -> i64                                                // read the base value
```

`RefineError` carries the failing predicate's source text and the offending value (`Display`). `unchecked` is gated behind `unsafe`
(RFC-0026) or restricted to the declaring module.

**Literal checking.** A literal of the base type in a context expecting the refined type is evaluated at compile time:

```metel
apply_discount(200, 15);      // ok: 0 <= 15 <= 100 holds
apply_discount(200, 150);     // error: 150 does not satisfy `0 <= self && self <= 100`
```

Non-literal values use `try_from`.

**Operations**

- A refined type has the base type's aspects only if derived (`deriving (Eq, Ord, Hash, Display)`), the same mechanism as RFC-0200.
- Arithmetic is **not** forwarded: `Percent + Percent` can leave the range. Provide total-by-construction operations
  (`checked_add -> Option<Percent>`) or write them by hand.
- Narrowing is free: `Percent` to `i64` is `get()`. Widening is `try_from`.
- A refinement can be refined further (`type Half := Percent satisfying (self <= 50)`); the predicates conjoin, which is entailment by
  extension (section 4).

**Example**

```metel
type Port := i64 satisfying (1 <= self && self <= 65535) deriving (Eq, Display);

fun listen(p: Port) { ... }

fun main() {
    listen(8080);                                       // literal: checked now
    match (Port::try_from(read_int())) {
        Ok { value } => listen(value),
        Err { value } => println("bad port: ${value}"),
    }
}
```

**Mutation of a sealed value** is left open: see open question 1.

### 2a. Refinements named under their base *(option, added 2026-12-27)*

> **Note (2026-12-27, RFC-0277 integration).** Until this RFC lands, the spec spells platform text `text_os`, a native
> type with the lang key `text_os`, and no dotted type syntax is in the grammar. Integrating this section restates
> `text_os` as the refinement `text.os` of `text`, adds the dot spelling, and drops the name `text_os`.

A refinement may be declared under the type it refines and written `Base.name`:

```metel
type text.utf8 := text satisfying (is_utf8(self)) deriving (Eq, Ord, Hash, Display);
type u64.nonzero := u64 satisfying (self != 0);
type [T].nonempty := [T] satisfying (self.len() > 0);

fun parse(t: &text.utf8) -> Json { ... }
let t: &text.utf8 := text.utf8::try_from(text::from_bytes(&bytes))?;   // `text::from_bytes`: free, `&[u8]` to `&text`
```

- **One construct with the residual.** `Pair.{ .right }` already restricts a type after a `.`, by its fields; `text.utf8`
  restricts it by a named predicate. Both read as "a restriction of `T`".
- **Who may declare one.** Only the base type's defining module, as for inherent methods, so `text.utf8` comes from std
  and two libraries cannot both declare `text.foo`. Elsewhere a refinement keeps its own name, as `Port` does.
- **Identity.** `Base.name` is a distinct nominal sealed type, as in section 2; only its name is scoped under the base,
  which a reader then sees at a glance.
- **Extension.** A refinement of a refinement extends it (`type u64.small := u64.nonzero satisfying (self < 256)`),
  so `u64.small ⇒ u64.nonzero` (section 4), and the conversion to either base is free.
- **Siblings.** Two refinements of one base are unrelated unless the base's module declares an implication between
  their predicates, which the checker trusts as it trusts a trusted operation: std declares that `is_utf8` implies
  `is_os_text`, so `&text.utf8` converts to `&text.os` for free. *(Under section 2c, not needed: `utf8` extends `os`.)*
- **Where it is written.** Only where a type is expected, and before `::` (`text.utf8::try_from`). It never names a
  refinement of a type parameter: `T.nonzero` has no meaning, since a refinement belongs to a concrete base.

The costs: `.` after a type gains a second form beside `T.{ .. }`; calls mix `.` and `::`; and the dotted name suits
families of standard refinements of one base (`text.utf8`, `text.os`, `u64.nonzero`, `[T].nonempty`) better than
domain types, which keep standalone names. Prior art names refinements standalone (Ada's subtypes, Rust's `NonZero<u32>`),
wraps them (Scala's `String Refined NonEmpty`), writes them inline (Liquid Haskell's `{v:Int | v > 0}`, F*), or brands them
(TypeScript's `string & { __brand }`); none scopes one under its base. Open question 10.

**Text** *(revised 2026-12-27, from RFC-0277 section 7a)*. The direction for text is one family: a base `text`, bytes
meant as text; `text.os`, what the platform can name (any bytes on Unix, WTF-8 on Windows); `text.utf8`, valid
UTF-8; and `type str := text.utf8`, a transparent alias, so programs keep writing `str`. Until this RFC lands, RFC-0277
provides `str` and `text.os` natively, and this RFC then restates them with no change to programs. How an owned type
names a refinement of its target is open: whether `String` is a refinement of a growable text buffer, or generic over
the refinement (open question 11).

**An unsized base.** Text needs a refinement of an unsized type, `text` (RFC-0277 section 7a), which section 2's
by-value surface cannot serve. For a base `B: ~Sized` the generated surface is borrowed:

```metel
text.utf8::try_from(t: &text) -> Result<&text.utf8, RefineError>
text.utf8::try_from_var(t: &var text) -> Result<&var text.utf8, RefineError>
s.get() -> &text                                            // `fun get(&self) -> &B`
```

and an owner of the refined value is a `Box<text.utf8>` or a library type over one. The operations that keep the
predicate (slicing at a character boundary, `trim`, concatenation) are trusted std operations whose results have the
refined type, since reasoning stays by construction (section 5); exclusive access through `&var text.utf8` needs open
question 1's answer.

### 2b. Default refinements *(recorded option, the close second for text, 2026-12-27)*

A family of dotted names may instead declare a **default**: its bare name denotes one member, and its base is named
by its own declaration, so no `.any` is ever written:

```metel
type str.os := ..                                       // the base, named by its declaration
type str.utf8 := str.os satisfying (is_utf8(self))
default str := str.utf8
```

1. **One spelling per type.** With a default, the bare name means the default and nothing else; the base is reached
   only by its own name.
2. **Without a default, nothing changes:** the bare name is the base, and `T.name` refines it.
3. **Declared with the type,** by its module, and never added later, which would change every use of the name.
4. **Methods live where they apply:** `extend str.os` serves all text, and the default reaches them through its base.

Here a dotted name is a member of a family rather than always a refinement of the bare name, which generalises
section 2a. A default fits only where code that needs the base is at the program's edges: text passes (system calls
and decoders), and a default `f64.finite` would not, since numeric code would write the base at every division.
Against section 2a's family with an alias (`text`, `text.os`, `text.utf8`, `type str := text.utf8`), which needs no new
mechanism, a default is the more general rule only if types other than text want one; that decides between them.

### 2c. Direction: refinements as aspects about values *(proposed, language owner, 2026-12-27)*

Section 2 makes a refined value a new nominal type. The proposed direction builds on aspects, narrowing and contracts
instead, and would replace section 2's sealed types for value subjects; sections 3 and 6, predicates over a row, become
the same mechanism with a type as the subject.

**Declaration: a refinement is an aspect about a value** of a target type, with a predicate:

```metel
aspect os for text satisfying (is_os_text(self));
aspect utf8: os for text satisfying (is_utf8(self));   // extends os: utf8 ⇒ os, by section 4
type str := text.utf8;

extend text.utf8 {                                     // methods only the refined type has
    fun chars(&self) -> List<Char> { .. }
}
```

- **Entailment is the super-aspect.** `aspect utf8: os` means `utf8 ⇒ os` by section 4's extension rule, so section
  2a's declared implication between siblings is not needed: valid UTF-8 is platform text that is also valid.
- **Identity.** A refined type is its base and the set of its refinements with the entailed ones removed, so
  `text.utf8 + os` is `text.utf8`, and `text.utf8 + nonempty` is `text.nonempty + utf8`.
- **Several facts combine as bounds do:** `text.utf8 + nonempty`. Coherence (section 4) and negation (`!utf8`) are
  unchanged.
- **Only the target's module declares one** under the target's name, as section 2a says.
- *An earlier sketch (language owner) wrote `refine T: name { satisfies .. }`, a block parallel to `extend`; the aspect
  form keeps that parallel without a new keyword.*

**Spelling: the dot** *(decided 2026-12-27)*. A refined type is written `text.utf8`, `&text.os`, `Box<text.utf8>`.
A colon (`text:utf8`) was considered: it reads as "satisfies", as a bound does, but `extend text:utf8` would then mean
either methods of the refined type or `utf8` granted to `text`, and only whitespace could tell them apart. The dot has
no such clash and already introduces a restriction of a type (`Pair.{ .right }`). The colon stays in declarations and
bounds.

**Semantics: a refined type is its base with facts on a place**, not a new type:

- **A check narrows.** `if utf8(name) { .. }` gives `name: &text.utf8` inside the branch, as a partial move narrows a
  value to a residual type (spec `ownership/partial-moves/narrowing.md`). No constructor runs and nothing is copied.
  *(Confirmation round, 2026-12-27.)* Only the refinement's own test narrows: `utf8(x)`, the function the aspect
  declaration generates, which evaluates the whole predicate, its super-aspects' included (section 4's
  `B(x) = A(x) && extra(x)`). A call of a function the predicate uses, `is_utf8(x)`, narrows nothing, since it may
  test less: with `aspect small: positive for i64 satisfying (self < 10)`, `self < 10` alone does not give `positive`.
- **A write widens,** as `ownership/partial-moves/widening.md` restores a residual: `&var` access or reassignment drops the
  fact, unless the operation declares that it keeps it. *(Confirmation round.)* A fact belongs to a place as the borrow
  checker resolves it, and it ends when any loan that can write that place or an overlapping one is **created**, not
  when the loan is used or ends: after `let q := &var *p;`, `*p` has lost its facts for good, even once `q` is dead. A
  two-phase reservation ends it at activation, so `x.update(read_positive(&x))` reads the fact in the argument; a
  closure that captures the place by `&var` ends it when the closure is created; and a fact restored by an `ensures`
  holds only on a normal return. An argument of a refined exclusive type, `update(&var x)` with
  `fun update(p: &var i64.positive)`, needs the fact at activation, where the call starts: the callee assumes it on
  entry, the caller's fact on `x` ends there, and it returns only through an `ensures`.
- **Keeping a fact is a contract** (RFC-0292): `fun push_str(&var self: text.utf8, s: &str) ensures (utf8(self))`. The
  trusted operations of section 2a become contracts that std states, so there is no separate list.
- **On a parameter, a refinement is a precondition.** `fun parse(t: &text.utf8)` means `expects (utf8(t))`, blamed on
  the caller, by RFC-0292's rule.
- **Through an owner.** A fact is about the target, so it passes through an owner whose `deref` and `deref_var` reach
  the same place: the `OwnsTarget` types (spec `types/box.md`), such as `Box<text.os>` with the `utf8` fact, and std
  owners that declare it, such as `String`. A user `Deref` passes no fact, since `deref` and `deref_var` may reach
  different places, and a mutation through `deref_var` widens. This answers open question 11 for owners.
- **A refined type is a type where types are compared.** In a type argument, a signature or a callable type,
  `text.utf8` is not `text`: `&text.utf8` converts to `&text` where a shared reference is expected, `&var text.utf8`
  never converts to `&var text`, and `fun(&text.utf8)` does not convert to `fun(&text)`. So
  `replace<T: ~Sized>(slot: &var &T, v: &T)` at `T = text.utf8` cannot store a raw `&text`, and
  `let f: fun(&text): i64 := parse` is an error. Unlike RFC-0292's other clauses, which callable conversion ignores, a
  refinement in a parameter's type is part of the type. Facts on places are how a value moves between the two types
  without a copy.
- **`try_from`** becomes a library function, `fun try_from(t: &text) -> Option<&text.utf8>`, built from the check and
  the narrowing.
- **No representation.** A fact has no storage, and a refined type has its base's layout.
- **A stored fact.** A field declared `name: text.utf8` keeps its fact across writes, which only operations that declare
  they keep it can make; how a struct field's fact is checked at construction is open (open question 12).

**What a predicate is.** A predicate is an ordinary function, not a `comptime fun`: a comptime function runs only at
compile time (RFC-0132), and a predicate also runs at run time, in a check, a narrowing or a contract. It must be
pure and total, and that is stated through its **effect row** (RFC-0245) together with its signature. *(Confirmation
round, 2026-12-27: an empty row alone is not enough, since `effects .{}` means no tracked effects.)* A predicate, and a
function it calls:

- has an empty row, without `Diverge`, and without panic;
- takes its subject and every argument by shared reference or as a `Copy` value, and captures nothing by `&var`, so it
  cannot write a place (`fun p(x: &var i64) -> boolean effects .{} { *x = 0; true }` is not a predicate);
- performs no control operation, even one it handles itself, so RFC-0245 section 6's control-transparency holds;
- drops no value whose type has a `Deinit` or a host destructor (spec `functions/native-functions.md`, opaque host
  types).

- **No `Diverge`** uses RFC-0245 section 7's rule: a loop or recursion must be proved to end. That gives termination;
  the conditions above give the rest of totality.
- **No panic** needs RFC-0245 section 8 to give a checkable guarantee, at least opt-in; under its working position A,
  panic is ambient and cannot be excluded. Checked refinements therefore depend on section 8's decision.
- **Why an empty row.** A proved fact lets the compiler drop a check, which is sound only when the check does nothing
  observable. And a predicate that cannot read through a `Cell<'d, T>` (`Mutate<'d>`, RFC-0290) or an atomic
  (`Shared`, RFC-0300) cannot depend on state that changes behind the checker's back, so a fact on a place can change
  only through a write the checker sees. A handler (RFC-0140) is ordinary code that ownership keeps away from a
  narrowed place it does not hold.

**What else changes under this direction.** Section 1's "`comptime fun` restrictions" read as the conditions above;
section 5's statement that the type system does not track facts is replaced by narrowing; `aspect X for T` adds a
target clause to the aspect declaration's grammar; and a method in `extend text.utf8` may not have the name of a
method of `text`, so a check never changes which method a call selects. Whether `extend text.utf8: A` can give `A`'s
evidence, and how it stays valid when the fact is lost, is open question 12.

The proof design that this leads to (RFC-0279) is layered by effect row: predicates and specification functions, proofs
that are erased and checked, comptime tactics whose output is checked, and ordinary code specified by contracts.

### 3. Type subjects: predicates over a row

```metel
aspect Dense satisfying (integer_labels_are_a_prefix(self));
aspect Tuple: Dense satisfying (closed(self) && no_identifier_labels(self));
```

| Predicate | Holds for a row when | Examples |
|---|---|---|
| `Dense` | its **integer** labels are exactly `.0 .. .N-1` for some `N ≥ 0`; identifier labels are unconstrained | `.{ .0: A, .1: B }`, `.{ .0: A, .x: C }`, `.{}`; not `.{ .0: A, .2: C }` |
| `Tuple` | it is **closed**, `Dense`, and has **no identifier labels** | `.{ .0: A, .1: B }`, `.{}`; not `.{ .0: A, .x: C }`, not an open row |

**A predicate over a row is an aspect granted by shape.** The language already has an aspect granted with no impl, from the
structure of a type, with a negative impl to opt out (the `auto` property: *granted structurally with no entry; a type opts out
with a negative impl*; std only, reserved; `Send` and `Sync`). `Dense` and `Tuple` are of that kind, granted from a row's label
set instead of its field types. That gives them, with no new construct:

- **Bounds**, positive and negative: `R: Tuple`, `R: !Tuple`, and the `+` and `where` forms (RFC-0040);
- **impl selection**: `extend<..R: Tuple> R: A` is a row-conditional impl (RFC-0121) whose condition is a predicate;
- **diagnostics**: an unsatisfied bound is `T0012`, with a note naming the cause, as RFC-0211's residual notes do: ``.{ .0: A, .2: C }`
  is not a `Tuple`: the integer label `.1` is missing``.

**How a predicate over a row is decided.**

- *A closed row*: by inspecting its labels, with no annotation, proof or solver.
- *An abstract or open row*: only by a declared bound. A parameter `record R: Tuple` is `Tuple`; `.{ .0: A, R }` with `R: Dense`
  says nothing about the whole row, because `R` is a row whose labels start where they start. The shift that relates them is what
  RFC-0125 computes, not a rule here.
- *After a narrowing*: the residual is a new closed row and its predicates are decided afresh. A partial move that leaves a gap
  leaves a row that is not a `Tuple`; one that removes a suffix leaves one that is. No rule is needed (RFC-0151 section 4a).

**What a row predicate does not change.** Type identity: `(A, B)` and `.{ .0: A, .1: B }` are one type, with no brand. Operations: a
row satisfying `Tuple` has every operation of a record, and a function that takes `R: Tuple` takes a record and uses it as one.
Layout and printing: RFC-0151 section 5a states them in terms of `Tuple`; this RFC supplies the predicate.

**It is not a type former.** The row is the same row; the predicate is a fact about it. A row cannot opt out of a shape fact, so
`extend .{ .0: A }: !Tuple` is an error (open question 3).

### 4. Entailment and coherence

**Entailment is by extension only.** `aspect B: A satisfying (extra)` means `B(x) = A(x) && extra(x)`, so `B ⇒ A` holds by
construction, with nothing to trust and nothing to check. `Tuple ⇒ Dense`, and `Half ⇒ Percent` in section 2, are of this kind.
An implication `P ⇒ Q` where `Q` is not a conjunct of `P` is not expressible. This keeps reasoning local to each declaration, as
the orphan rule keeps coherence local: no other module's declarations are needed to know what implies what.

**Coherence is propositional and conservative.** The rule stays that two impls whose conditions do not exclude each other overlap
and are rejected (`T0015`). With predicates as named atoms and extension edges, "do they exclude each other" is a small
propositional question: overlap exists iff both conditions can hold at once, given the extension edges.

- `P` and `!P` are disjoint for any predicate, without evaluating it.
- `Tuple` and `!Dense` are disjoint, by contraposition of `Tuple ⇒ Dense`.
- `Q` extends `P`, so impls on `P` and on `Q` overlap (there is no specialization); the author writes `P + !Q` beside `Q`.
- Unrelated predicates are treated as overlapping, unless the standard library states that the std predicates exclude each other
  (for example, `Tuple` has no identifier label).

The conservative direction is safe: the worst outcome is a `T0015` the author resolves, never an unsound pair of impls. There is no
`excludes` declaration yet.

**Negative bounds.** `R: !Tuple` holds on a closed row when the predicate evaluates false, which is the spec's closed-world rule; on
an abstract row only if declared as a bound.

### 5. What is deferred, and the extension points

**Flow-sensitive refinement is deferred, not a non-goal.** The type system does not track facts (`if (n >= 0) .{ ... }` does not give
`n` a refined type), because that needs a proof engine. Row narrowing for moves is already path-sensitive (RFC-0117), so the
infrastructure for path-sensitive facts has precedent.

**A solver is a named extension point.** The design is shaped so that one can be added without changing the meaning of any program:

1. Obligations are goals with a three-valued answer (section 1). A solver can only turn *Unknown* into *Proved*, so it accepts more
   programs and never changes which values satisfy a predicate.
2. A predicate is classified into a **named analyzable fragment** when it falls inside one, and is evaluation-only otherwise.
   Whether classification is implicit or declared is open question 2.
3. Each fragment is a **decision procedure specified in the language**, in-tree, with no heuristic search and no time limits, so
   acceptance is defined by the language and not by a tool. Two candidates: label-set theory (finite sets, prefixes of the
   integers) and linear integer arithmetic. Both are specified as extension points when a driving case exists, and neither is built
   now. Each is added by its own RFC.
4. An external SMT backend, if ever used, is an opt-in tool outside the language definition and never affects acceptance.
5. The goal interface is stated minimally here. The abstract ownership solver (#1813, goals answered yes with a witness, no, or
   unknown) is the intended first host, decided when that solver exists.

**No longer deferred: the checked impl form is specified in section 6** (language owner, 2026-11-26). It touches RFC-0137's
rule that a struct never satisfies a row bound, as expected when this was deferred; RFC-0243 carries that amendment.

**Deferred in this RFC.**

- *Length predicates and indexing* (`Len(N)`, `Tuple<N + 1>`): they need a compile-time integer in a bound, which is const generics
  (RFC-0053 deferred them; #1811 waits on RFC-0132's compile-time `N`). RFC-0272 proposes computed integers in types and
  leaves conditions on them, such as `N > 0` in a signature, to this RFC.
- *Predicates over field types* beyond what row bounds already say.

### 6. Granting a predicate aspect: the colon list, refined, never `extend`

A predicate aspect has no body — `Dense` and `Tuple` have none — so it is never granted through `extend`: there is nothing
to extend, and `extend` stays reserved for aspects with real behavior (RFC-0250's `using Name`, a different and unrelated
mechanism, below). Instead (language owner, 2026-11-26), `satisfying` is an explicit refinement of RFC-0212's `declared`
property, and granting a predicate aspect to a named type is an extension of RFC-0207's existing colon list, not a new
grant site.

- **Both keywords are written explicitly on the aspect's own declaration; neither implies the other.**
  `declared aspect Positive satisfying (self > 0);` is declared *and* has a condition. `declared` alone is RFC-0207's
  original, unchecked promise. `satisfying` alone is a predicate usable wherever section 3 already applies one ambiently —
  closed rows, open-row bounds — but it has **no named-type grant path at all**: `declared` is what opens that door, and
  writing `satisfying` does not open it on its own. A colon-list entry naming an aspect that is `satisfying` but not
  `declared` is rejected (`declared` required).
- **A `declared` aspect's colon-list entry is bare (`T: A`) unless `A` is also `satisfying`, in which case the entry must be
  `T: satisfying A`.** A bare entry naming a `declared, satisfying` aspect is a hard error — `satisfying A` is required,
  never silently accepted as the unchecked form. `satisfying A`'s predicate is evaluated with `self` bound to `T`'s row, by
  the same rule section 3 already uses for a closed row: inspecting its labels, with no annotation, proof or solver.
  Accepted iff the predicate holds. No body is installed; the grant only records that `A` holds for `T`, the same fact
  bounds already read from a row directly.
- **This reuses RFC-0212 section 1's existing rule, not a new one.** `declared` already makes `extend T: A` an error with
  a fix-it, for any `declared` aspect, checked or not — `satisfying` adds a second, checked colon-list entry to the one
  door `declared` already opens; it does not change what `extend` does.

This directly answers the motivating example above, now spelled `struct Config: satisfying Positive;`, and is RFC-0207's
answer for a `declared` user marker (rule 1): the marker stops being an unchecked promise once both keywords are written.
`A: Derivable` (RFC-0238) is a different and unrelated route to a type's aspects — a comptime deriver computes a new impl's
body by running restricted code against `typeinfo(T)`, where this section only records a fact some other declaration
already states; a `satisfying` aspect has no deriver to register, and this section's grant never calls one.

**This section does not close RFC-0243's migration gap.** A struct migrated from a `record` that automatically matched a
plain aspect's *blanket impl* — real behavior, not a fact — needs RFC-0250's `extend T: A using Name;`, always named, never
bare. That belongs there: this section is for facts with no body; RFC-0250's mechanism is for adopting someone else's body
by explicit reference. RFC-0250 section 0 is deferred from v0.17.0 (2026-11-28), so until it ships the gap is accepted,
not closed (RFC-0243, Migration).

---

## Interactions

- **RFC-0200 (newtypes):** a refined type is a newtype plus a predicate; `deriving` is shared.
- **RFC-0132 / RFC-0092 (comptime):** the predicate and the literal check run through comptime; its restrictions are the predicate's.
- **RFC-0151 / RFC-0125:** `Tuple` and `Dense` are what they name and need. RFC-0125's Option A takes `R: Tuple` and `R: Dense`.
- **RFC-0118 / RFC-0123 / RFC-0189:** the row-bound language this extends by one kind of atom, a label-set predicate.
- **RFC-0096:** the `auto` property, a separate std-reserved category from `declared`/`satisfying` (section 6).
- **RFC-0121 / RFC-0060:** row-conditional impls and coherence; unaffected by section 6, which never involves one — a
  predicate aspect has no impl, named or otherwise.
- **RFC-0137 / RFC-0243:** section 6 touches RFC-0137's rule that a struct never satisfies a row bound without an explicit
  entry. RFC-0243's migration gap (named records losing an automatic plain-aspect *blanket impl* on retirement) motivated
  this section's design but would be closed by RFC-0250's `using Name` (deferred from v0.17.0, 2026-11-28), not by
  section 6 — section 6 only ever grants a fact with no body.
- **RFC-0212:** section 1's `declared` is the property `satisfying` refines (section 6); both keywords are required,
  explicitly, on the aspect's own declaration, and `declared`'s existing "`extend` is an error" rule is what section 6
  relies on rather than restating.
- **RFC-0238:** `Derivable` is a different and unrelated route to a type's aspects; section 6 states that the two do not
  compose.
- **RFC-0250:** the mechanism for adopting an existing aspect's *behavior* by explicit reference (`extend T: A using
  Name;`, always named, never bare) — complementary to, and never confused with, this section's predicate-only grants.
- **RFC-0213:** the super-aspect relation, whose "a proof of `A` proves `B`" extension by `aspect B: A satisfying` mirrors.
- **RFC-0241 (Metel-Core), section 7.9:** where a solver and flow-sensitive refinement would sit on the compiler's typed
  representation: a pass over Core, with a predicate slot reserved on types and facts through references waiting on borrow checking.
- **RFC-0170 / RFC-0165 (literal types, unions):** `Port` could be seen as a large union of literal types; refinement avoids
  enumerating it.
- **RFC-0142 (checked arithmetic):** `checked_*` results feed `try_from`; its totality requirement is the predicate's.
- **RFC-0119 (record conversions):** `try_from` follows the same naming; fallible direction.
- **RFC-0201 (pattern synonyms):** a partial synonym over a refined type gives `match` support.
- **RFC-0160 (aliases):** plain aliases stay transparent; only `satisfying` on a `type` introduces identity.
- **RFC-0207 / RFC-0212:** user markers (`declared aspect`) stay an unchecked promise until also made `satisfying` and
  checked by section 6.
- **RFC-0211 / RFC-0214:** a residual's predicates are decided afresh; an impl for a residual may name one.

---

## Alternatives considered

1. **Two RFCs: value refinement and row predicates.** The earlier split. Rejected: the same predicate language, comptime
   restrictions, diagnostics and derivation, and a user-declared row predicate would be a second `satisfying`.
2. **Status quo** (private field and `new`). Fully expressible today for values; this RFC is ergonomics and compile-time literal
   checking, and for rows there is no spelling at all.
3. **Full refinement or dependent types** (Liquid Haskell) now. Rejected: it needs an SMT-style solver and a stable core surface
   (roadmap *Compiler-ready pipeline*). Section 5 keeps the door open for decision procedures per fragment.
4. **A new bound class** with its own expression language (`where labels(R) = 0..n`). More general, and a second language for
   conditions beside aspects; the aspect route gets bounds, negation, impl selection and coherence at once.
5. **Only literal types** (RFC-0170). Cannot express ranges or label-set shapes.
6. **Label arithmetic** in label variables (`.[L + 1]`, RFC-0188), stating a shift in the row syntax. It addresses RFC-0125's
   renumbering, not the predicate, and composes with this RFC.

---

## Open questions

1. **Mutation of a sealed value** (section 2). If a sealed `NonEmpty<T>` lets its inner `T[]` be mutated through `&var`, `pop` breaks
   the invariant. Four policies are on the table, and none is chosen:

   | Policy | How it works | Cost |
   |---|---|---|
   | **M1: immutable** | no `&var` to the inner; updates are `self -> Self` | O(1) by ownership (move the inner out, push, re-wrap with the module-private `unchecked`), but a `&var` context (a struct field updated from `&var self`) must move the value out and put a valid replacement back, and a sealed `NonEmpty` has no empty placeholder, so a throwaway value must be built |
   | **M2: checked mutation** | `&var self` methods allowed in the declaring module, with the predicate re-checked at the method's exit | a run-time check per call, and rules for early `return`, panics and nested borrows |
   | **M3: trusted module** | outside the declaring module only `get()` and consuming operations; inside it `&var` to the inner is allowed and the module is trusted to keep the invariant (what `unchecked` already means, and what private-field-plus-`new` gives today) | the compiler guarantees nothing about the invariant; M2 can be added later as an opt-in check, so choosing M3 locks nothing out |
   | **M4: guarded access** | `&var` gives a scoped guard that re-checks on release | the heaviest design |

   A caution on the argument for M1: facts about a sealed value live in its type, so they survive mutation by trusted module code;
   flow facts concern plain variables (`n: i64` after `if n >= 0`), which an assignment kills regardless.
2. **Is analyzability implicit or declared?** Under implicit classification, a predicate falls into a named fragment (or not) by its
   form, and the author is told by a note only when it is opaque. The risk is a silent cliff: a small rewrite can change whether a
   predicate is analyzable, though never what it means, only how many programs are accepted. Declared analyzability (a separate form,
   or an error when a predicate is outside the fragment) is explicit, at the cost of two forms.
3. **The `auto` property, or a new one?** `auto` allows a type to opt out by a negative impl; a shape fact has no opt-out. Reuse
   `auto` and make the negative impl of a shape predicate an error, or add a property for aspects decided by structure alone?
4. **Names.** `Tuple` collides with the type former and, if a program defines its own, with that; `Dense` is vague outside rows.
   Are `Positional` and `Sequence` better, and is a name that shadows legal?
5. **User-declared type predicates.** The mechanism allows `aspect X satisfying (...)` over a row's `TypeInfo`. The `auto` property is
   std-only and reserved, so the first version has only `Dense` and `Tuple`. When may a program declare its own, and how is
   coherence stated for predicates the compiler cannot compare?
6. **Open rows and non-`record` parameters.** `Dense` of `.{ .0: A, R }` is undecidable; may a bound on `R` ever imply something
   about the whole row? May a predicate bound appear on a parameter that is not a row, and is it then simply unsatisfied?
7. **Carried from the original draft.** Is a `satisfying` keyword preferable to attribute syntax (`#refine(...)`)? Must the predicate
   be total, and what happens at compile time when it overflows or divides by zero (section 1 requires totality)? Does `unchecked`
   need `unsafe` (RFC-0026 is a draft) or is module-private enough? Do `Copy`, `Clone` and `Drop` of a refined type follow the base
   unconditionally? How are refined types represented in generic code (`List<Percent>`)?
8. **Length.** If RFC-0125's result types need a length, this RFC needs const generics; if they do not, it does not.
9. **Error text.** The `T0012` note for an unsatisfied row predicate names the missing label; for an open row it must say the row is
   open.
10. **Naming a refinement under its base** (section 2a). Is `Base.name` adopted beside standalone names, and may a module
    other than the base's declare one under a name of its own module (`text.mylib_name`), or never?
11. *(Added 2026-12-27, from RFC-0277.)* How does an owned type name a refinement of its target: is `String` a
    refinement of a growable text buffer, generic over the refinement, or a type of its own whose target is
    `text.utf8`? And does section 2a's family with an alias stay the direction, or does section 2b's default
    refinement replace it?
12. *(Added 2026-12-27, section 2c.)* How is a struct field's fact checked when the struct is built, and does a fact on a
    field widen when the struct is borrowed exclusively, or only when the field is written? What happens to a stored
    fact when a mutator writes an invalid value and then exits early? And can `extend text.utf8: A` give `A`'s evidence
    to generic code, given that the fact can be lost?
13. *(Added 2026-12-27, from the RFC-0277 integration; language owner.)* **Is entailment subtyping, and with what
    variance?** RFC-0277 reaches `&text_os` from `&String` through `Deref`, which converts only the outermost reference:
    `&[Box<str>]` does not become `&[Box<text_os>]`, nor `Box<str>` a `Box<text_os>`, nor `Option<&str>` an
    `Option<&text_os>`. `Deref` cannot go deeper, because it is a function: converting the elements of a slice would
    run user code on each and build a new list, so it is neither free nor a coercion. What can go deeper is a view with
    no conversion step. A `text.utf8` has the bytes and metadata of a `text.os`, so a `&[Box<text.utf8>]` already *is*
    a valid `&[Box<text.os>]`, and entailment (`utf8: os`, section 2c) could be subtyping: forgetting a refinement is
    free.
    - **Variance.** Shared and owned positions may be covariant: `&[Box<text.utf8>]` to `&[Box<text.os>]`,
      `Box<text.utf8>` to `Box<text.os>`, `List<Box<text.utf8>>` to `List<Box<text.os>>`, `Option<&text.utf8>` to
      `Option<&text.os>`, since nothing writes through them. Exclusive positions must be invariant:
      `&var [Box<text.utf8>]` to `&var [Box<text.os>]` would let a callee store a name that is not UTF-8 in a slot
      the caller still reads as `str`, the unsoundness of covariant mutable arrays (Java's `ArrayStoreException`).
      Metel already tracks variance for anchors (`Reborrow` needs a type covariant in one anchor), which is the
      precedent.
    - **Types and facts.** Section 2c's facts on places end when a writable loan is created, so a narrowed place is
      safe under `&var`. A slot whose *declared* type is refined, an element of `[Box<str>]`, carries no fact that can
      end, so invariance is what protects it. The rule must say which positions are declared refined types and which
      are narrowed facts.
    - **Options.** (1) Keep conversion at the outermost reference, with trusted std helpers for the common cases
      (`as_os_slice(&[Box<str>]) -> &[Box<text_os>]`, `Box<str>::into_os`): explicit, but one function per case. (2)
      Entailment as subtyping with variance, stated here once for every refinement (`str`/`text_os`, a non-empty
      list, a validated identifier); it adds subtyping between named types, which Metel's inference does not have
      today, so inference must say where a subtype is accepted (the coercion positions of RFC-0172, or everywhere). (3)
      A "same representation" marker aspect, as `CoerceUnsized` is, applied covariantly before this RFC: a second
      mechanism that (2) would replace.
    - **Direction** *(language owner, 2026-12-27)*: (2), with (1)'s helpers as the interim, removed when this RFC
      lands; (3) is not taken. `Deref` stays as it is, so a conversion that runs code happens only at the outermost
      reference, and one that reaches through containers is free.

---


## Implementation notes

- **Value subjects:** the `type ... satisfying` declaration, the generated `try_from`, `unchecked` and `get`, and comptime literal
  checking; the first stage needs only RFC-0132's evaluator.
- **Type subjects:** the standard library declares `Dense` and `Tuple`; the compiler grants them from a row's label set and
  implements that `Tuple` implies `Dense`. Bounds, negative bounds, impl selection and coherence reuse the aspect machinery, so no new
  bound class is needed. No new syntax beyond `satisfying`.
- **Granting a predicate aspect (section 6):** extends RFC-0207's colon-list grammar with a `satisfying <name>` entry form,
  alongside the existing bare one. `declared` and `satisfying` are both read from the aspect's own declaration (RFC-0212);
  no new grammar is needed on `extend` itself, since this section never touches it. `T0045`-style rejects: a bare entry for
  a `declared, satisfying` aspect, and any colon-list entry at all for a `satisfying`-without-`declared` aspect.
- **Goals:** obligations are recorded as goals with a three-valued discharge; the first discharger is evaluation and the
  propositional rules of section 4.
- **Fixtures:** each predicate on closed rows (satisfied, gap, identifier label, open), a bound on a parameter, an impl over `Tuple`,
  disjoint impls (`Tuple` and `!Tuple`, `Tuple` and `!Dense`), the residual after a partial move, the error note; for values, the
  literal check, `try_from`, a refined type refined further, and a predicate that fails to evaluate.

---

## Decision

**Outcome:** *(pending)*
