---
id: rfc-0275
title: "Closure Environments"
date: '2026-12-04'
status: draft
bucket: core
---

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

Each closure literal introduces one environment type, per instantiation of the generic function around it. Two literals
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
linear when a capture is linear, and it then has to be declared `linear` (RFC-0194). It is destroyed as its fields are.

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

Proposed: A for branches and array elements. A `var` that receives different closures needs an annotation, because its type
is fixed before the second closure is seen. The cost is an error for reassignments that work today, with the fix in the
message.

## 5. Named environments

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
- **Inference (RFC-0262).** A literal may leave out its qualifiers when its type is expected. With an environment type the
  callable aspects follow from the body, so there is less to leave out.
- **Recursive closures (RFC-0198).** `let rec` names the closure in its own body. The environment must not contain itself,
  so the body refers to the environment it was called with.
- **The compiler.** Closure conversion becomes the construction of a struct. The contracts that the move check keeps for
  captures become ordinary types of fields.

---

## Tests for the design

1. A closure that captures a `String` by value is cloned through `Clone`.
2. A closure that captures an `&var` is not `Copy`.
3. A generic function called with two closures is compiled for each of them.
4. The three examples of section 4.
5. A closure that returns a closure, and a closure that captures a closure.
6. A linear capture: the closure must be called, also after it is packed.

## Interactions

- **RFC-0274** gives packing. This RFC can be written without it, with RFC-0232's coercion to an aspect object.
- **RFC-0161, RFC-0232.** The callable aspects and the written types.
- **RFC-0197** (generic closures). One environment type with a generic `Call` implementation.
- **RFC-0238.** Derivation over fields.
- **RFC-0003.** `Send` for closures that start a fiber.

## Alternatives considered

1. **Keep rule 4 and add facts to the written type**, such as `clone fun(A): B`. Each fact needs a keyword, and generic code
   still loses the concrete type.
2. **Show the captures in the type**, as a record. Two closures with the same captures would have the same type and
   different bodies, so the type could not select the body.

## Open questions

1. Which option of section 4?
2. Is `let f := literal` the environment, as section 3 says? Every later use then depends on the rules of section 4.
3. Which library aspects does an environment get without being asked? Every derivable one is convenient. A list that the
   aspect opts into is more predictable.
4. How is the type of a closure shown in an error message? A number or a source position is precise, and the written
   function type is easier to read.
5. The syntax of section 5, how it separates the parameters of construction from those of the call, and whether the single
   declaration is worth having.
6. Does a named environment need written generic parameters and origins, and can a module add implementations to it?

## Decision

**Outcome:** *(pending)*
