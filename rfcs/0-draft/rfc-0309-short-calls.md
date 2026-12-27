---
id: rfc-0309
title: "Short Calls"
date: '2026-12-27'
status: draft
bucket: undecided
---

> **Draft (2026-12-27).** Written after a discussion of how far Metel could go towards Haskell-style currying. Nothing
> here is accepted or implemented.

## Summary

A call that binds some of a function's parameters, but not all of the required ones, is a **short call**. Today it is an
arity error (`T0004`). This RFC makes it a function value over the parameters that are left:

```metel
fun clamp(x: i64, lo: i64, hi: i64) -> i64 { .. }

clamp(5, 0, 3)        // i64, as today
clamp(5)              // fun(i64, i64): i64
clamp(5)(0)(3)        // i64
clamp(lo = 0, hi = 3) // fun(i64): i64, over `x`
```

A short call means a closure that captures the written arguments, as a `>->` chain does. Whether it is `once`, `var` or
`Copy`, and which loans it holds, therefore follow from the closure rules and need no rules here. There is no new syntax and no
new type: `fun(A, B): R` and `fun(A): fun(B): R` stay different types (section 7).

No accepted program changes meaning, because every short call is an error today. The cost is that a forgotten argument is
no longer always reported at the call. Section 6 limits that cost, and it is the main thing to test before review.

---

## Motivation

1. **Fixing an argument takes a closure.** `|x| clamp(x, 0, 3)` names a parameter only to pass it on. When a captured
   argument is not `Copy`, the closure also needs a capture list, a qualifier, or both: `[a = conn] once |m| send(a, m)`.
2. **Metel already has what makes this safe.** In most languages, currying conflicts with default parameters and hides
   ownership. Here a call that uses defaults says so with `..` (RFC-0248), so a missing argument is never ambiguous.
   Keyword arguments (RFC-0223) can fix any parameter of a declared function, not only the first. The closure rules already
   decide how often a function that owns its arguments can be called.
3. **`>->` takes functions of one parameter after its first stage.** `parse >-> clamp(lo = 0, hi = 100) >-> show` reads as
   the chain it is.

---

## 1. When a call is short

Arguments bind first, by the rules of RFC-0223 and RFC-0248. A parameter is **required** when nothing binds it and it is
not a rest parameter. The call is then:

| Call | Result |
|---|---|
| No required parameter is left | An ordinary call, unchanged |
| It ends in `..`, and a parameter without a default is left | `T0004`, unchanged |
| It has too many arguments | `T0004`, unchanged |
| No argument is written between its parentheses, and a parameter is left | `T0004`, unchanged |
| At least one argument is written, there is no `..`, and a parameter is left | **A short call** |

- **1a. Defaults.** A parameter with a default is required when the call has no `..`. `connect("db", ..)` calls `connect`;
  `connect("db")` is a function over `port` and `tls`. A function that fixes one argument and uses the defaults for the rest
  is still written as a closure, `|host| connect(host, ..)`.
- **1b. Rest parameters (RFC-0247).** A rest parameter with no arguments is bound to the empty tuple, as in any call, so it is
  never what makes a call short, and the resulting function does not take it.
- **1c. The receiver** of a method call is not an argument written between the parentheses: `x.f()` with parameters left is
  `T0004`.
- **1d. Which calls.** Calls to free functions, associated functions, methods, aspect methods and native functions, and calls
  through a value with a known callable type. Struct and enum constructors are excluded: a missing field stays an error.
- **1e. Unknown arity.** If the callee's parameters are not known where the call is checked, the call fixes its arity
  at the arguments written, as today. It is never treated as short. If the arity is a row parameter (`dyn Call<Args, Ret>`), the call is
  checked as today.
- **1f. Row expansion (RFC-0256).** `f(..row)` supplies the whole argument list and is never short.

Free functions are not overloaded, so a call with fewer arguments cannot select another function.

## 2. What a short call means

**2a. Meaning.** A short call is one closure literal. Its captures are fresh names initialized by the callee, when the
callee is not a declared function, by the receiver, if there is one, and by the written arguments, in the order written.
Its parameters are the required parameters in declaration order. Its body makes the full call. A program cannot write the
fresh names.

```metel
clamp(5, hi = h())      // [a = 5, b = h()] |lo| clamp(a, lo, hi = b)
g(5)                    // [f = g, a = 5] |y| f(a, y)              g: fun(i64, i64): i64
list.insert(0)          // [r = &var list, a = 0] var |v| r.insert(a, v)
```

**2b. Conversion.** Each argument is checked against its parameter's type, and converted to it, where the short call is
written, exactly as in a full call. The converted value is captured.

**2c. Evaluation.** The callee, the receiver and the arguments are evaluated once each, when the short call is evaluated.
`f(next())` calls `next` once, however often the result is called. Nothing of the callee's body runs until the last required parameter
is bound.

**2d. The result is positional.** Its parameters have no names, as for any function value, so a keyword in a later call is
`T0041`: `clamp(5)(hi = 3)` is an error, `clamp(5, hi = 3)` is not.

**2e. Short calls repeat.** A call through the result can be short again: `clamp(5)(0)(3)` and `clamp(5)(0, 3)` both equal
`clamp(5, 0, 3)`. An implementation may make the full call directly when the intermediate functions cannot be observed.

**2f. Generics.** The result is one function, not a generic one, even in a `let`. Type parameters that neither the arguments, the expected
type nor later uses determine are `T0002`.

## 3. Ownership

These are consequences of 2a and the closure rules, not new rules.

| Written argument | The result |
|---|---|
| `Copy` value | reusable, and `Copy` if every capture is |
| Owned, not `Copy`, taken by value | `once` |
| `&T` | reusable, and holds the loan |
| `&var T` | `var`, not `Copy`, and holds the exclusive loan |

- **3a. The strictest capture decides.** One owned argument makes the result `once`, whatever the others are. The callee
  counts as a capture, so a short call of a `once fun` that is not `Copy` is `once`, and one of a `var fun` is at least `var`.
- **3b. The signature decides, not the callee's body.** `fun len_plus(s: String, n: i64)` may only read `s`, but it takes
  `s` by value, so `len_plus(name)` is `once`. A function meant to be fixed and reused takes `&String`.
- **3c. Generic code.** An argument whose type is an unbounded type parameter is not `Copy`, so the result is `once` for
  every instantiation (`spec.functions.closures.legality-17`). With `T: Copy` it is reusable. No qualifier is computed from
  a type argument.
- **3d. The callee moves.** A full call `g(a, b)` borrows `g`. A short call `g(a)` through a value captures `g`, as an
  operand of `>->` is captured: it is copied if it is `Copy` and moved otherwise. Named functions are `Copy`. The
  use-after-move diagnostic (`T0019`) says that the short call moved `g`.
- **3e. Linear arguments.** A captured linear value makes the result linear by the closure rules (RFC-0194).

A `once` result is never accepted where a reusable function is expected, as for any closure:

```metel
fun send(c: Conn, m: String) { .. }

msgs.each(send(conn));     // error: `send(conn)` is `once` because it owns `conn`
```

## 4. Pipelines and composition

**4a. `|>` is unchanged.** `x |> f(a)` inserts `x` as the first argument and is then checked as `f(x, a)`, so it is short
exactly when `f(x, a)` is. The input counts as a written argument. A pipeline never means `f(a)(x)`.

**4b. `>->` takes short calls as operands**, with no change to its rules, because an operand is any function value. Keywords
leave the parameter that carries the data open: `parse >-> clamp(lo = 0, hi = 100)`.

## 5. Effects

A short call has the effects of evaluating its callee, receiver and arguments. The effects of the callee's body belong to
the function it returns (RFC-0245). Contracts (RFC-0292) are checked at the full call.

## 6. Forgotten arguments

Today every missing argument is `T0004` at the call. These rules keep that wherever the compiler can tell that a function
was not wanted.

**6a. An unused short call is an error.** A short call whose value is dropped by an expression statement is `T0004`. Without
this rule, `save(file);` with a missing argument would compile and do nothing. `let _ := save(file);` is accepted.

**6b. A short call used as something else is an arity error.** Where the value of a short call must have a type that cannot be a callable,
the error is `T0004` at the call, not `T0001` at the use. It names the parameters that are left:

```text
[T0004] `connect` is missing `port` and `tls`; end the call with `..` to use their defaults
        without them this call is a `fun(i64, boolean): Conn`, but a `Conn` is expected here
```

The same holds for `?`, an operator, a field access or a method call on the result, and an unmet non-callable aspect bound.

**6c. An error reached through a binding points back.** In `let c := connect("db"); c.query(q);`, the error is
at `c.query`, with a note at `connect("db")` naming the missing parameters.

**6d. What is no longer caught at the call.** A short call is accepted silently where any type fits: an unannotated `let`,
an unbounded type parameter, an element of an inferred list. The mistake then shows up at a later use, or as an unused
binding. A new required parameter also changes existing calls into short ones, and some of those callers will see the error
away from the call.

## 7. What this does not do

**The two function types stay different.** `fun(A, B): R` and `fun(A): fun(B): R` do not convert to each other. A short call
makes the adapter short where one is wanted:

```metel
let nested := |x| clamp(x);          // fun(i64): fun(i64, i64): i64
let flat := |a, b| add_to(a)(b);     // fun(i64, i64): i64
```

Making them one type would need each of these, and this RFC proposes none:

1. **No argument rows.** `Call<..Args, Ret>` would match one type in two ways, so a bound over every arity
   (`call_twice<..Args, Ret>`) could not be inferred.
2. **A computed qualifier.** The inner function is `once`, `var` or reusable depending on `A`, so a generic `A` would need
   qualifiers that are computed or polymorphic.
3. **An owner for the outer function.** Calling through `&self` only borrows it, but the inner function needs its captures. That
   takes a result type that mentions the borrow of `self`, a `Copy` bound, or shared ownership of environments.
4. **A run-time arity check** in calls through function values.

**No placeholder.** A `_` argument, `clamp(_, 0, 3)`, is not proposed. Keywords cover declared functions. For a
function value, which has no parameter names, fixing a later parameter still takes a closure. RFC-0205's sections are
unaffected.

---

## Prior art

Read for this RFC, except Swift and Roc, which are cited from memory and to be checked in review.

- **Clean** has functions of fixed arity and calls an application with fewer arguments curried
  ([report 3.7.1](https://gitlab.com/clean-and-itasks/language-report/-/blob/ecd70a3/CleanRep.2.2_5.htm)). Applying a
  function to a unique argument gives an "essentially unique" function, which can never be treated as shared
  ([report 9.4.1](https://gitlab.com/clean-and-itasks/language-report/-/blob/ecd70a3/CleanRep.2.2_11.htm)). This is the
  `once` row of section 3. Clean handles generic code with attribute variables and inequalities; 3c avoids them.
- **OxCaml** limits the function returned by a partial application by the modes of the captured argument and of the original
  function ([`curry_mode`](https://github.com/oxcaml/oxcaml/blob/35b972c/typing/ctype.ml#L2177)), which is 3a. With a
  `local` argument, `a @ local -> b -> c` and `a @ local -> (b -> c)` are different types
  ([reference](https://github.com/oxcaml/oxcaml/blob/35b972c/jane/doc/extensions/_02-stack-allocation/reference.md#curried-functions)),
  though without modes they are equal. It checks `y |> f x` as `f x y`, as 4a does. Its documentation warns that making a
  parameter `local` breaks partial applications
  ([pitfalls](https://github.com/oxcaml/oxcaml/blob/35b972c/jane/doc/extensions/_02-stack-allocation/pitfalls.md)); see Costs.
- **Swift** removed curried declarations, `func f(a: Int)(b: Int)`, in Swift 3. **Roc** has no automatic currying, in part
  because of the errors that forgotten arguments give.

Both Clean and OxCaml have a garbage collector, so neither answers who owns the callee. Rule 3d is Metel's own.

---

## Interactions

- **RFC-0248 (implemented).** Amended: section 2, item 3 says that without `..` every fixed parameter must be bound, and
  `spec.functions.default-parameter-values.legality-3` makes a missing one `T0004`. RFC-0248 rejected implicit defaults so
  that a call shows when something is left to the declaration. That still holds: a short call never uses a default.
- **RFC-0223 (implemented).** Amended: `spec.functions.keyword-arguments.legality-1` requires every parameter to be bound.
- **RFC-0258 (composition).** The model for section 2. Its operands are captured by value in the same way.
- **RFC-0232, RFC-0240.** No change to callable types or their spelling.
- **RFC-0205 (hole sections, draft).** Independent. `(_ * 10)` covers operators, which a short call does not.
- **RFC-0125 (variadic generics, draft).** Its `curry` is needed only for functions generic over arity.
- **RFC-0293 (stage and supply, draft).** Its open question 5 asks whether fixing a written static parameter gives a function
  value directly. Under this RFC `get(.id)` is a short call, subject to 2f. Whether it needs an environment at all is left there.
- **RFC-0265 (callable defaults, draft).** A callable that promises defaults still needs `..` to use them, so 1a carries over.
- **RFC-0275 (closure environments).** A short call's environment type is that of the closure it means.
- **Anchors (metel-core#848).** The type of a result that holds a loan should show the loan's anchor. The current
  interpreter does not check this for closures: returning a closure that holds a reference to a local is accepted. Short
  calls would make that easy to write by accident, so an implementation should reject a short call that captures a
  reference, a borrowed receiver included, until anchors are checked. This is an order of implementation, not a rule of the language.

---

## Costs

- **Weaker arity checking.** See 6d. This is the main argument against the RFC.
- **A call no longer shows by itself that it runs the function.** A reader must know the arity: `save(file)` may be a call or a
  function. Metel otherwise prefers to mark such things, as `..` does.
- **Parameter ownership is more visible in an API.** Changing a parameter from `Copy` or `&T` to an owned type turns callers'
  reusable functions into `once` ones.
- **A short call builds an environment**, as the closure it means does, with no `|..|` to show it.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Do nothing; write closures | Always available, and it keeps arity checking intact. This is the baseline the RFC has to beat. |
| A placeholder, `clamp(_, 0, 3)` | Opt-in at each call, keeps `T0004` everywhere, and works on any position of a function value. It has one marker per open parameter and is not currying. **The best fallback** if section 6 proves too weak. |
| A trailing marker for "the rest stays open" | Keeps `T0004` and mirrors `..`, but needs a new token that is easy to confuse with `..`. |
| Parameter groups, `fun add(a: i64)(b: i64)` | Only new declarations benefit, and `x \|> f(a)` would need a second rule for them. Swift removed the same feature. |
| One type for `fun(A, B): R` and `fun(A): fun(B): R` | Section 7. |
| Implicit conversion between the two types | Can be added later. It would insert adapters that move or copy a function without a mark. |
| Short calls that borrow the callee | `let h := g(a);` would tie `h` to `g`, so `h` could not be returned. Capturing by value matches `>->`. |

---

## Open questions

1. **Are the errors good enough?** Section 6 is a claim until tested. Before review, a prototype should be run over the std and
   test corpus with one argument deleted from each call, and report how many mistakes are still found at the call, how many
   elsewhere, and how many not at all. If too many are missed, the placeholder is the better design.
2. **Should an unannotated `let` accept a short call?** Requiring an annotation there would catch most of 6d, at the cost of
   `let dec := sub(b = 1);`.
3. **Receivers.** `x.f(a)` captures `x` by the method's receiver mode, so a `&var self` method holds an exclusive loan
   with no `&var` written. Should short method calls be allowed from the start, or only once anchors are checked?
4. **Defaults left open.** Should `connect("db")` be an error when every missing parameter has a default? A forgotten `..` is then
   caught at the call, but whether a call may be short depends on the defaults of the callee.
5. **Results that borrow from a `&var` argument.** For `fun slot(v: &var List<T>, i: i64) -> &var T`, `slot(&var xs)` must not
   give two live exclusive references. The closure rules should reject or limit this once anchors are checked; confirm it.
6. **Pipelines.** Should a short stage be an error, since `x |> f()` with a parameter missing is more often a mistake than a
   function meant as the pipeline's value?

---

## Evidence

The closures that short calls stand for were run on the interpreter at metel-core `bf77d73`:

| Case | Result |
|---|---|
| `Copy` arguments, fixed by position and keyword; called twice and copied | accepted |
| Owned argument, called once | accepted |
| Owned argument, called twice | `T0019` |
| Owned argument, passed where a reusable `fun` is expected | `T0001` |
| `&var` argument, called twice | accepted as `var` |
| A non-`Copy` function value captured, then used | `T0019` |
| A `once fun` value captured, the result called twice | `T0027`, asks for `once` |
| Owned argument of an unbounded type parameter, returned as a reusable `fun` | `T0027`, asks for `once` |
| `clamp(5)`, `clamp(5, hi = 3)` | `T0004`; the second names the unbound `lo` |

Short calls themselves have not been prototyped.

---

## Decision

**Outcome:** *(pending)*
