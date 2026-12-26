---
sidebar_position: 6
---

# The Module Graph

## Circular Imports

[Imports may form cycles](#spec.modules.circular-imports.legality-1): an `import` or `export` may
name a module that, directly or through others, imports the current one, and a `root::` or `super::`
path may name an item of a module that depends on the current one. Every name exists before any is
resolved, so the order of modules does not matter. What may not form a cycle is evaluation
([Checking Order](#checking-order)).

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.modules.circular-imports.legality-1}

> **Pending** metel-core#2567 the current interpreter rejects a circular module graph at load time.

An `import`, an `export` or a qualified path may name a module that depends on the current one,
directly or through others. The module graph may contain cycles.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2567" reason="The current interpreter still rejects import cycles; the fixture is skipped as pending." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0294](../../../rfcs/3-integrated/rfc-0294-cyclic-imports-acyclic-evaluation.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2567: The current interpreter still rejects import cycles; the fixture is skipped as pending._</span>
<!-- rfc.py:exemption:rendered:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Not run yet</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGE6OlRoaW5nO1xuaW1wb3J0IGI6OndyYXA7XG5cbmZ1biBtYWluKCkge1xuICAgIGxldCB0OiBUaGluZyA6PSB3cmFwKDMpO1xuICAgIGFzc2VydCh0Lm90aGVyLnggPT0gMyk7XG59XG4ifSx7Im5hbWUiOiJhLm10bCIsInNvdXJjZSI6Ii8vIGEgaW1wb3J0cyBiIGFuZCBiIGltcG9ydHMgYTogdGhlIGN5Y2xlIGlzIGxlZ2FsLCBldmVyeSBuYW1lIGV4aXN0cyBiZWZvcmUgYW55IGlzIHJlc29sdmVkLlxuaW1wb3J0IGI6Ok90aGVyO1xuXG5wdWIgc3RydWN0IFRoaW5nIHsgb3RoZXI6IE90aGVyIH1cbiJ9LHsibmFtZSI6ImIubXRsIiwic291cmNlIjoiaW1wb3J0IGE6OlRoaW5nO1xuXG5wdWIgc3RydWN0IE90aGVyIHsgeDogaTY0IH1cblxucHViIGZ1biB3cmFwKHg6IGk2NCkgLT4gVGhpbmcgeyBUaGluZyhvdGhlciA9IE90aGVyKHggPSB4KSkgfVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9tb2R1bGVfbG9hZGluZy9hX2NpcmN1bGFyX21vZHVsZV9ncmFwaF9sb2FkcyIsIm5hbWUiOiJhX2NpcmN1bGFyX21vZHVsZV9ncmFwaF9sb2FkcyJ9"></details>
<!-- rfc.py:fixtures:end -->

</details>

## Module Graph Loading

The module graph is [built from both `import` and `export` declarations](#spec.modules.module-graph-loading.legality-2) — a re-export
needs its target module loaded exactly as much as an ordinary import does, since a
name that resolves nowhere can't be re-exported:

1. The root file is parsed.
2. All `import` and `export` declarations are collected; each is resolved to a file
   path via the `::` → `/` mapping.
3. Each referenced file is loaded recursively, once; a module already loaded is not loaded again, so a
   cycle ends the traversal.
4. Only files reachable via at least one `import` or `export` declaration are loaded.

An `export` still differs from an `import` in what it does with the resolved name —
`import` brings it into local scope, `export` re-exports it through the current
module's public API without making it locally visible — but both equally decide
*which files enter the module graph at all*.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.modules.module-graph-loading.legality-1}

Every non-prelude import must resolve to a loadable module. A missing module is a load
error rather than an import that contributes an empty scope.

<!-- rfc.py:last_reviewed 722a13049df7dd2ba817e781ebbc6bb3689f9d6e text=56ea875ecb0d -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0031](../../../rfcs/4-implemented/rfc-0031-topological-typechecker.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<p class="rigor-backlink"><em>Tested by</em></p>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBmaW5kIG1vZHVsZSIsImxpbmUiOm51bGwsInN0YXR1cyI6ImxvYWRfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJtYWluLm10bCIsInNvdXJjZSI6ImltcG9ydCBub25leGlzdGVudDo6VGhpbmc7XG5mdW4gbWFpbigpIC0+IGk2NCB7IHJldHVybiBUaGluZygpOyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9sb2FkaW5nL2ltcG9ydF9ub25leGlzdGVudF9tb2R1bGVfaXNfYV9sb2FkX2Vycm9yIiwibmFtZSI6ImltcG9ydF9ub25leGlzdGVudF9tb2R1bGVfaXNfYV9sb2FkX2Vycm9yIn0="></details>
<!-- rfc.py:fixtures:end -->

##### Legality Rule {#spec.modules.module-graph-loading.legality-2}

Imports and re-exports both contribute module-graph edges. A missing module is a load error, and a
bare re-export loads its target module. A cycle in the graph is not an error
([circular-imports legality-1](#spec.modules.circular-imports.legality-1)).

<!-- rfc.py:last_reviewed 8156f9b70d40f62450255e0a8c9ce9c1af2d21b4 text=a5e65d3f72fa -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0030](../../../rfcs/4-implemented/rfc-0030-module-system-redesign.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:fixtures:start -->
<details class="rigor-fixtures-toggle" open>
<summary>Tested by (2)</summary>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6ImNhbm5vdCBmaW5kIG1vZHVsZSIsImxpbmUiOm51bGwsInN0YXR1cyI6ImxvYWRfZXJyb3IifSwiZmlsZXMiOlt7Im5hbWUiOiJtYWluLm10bCIsInNvdXJjZSI6ImltcG9ydCBub25leGlzdGVudDo6VGhpbmc7XG5mdW4gbWFpbigpIC0+IGk2NCB7IHJldHVybiBUaGluZygpOyB9XG4ifV0sImhyZWYiOiJodHRwczovL2dpdGh1Yi5jb20vbWV0ZWwtbGFuZy9tZXRlbC1jb3JlL2Jsb2IvdjAuMTcuMC9tZXRlbC1pbnRlcnByZXRlci90ZXN0cy9pbnRlZ3JhdGlvbi9zb3VyY2VzL21vZHVsZV9sb2FkaW5nL2ltcG9ydF9ub25leGlzdGVudF9tb2R1bGVfaXNfYV9sb2FkX2Vycm9yIiwibmFtZSI6ImltcG9ydF9ub25leGlzdGVudF9tb2R1bGVfaXNfYV9sb2FkX2Vycm9yIn0="></details>
<details class="spec-fixture" data-fixture="eyJleHBlY3QiOnsiY29kZSI6bnVsbCwiY29sIjpudWxsLCJjb250YWlucyI6bnVsbCwibGluZSI6bnVsbCwic3RhdHVzIjoic3VjY2VzcyJ9LCJmaWxlcyI6W3sibmFtZSI6Im1haW4ubXRsIiwic291cmNlIjoiaW1wb3J0IGZhY2FkZTo6YW5zd2VyO1xuZnVuIG1haW4oKSAtPiBpNjQgeyBhbnN3ZXIoKSB9XG4ifSx7Im5hbWUiOiJmYWNhZGUubXRsIiwic291cmNlIjoiZXhwb3J0IGhlbHBlcjo6YW5zd2VyO1xuIn0seyJuYW1lIjoiaGVscGVyLm10bCIsInNvdXJjZSI6InB1YiBmdW4gYW5zd2VyKCkgLT4gaTY0IHsgNDIgfVxuIn1dLCJocmVmIjoiaHR0cHM6Ly9naXRodWIuY29tL21ldGVsLWxhbmcvbWV0ZWwtY29yZS9ibG9iL3YwLjE3LjAvbWV0ZWwtaW50ZXJwcmV0ZXIvdGVzdHMvaW50ZWdyYXRpb24vc291cmNlcy9tb2R1bGVfc2VtYW50aWNzL3JmYzAwMzBfYmFyZV9leHBvcnRfbG9hZHNfbW9kdWxlIiwibmFtZSI6InJmYzAwMzBfYmFyZV9leHBvcnRfbG9hZHNfbW9kdWxlIn0="></details>
</details>
<!-- rfc.py:fixtures:end -->

</details>

## Checking Order

A program's modules are loaded once each, then every declaration is registered by name, then names
are resolved, and only then is anything checked. A name whose meaning depends on a type, a variant
written by its short name, a method or an associated item, is resolved by the check that has the
expected type. [The order in which declarations are checked is not
observable](#spec.modules.checking-order.legality-1): every check that can report a diagnostic runs,
whether or not anything uses its result, so an unused `@doc(123) fun f() {}` is still `T0001`.

[Each fact the compiler computes about a declaration depends only on what its computation
reads](#spec.modules.checking-order.legality-3). The facts, and what each reads, are:

| Fact | Reads |
|---|---|
| Declared shape: fields, variants, parameters and types as written | the declaration |
| Signature | the shape, and any compile-time value it mentions |
| Layout | the shape, the compile-time values its types mention (`[u8; N]`), the layouts of its fields' types, and the arguments of the compiler attributes that affect layout |
| Whether the item carries a given compiler attribute | the item's attribute list only |
| Validity of one compiler attribute | its arguments and the item's kind, never the item's value |
| Body check | the signatures of what the body names, not their bodies; the compile-time values it mentions in types and repeat counts; the program's set of aspect implementations where it selects one; and, where it resolves an associated type of an `-> extends A` result, the hidden type of that result |
| Hidden type of an `-> extends A` result | the body check of the function that returns it |
| Program's set of aspect implementations | the header of every implementation: its parameters, target, aspect, bounds and associated types, not its methods |
| Compile-time value | what its evaluation reads; a body runs only after its check completes |
| Use-site warnings (`@deprecated`, `@must_use`) | the resolved declaration's attributes and their validated arguments, the checked type of the expression and its declaration's attributes, and for an aspect call the slot and the selected implementation's method; nothing reads the warnings |

So `@doc(TEXT) pub let TEXT: String := "text";` forms no cycle: the attribute's validity reads
`TEXT`, and `TEXT`'s value does not read its documentation. Recursive functions, across modules too,
form none either. One cycle is specific to opaque results: resolving an associated type of
`open()`'s `-> extends Read` result reads `open`'s body check, so if `open`'s body calls a function
whose body does that, [the checks form a cycle and the program is rejected with
`T0051`](#spec.modules.checking-order.legality-3).

[A value computed at compile time may not depend on
itself](#spec.modules.checking-order.legality-2). A constant, a compile-time value in a signature or an
attribute argument is computed on demand when something reads it; if computing it reads it again, the
program is rejected with `T0051`. The error is reported at the cycle's first value in program order,
module path first and then position, whichever value was demanded first, and names the chain from
it:

<!-- doc-example: expect-fail reason="the evaluation cycle is the point" -->
```metel
let A: i64 := B + 1;   // T0051: A depends on itself (A -> B -> A)
let B: i64 := A;

fun main() {}
```

A function that is declared but not called during the computation adds no dependency, and a branch
not taken adds none. [A type that contains itself by value is a different
error](#spec.modules.checking-order.legality-4), `T0064`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.modules.checking-order.legality-1}

Whether a program is accepted, and every diagnostic it receives, does not depend on the order in
which its modules or declarations are checked. Every check that can produce a diagnostic runs,
whether or not anything else needs its result.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2567" reason="Testing it means varying the checker's demand order for one program, which the query-based checker of the cyclic-imports work provides." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2567: Testing it means varying the checker's demand order for one program, which the query-based checker of the cyclic-imports work provides._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.modules.checking-order.legality-2}

> **Pending** metel-core#2568 module-level constants are not yet computed at compile time.

A compile-time value whose computation reads itself, directly or through other compile-time values,
signatures or attribute arguments, is rejected with `T0051`, reported at the value of the cycle that
comes first in program order and naming the chain from it. Only reads that the computation performs
count, and a body's check is complete before the body runs at compile time, so a body that mentions a
value computed by running that body is a cycle whatever branch the run would take.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="Module-level constants are not yet computed at compile time." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0294](../../../rfcs/3-integrated/rfc-0294-cyclic-imports-acyclic-evaluation.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: Module-level constants are not yet computed at compile time._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.modules.checking-order.legality-3}

> **Pending** metel-core#2567 the current interpreter checks modules in dependency order rather than by query.

Each fact the compiler computes about a declaration depends exactly on the facts its computation
reads, which for each kind of fact are those the table of this section lists. A dependency cycle among
these facts is rejected with `T0051`, unless it runs through field layouts alone
([legality-4](#spec.modules.checking-order.legality-4)).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2567" reason="The current interpreter checks modules in dependency order; the query-based checker is part of the cyclic-imports work." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2567: The current interpreter checks modules in dependency order; the query-based checker is part of the cyclic-imports work._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Legality Rule {#spec.modules.checking-order.legality-4}

> **Pending** metel-core#2567 the current interpreter accepts a type that contains itself by value.

A type whose layout depends on its own layout, through the types of its fields held by value,
directly or through other types, is rejected with `T0064`, naming the chain of fields. A type implementing
[`OwnsTarget`](../types/box.md#spec.types.box.places-through-a-box.legality-1), such as `Box<T>`, and `List<T>` hold
their targets through an indirection and end the chain, so `enum Tree { Leaf, Node { left: Box<Tree> } }` is accepted;
the diagnostic suggests `Box`. A cycle of ownership classes through an indirection is not a checking-order cycle
([ownership classes](../ownership/classes.md#spec.ownership.ownership-classes.legality-8)).

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2567" reason="The current interpreter computes no layouts and accepts such types; layout queries are part of the query-based checker." -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2567: The current interpreter computes no layouts and accepts such types; layout queries are part of the query-based checker._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>

## Module-Level Declarations

A module holds declarations only. [A statement at module level is
rejected](#spec.modules.module-level-declarations.legality-1) with `T0054`, as are a module-level
`var` and a module-level `comptime let`: statements belong to functions, mutable global state is not
part of the language, and a module-level `let` is already a constant
([Constants](../declarations/variables/constants.md)). Nothing at module level runs when the program
starts, so modules need no initialization order, in a cycle or not.

[The root module's `fun main()`](../functions/declarations.md#spec.functions.program-entry-point.legality-1) is
the program's entry point, and [no code runs before it](#spec.modules.module-level-declarations.dynamics-1).

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.modules.module-level-declarations.legality-1}

> **Pending** metel-core#2568 the current interpreter accepts module-level statements and `var`.

A statement, a `var` declaration or a `comptime let` declaration at module level is rejected with
`T0054`, in every module, the root included.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="The current interpreter accepts module-level statements and var." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0294](../../../rfcs/3-integrated/rfc-0294-cyclic-imports-acyclic-evaluation.md), [rfc-0297](../../../rfcs/3-integrated/rfc-0297-module-level-declarations.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: The current interpreter accepts module-level statements and var._</span>
<!-- rfc.py:exemption:rendered:end -->

##### Dynamic Semantics {#spec.modules.module-level-declarations.dynamics-1}

> **Pending** metel-core#2568 the current interpreter runs the root module's statements before `main`.

Running a program calls the root module's `main` function; no other code runs before it.

<!-- rfc.py:exemption kind="blocked" ref="metel-core#2568" reason="The current interpreter runs root-module statements first." -->

<!-- rfc.py:origins:start -->
<span class="rigor-backlink">_Referenced by: [rfc-0297](../../../rfcs/3-integrated/rfc-0297-module-level-declarations.md)_</span>
<!-- rfc.py:origins:end -->

<!-- rfc.py:exemption:rendered:start -->
<span class="rigor-backlink">_Exempt from fixture coverage — blocked on metel-core#2568: The current interpreter runs root-module statements first._</span>
<!-- rfc.py:exemption:rendered:end -->

</details>
