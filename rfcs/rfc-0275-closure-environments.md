---
id: rfc-0275
title: "Closure Environments"
date: '2026-12-04'
coverage:
  "1": { spec: "spec.functions.closures.legality-39" }
  "2": { spec: "spec.functions.closures.legality-39" }
  "3": { spec: "spec.functions.callable-types.legality-4" }
  "4": { spec: "spec.functions.closures.legality-40" }
  "4a": { spec: "spec.types.type-inference.legality-4" }
  "5": { kind: untestable, reason: "Deferred to metel-core#2635; not part of the accepted rules." }
  "6": { kind: untestable, reason: "Lists what changes in other designs; its rules are those of sections 1 to 4." }
  "7": { kind: untestable, reason: "States what other designs need from the type of a closure; no rule of its own." }
  "7a": { spec: "spec.functions.closures.legality-7" }
  "8": { spec: "spec.functions.callable-types.legality-19" }
status: integrated
bucket: core
updated: '2026-12-31'
tracking: 'https://github.com/metel-lang/metel-core/issues/2385'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2638'
impl_status: not-started
---

> **Note 2026-12-21.** RFC-0274 section 9 makes a written function type the unsized existential `Dyn<Call<..>>`, except
> as a parameter's type, where it is generic over the closure. Packing into a written function type (section 3) is
> therefore packing behind a pointer (`&fun(A): B`, `Box<fun(A): B>`); `twice(inc)` packs nothing and is compiled for
> `inc`. Section 4's option A gives such a pointer, or `Box`, as the common type of different closures. The by-value
> forms written in sections 3 and 4 are to be read that way; this RFC does not specify storing a packed closure by value.
>
> **Note 2026-12-23.** Section 7a adds local functions (language owner): a local `fun` is an item at every point a
> closure or a path meets it. It is never a capture item, has no path in source, and has a declaration identity that its
> own type (section 3) keys on.
>
> **Takes RFC-0274 section 9 (2026-12-29, language owner).** Treating a written function type as `Dyn` of a callable
> aspect, the parameter rule (a function type written directly as a parameter's type is generic over the closure, and
> nothing else is, per RFC-0274 open question 8), the table of positions, and the change of
> `spec.functions.callable-types.legality-10` from slot to view for written function types move here from RFC-0274,
> because they rest on each closure having a sized type of its own (this RFC's section 3). RFC-0274 keeps written
> function types at their current rules until then.
>
> **Decided 2026-12-30 (language owner, RFC-0274 batch confirmation).** The written-function-type rules that moved
> from RFC-0274 are written out as section 8, under RFC-0274's one aspect per object (option N1). The open questions
> are answered: section 4's option A; `let f := literal` holds the environment; only section 2's facts are given
> without asking; a closure type is shown by its position and written type; named environments (section 5) move to
> metel-core#2635; `copy` outside a parameter's type is an error.
>
> **Revised 2026-12-31 (language owner, after integration).** Section 4 drops option A: closures have no join of
> their own, and an expected type reaches each branch instead (section 4a, a general rule). Section 8 rule 1 becomes
> the contextual reading of a written function type: as a parameter's or a result's whole type, after aliases are
> expanded, it is `extends` of its callable aspect, so a function returns a closure with no `Box` and an alias of a
> function type is generic as a parameter. This revises RFC-0274 open question 8's answer of 2026-12-29 on aliases.
> A function type by value anywhere else is an error, so a callback that takes a callback is written with `&fun`.

> **Status — under review (2026-12-07).** Committed to the v0.17.0 stage Function types with RFC-0262

> **Status — accepted (2026-12-30).** Accepted 2026-12-30 by the language owner in the RFC-0274 batch confirmation (metel-docs#987)

> **Status — integrated (2026-12-30).** Integrated into functions/closures/environments.md (new), functions/callable-types.md (closure types of their own, written function types as Dyn of a callable aspect, the parameter rule, positions, &var as a view, copy as a parameter bound), first-class-functions (copy), closures capture-semantics (items in capture lists) and declarations (local items: paths and identity), 2026-12-30

## Summary

Every closure has a type of its own, its **environment**. It behaves like a struct whose fields are the captures and that
implements the callable aspects. A written function type, `fun(A): B`, is where an environment is stored when its type is
not wanted. Today a closure literal has the written function type from the start (RFC-0232 rule 4), so the captures are
hidden at once.

An environment can also be given a name. That part was RFC-0264, which this RFC replaces. Syntax for names is
illustrative. Nothing here is accepted or implemented.

## Motivation

1. **The captures decide what a closure can do.** Whether it can be copied, cloned, sent to another fiber, dropped or
   traced follows from its captures. For structs this is ordinary derivation from the fields. For closures each fact is a
   rule of its own.
2. **A hidden environment loses facts.** A written function type names its facts in advance. A closure that is `Clone`
   but not `Copy` cannot be cloned, because no function type says `Clone`.
3. **The compiler already rebuilds the environment.** The move check keeps the owned captures of a closure beside its
   type, and merges them by hand.
4. **Generic code loses the concrete type.** `fun map<F: Call<..>>(f: F)` gets the erased type for a literal, so it
   cannot be compiled for that closure. GAP-FUNCTIONS-012 records this.

---

## 1. The environment type

Each closure literal introduces one environment type, per instantiation of every generic function and every generic
closure binder (RFC-0197) around it that the environment depends on. So `<T: Copy>|x: T| { [x] || { x } }` called at `i64`
and at `boolean` has two inner environments, with different fields. The callable capability is solved once, on the
definition, and the instantiations share it. Two literals
have different types even when they are written the same.

| Capture | Field |
|---|---|
| `[x]` | the value |
| `[&x]` | `&X` |
| `[&var x]` | `&var X` |
| `[name = expr]` (RFC-0273) | the value of the expression |

The fields cannot be named outside the closure. The type implements `Call`, `CallMut` or `CallOnce` under the rules of
RFC-0161.

## 2. Facts about an environment

An environment has `Copy`, `Clone`, `Discard`, `Send` or `Sync` when a struct with the same fields could have it. It is
linear when a capture is linear, and it then has to be declared `linear` (RFC-0194). The linear class is applied before
the other facts are derived: a linear environment, or one declared `linear` even with no fields, is never `Copy` and never
`Discard`, whatever its fields. It is destroyed as its fields are.

A library aspect can be provided the same way, if the aspect has a derivation that works on fields (RFC-0238). A closure
has no place to write `derives`, so the derivation runs when the fact is needed. Whether every derivable aspect takes part
is open question 3.

## 3. Packing into a written function type

An environment converts to a written function type where one is expected: an annotation, a parameter, a field, a return
type. This is the packing of RFC-0274. The written type keeps the facts it names and hides the rest.

```metel
let inc := |x: i64| -> i64 { x + 1 };          // the environment type
let f: fun(i64): i64 := inc;                   // packed
fun twice(g: fun(i64): i64) -> i64 { g(g(1)) }
twice(inc);                                    // packed at the call
```

A named function used as a value has a type of its own too, with no fields, and packs in the same way.

Packing keeps the obligation to call. An environment that is `linear` (RFC-0194) packs only into a `linear` function
type, and a join or a pack of a `linear` environment with an affine one, as in `if (b) { [ticket] linear || { finish(ticket); } } else { once || {} }`,
strengthens the affine arm to the linear destination: the result is not `Discard`, and the obligation of the first arm
cannot be dropped. A declared `linear` is kept even if the environment has no fields.

A `Copy` environment that is `once` packs into a reusable function type, because each call takes a copy and nothing is
lost. One that is `var` does not, as today: a copy for each call would drop the mutation, and the state cannot be shared
through the shared receiver of a reusable call. Packing such an environment needs an owned adapter that this RFC does
not propose.

## 4. Where two closures meet

Today these are accepted, because all closures of one signature share a type:

```metel
let f := if (c) { inc } else { two };
var g := |x: i64| -> i64 { x + 1 };
g = |x: i64| -> i64 { x + 3 };
let handlers := [inc, two];
```

With distinct types a rule is needed for the common type:

| Option | Result | Cost |
|---|---|---|
| **A. Pack when they differ** | Branches and array elements of different environments take the written function type with the facts that all of them have | The type of an expression depends on a comparison of its parts |
| **B. Ask for an annotation** | An error that suggests the written type | More to write, and every use above needs a change |
| **C. Pack at every binding** | `let` and `var` hold the written type. Only an argument to a generic parameter keeps the environment | Less changes. `let f := ..; map(f)` still loses the type |

Decided (2026-12-30): A for branches and array elements, and for any single destination that two distinct environments flow into, such
as a bare generic parameter (`first(a, b)` with two closures of the same signature, which works today). The destination
is the written function type with the facts that all of the incoming values have, and it is `Copy` only if every one is. A `var` that receives different closures needs an annotation, because its type
is fixed before the second closure is seen. The cost is an error for reassignments that work today, with the fix in the
message.

**Revised 2026-12-31 (language owner): no join of closures.** Option A packed into the written function type, which is
now unsized, so `let f := if (c) { inc } else { two };` would have given `f` an unsized type, and an implicit `Box`
there would be the hidden allocation RFC-0274 removed. A join behind a pointer the program wrote (`&inc`, `&two`) was
considered, but it is a rule only closures would have. Instead closures have no join of their own: values of different
closure types meeting in one place are an error unless the place has an expected type, and section 4a makes that type
reach each branch. The diagnostic suggests the type, with `&` or `Box::new` on each value:

```metel
let f: &fun(i64): i64 := if (c) { &inc } else { &two };
let handlers: [Box<fun(i64): i64>; 2] := [Box::new(inc), Box::new(two)];
```

`first(inc, two)` for `first<F>(a: F, b: F)` is the same error, as for any two arguments of different types given to
one type parameter; the program converts them first (`let a: &fun(i64): i64 := &inc;`). Prior art: Rust and C++ reject both forms and accept the same fixes; Swift and
garbage-collected languages give closures of one signature one heap-allocated type.

**Later, an opaque union.** Where the place is an opaque result (`-> fun(i64): i64`, section 8), different closures
could share it as a structural union of their types (RFC-0165), which implements the callable aspect by member: no
allocation, and `Copy` when each closure is. This is Rust's "`enum impl Trait`" idea. It needs RFC-0165, and a change
to the one-concrete-type rule of return-position `extends`, so it is proposed there and is not part of this RFC.

## 4a. An expected type reaches each branch

*(Added 2026-12-31.)* When an `if`, a `match` or a block is at a place with an expected type, each branch, each arm and
the block's last expression is at that place too, and converts to the expected type on its own, at the places where
values already convert (bindings, arguments, returns, `break` values, ascriptions, fields and array elements). Without
an expected type the branches must have one type, as today. The rule is general: `let s: &Dyn<Shape> := if (c) { &sq }
else { &ci };` is accepted by it as well. Its implementation is metel-core#2641.

## 5. Named environments

*(Deferred 2026-12-30 to metel-core#2635, open questions 5 and 6. The design below is its starting point and is not
part of this RFC's accepted rules.)*

```metel
closure AdderEnv(offset: i64) |x: i64| -> i64 { x + offset }

let a := AdderEnv(10);
let b := AdderEnv(20);
```

The declaration introduces the environment type and a constructor whose parameters are the captures. The body sees the
declared captures and no other local. The name can be used in annotations, fields and generic arguments, and it is a place
to write `derives`.

A public type with a private representation combines it with an opaque type (RFC-0252):

```metel
pub type Adder := opaque AdderEnv with Call<.{ .0: i64 }, i64>;

pub fun make_adder(offset: i64) -> Adder { AdderEnv(offset) }
```

A single declaration, `pub opaque closure Adder(offset: i64) |x: i64| -> i64 { .. }`, could stand for both. Construction
would be private to the module, so that a public function controls it.

Named environments are not needed for sections 1 to 4 and can be added later. A struct that implements a callable aspect
by hand already does the same, with more to write.

## 6. What this changes

- **RFC-0232 rule 4.** A literal no longer has the written function type. Rules 1 to 3 and 5 to 10 stay.
- **Write permission (RFC-0262).** A write to a by-value capture is permitted by a written `var` or `once`, or by the
  slot the closure is packed or passed into. The check is made against the context and does not change the type of the
  closure, so the type of a literal still does not depend on where it is used, and `apply(|| { v = x; })` with a `var`
  parameter keeps working.
- **Inference (RFC-0262).** A literal may leave out its qualifiers when its type is expected. With an environment type the
  callable aspects follow from the body, so there is less to leave out.
- **Recursive closures (RFC-0198).** `let rec` names the closure in its own body. The environment must not contain itself,
  so the body refers to the environment it was called with.
- **The compiler.** Closure conversion becomes the construction of a struct. The contracts that the move check keeps for
  captures become ordinary types of fields.

## 7. What other designs need from it

Where a design states a need, the source is given. Where none does, it says so.

| Design | What it needs from the type of a closure | Source |
|---|---|---|
| **Sendability** | `Send` and `Sync` follow from the captures, by the rule for a struct. The check has to happen before the closure is erased: `Spawnable::spawn` takes a written `fun(): Output`, and a marker on an erased callable (`+ Send`) was set aside | RFC-0050 and RFC-0153 state the rule. RFC-0003 draft. RFC-0266 set aside |
| **Tracing and a collector** | The collector has to find the edges inside a closure. An erased callable carries a trace entry, so it needs a call aspect and a tracing aspect at once | RFC-0274 motivation 2. RFC-0139 never mentions closures, and has to say how a captured handle is a root or an edge, and how a moving collector updates a field of an environment |
| **Linear and `Discard`** | `Discard` and `linear` follow from the captures. Today a closure that captures a linear value must be declared `linear`, which this makes a consequence | RFC-0194 |
| **Borrows and origins** | A `[&x]` capture is a borrow, so the type of the closure carries the origin of it, as a struct with a reference field does. A written function type that erases the environment has to keep the origin | RFC-0122 section 2f. RFC-0159. Open question 6 here |
| **Effects** | The effect row of a closure is inferred, and a call of a captured callable contributes that callable's row. The row belongs to the `Call` implementation of the environment | RFC-0245 rules 2 and 4 |
| **Context parameters** | A closure that uses a context either closes over it, as a field, or takes it at the call. Both are a field or a call parameter of an environment, and the second would be a deferred-context function type otherwise | RFC-0113 question 4 |
| **Proofs and refinements** | Not stated. A proof value and a brand name are erased at run time and still have to be fields of the environment while checking, and a refinement of a captured value stays on its field. The type of an environment cannot mention a run-time value (RFC-0272), as no type can | RFC-0279 and RFC-0202 say nothing about closures. Inferred, to be confirmed |
| **Generic code and the compiler** | Code generic over a callable is compiled for the concrete closure, and the move check stops keeping the captures of a closure beside its type and merging them (`owned_captures`, `merge_contracts`, `bind_template`) | GAP-FUNCTIONS-012. RFC-0232 motivation 4 |
| **Returning a closure** | A function returns a closure without naming its type, through an opaque type | RFC-0252, RFC-0274 |

What this asks of the design:

1. **Facts per capture, not one fact per closure.** Each row above reads individual captures: their types, whether each is
   moved, written or borrowed, and whether it is linear. A closure's capability (RFC-0262) is a summary of them.
2. **One capability per definition, from the bounds in force there.** The environment implements the aspect that the
   analysis of RFC-0262 finds, and the weaker ones follow by blanket implementations (`Call` gives `CallMut` gives
   `CallOnce`). A closure that captures `x: T` and returns it is `CallOnce`, unless a bound `T: Copy` is in scope at the
   definition. A later instantiation does not change it. This is Rust's rule, and implementations that are conditional on
   a bound can be added later without changing it.
   The capability is decided in type checking, after the body is typed, and the obligations that need it (`F: Call`, the
   operation a call selects) wait for that. Nothing is inferred from it, so typing does not depend on it. The move
   checker verifies the result.
3. **Erasure is where facts are chosen.** Packing into a written function type keeps the facts the type names, so
   `Send`, a tracing aspect and an origin have to be nameable there, or checked at the pack. Without that the facts of the
   closure are lost for the systems above.
4. **The type of a literal does not depend on where it is used.** Context chooses the types of its parameters and whether
   the pack is allowed. It does not choose the closure's own type, or the order in which arguments are checked would.
5. **The capture list is the field list**, so capture modes stay explicit (RFC-0050) and are part of the type.

## 7a. Local functions

A `fun` declared in a block is an item, not a value with an environment (RFC-0195,
`spec.functions.local-functions.legality-1`): it sees items and its own parameters, and never the enclosing function's
locals or type parameters. Three places still treat it differently from a module-level function. This section makes it
an item at all of them, as Rust treats a nested `fn`.

**1. An item is never a capture item.** The capture list is the environment's field list (section 7, item 5), and an
item is not a field: it is reached by name resolution, at any level. `spec.functions.closures.legality-7` says this of
"module-level functions, constants, types, and aspects" (metel-core#2397). It now says it of items, declared at module
level or in a block:

```metel
fun inc(x: i64) -> i64 { x + 1 }

fun main() {
    fun twice(v: i64) -> i64 { v * 2 }
    let a := [inc] |p: i64| { inc(p) };       // T0026: `inc` is declared at module level and needs no capture
    let b := [twice] |p: i64| { twice(p) };   // T0026: `twice` is a local function and needs no capture
    let c := [] |p: i64| { twice(p) };        // accepted: an empty list, and `twice` is not a capture
    let f := twice;                            // a value of `twice`'s own type (section 3)
    let d := [f] |p: i64| { f(p) };           // accepted: `f` is a local, captured by copy
}
```

The diagnostic for `[twice]` names the local function and gives both fixes: remove the entry, or bind the function with
`let` to capture it as a value. Before this RFC the interpreter accepted `[twice]` and rejected `[inc]`. Removing the
entry fixes a program that has one, and its meaning does not change. Listing an item would be a second spelling of
`let f := twice`, and #2397 already decided against it for module-level functions.

**2. No path reaches into a function body.** A local item is named where it is in scope (hoisted in its block,
`scoping-and-shadowing.legality-3`), by its bare name or by a path that starts at it. A module path or `self::` never
reaches it, and neither does the enclosing function's name: `self::twice` and `main::twice` are unresolved names
(T0003), and a module-level `twice` of the same name stays reachable as `self::twice` inside the block. A path through
an in-scope local type is unchanged: in a block that declares `enum E { Ready }`, `E::Ready()` constructs the variant
(`spec.declarations.enums.variant-construction.legality-1`), since the path starts at `E`. This is Rust's rule: items
in a block are in an anonymous scope that no path from outside names.

**3. A local item has a declaration identity.** What a path gives a module item, the compiler gives a local one without
a source spelling: the path of the enclosing item, the position of its block within that item, and its name. The
position tells apart two `fun helper` in sibling blocks, as Rust's definition path does with a disambiguator. The
identity is what keys on a declaration:

- **Its own type.** A local function used as a value has its own type, the declaration with the substitutions fixed
  where it is referenced (section 3, Rust's `FnDef(declaration, substitutions)`), and packs into a written function type
  as a module-level function does. Its own inferred type parameters stay open, as Interactions says for a module-level
  one: for a local `fun id<T>(x: T) -> T`, `let f := id` may be called at `i64` and at `String`
  (`spec.functions.first-class-functions.legality-2`). Two local functions with the same signature in different blocks
  have different own types.
- **Instances.** A generic local function is instantiated per substitution, keyed by the identity, as a module-level one
  is (RFC-0241, instance preparation).
- **Attributes.** `item.@get(..)` on a local function's own type looks up the metadata of its declaration (RFC-0298
  sections 3 and 4, where RFC-0095's former section 8a moved).
- **Diagnostics.** A message shows the identity as `main::{block 2}::twice`, a form that is not a path and cannot be
  written.

A host cannot write a local item's identity, so `@native` stays limited to module-level functions and members of
module-level `extend` blocks (RFC-0249 section 2).

**What changes when this is integrated.** `spec.functions.closures.legality-7` reads "items, declared at module level
or in a block" in place of its list of module-level items, and the local-functions section of
`reference/spec/functions/declarations.md` gains the two rules on paths and identity. Implementation: metel-core#2580.

---

## 8. Written function types

*(Added 2026-12-30, from RFC-0274's former section 9, which moved here on 2026-12-29; adapted to RFC-0274's one
aspect per object.)* A written function type is `Dyn` of a callable aspect (RFC-0274 section 8): `fun(X): Y` is
`Dyn<Call<.{ .0: X }, Y>>`, and `var fun` and `once fun` use `CallMut` and `CallOnce`. Each closure has a type of its
own (section 1), which packs into it (section 3). A function type is therefore unsized, with one exception.

**1. A parameter whose type is a written function type is generic over the closure.** It is an inferred type parameter
`F` bounded by the callable aspect, as RFC-0245 rule 4b makes it generic over its row:

```metel
fun twice(g: fun(i64): i64) -> i64 { g(g(1)) }
// is fun twice<F: Call<.{ .0: i64 }, i64>>(g: F) -> i64, with rule 4b's row
twice(inc);                                      // compiled for `inc`'s environment, nothing packed
```

So the most common use is written as today, is compiled for the concrete closure (GAP-FUNCTIONS-012), and allocates
nothing.

*(Revised 2026-12-31, language owner.)* The rule is the contextual reading of a written function type, the one Metel
already gives `extends Aspect`: as the whole type of a parameter or a result, after aliases are expanded, `fun(A): B`
is `extends Call<..>`. As a parameter it is the generic above; as a result it is an opaque type, so
`fun adder(n: i64) -> fun(i64): i64 { [n] |x: i64| -> i64 { x + n } }` returns the closure with no `Box`, which
section 7 had left to opaque types. `type Handler := fun(i64): i64; fun run(h: Handler)` is generic too, which revises
the 2026-12-29 answer to RFC-0274 open question 8. A function type inside another type (`&fun(A): B`,
`Box<fun(A): B>`) and `Dyn<A>` written out keep the meaning of their position, and a generic over a callable is
otherwise written `<F: Call<..>>`. By value anywhere else, including as a parameter of another function type, a written
function type is an error that suggests `&fun(A): B` or `Box<fun(A): B>`: a callback that takes a callback is
`fun(&fun(i64): i64): i64`, since a function type cannot be generic (that would be rank-2). Facts that
concurrency and collection check, such as `Send` (section 7), are checked on the concrete environment here, before
anything is erased.

**2. Elsewhere the function type is the unsized existential, behind a pointer:**

| Position | Written | Meaning |
|---|---|---|
| a parameter | `g: fun(A): B` | generic over the closure (rule 1) |
| a result | `-> fun(A): B` | an opaque type: one closure, unboxed (rule 1) |
| a parameter, dispatched at run time | `g: &fun(A): B` | one compiled body for every closure; a borrow |
| a field, a collection element, a result | `Box<fun(A): B>` | an owned closure; the allocation is visible |
| a `let` holding one closure | `let f := inc;` | the closure's own type (section 3) |

A parameter that takes ownership of an unsized closure with no allocation (`&own once fun(A): B`) is RFC-0301's; the
effect row of a function type is RFC-0245's, and `linear fun` RFC-0194's.

**3. `&var` of a function type is a view.** An `&var fun(A): B` is an exclusive view of one closure, through which it
may be called, not a slot that can be replaced (RFC-0274 section 9a, item 8). Replacing a stored closure goes through
`&var Box<fun(A): B>`. `spec.functions.callable-types.legality-10` changes so at integration.

**4. `copy`.** As a parameter's type, `copy fun(A): B` is the bound `F: Call<..> + Copy` (rule 1): the closure is
known, and `Copy` is checked on its environment. Anywhere else, as in `&copy fun(A): B`, `Box<copy fun(A): B>` or a
field, it would name `Dyn<Call<..> + Copy>`, two aspects in one object, which RFC-0274 section 1 does not admit in this
release, so it is an error (open question 7). The message suggests naming the combination,
`aspect CopyCall requires Call<.{ .0: A }, B> + Copy {}`, and `Box<Dyn<CopyCall>>`; metel-core#2634 may widen this.

**5. Widening.** Upcasting a callable's principal from `Call` to `CallMut` to `CallOnce` keeps the table and converts
inside covariant containers (RFC-0274 section 6). A change of parameter or result types never converts implicitly; a
program writes an adapter closure.

## Tests for the design

1. A closure that captures a `String` by value is cloned through `Clone`.
2. A closure that captures an `&var` is not `Copy`.
3. A generic function called with two closures is compiled for each of them.
4. The three examples of section 4.
5. A closure that returns a closure, and a closure that captures a closure.
6. A linear capture: the closure must be called, also after it is packed.
7. Section 7a: `[twice]` for a local function is T0026, and `[f]` after `let f := twice` is accepted; `self::twice`
   for a local `twice` is T0003; two local `helper` functions in sibling blocks used as values have different own
   types.

## Interactions

- **RFC-0195** makes a local `fun` an item that does not capture; section 7a carries that rule to capture lists, paths
  and identity. **RFC-0249** keeps `@native` off local functions for the reason section 7a gives.
- **RFC-0274** gives packing. This RFC can be written without it, with RFC-0232's coercion to an aspect object.
- **RFC-0161, RFC-0232.** The callable aspects and the written types.
- **RFC-0197** (generic closures). One environment type with a generic `Call` implementation.
- **RFC-0238.** Derivation over fields.
- **RFC-0003.** `Send` for closures that start a fiber.
- **Rust** gives each closure a type of its own with the captures as fields, decides the kind in type checking
  and derives `Copy`, `Clone`, `Send` and `Sync` from the captures. Rust also uses an expected closure kind before it
  checks the body. Two different closures in a branch are an error unless they are coerced (boxed, or without captures
  and so a function pointer). Option A of section 4 is more permissive.
- **RFC-0262.** A closure's capability, inferred from its body. Its section 4 states what it keeps open for this RFC.
- **RFC-0293, RFC-0095.** A named function's own type (section 3) is what lets a function with static parameters be a
  value without packing (RFC-0293 section 8), and what attribute lookup keys on (`field.@get(display::rename)`, RFC-0095
  section 8a). RFC-0232 rule 4, which gives a named function used as a value the erased written type, is superseded on
  this point. A call through a value of a function's own type keeps the declaration's call rules: keyword arguments and
  `..` for defaults, which RFC-0223 and RFC-0248 forbid only through erased values (RFC-0298 section 1, 2026-12-16).
  A variadic function's arity is chosen at each call, not at the reference (RFC-0247 section 4, 2026-12-17). When this
  RFC is integrated, the spec's rules against keywords and `..` through a function value (calls.md, keyword arguments
  legality-3 and defaults legality-4) are reworded to name a value of a written function type. First-Class Functions
  legality-2, which rejects an uninstantiated generic function as a value, is reworded the same way: a value of a
  function's own type is the declaration, uninstantiated, and may cross a generic parameter boundary
  (`item.@get(deprecated)`); each call or packing instantiates it with the existing checks, and packing into a written
  function type needs concrete types. This is ML's let-polymorphism. *(Adversarial review, 2026-12-17.)* An own
  type is the declaration **with the substitutions fixed where it is referenced**: the impl's parameters and an explicit
  turbofish, so `W::<u8>::marker` and `W::<u64>::marker` have different own types; the function's own inferred
  parameters stay open for each call. Rust's function item type, `FnDef(declaration, substitutions)`, is the same.
  *(Adversarial review, 2026-12-17.)*

## Alternatives considered

1. **Keep rule 4 and add facts to the written type**, such as `clone fun(A): B`. Each fact needs a keyword, and generic code
   still loses the concrete type.
2. **Show the captures in the type**, as a record. Two closures with the same captures would have the same type and
   different bodies, so the type could not select the body.

## Open questions

1. ~~Which option of section 4?~~ Answered 2026-12-30 (language owner): A, for branches, array elements and any single
   destination that two environments flow into; a `var` that receives different closures needs an annotation, and the
   message gives it.
2. ~~Is `let f := literal` the environment?~~ Answered 2026-12-30: yes (section 3), and generic calls keep the exact type.
3. ~~Which library aspects does an environment get without being asked?~~ Answered 2026-12-30: only section 2's facts
   (`Copy`, `Clone`, `Discard`, `Send`, `Sync`, linearity). Other derivable aspects wait for RFC-0238, so a closure's
   type gains no aspect silently.
4. ~~How is the type of a closure shown in an error message?~~ Answered 2026-12-30: by its position and its written type,
   `closure at main.mt:12 (fun(i64): i64)`, a form that is not a path, as local functions show theirs (section 7a).
5. ~~The syntax of section 5, and whether the single declaration is worth having.~~ Deferred 2026-12-30 to
   metel-core#2635 with section 5.
6. ~~Does a named environment need written generic parameters and origins, and can a module add implementations to
   it?~~ Deferred 2026-12-30 to metel-core#2635.
7. ~~**`copy` outside a parameter's type**~~ Answered 2026-12-30: an error (section 8, rule 4), since it would name two
   aspects in one object. Earlier question (added 2026-12-29, RFC-0286): With `+ Copy` withdrawn from objects, `copy
   fun(A): B` as a parameter's type is the bound `F: Call<..> + Copy`, and names no object. Elsewhere, as in
   `&copy fun(A): B`, `Box<copy fun(A): B>` or a field, it would be `Dyn<Call<..> + Copy>`, which is now an error. Is
   `copy` there an error, a bound on the hidden closure that the object does not use, or the principal
   `aspect CopyCall requires Call<..> + Copy`, which makes a boxed closure `Clone` by RFC-0274 section 8 rule 6a?

## Decision

**Outcome:** Accepted 2026-12-30 (language owner) for v0.18.0, Existential types, in the RFC-0274 batch confirmation (metel-docs#987). Integrated 2026-12-30 into functions/closures/environments.md and functions/callable-types.md (metel-docs#988, #989; pin metel-core#2639). Implementation: metel-core#2638, with metel-core#2641 for expected types in branches, in Rewrite backlog.
