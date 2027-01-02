---
id: rfc-0314
title: "Placeholder Arguments"
date: '2026-12-27'
status: draft
updated: '2026-12-27'
bucket: addition
tracking: 'https://github.com/metel-lang/metel-core/issues/2626'
---

> **Draft (2026-12-27).** Nothing here is accepted or implemented.

> **Direction (language owner, 2026-12-27).** Partial application is always explicit. The first version of this draft,
> "Short Calls", made a call with missing arguments a function value; it is now the first rejected alternative.

## Summary

`_` in place of an argument leaves that parameter open. The call is then a function value over its open parameters:

```metel
fun clamp(x: i64, lo: i64, hi: i64) -> i64 { .. }

clamp(5, 0, 3)          // i64, as today
clamp(_, 0, 3)          // fun(i64): i64
clamp(5, _, _)          // fun(i64, i64): i64
clamp(5)                // error `T0004`, as today
```

A call with a placeholder means a closure that captures the other arguments, as a `>->` chain does. Whether it is `once`,
`var` or `Copy`, and which loans it holds, therefore follow from the closure rules and need no rules here. There is no new
type.

`_` also marks the holes of RFC-0205's sections, `(_ * 10)`. One rule covers both: **a `_` belongs to the innermost call
or section around it** (section 3).

---

## Motivation

1. **Fixing an argument takes a closure.** `|x| clamp(x, 0, 3)` names a parameter only to pass it on. When a captured
   argument is not `Copy`, the closure also needs a capture list, and often a qualifier: `[a = conn] once |m| send(a, m)`.
2. **`>->` takes functions of one parameter after its first stage.** `parse >-> clamp(_, 0, 100) >-> show` reads as the
   chain it is.
3. **A function value that applies defaults is a closure too.** `|host| connect(host, ..)` (RFC-0248 section 4) becomes
   `connect(_, ..)`.
4. **Metel marks what a call leaves out.** `..` says that defaults are used, so a reader sees it at the call. `_` says that
   a parameter is left open, and a forgotten argument stays an arity error at the call.

---

## 1. Syntax

```
call_arg    = keyword_arg | "_" | expr
keyword_arg = ident "=" ( "_" | expr )
```

- **1a. Whole arguments only.** The placeholder is the entire argument. `f(_ + 1)` is an error, as in RFC-0205; the section
  `f((_ + 1))` is an ordinary argument. `f((_))` is an error.
- **1b. Where.** In calls to free functions, associated functions, methods, aspect methods and native functions, in
  constructor calls (`Point(_, y = 0)`), and in calls through function values (`g(_, 3)`).
- **1c. Binding.** A placeholder binds its parameter by the rules of RFC-0223, as any argument does. Every other rule about the
  argument list is unchanged: a parameter that is not bound is `T0004`, and a keyword in a call through a function value is
  `T0041`.
- **1d. Defaults.** `..` may follow: `connect(_, ..)` leaves `host` open and uses the defaults for the rest. The defaults are
  evaluated at each call of the result, since one may read an open parameter.
- **1e. Not the receiver.** `_.len()` has no written receiver to open. The section `(_.len())` does that.
- **1f. Run-time parameters only.** A placeholder for a static parameter (RFC-0293), and one in an `@` intrinsic or an
  attribute, is an error. In a type, `_` still means an inferred type.

`_` is an undefined name in expression position today (`T0003`), so no accepted program changes meaning. A pattern's `_` is
told apart by position, as in RFC-0205.

## 2. What it means

**2a. Meaning.** A call with at least one placeholder is one closure literal. Its captures are fresh names initialized by
the callee, when the callee is not a declared function, by the receiver, if there is one, and by the written arguments, in
the order written. Its parameters are the placeholders in the order written. Its body makes the full call. A program cannot
write the fresh names.

```metel
clamp(_, 0, hi = h())   // [a = 0, b = h()] |x| clamp(x, a, hi = b)
g(5, _)                 // [f = g, a = 5] |y| f(a, y)
list.insert(0, _)       // [r = &var list, a = 0] var |v| r.insert(a, v)
connect(_, ..)          // |h| connect(h, ..)
```

**2b. Conversion.** Each written argument is checked against its parameter's type, and converted to it, where the call is
written, as in a full call. The converted value is captured. An open parameter has the type the callee gives it.

**2c. Evaluation.** The callee, the receiver and the written arguments are evaluated once each, when the call with the
placeholder is evaluated. `scale(_, rate())` calls `rate` once, however often the result is called. Nothing of the callee's
body runs until the result is called.

**2d. The written order is the new order.** `sub(b = _, a = _)` takes `b` first, so it swaps the arguments.

**2e. The result is an ordinary function value.** Its parameters have no names. It can be called with placeholders in turn:
`clamp(5, _, _)(0, _)(3)` equals `clamp(5, 0, 3)`. An implementation may make the full call directly when the functions in between cannot be
observed.

**2f. All parameters open.** `clamp(_, _, _)` is accepted and is `clamp` as a function value.

**2g. Generics.** The result is one function, not a generic one, even in a `let`. Type parameters that neither the
arguments, the expected type nor later uses determine are `T0002`.

**2h. What follows the call applies to the function.** In `parse(_)?` and `f(_).len()`, the `?` and the method are used on a
function value, which is an error. The diagnostic suggests a closure, `|s| parse(s)?`.

## 3. Placeholders and hole sections

RFC-0205 uses `_` for the holes of a section. Both forms follow one rule.

**3a. Innermost wins.** A `_` that is a whole argument of a call is a placeholder of that call. Any other `_` in expression
position is a hole of the innermost section around it.

```metel
filter(_, (_ % 2 == 1))                  // |xs| filter(xs, |x| x % 2 == 1)
parse >-> clamp(_, 0, 100) >-> (_ * 2)
f(g(_, 1), _)                            // |y| f(|x| g(x, 1), y)
```

The second argument of the first line is a section, so its `_` belongs to it and not to `filter`.

**3b. Parentheses around a call only group.** `(clamp(_, 0, 3))` is the call `clamp(_, 0, 3)`. The forms `(pad(_, ..))` and
`(connect(_, ..))`, which RFC-0204, RFC-0248 and RFC-0258 describe as sections, keep their meaning.

**3c. A section does not reach into a call's arguments.** In `(f(_) + 1)` the `_` belongs to `f`, so the expression adds 1 to a
function and is an error. The diagnostic suggests `f >-> (_ + 1)` or `|x| f(x) + 1`. If a section took every `_` inside it,
putting an operator next to `f(_, 1)` would change what that call means.

**3d. No mixing in one call.** A call whose receiver is a hole of a section cannot have a placeholder: `(_.insert(0, _))` is an
error. By 3a it would be a function that returns a function, which is rarely meant. Write `|xs, v| xs.insert(0, v)`.

**3e. They evaluate differently.** A section is a closure around an expression, so `(_ * rate())` calls `rate` at every call
of the result, and `scale(_, rate())` once (2c).

## 4. Ownership

These are consequences of 2a and the closure rules, not new rules.

| Written argument | The result |
|---|---|
| `Copy` value | reusable, and `Copy` if every capture is |
| Owned, not `Copy`, taken by value | `once` |
| `&T` | reusable, and holds the loan |
| `&var T` | `var`, not `Copy`, and holds the exclusive loan |

- **4a. The strictest capture decides.** One owned argument makes the result `once`, whatever the others are. The callee
  counts as a capture, so a placeholder call of a `once fun` that is not `Copy` is `once`, and one of a `var fun` is at least
  `var`.
- **4b. The signature decides, not the callee's body.** `fun len_plus(s: String, n: i64)` may only read `s`, but it takes `s`
  by value, so `len_plus(name, _)` is `once`. A function meant to be fixed and reused takes `&String`.
- **4c. Generic code.** An argument whose type is an unbounded type parameter is not `Copy`, so the result is `once` for
  every instantiation (`spec.functions.closures.legality-17`). With `T: Copy` it is reusable.
- **4d. The callee moves.** A full call `g(a, b)` borrows `g`. A placeholder call `g(a, _)` through a value captures `g`, as
  an operand of `>->` is captured: it is copied if it is `Copy` and moved otherwise. Named functions are `Copy`. The
  use-after-move diagnostic (`T0019`) says that the placeholder call moved `g`.
- **4e. Linear arguments.** A captured linear value makes the result linear by the closure rules (RFC-0194).

A `once` result is never accepted where a reusable function is expected, as for any closure:

```metel
fun send(c: Conn, m: String) { .. }

msgs.each(send(conn, _));     // error: `send(conn, _)` is `once` because it owns `conn`
```

## 5. Pipelines and composition

**5a. A placeholder of a pipeline stage's own call is an error.** `x |> clamp(_, 3)` could be read as "put `x` here", but
`|>` always inserts its input first, so this keeps RFC-0204's rule. Inside an argument of the stage it is allowed:
`xs |> map(clamp(_, 0, 3))`.

**5b. `>->` takes placeholder calls as operands**, with no change to its rules, because an operand is any function value.

## 6. Effects

A placeholder call has the effects of evaluating its callee, receiver and written arguments. The effects of the callee's body and of
its defaults belong to the function it returns (RFC-0245). Contracts (RFC-0292) are checked at the full call.

---

## Prior art

Read for this RFC, except Scala, Swift and Roc, which are cited from memory and to be checked in review.

- **Scala** writes `f(_, 1)` for a function and `_ + 1` for an anonymous function, with the same split as 3a. It lets
  `f(_ + 1)` pass the function `x => x + 1`, with no inner parentheses, so `f(_)` and `f(_ + 1)` look alike and differ in
  meaning. Metel keeps the parentheses.
- **Clean** has functions of fixed arity and calls an application with fewer arguments curried
  ([report 3.7.1](https://gitlab.com/clean-and-itasks/language-report/-/blob/ecd70a3/CleanRep.2.2_5.htm)). Applying a
  function to a unique argument gives an "essentially unique" function, which can never be treated as shared
  ([report 9.4.1](https://gitlab.com/clean-and-itasks/language-report/-/blob/ecd70a3/CleanRep.2.2_11.htm)). This is the
  `once` row of section 4.
- **OxCaml** limits the function returned by a partial application by the modes of the captured argument and of the original
  function ([`curry_mode`](https://github.com/oxcaml/oxcaml/blob/35b972c/typing/ctype.ml#L2177)), which is 4a. Its
  documentation warns that making a parameter `local` breaks partial applications
  ([pitfalls](https://github.com/oxcaml/oxcaml/blob/35b972c/jane/doc/extensions/_02-stack-allocation/pitfalls.md)); see Costs.
- **Swift** removed curried declarations, `func f(a: Int)(b: Int)`, in Swift 3. **Roc** has no automatic currying, in part
  because of the errors that forgotten arguments give.

Clean and OxCaml have a garbage collector, so neither answers who owns the callee. Rule 4d is Metel's own.

---

## Interactions

- **RFC-0205 (hole sections, draft).** Amended with this draft to share section 3's rule and to say which locals a section may
  use. Either RFC can land first; until RFC-0205 does, a `_` that is not a whole argument is an error.
- **RFC-0223 (implemented).** Extended: a placeholder is an argument that binds its parameter without a value.
- **RFC-0248 (implemented).** Unchanged. Its section 4 expected `(connect(_, ..))` to come from RFC-0205; it comes from here.
- **RFC-0204 (implemented).** Unchanged; see 5a.
- **RFC-0258 (composition, integrated).** The model for section 2. Its operands are captured by value in the same way.
- **RFC-0232, RFC-0240.** No change to callable types or their spelling.
- **RFC-0247 (variadic parameters, under review).** A positional placeholder may land in an open rest: `log("info", _)`
  is a function of one more argument, whose type must be determined (2g).
- **RFC-0256 (row expansion, draft).** `f(..row)` is the sole argument of its call, so it does not combine with a placeholder.
- **RFC-0293 (stage and supply, draft).** Its open question 5 asks whether `get(.name, _)` gives a function value directly.
  Here it is a placeholder call. Its static argument needs no capture, so it captures nothing and is `Copy`.
- **RFC-0275 (closure environments).** The environment type is that of the closure the call means.
- **Anchors (metel-core#848).** The type of a result that holds a loan should show the loan's anchor. The current
  interpreter does not check this for closures: returning a closure that holds a reference to a local is accepted. A
  placeholder call makes that easier to write, so an implementation should reject one that captures a reference, a borrowed
  receiver included, until anchors are checked. This is an order of implementation, not a rule of the language.

---

## Costs

- **`_` gets a second meaning in expressions**, next to RFC-0205's holes, and 3c is a case people will meet.
- **A long run of placeholders is wordy**: `f(a, _, _, _)`. A marker for "all the rest" could be added later.
- **Parameter ownership is more visible in an API.** Changing a parameter from `Copy` or `&T` to an owned type turns
  callers' reusable functions into `once` ones.
- **A placeholder call builds an environment**, as the closure it means does, with only `_` to show it.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Omitted arguments, so that `clamp(5)` is a function | The first version of this draft. A forgotten argument is no longer always reported at the call, a new required parameter silently changes old calls, and a reader must know the arity to tell a call from a function. Rejected by the language owner (2026-12-27). |
| One marker for all the rest, `clamp(5, _..)` | A new parameter silently joins the open ones, it is easy to misread as `..`, and opening an earlier parameter needs keywords. It can be added later. |
| A marker on the call, `partial clamp(5)` | A new keyword that does not show which parameters are open. |
| A library function, `partial(clamp, (5,))` | No keywords and no defaults, and every arity needs RFC-0125. |
| Parameter groups, `fun clamp(x: i64)(lo: i64, hi: i64)` | Only new declarations benefit, the call `clamp(5)` is unmarked, and `x \|> f(a)` would need a second rule for them. |
| Haskell-style currying, where `fun(A, B): R` and `fun(A): fun(B): R` are one type | `Call<..Args, Ret>` would match one type in two ways. The inner function is `once`, `var` or reusable depending on `A`, so generic code would need computed qualifiers. The inner function also needs the captures of an outer one that `&self` only borrows. `\|x\| clamp(x, _, _)` converts where it is wanted. |
| Sections take every `_` inside them | See 3c. |
| Capturing the callee by borrow | `let h := g(a, _);` would tie `h` to `g`, so `h` could not be returned. Capturing by value matches `>->`. |
| Do nothing; write closures | Always available. This is the baseline. |

---

## Open questions

1. **Receivers.** `x.f(a, _)` captures `x` by the method's receiver mode, so a `&var self` method holds an exclusive loan
   with no `&var` written. Should methods with a borrowed receiver be allowed once anchors are checked, or should the borrow be written?
2. **Results that borrow from a `&var` argument.** For `fun slot(v: &var List<T>, i: i64) -> &var T`, `slot(&var xs, _)` must
   not give two live exclusive references. The closure rules should reject or limit this once anchors are checked;
   confirm it.
3. **Unqualified variant calls.** `Option::Some(_)` works as any constructor call. `Some(_)` is `T0002` today for any positional
   argument, so it needs `Some(value = _)`. Is that acceptable?

---

## Evidence

The closures that placeholder calls stand for were run on the interpreter at metel-core `bf77d73`:

| Case | Result |
|---|---|
| `Copy` arguments, fixed by position and keyword; called twice and copied | accepted |
| Defaults, `\|h\| conn(h, ..)`; swapped keywords; a constructor; an operand of `>->` next to a section's closure | accepted |
| Owned argument, called once | accepted |
| Owned argument, called twice | `T0019` |
| Owned argument, passed where a reusable `fun` is expected | `T0001` |
| `&var` argument, called twice | accepted as `var` |
| A non-`Copy` function value captured, then used | `T0019` |
| A `once fun` value captured, the result called twice | `T0027`, asks for `once` |
| Owned argument of an unbounded type parameter, returned as a reusable `fun` | `T0027`, asks for `once` |
| `clamp(_, 0, 3)`, `sub(b = _, a = 1)`, `(_ * 10)` | `T0003`, undefined name `_` |

Placeholders themselves have not been prototyped.

---

## Decision

**Outcome:** *(pending)*
