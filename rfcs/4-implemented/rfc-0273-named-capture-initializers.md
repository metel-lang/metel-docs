---
id: rfc-0273
title: "Named Capture Initializers"
date: '2026-12-04'
status: implemented
bucket: addition
coverage:
  "1": { spec: "spec.functions.closures.legality-33" }
  "2": { spec: "spec.functions.closures.legality-34" }
  "3": { spec: "spec.functions.closures.legality-33" }
  "4": { kind: untestable, reason: "How RFC-0258 uses this one: the lowering of a chain is anchored in spec.expressions.composition, whose rules are this RFC's customer, not its content." }
  "5": { kind: untestable, reason: "Compatibility discussion: what changes for programs, not a rule of its own." }
updated: '2026-12-14'
tracking: 'https://github.com/metel-lang/metel-core/issues/2405'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2406'
impl_status: implemented
---

> **Dependent part transferred (2026-12-14, PROCESS.md "Dependent parts").** The condition in closures
> legality-36 that an initializer which can exit may not follow an item holding a value that is not `Discard` is
> RFC-0089's to build (metel-core#1831): no value is outside `Discard` before it. This RFC's exit is metel-core#2406.

> **Status — draft (2026-12-04).** Split from [RFC-0262](../3-integrated/rfc-0262-inferred-closure-capabilities-and-named-capture-initializers.md),
> formerly its section 2. Not planned for a release.
>
> **Design completed (2026-12-07).** The scoping, typing, ownership and exit rules are stated (sections 1 and 2), the
> `.clone()` form is settled (section 3), and the use that needs this RFC is written out (section 4). It is the
> missing piece of RFC-0258: a `>->` chain whose operands are not names cannot be lowered without it (metel-core#2346).

> **Status — under review (2026-12-07).** Needed by RFC-0258 (v0.17.0 Pipelines); design completed and reviewed

> **Status — accepted (2026-12-07).** Design complete and reviewed; the owner decided the clone form

> **Status — integrated (2026-12-07).** Written into reference/spec/functions/closures/capture-semantics.md

> **Status — implemented (2026-12-14).** The last part, the residual captured after an initializer moves a field (closures dynamics-15), landed in metel-core#2406.

## Summary

Allow a capture to bind the result of an ordinary expression at creation time.
`[snapshot = source.clone()]` replaces the special `[source.clone()]` capture, which this RFC removes.
The same syntax can capture a projection or a computed value, or a value that has to be computed once when the
closure is built.

## Motivation

1. **Capture lists make ownership choices visible, but one form is special.** `[x.clone()]` looks like an expression,
   yet only that one call shape is legal, and it does not behave like the call it looks like. An initialized capture uses ordinary expression typing and shows the name
   of the captured value.
2. **A closure cannot hold a value it did not take from a binding.** A capture takes an existing local. To hold the
   result of `make_parser()`, or one field of a record, a program has to bind it to a local first, and that is not
   always possible at the point where the closure is written: the language has no block expression (metel-core#2398),
   so a closure written inside an expression, or behind `&&`, `if` or `match`, has no place for a preceding `let`
   that keeps the order of evaluation.
3. **RFC-0258 needs it.** A `>->` chain evaluates its operands once, when the chain is built, and the closure it
   means holds the results. RFC-0258 section 1 writes that closure with this RFC's notation. Without it the compiler
   can lower only a chain whose operands are names (metel-core#2346).

## 1. Syntax and scope

A capture list item may also be `name = expression`:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
let source := "log".to_string();
let prefix_len := [snapshot = source.clone()] || { snapshot.len() };
assert(prefix_len() == 3);
assert(source == "log");                              // the clone ran at creation
```

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
let request := .{ .title = "title".to_string(), .size = 5 };
let size := [length = request.size] || { length };
let consume_title := [title = request.title] || { title };  // once
assert(size() == 5);
assert(consume_title() == "title");
```

- **Grammar.** `capture_item` gains `ident "=" expr` (where `expr` is an expression without assignment). It is tried
  before the bare `ident`. `=` is never part of a capture item today, so no program changes meaning, and `[a == b]`,
  `[a = b == c]`, nested closures and capture lists inside an initializer, and `||` or `|>` in one, all parse as the
  expression they are. An implementation classifies an item from its grammar node, not from the text: the existing
  builder treated an item that ends in `.clone()` as the clone form, and `[a = b.clone()]` is an initializer.
- **Order of effect.** The items take effect strictly in the order written, each of any form, and each updates the
  enclosing flow before the next item starts. A bare `[n]` copies or moves `n` at its own position, so with
  `var n := 0`, `[n, stamp = bump(&var n)]` holds `(0, 1)`, and `[left = pair.left, pair]` sees the residual of `pair` after
  the partial move. The state reaching any exit from an initializer (`?`, `return`, `break`, `continue`, a panic) is
  the state after the items already taken.
- **When it runs.** Every initializer is evaluated once, when the closure literal is evaluated, before the closure
  exists. A call of the closure never evaluates an initializer.
- **Where it resolves.** All initializers are resolved first, in the enclosing scope at the closure literal: they see
  the enclosing locals and parameters, and an outer binding of a name the list introduces. They do not see the
  closure's own parameters, nor any name the list introduces, earlier, later or their own. Then the introduced names
  are bound for the body, and then the closure's parameters, which shadow them as they shadow any capture today. With
  outer `a = 7`, `[a = 1, b = a] |a: i64| { (a, b) }` returns `(argument, 7)`.
- **Distinct names.** A name may appear once in a list, under any mix of forms (closures `legality-5`): `[x, x = 1]`
  and `[x = 1, x = 2]` are errors, `T0026` with the other capture-list errors.
- **The list stays exhaustive for the body.** A free local used in the *body* must be listed. A local used only to
  compute an initializer needs no capture of its own of the closure being built, because it is used in the enclosing
  scope. When that enclosing scope is itself a closure body, the use is the enclosing closure's own (section 2).

## 2. Typing and ownership

- **The type** of the capture is the type of the expression. No expected type reaches it, so an expression that needs
  one, such as a bare generic function, needs an ascription. `[n = x as i64]` fixes a type the same way.
- **It is an owned capture** like `[x]` of a binding of that type. Whether it is `Copy`, and whether the closure is
  `once` or `var`, follow RFC-0262 and closures `legality-17`: a capture of type `T` with no `Copy` bound is not
  `Copy`, and a body that consumes it makes the closure `once`.
- **The initializer is ordinary enclosing code.** Moves, partial moves, borrows and temporaries are those of the
  enclosing flow at the evaluation point. A place expression of a non-`Copy` type moves it, as an argument would:
  `[title = request.title]` is a partial move of `request`, and `[length = request.size]` copies a `Copy` field. A
  borrow that is not part of the value the capture holds ends with its own initializer, so
  `[a = bump(&var n), b = bump(&var n)]` is two successive borrows.
- **A reference result is a captured reference value.** `[r = &x]` captures the reference as `[r]` captures a local
  that holds one. What it may refer to follows the rule that `[&x]` has: a reference whose referent is a capture of an
  enclosing closure is `T0030` (closures `legality-11` and `-22`), whatever way it is written. An implementation that
  checks the direct form only leaves `let r := &x; [r]` open; that gap exists today (metel-core#2404) and this RFC
  adds the initializer to the cases it must cover. A reference held by a captured value keeps its place borrowed while
  the closure lives, so a later item that moves or writes that place is an error, as it is in any retained borrow
  (RFC-0122, a draft, owns the enforcement). How long a reference may live is also RFC-0122's business: the language
  accepts a returned `[&x]` today, and this RFC adds no way to hold a reference that `[r]` does not give.
  `[&x]` and `[&var x]` still give direct access to an enclosing binding and are not initializers. `[r = p]` with
  `p: &var T` moves the reference.
- **Exits belong to the enclosing context.** `?`, `return`, `break` and `continue` in an initializer exit the
  enclosing function, closure or loop, and no closure is created. Every value the earlier items already hold, from
  an initializer or a bare capture, is dropped, in the reverse of the order taken, so each must be `Discard`: an
  initializer that can exit is an error when an earlier item holds a value that is not (RFC-0089, RFC-0194). The
  closure's obligation to be called cannot protect a value of a closure that was never built.
- **An initializer is a use in the closure that contains the literal.** For an enclosing closure, an initializer's
  moves, writes, borrows, calls and exits count as uses in its body, for its captures and its capability, whether or
  not the built closure is ever called: in `[s] || { [title = s.title] || { title.len() } }` the outer closure is
  `once` and has to list `s`, and an initializer with `?` exits the outer closure while a `?` in the inner body exits
  the inner one. The place of calls, error conversion and cleanup at abort is creation time.
- **Effects** of computing a capture (RFC-0245) are effects of creating the closure, not of calling it.
- **Generic code.** An initializer is checked in the definition like any expression; its type may mention type
  parameters, and then the capture is non-`Copy` unless bounded (`legality-17`).
- **Linear values** are captured under RFC-0194 like any owned capture.

## 3. The `.clone()` form is removed

A capture item is `x`, `&x`, `&var x` or `x = expression`. `x.clone()` is not an item. The call is written in an
initializer, `[x = x.clone()]`, where it is an ordinary method call: the method lookup, the `Clone` bound and the type
are those it has anywhere else, `x` is untouched, and the capture is owned by the closure. `[x.clone()]` is a parse
error. Nothing in the language treats a clone capture specially, so no stage needs a case for it.

The form was not the call it looked like, which is why it is removed rather than redefined. The spec said only that it
"stores an independent copy" (closures `dynamics-5`), and the interpreter took the binding's own type and made a
structural copy of its value. It never consulted the `Clone` aspect or method lookup (metel-core#2403):

- a type with its own `Clone` impl was copied field by field, and the impl did not run, so `[t.clone()]` and
  `let c := t.clone(); [c]` captured different values;
- a type with no `Clone` impl at all was accepted, where `[x = x.clone()]` is the ordinary missing-method error;
- with `rr: &&T`, the capture held a `&&T`, where `rr.clone()` is a `&T`;
- the copy of a partly moved record kept its original shape, so a closure could restore a moved field through it;
  `[q = q.clone()]` clones the residual, which has no such field. An owned `[q]` still restores it.

Removing the short form repairs all of these and changes the meaning of an accepted program in exactly those cases. The
owner decided on 2026-12-07 that the form has no special treatment anywhere, in preference to redefining it as sugar.
RFC-0050 and the other implemented RFCs describe the short form as they were written.

## 4. What this is for: RFC-0258

The lowering of `f1 >-> f2? >-> f3` is the closure

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
[a = f1, b = f2, c = f3] |p| { c(b(a(p))?) }
```

where `f1`, `f2` and `f3` are any expressions, so `reader >-> make_parser()` calls `make_parser` once, when the chain is
built. The compiler writes this form in place with names no program can write. The operands are acquired in the
order written, and the calls then follow the ordinary order of a call (the callee, then the argument).

Not every operand becomes an initializer, because not every operand is a value that needs one:

| Operand | Written as | Why |
|---|---|---|
| a module-level `fun` | its name, in the body | a function is resolved by name and is never a capture (closures `legality-7`); a generic one keeps the instantiation its use gives it |
| a local | `[a]` | it is a value that already exists; it moves in, as any capture |
| anything else | `[x = operand]` | evaluated once, when the chain is built; this includes a module-level `let` or `var`, whose value is read at that time |

A `once` or `var` operand makes the chain `once` or `var`, and a linear one is covered by RFC-0194 and the rule in
section 2 for an abort, as the rest of RFC-0258 section 3 says. A chain with a `?` stage can abort the chain's own
call, which is a different exit from the one in a parenthesized operand `(make_step()?)`, which aborts the creator.

The lowering of metel-core#2346 that exists before this RFC is implemented handles only operands that are names, and it
differs from this one in two accepted cases, which this RFC corrects, as RFC-0258 section 1 already states them:
`id >-> step >-> step` with a non-`Copy` local `step` compiles and calls one capture twice, where the chain moves its
operand in, so the second use is `T0019`; and a module-level `var step` read at call time is read when the chain is built.

It does not give the parameter count of a first operand whose declaration does not show it, which the lowering
needs before a type is known; that stays with RFC-0258 and is implemented there (metel-core#2401): the program is
checked once to read the count from the operand's inferred function type.

## 5. Compatibility

The new item changes no program: `ident = expression` was never a capture item, so every program that uses it was a
parse error. No code is new: errors use `T0003` (a name that is not visible), `T0026` (a repeated name), `T0030` (a
reference into an enclosing environment) and the ordinary codes of the initializer's expression.

Two things change the meaning of an accepted program, and both are corrections:

- the `.clone()` form, section 3: it is removed, so `[x.clone()]` is a parse error and the call is written
  `[x = x.clone()]`. The call then runs the type's `Clone` impl, a type without `Clone` is an error, and a capture of
  `&&T` holds the `&T` that `clone` returns;
- the interim `>->` lowering, section 4: the same non-`Copy` local used as two operands, and a module-level `var` as an
  operand. The release that ships the interim lowering is v0.17.0, so no released program is affected.

## Relationship to other RFCs

- [RFC-0050](../4-implemented/rfc-0050-closure-capture-lists.md) and
  [RFC-0157](../4-implemented/rfc-0157-copy-and-clone-model-re-analysis.md) supply explicit
  capture lists and capture ownership. This proposal generalizes the dedicated clone form.
- RFC-0262 infers `once` and `var` from the captures and the body. A named capture is an owned capture like any other.
- [RFC-0258](../3-integrated/rfc-0258-function-composition.md): section 4.
- RFC-0275: a named capture is a field of the closure's
  environment, with the type of its expression; the name is not visible outside the closure.
- RFC-0164 owns an escaping `?`.
  In a capture initializer, the exit belongs to the enclosing context.
- RFC-0194 owns the obligation to call a linear closure.
  A named capture that owns a linear result is subject to that rule just like a bare owned capture.
- RFC-0245 owns effect tracking.
  Effects of computing a capture belong to closure creation.
- RFC-0122 (under review) owns how long a captured reference may live and the enforcement of a retained borrow.
- RFC-0089 and RFC-0194: the abort rule of section 2 needs `Discard` of every value an abort drops.
- RFC-0197: an initializer's type is monomorphic in the closure; a still-polymorphic
  environment field is not allowed, so a generic operand is named, not captured (section 4).

## Alternatives

**Keep clone as dedicated syntax.** The shorthand is shorter for a same-name capture. It does not cover a field, a
projection, or a computed value, and it is the only capture item whose meaning differs from the expression it looks like
(section 3). Rejected by the owner, 2026-12-07.

**An ordinary temporary.** `let t := expr; [t] || { … }` is equivalent when the `let` can be introduced at the same
evaluation point. It cannot when the closure is written inside an expression, behind a short-circuit, or in a chain,
because the `let` would run before, or whether or not, the expression runs.

**Evaluate the initializers before all the other items.** It would let a bare capture see a state no list order
shows. Rejected for the order in section 1.

## Open questions

None. The one that was open, whether `[x.clone()]` calls `Clone::clone`, is decided (language owner, 2026-12-07):
it is not a form of its own, and the call is written as an initializer (section 3).

## Decision

**Outcome:** Accepted (2026-12-07). The owner decided the one open question: `[x.clone()]` has no special treatment
anywhere, so the short form is removed and the call is written `[x = x.clone()]`, an ordinary method call.

**Implementation:** metel-core#2406. Done: the syntax, scoping, typing, ownership, order of effect, exits, the `copy`
check, the removal of the `.clone()` form, initializers in generic function bodies and in closures generalized over a
row, references into an enclosing environment (held directly, in a local, or returned by a call; metel-core#2404), the
tooling queries, and the lowering of `>->` operands that are not names. Not enforceable yet: the rule that an initializer
which can exit may not follow an item holding a value that is not `Discard`, because no value is outside `Discard`
until RFC-0089 is enforced; it is recorded as Pending in the spec and belongs with the enforcement of RFC-0089 and RFC-0194.
