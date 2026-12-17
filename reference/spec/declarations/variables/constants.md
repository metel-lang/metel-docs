---
sidebar_position: 5
---

# Constants

A module-level `let` declares a constant: a named value computed when the program is compiled,
usable anywhere a compile-time value is, as an array length or an attribute argument.

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

<!-- doc-example: skip reason="module-level constants are not yet computed at compile time" -->
```metel
copy struct Point { x: i64, y: i64 }

let WIDTH: u64 := 4;
let ORIGIN: Point := Point(x = 0, y = 0);
let TEXT: String := "a constant";

fun row(cells: [u8; 2 * WIDTH]) -> u64 { 2 * WIDTH }

fun main() { println(ORIGIN.x); }
```

## Declaring a Constant

[A constant's type is written](#spec.declarations.variables.constants.legality-1), so checking one constant never needs another's
initializer, and [a constant is visible throughout its module](#spec.declarations.variables.constants.legality-2), before its
declaration too, as a function is. A constant is immutable: assigning to it, or taking `&var` of it or
of a part of it, is rejected as for any `let` ([Immutable Bindings](index.md#immutable-bindings)).
`pub let` exports it ([Visibility](../../modules/visibility.md)).

Because constants are visible in any order, a bare variant written before a constant of the same
name names the constant: `let FIRST: Mode := Red;` above `let Red: Mode := Mode::Blue;` reads the
constant. Writing the variant qualified, `Mode::Red`, keeps its meaning.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.declarations.variables.constants.legality-1}

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

A module-level `let` declares a constant. Its type annotation is required; a module-level `let`
without one is rejected with `T0002`.

<!-- rfc.py:last_reviewed 203b78831b751987789f7620cd188e542b160573 -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0297](../../../../rfcs/3-integrated/rfc-0297-module-level-declarations.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAyIiwiY29sIjpudWxsLCJjb250YWlucyI6Im5vdCBkZXRlcm1pbmVkIGJ5IGl0cyBpbml0aWFsaXplciIsImxpbmUiOm51bGwsInN0YXR1cyI6InR5cGVjaGVja19lcnJvciJ9LCJmaWxlcyI6W3sibmFtZSI6InYwXzE1XzBfbmVnX3RvcF9sZXZlbF9jbG9zdXJlX3VuZGV0ZXJtaW5lZF9ieV9pbml0aWFsaXplci5tdGwiLCJzb3VyY2UiOiIvLyBBIG1vZHVsZS1sZXZlbCBgbGV0YCBkZWNsYXJlcyBhIGNvbnN0YW50IGFuZCBuZWVkcyBhIHdyaXR0ZW4gdHlwZTsgYSBjbG9zdXJlIGlzIG5vdCBhIGNvbnN0YW50IGVpdGhlclxuLy8gKGNsb3N1cmVzLmxlZ2FsaXR5LTM3KS4gQmVmb3JlIGNvbnN0YW50cywgbWV0ZWwtY29yZSMxNzE4IHJlcXVpcmVkIGEgdG9wLWxldmVsIGNsb3N1cmUgdG8gYmUgZGV0ZXJtaW5lZCBieSBpdHMgaW5pdGlhbGl6ZXIuXG5sZXQgaWQgOj0gfHh8IHsgeCB9O1xuXG5mdW4gbWFpbigpIHsgYXNzZXJ0KGlkKDEpID09IDEpOyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9jbG9zdXJlcy92MF8xNV8wX25lZ190b3BfbGV2ZWxfY2xvc3VyZV91bmRldGVybWluZWRfYnlfaW5pdGlhbGl6ZXIubXRsIiwibmFtZSI6InYwXzE1XzBfbmVnX3RvcF9sZXZlbF9jbG9zdXJlX3VuZGV0ZXJtaW5lZF9ieV9pbml0aWFsaXplci5tdGwifQ=="></details>
<details class="rigor-fixtures-toggle" open>
<summary>Not run yet (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6IlQwMDAyIiwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoidHlwZWNoZWNrX2Vycm9yIn0sImZpbGVzIjpbeyJuYW1lIjoibmVnX21vZHVsZV9sZXZlbF9sZXRfd2l0aG91dF9hX3R5cGVfaXNfdDAwMDIubXRsIiwic291cmNlIjoiLy8gQSBtb2R1bGUtbGV2ZWwgYGxldGAgZGVjbGFyZXMgYSBjb25zdGFudCBhbmQgbmVlZHMgYSB3cml0dGVuIHR5cGUsIGBwdWJgIG9yIG5vdDtcbi8vIGJlZm9yZSBjb25zdGFudHMsIG1ldGVsLWNvcmUjMTcxMyByZWplY3RlZCBgcHViYCBoZXJlIGluc3RlYWQuXG5wdWIgbGV0IGYgOj0gfHg6IGk2NHwgeDtcbmZ1biBtYWluKCkgeyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL2V2YWx1YXRvci9mdW5jdGlvbnMvbmVnX21vZHVsZV9sZXZlbF9sZXRfd2l0aG91dF9hX3R5cGVfaXNfdDAwMDIubXRsIiwibmFtZSI6Im5lZ19tb2R1bGVfbGV2ZWxfbGV0X3dpdGhvdXRfYV90eXBlX2lzX3QwMDAyLm10bCJ9"></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGNvbmZpZzo6TElNSVQ7XG5cbmZ1biBtYWluKCkge1xuICAgIGFzc2VydChMSU1JVCA9PSA0Mik7XG59XG4ifSx7Im5hbWUiOiJjb25maWcubXRsIiwic291cmNlIjoicHViIGxldCBMSU1JVDogaTY0IDo9IDQwICsgMjtcbiJ9XSwiaHJlZiI6Imh0dHBzOi8vZ2l0aHViLmNvbS9tZXRlbC1sYW5nL21ldGVsLWNvcmUvYmxvYi92MC4xNy4wL21ldGVsLWludGVycHJldGVyL3Rlc3RzL2ludGVncmF0aW9uL3NvdXJjZXMvbW9kdWxlX3NlbWFudGljcy9hX3B1YmxpY19jb25zdGFudF9pc19pbXBvcnRlZCIsIm5hbWUiOiJhX3B1YmxpY19jb25zdGFudF9pc19pbXBvcnRlZCJ9"></details>
</details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.declarations.variables.constants.legality-2}

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

A constant is in scope throughout its module, before its declaration included. Within the module it
takes precedence over a bare variant of the same name.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="The current interpreter scopes module-level let sequentially." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: The current interpreter scopes module-level let sequentially._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Evaluating a Constant

[A constant's initializer is evaluated when the program is
compiled](#spec.declarations.variables.constants.dynamics-1), by the ordinary dynamic semantics, on values the compiler
holds. Short-circuiting applies, so `false && Y` does not evaluate `Y`, and float arithmetic
follows IEEE 754, so `1.0 / 0.0` is infinity. [What would panic at run
time](#spec.declarations.variables.constants.legality-4), an integer overflow or a division or remainder by zero, is an
error at the constant instead.

[The initializer may perform only these operations](#spec.declarations.variables.constants.legality-3):

- produce a literal;
- apply an operator to primitive scalars, the integer, float, `boolean` and `char` types: the
  arithmetic, bitwise, comparison and logical operators and unary `-` and `!`;
- read a constant;
- construct a struct, an enum variant, a tuple, a record or an array, repeat arrays included.

[Anything else is rejected at the constant with `T0055`](#spec.declarations.variables.constants.legality-3): a call, which includes an `as` conversion, an
interpolated string and an operator on a type that is not a primitive scalar; a coercion to a view
such as `[T]`; and a drop that would run a `Deinit`, such as `[S(x = 0); 0]` where `S` has one. Values
the compiler holds run no host code when they end, so `["x"; 0]` is a constant. A variant written by its short name (`None`)
resolves through the declared type.

[Computing constants on demand, in any order, gives the same results](#spec.declarations.variables.constants.dynamics-1), and [a constant that depends on
itself](../../modules/module-graph.md#checking-order) is an error.

<details>
<summary>Formal rules</summary>

##### Dynamic Semantics {#spec.declarations.variables.constants.dynamics-1}

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

A constant's initializer is evaluated during compilation by the dynamic semantics of its
expressions, typed against the declared type. The result does not depend on the order in which
constants are evaluated.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="Module-level constants are not yet computed at compile time." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: Module-level constants are not yet computed at compile time._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.declarations.variables.constants.legality-3}

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

A constant's initializer may perform only literals, the operators on primitive scalar types (the
integer, float, `boolean` and `char` types; arithmetic, bitwise, comparison and logical operators,
unary `-` and `!`), reads of constants, and construction of structs, enum variants, tuples, records and
arrays. Any other operation it performs, a call, an `as` conversion, an interpolated string, an operator
on another type, a coercion to a view or a drop that runs a `Deinit`, is rejected with `T0055`. The
restriction applies to the operations evaluation performs, not to the syntax written.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="Module-level constants are not yet computed at compile time." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: Module-level constants are not yet computed at compile time._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.declarations.variables.constants.legality-4}

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

An evaluation of a constant that would raise `R0007` at run time, an integer overflow or an integer
division or remainder by zero, is rejected at the constant with `T0056`.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="Module-level constants are not yet computed at compile time." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: Module-level constants are not yet computed at compile time._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Using a Constant

[A constant is known at compile time](#spec.declarations.variables.constants.legality-5), so it serves as an array length or
repeat count (`[u8; 2 * WIDTH]`) and as an attribute argument. A constant is a value, not a place:
[each use is a fresh copy of it](#spec.declarations.variables.constants.dynamics-2), and its address is not observable.

[In code that runs at run time, a constant is usable only if its type is `Copy` and holds no view or
reference](#spec.declarations.variables.constants.legality-6): such a value is copied bit for bit at each use. A constant of
another type, such as `String`, is computed and read by other constants and by attribute arguments,
but using it in a function body is rejected with `T0057`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.declarations.variables.constants.legality-5}

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

A reference to a constant is a compile-time value: it may appear in an array length, a repeat count
or an attribute argument.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="Module-level constants are not yet computed at compile time." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: Module-level constants are not yet computed at compile time._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.declarations.variables.constants.legality-6}

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

A use of a constant in code evaluated at run time is rejected with `T0057` unless the constant's
type is `Copy` and contains no view (`[T]`) and no reference.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="Module-level constants are not yet computed at compile time." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: Module-level constants are not yet computed at compile time._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.declarations.variables.constants.dynamics-2}

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

Each use of a constant in run-time code produces a bit copy of its value. Borrowing a constant
(`&C`) borrows a value no code can mutate; its address is not observable.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="Module-level constants are not yet computed at compile time." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: Module-level constants are not yet computed at compile time._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
