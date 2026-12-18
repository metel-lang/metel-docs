---
id: rfc-0295
title: "Option Parameters"
date: '2026-12-16'
status: draft
bucket: core
---

> **Open proposal (language owner, 2026-12-16).** Kept as a draft. Attributes no longer motivate it: an
> attribute application is a form of its own in which unwritten parameters take their defaults (RFC-0095 section 1).
> What remains is the case for ordinary functions.

## Summary

A parameter marked `named` is passed only by name. With a default it is an **option**, and a call that does not write
it uses the default without RFC-0248's `..`; without one it is required, as Python's keyword-only parameters are. One option is written `named x: T := d`; two or more are grouped,
`named { a: A := .., b: B := .. }`.

```metel
fun connect(host: String, named { port: i64 := 5432, tls: boolean := true }) -> Conn { .. }

connect("db")                          // port = 5432, tls = true
connect("db", port = 6000)             // an option is written by name
connect("db", 6000)                    // error: `port` is an option; write `port = 6000`

pub attribute deprecated<I: meta::Named>(self: I, note: String, named since: Option<String> := None);
@deprecated("use origin")              // since = None
@deprecated("use origin", since = Some(value = "0.18"))
```

Parameters without `named` keep RFC-0248's rules unchanged: a defaulted parameter is used only through a final `..`.

---

## Motivation

1. **Some parameters are data, some are settings.** RFC-0248 requires `..` at the call to use a default, so that a call
   shows which arguments come from the declaration. For data that is the right trade. For a setting that almost every
   caller leaves alone, it puts `..` on almost every call: `connect("db", ..)`.
2. **Attributes are mostly settings.** RFC-0095's attributes are comptime functions called by ordinary rules. Under
   RFC-0248, `@deprecated("use origin")` is an error and must be written `@deprecated("use origin", ..)`, and `@must_use`
   with an optional note must be written `@must_use(..)`. Exempting attribute position from RFC-0248 would make one
   function bind its arguments differently in two places (adversarial review of RFC-0095, finding 14, 2026-12-16).
   *(Superseded 2026-12-16: an attribute is applied only in attribute position, so a separate attribute form that
   implies defaults gives each function one spelling; RFC-0095 section 1 adopts it.)*
3. **The declaration's author knows which parameters are settings.** Letting the declaration say so solves both cases
   with one rule, for every call.

RFC-0248 rejected "implicit defaults" because a call would hide which arguments come from the declaration. This RFC keeps
that rule for every parameter not marked `named`. For an option, the author has declared that leaving it out is the normal
call, and options are keyword-only, so leaving one out never changes how the remaining arguments bind.

---

## Proposal

### 1. Declaring options

A parameter preceded by `named` is an option. Two or more options are written as one braced group:

```metel
fun pad(s: String, named fill: String := " ") -> String
fun connect(
    host: String,
    named {
        port: i64 := 5432,
        tls: boolean := true,
    },
) -> Conn
```

1. **One spelling per declaration.** A single option is `named x: T := d`; two or more are `named { .. }`. A braced group
   of one is an error with a fix-it to the unbraced form, and a second `named` in one declaration is an error pointing at
   the first; its fix-it merges them into one group.
2. **An option has a default in the declaring signature** (RFC-0248 section 1, written with `:=`): a function's, or
   an aspect method's in the aspect. **A `named` parameter without a default is required:** every direct call writes it
   by name, and once packed it is a fixed positional slot like an option. Python's rule, with no `required` keyword
   (Dart's) (language owner, 2026-12-17).
3. **Options come after the written parameters**, and before a rest parameter (RFC-0247) and context parameters
   (RFC-0113), if any.
4. **Where.** Declarations of functions, methods, associated functions, aspect methods and comptime functions: the
   places RFC-0248 allows defaults. `self` is never an option. Function types and closures have no defaults, so no
   options. For an aspect method, the aspect declares the options and their defaults, and an implementation repeats them
   with `named`, the same names, types and order, and no defaults, as RFC-0248 rules for defaults; a mismatch is an
   error naming the aspect's declaration. The impl form is `named x: T` or `named { a: T, b: U }` without `:=`, allowed
   only in an implementation of an aspect method. *(Adversarial review, 2026-12-16; this settles the former open
   question on options in an aspect implementation.)*
5. **`named` is a contextual keyword**, special only at the start of a parameter followed by a name or `{`; it stays an
   ordinary identifier elsewhere.

### 2. Calling

1. **An option is written by name only**: `connect("db", port = 6000)`. A positional argument never binds an option.
2. **An option not written takes its default**, with no `..`. A final `..` remains for non-option parameters with
   defaults and for a rest default (RFC-0248 sections 2 and 5); it never needs to cover options.
3. **Evaluation.** Defaults of unwritten options are evaluated as RFC-0248 section 3 evaluates requested defaults: after
   the explicit arguments, in declaration order.
4. **Through function values.** As for RFC-0248's defaults and RFC-0223's keyword arguments, options exist only in a
   direct call to a named declaration, or a call through a value of its own type (RFC-0275), which is the same call. A function packed into a written function type takes every parameter, options
   included, positionally in declaration order.
   - **With a variadic rest.** Once packed, an option is a fixed positional parameter in RFC-0247 section 4's sense, so
     the rest row takes only the positions after every fixed parameter and option. In a direct call an option is
     supplied only by name, so positional arguments never reach it, and a final `..` closes the rest with RFC-0248
     section 5's rest default. *(Adversarial review, 2026-12-16.)*

     ```metel
     fun f<..R>(named mode: i64 := 0, ..xs: .{ R }) { .. }
     f(1, 2)                          // mode = 0, xs = .{ 1, 2 }
     f(1, mode = 3)                   // mode = 3, xs = .{ 1 }
     let g: fun(i64): () := f;
     g(7)                             // mode = 7, xs = .{}
     let h: fun(i64, String): () := f;
     h(7, "x")                        // mode = 7, xs = .{ "x" }
     ```
   - **Packed slots** are, in order: the fixed positional parameters, the options in declaration order, then the rest's
     positions. **Keyword-only parameters after a rest** (RFC-0247 section 1) are never slots: packing binds each to
     its default, and one without a default makes packing an error suggesting a closure, as RFC-0247 section 4 says.
     So `fun f<..R>(named mode: i64 := 0, ..xs: .{ R }, suffix: i64 := 1)` packed into `fun(i64, i64): ()` gives
     `mode`, then `xs = .{ _ }`, with `suffix = 1`. Python's parameters after `*args` are keyword-only for the same
     reason. *(Adversarial review, 2026-12-17.)*
5. **Attributes** *(no longer needed, RFC-0095 section 1)* would follow the same rules: `@deprecated("x")`, `@deprecated("x", since = Some(value = "0.18"))`, `@must_use`.

### 3. A family of supply modifiers

RFC-0293 classifies a parameter by supply. `named` is a modifier on the written supply: written by name, with a fallback
to the default. RFC-0113's `context` is the resolved supply: found in scope, or written explicitly. Both are omittable
and passed by name when written, so the same form fits both, and this RFC proposes it for RFC-0113's review:

```metel
fun run(job: Job, named retries: u8 := 3, context { log: Logger, alloc: Heap })
```

A parameter has one supply, so `named` and `context` never apply to the same parameter.

What this would change in RFC-0113, for its review: its declaration form, a `context(alloc: Heap)` clause before the
function, would move into the parameter list (`context alloc: Heap` or `context { .. }`), after any options (rule 3).
Its call-site override, `make_user(context alloc = other_heap, "Ada")`, stays as it is. *(Adversarial review,
2026-12-16.)*

---

## In Metel-Core

None. Options are resolved at the call: elaboration fills every unwritten option with its default, as RFC-0248's `..`
does, and Core sees a call with every argument bound. Keyword-only binding is a rule of the surface call. No formal sketch
is needed.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Attribute position implies `..` (RFC-0095 finding 14, option A) | Adopted for attributes by RFC-0095 (2026-12-16) as a separate attribute form: attributes are applied only in that position, so no function binds two ways. Ordinary functions get nothing from it, which is what this RFC still addresses. |
| Implicit defaults everywhere (revise RFC-0248) | Reverses RFC-0248's decision for data parameters; positional calls could change meaning when a defaulted parameter is inserted. |
| A bare `..` separator in the declaration | A fourth meaning for `..` in parameter lists, next to `..rest`, `<..R>` and the call-site marker. |
| A `;` separator (Julia) | `,` and `;` are hard to tell apart. |
| Unlabelled braces (Dart) | The group says nothing about what it is; `named { .. }` labels it and extends to `context { .. }`. |
| A distinct default token (`?=`) | Nearly identical to `:=`, with a different calling rule. |
| An `@option` attribute | A calling rule decided by an attribute in std; attributes do not change behaviour except where the spec says so (RFC-0095 section 9). |
| `Option<T>` parameters may be omitted | `Option` would gain a calling-convention meaning, and other defaults are not covered. |
| Grouping always optional (`named (a)` and `named a` interchangeable) | Two spellings of one declaration, which RFC-0293 removed for static parameters. |

---

## Prior art

- **Dart**: named parameters in braces, optional with defaults; `required` for mandatory ones.
- **Python**: keyword-only parameters after `*`, with defaults omitted silently.
- **Kotlin, Swift, C#**: defaulted parameters omitted at the call; named arguments.
- **Julia**: keyword arguments after `;`.
- **Rust**: no defaults; `..Default::default()` in struct literals, the model for RFC-0248's `..`.

---

## Interactions

- **RFC-0248.** Unchanged for parameters without `named`; options are a second kind of defaulted parameter.
- **RFC-0223.** Keyword arguments bind options; options are never positional.
- **RFC-0247.** Options come before a rest parameter.
- **RFC-0113.** Proposed: `context` takes the same one-or-group form (section 3).
- **RFC-0293.** `named` refines the written supply; `context` is the resolved supply.
- **RFC-0095.** Attributes imply their defaults by their own form (section 1 there) and do not need options.

---

## Open questions

1. ~~Required keyword-only parameters.~~ `named x: T` without a default is required (section 1, rule 2) (language owner, 2026-12-17).

---

## Decision

**Outcome:** *(pending)*
