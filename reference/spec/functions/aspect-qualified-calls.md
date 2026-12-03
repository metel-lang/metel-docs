---
sidebar_position: 8.5
---

# Aspect-qualified calls

> **Planned for v0.17.0 (RFC-0259).** A call can name the instantiated aspect that supplies its method. Today a receiver with several impls of one aspect has no way to choose, short of a helper function with a bound.

A type can implement one aspect at several type arguments, such as `Conv<i64>` and `Conv<String>`. A call through
a bound that names the arguments selects one, but a direct call on a receiver with both impls has no unique target
and is [`T0013`](../declarations/aspects/function-parameter-bounds.md#spec.declarations.aspects.aspect-bounds-on-function-type-parameters.legality-18).
A qualified call writes the receiver first, then the aspect path and the method, and selects the instance:

<!-- doc-example: skip reason="pending -- qualified calls are not implemented" -->
```metel
let n := item.Conv<i64>::conv();
let s := item.Conv<String>::conv();
counter.Increment::inc();
item.conversions::Conv<i64>::conv();   // a module-qualified aspect path
```

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.functions.aspect-qualified-calls.legality-1}

A qualified call `receiver.Aspect<Args>::method(arguments)` applies the qualifier to that call only. The receiver is
passed as in an ordinary dot call, with the same implicit borrowing and moves. The qualifier is an aspect name in
scope or a module-qualified path, resolved in the caller's scope under the ordinary path and visibility rules; an
imported name or alias and a module path select the same aspect when they resolve to one declaration. In
`item.conversions::Conv<String>::conv().trim()` the qualifier applies to `conv()` only.

> **Planned for v0.17.0 (RFC-0259).** The qualified call form.

##### Legality Rule {#spec.functions.aspect-qualified-calls.legality-2}

For a concrete receiver, the call selects the implementation of the named instantiated aspect under the ordinary
coherence and visibility rules, and it is an error when the type has none. For a generic receiver, the current bounds
must entail that aspect instance, so a parameter with both `Conv<i64>` and `Conv<String>` bounds can select either.
The qualifier selects only the named aspect and its method, including a default method the aspect supplies. An
unqualified call with several applicable impls remains `T0013`.

> **Planned for v0.17.0 (RFC-0259).** Selection by the named aspect instance.

##### Legality Rule {#spec.functions.aspect-qualified-calls.legality-3}

The selected method keeps its declared receiver access and its ordinary ownership, argument-binding and effect
rules. The qualifier cannot supply an implementation that ordinary accessibility, an unmet bound or an invalid
receiver excludes. The expected result type checks the selected call as usual; the qualifier alone decides the aspect
identity.

> **Planned for v0.17.0 (RFC-0259).** A qualified call is an ordinary call to one impl.

##### Legality Rule {#spec.functions.aspect-qualified-calls.legality-4}

A qualified call on an owned or borrowed aspect object uses the object's retained evidence directly. The named
aspect instance and the method must be present in that evidence, including the evidence for required super-aspects.
Naming an aspect that the hidden concrete type implements does not make it available through the object, and a method
excluded from the erased interface stays unavailable. For `value: &dyn Conv<i64>`, `value.Conv<i64>::conv()` is
accepted and `value.Conv<String>::conv()` is rejected.

> **Planned for v0.17.0 (RFC-0259).** Qualified calls on erased receivers.

</details>
