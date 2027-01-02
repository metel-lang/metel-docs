---
id: rfc-0264
title: "Named Closure Environments"
date: '2026-12-02'
status: superseded
bucket: undecided
updated: '2026-12-04'
superseded_by: rfc-0275
---

> **Status — superseded (2026-12-04).** Merged into RFC-0275 section 5, which also covers the question held here.

## Summary

Let a closure declaration introduce a concrete environment type with a name.
Combine that declaration with a named opaque type from RFC-0252 when an API
needs a public callable type and a private representation. Consider a single
`opaque closure` declaration as shorthand for that combination. The examples
use candidate syntax.

## 1. Named closure declarations

```metel
closure AdderEnv(offset: i64) |x: i64| -> i64 {
    x + offset
}

let a := AdderEnv(10);
let b := AdderEnv(20);
```

The declaration introduces one environment type per instantiation and a
constructor whose parameters initialize its captures. The pipe parameters
belong to calls of the resulting value. Construction evaluates the capture
arguments using ordinary call rules. Invoking the result executes the body.
The body sees the declared captures and follows the ordinary closure rules
for access and consumption. An enclosing local must be supplied through a
capture parameter.

The environment's fields are private implementation details. The name
can appear in annotations, aggregates and generic arguments. The compiler
supplies callable and ownership evidence using RFC-0232 and the ordinary
capture rules. For example, an owned copyable integer capture can be copied
when the callable promises `Copy`. A shared reference capture preserves its
origin and lifetime. A linear capture preserves its consumption obligation.

## 2. Two declarations

```metel
closure AdderEnv(offset: i64) |x: i64| -> i64 {
    x + offset
}

pub type Adder := opaque AdderEnv
    with Callable<.{ .0: i64 }, i64> + CallMany + CallShared;

pub fun make_adder(offset: i64) -> Adder {
    AdderEnv(offset)
}
```

`AdderEnv` names the concrete callable inside the module. `Adder` is the public
opaque type. Callers can store it and use its published callable guarantees.
They obtain values through the factory and cannot project captures through
`Adder` or infer unpublished aspects from them. The factory can validate
arguments or change the hidden representation while preserving the published
contract.

The example assumes RFC-0252 permits direct use of the representation in the
defining module. If it requires explicit wrapping, the factory uses that
operation. RFC-0252 owns this choice, including the rules for coherence,
representation changes and ownership across the opaque boundary.

## 3. Single declaration

```metel
pub opaque closure Adder(offset: i64) |x: i64| -> i64
    with CallMany + CallShared
{
    x + offset
}
```

This form introduces a public opaque type and a private generated
environment together. The call signature supplies the `Callable` instance.
The explicit marker list states the additional guarantees clients receive.
The compiler checks those guarantees against the environment just as it
would in the two-declaration form.

The first version should default to module-private construction, so a
public factory can control initialization. An explicit public constructor
is an alternative. It would make the capture initializer parameters part of
the public API, even though the capture layout stays private. Under private
construction, a factory can use `Adder(offset)` inside the defining module.
Its result has the same public type and capabilities as in section 2.

## 4. Interactions and scope

- RFC-0232 owns the callable evidence and capture-derived capabilities.
  RFC-0262 owns inference for closure literals, and RFC-0273 owns capture initializers.
- RFC-0252 owns named opaque identity and visibility. Borrowable projections
  and disjointness contracts are independent of this proposal.
- RFC-0037 covers opaque returns when callers can use an inferred result
  type. This RFC lets another declaration name the type explicitly.
- A struct with a `Callable` impl remains the baseline when callers need
  visible fields or custom representation. A `typeof` alias for an existing
  anonymous literal is a separate way to name a type locally.
- A named environment still has one representation per instantiation. A factory
  returning one of several distinct environments needs a common representation
  or an erased callable.

## Open questions

1. Settle the syntax of named closures and how it distinguishes construction
   parameters from call parameters and capture initializers.
2. Decide whether the single declaration ships alongside the two-declaration
   form or follows after its desugaring is specified.
3. Choose how an opaque closure exposes a constructor and which constructor
   parameters become part of its public API.
4. Decide how generic parameters, lifetime information, and any allowed
   additional impls are written. Apply RFC-0252's visibility and coherence
   rules to the opaque forms.

## Question held for this RFC

A closure literal has its written function type (RFC-0232 rule 4). A type distinct for each literal needs a rule for
the common type of reassignments and branches that keeps `Copy` when every incoming value has it (GAP-FUNCTIONS-012).

---

## Decision

**Outcome:** *(pending)*
