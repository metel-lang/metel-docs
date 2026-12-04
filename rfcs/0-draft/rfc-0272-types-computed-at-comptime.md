---
id: rfc-0272
title: "Types Computed at Comptime"
date: '2026-12-04'
status: draft
bucket: core
---

## Summary

A type may contain an expression that is known at comptime:

```metel
fun concat<T, comptime N: u64, comptime M: u64>(a: [T; N], b: [T; M]) -> [T; N + M] { .. }

comptime fun Unsigned(comptime bits: u64) -> type { .. }
let x: Unsigned(16) := 0;                                  // the type the call returns
```

When every value in the expression is known, it is evaluated. When it mentions a parameter that is not known yet, as
`N + M` does inside `concat`, the type keeps the expression, and a small fixed set of rules decides when two such types
are equal. Generic code is still checked once, at its definition.

Types depend on comptime values only. A type never mentions a runtime value.

---

## Motivation

RFC-0132 admits a bare `comptime N: u64` in `[T; N]` and stops there, because `[T; N + 1]` needs a rule for when two
computed sizes are the same type. RFC-0092 makes a type an ordinary comptime value without saying what a signature that
calls a type-returning function means. Three things wait on those rules:

- **Sizes that follow from other sizes.** Concatenating, splitting or flattening fixed arrays, and
  `struct Matrix<comptime R: u64, comptime C: u64> { data: [f64; R * C] }`, which RFC-0132 §3.5c excludes by name.
- **Result types computed from rows.** RFC-0125's option A writes `cons`, `tail` and `zip` as comptime functions. Its
  first prerequisite is a comptime function whose result can be used as a type in a signature.
- **Code that differs by type.** RFC-0174 question 11 asks whether `comptime if (field.type == i64)` may treat the field
  as an `i64` inside the arm.

---

## Proposal

### 1. Where a comptime expression may appear in a type

| Position | Example | Expected |
|---|---|---|
| Array size | `[T; N + 1]` | `u64` |
| Comptime argument | `Matrix<{ R * 2 }, C>` | the parameter's type |
| A whole type | `Unsigned(16)`, or a `comptime let` of type `type` | `type` |
| Label slot (RFC-0132 §3.6b) | `.{ .[f(.name)]: T }` | `Label` |

The expression must be comptime-known (RFC-0132 §1.1). The comptime functions it calls follow RFC-0132 §4, so they have
no I/O and give the same result for the same arguments.

An ordinary parameter or local is an error in any of these positions, and the error names it:

```metel
fun zeros(n: u64) -> [i64; n] { .. }       // error: `n` is not known at comptime
```

In a label slot, an expression that still mentions a parameter is an error unless it is the bare parameter. Whether a
record has duplicate labels must be decidable where the record is written.

### 2. Known expressions are evaluated

An expression that mentions no parameter is evaluated, and the type is the result. `[i64; 2 + 2]` and `[i64; 4]` are
one type. If evaluation fails, by overflow, a panic or a limit, the type is an error at that position.

An expression that mentions a parameter is evaluated at each instantiation. Every such expression the program writes is
evaluated there, even if section 3 simplified it while checking. A failure is reported at the call that caused the
instantiation, with a note at the expression. Expressions in an arm that `comptime if` did not select are not
evaluated.

### 3. Equality while a parameter is unknown

Inside `concat`, `N` and `M` have no values. Two expressions are equal when their simplified forms are the same:

1. A part that mentions no parameter is replaced by its value.
2. `+`, `-` and `*` on `u64` are simplified as arithmetic on whole numbers: `N + 1` equals `1 + N`, and `N + N` equals
   `2 * N`. Section 2 evaluates what was written, so an instance that overflows is an error and not a wrong size.
3. Anything else is kept as written, with its operands simplified. Two calls are equal when they call the same function
   with equal arguments. Two uses of `/` are equal when their operands are.

The body of a comptime function is never examined by these rules. `double(N)` and `N * 2` are not known to be equal,
whatever `double` does.

Two expressions that are not known to be equal may still be equal for some `N`. The rules treat that as follows:

- Where equality is **needed**, as in passing an argument or returning a value, it is a type error. The message says
  that the two could not be shown equal.
- Where a **difference** is needed, as in deciding that two implementations do not overlap or that `T: !A` holds, the
  two are treated as possibly equal.

Either way the program is rejected, never accepted on a guess.

```metel
fun swap<T, comptime N: u64, comptime M: u64>(a: [T; N], b: [T; M]) -> [T; N + M] {
    concat(b, a)                             // [T; M + N]: accepted
}
fun grow<comptime N: u64>(a: [i64; N]) -> [i64; N + 1] {
    a                                        // error: `N` and `N + 1` could not be shown equal
}
```

### 4. Inference

A parameter is inferred only from a position where it stands alone. The expressions that mention it are checked
afterwards.

```metel
fun init<T, comptime N: u64>(a: [T; N + 1]) -> [T; N] { .. }

init::<i64, 3>(four);       // `N` is given, and `[i64; 4]` is checked against it
init(four);                 // error: `N` cannot be inferred from `N + 1`
```

A parameter may be inferred to be an expression: `concat(a, concat(a, a))` infers `M` as `N + N`. Equal calls do not
make their arguments equal, so `F(A)` and `F(B)` being one type says nothing about `A` and `B`.

### 5. What a comptime condition tells the checker

RFC-0132 §5 checks both arms of a `comptime if` whose condition mentions a parameter, with no assumption inside an arm.
This RFC adds one. If the condition is `a == b`, or several of these joined by `&&`, the first arm is checked knowing
each equality. The `else` arm, and every other form of condition, is checked as before.

```metel
fun show_field<T: Display>(x: &T) -> String {
    comptime if (T == String) { quote(x) }           // `x` is a `&String` here
    else { x.to_string() }
}

fun as_pair<T, comptime N: u64>(a: [T; N]) -> Option<[T; 2]> {
    comptime if (N == 2) { Option::Some(value = a) }      // `[T; N]` is `[T; 2]` here
    else { Option::None }
}
```

An equality is used by replacement. After simplifying both sides, if one side is a parameter or a call that does not
occur in the other, it is replaced by the other side throughout the arm. Equalities are applied in the order written.
An equality with no such side adds nothing.

This is also the way past section 3 when the checker cannot see that two sizes agree. Inside
`comptime if (double(N) == N * 2) { .. }` the two are equal, and the condition is evaluated at each instantiation.

### 6. A value whose type is an unknown call

Inside a generic definition, the type `F(T)` with `T` unknown behaves as a type parameter with no bounds does. A `where`
clause can state what it has, and the caller must satisfy it, as for any bound:

```metel
fun describe<T>(x: F(T)) -> String where F(T): Display { x.to_string() }
```

### 7. Types declared in a comptime function

A comptime function may return a type declared in its own body:

```metel
comptime fun Tagged(comptime T: type) -> type {
    struct Value { tag: u64, value: T }
    Value
}
```

A type declared in a comptime function may use that function's comptime parameters, as `value: T` does. Today a type
declared in a function cannot use the function's type parameters, and that stays so for functions that are not comptime.

The type's identity is the declaration together with the comptime arguments of the enclosing function. `Tagged(i64)` is
one type wherever it is written, and differs from `Tagged(String)` and from any other function's `Value`.

By section 6, generic code that has a `Tagged(T)` cannot reach its fields. A generic struct is the better tool when only
the field types vary.

### 8. Implementations

The target of an `extend` and the aspect arguments it is written for may contain a known expression, which is evaluated
first. They may not contain an expression that mentions a parameter, other than the bare parameter:

```metel
extend Tagged(i64): Display { .. }                     // an implementation for that one type
extend<T, comptime N: u64> [T; N]: Display { .. }      // accepted
extend<T, comptime N: u64> [T; N + 1]: Display { .. }  // error
```

Matching `[T; N + 1]` against a type would mean solving for `N`, and overlap with `[T; N]` would depend on it.
Associated types and method signatures inside an implementation have no such limit.

### 9. Order of evaluation and cycles

A comptime function is checked before it is run, and its signature is resolved before it is checked. An expression in a
type that needs its own result is a cycle and an error that lists the steps:

```metel
comptime fun size() -> u64 { let a: [u8; size()] := ..; 4 }     // error: the body of `size` needs `size()`
```

The same holds when the steps pass through implementations: an `extend` target that calls a function whose body needs
that implementation is a cycle.

A generic function may call itself with a computed argument, as `f::<{ N - 1 }>()` in the `else` arm of
`comptime if (N == 0)`. The arm is chosen first, so this ends. One that does not end reaches the instantiation limit and
is an error.

### 10. Nothing is left at run time

Every instance has known comptime arguments, so every type in it is concrete. A computed type has the representation it
would have had if its result had been written by hand.

---

## Interactions

- **RFC-0132** (under review). Owns comptime-known expressions, comptime functions and their limits. Section 1 widens
  its §3.4 and §3.6b, section 5 extends its §5, and this RFC answers its question 4. Its §3.2 excludes comptime function
  calls as arguments until its questions 1 and 2 are settled, and section 1 here waits on the same answer. Array sizes
  that use only arithmetic do not.
- **RFC-0092** (under review). Owns `type` as a value and `==` on types. Sections 1, 2 and 7 say what such a value means
  in a type position.
- **RFC-0174** (under review). Section 5 answers its question 11: `comptime if (field.type == i64)` gives the arm a
  field of type `i64`.
- **RFC-0125** (under review). Sections 1 and 6 provide prerequisite (i) of its option A. A generic caller sees
  `cons(A, R)` as an unknown call, so what it may do with the result has to be stated in a `where` clause.
- **RFC-0202** (under review). A condition such as `N > 0` in a signature belongs to its predicates, not here. Until
  then a signature that mentions `[T; N - 1]` accepts any `N` at its definition, and a call with `N = 0` is an error.
- **RFC-0060, RFC-0228** (aspect coherence and impl identity). Section 8 keeps overlap and selection as they are.
- **RFC-0053** (implemented). `[T; 4]` is unchanged.

---

## Non-goals

- **Types that depend on runtime values.** A length known only at run time is a slice or a list. A checked property of a
  runtime value is a sealed type (RFC-0202).
- **Proofs written by the user**, and any external solver. Acceptance is defined by section 3 alone.
- **Comptime parameters whose own type is computed**, as `comptime A: [u64; N]`. RFC-0132 limits parameter types.

---

## Alternatives considered

- **Check each instance, as Zig does.** No equality rules are needed, since every value is known. Errors then appear
  inside library code at the caller's types, which RFC-0132 §3.3 and RFC-0173 reject for generic code.
- **Known expressions only.** `[T; 2 + 2]` is accepted and `[T; N + 1]` is not. This is section 2 without section 3 and
  could ship first. It covers none of the generic cases in the motivation.
- **Look inside comptime functions.** `double(N)` would equal `N * 2` by running `double` on an unknown `N`. It accepts
  more, makes the body of a function part of its interface, and needs a termination rule. Section 5 covers the need at
  the cost of an explicit condition. Open question 3.
- **A solver for arithmetic.** It would accept more equalities and inequalities. RFC-0202 section 5 sets the terms on
  which one could be added, and section 3 can be widened later without rejecting a program it accepts.

| Language | Computed values in types | Unknown parameters |
|---|---|---|
| Zig | any comptime expression | not compared: each instance is checked |
| C++ | any constant expression | compared as written, checked again per instance |
| Rust (stable) | constant expressions without parameters | a bare parameter only |
| Idris, Lean | any term, including runtime values | compared by evaluation, with proofs for the rest |

---

## Open questions

1. **Spelling of a comptime argument.** `Matrix<{ R * 2 }, C>` uses braces, because `>` inside an expression would end
   the list. A literal, a name or a call could do without them.
2. **Calls in type position.** `Unsigned(16)` is written as at a value position. Function types start with `fun`, so it
   is free today. Does it stay readable next to `Unsigned<16>`?
3. **Functions the checker may look inside.** Is an opt-in marker wanted, so that a short function such as `double` can
   be used in types without a condition?
4. **Methods on a type declared in a comptime function** (section 7). May its `extend` blocks be written beside it in
   the function body?
5. **Ownership** of such a type, for field visibility and for the orphan rule: the module that declares the function, or
   the one that calls it? The draft assumes the first.

---

## Decision

**Outcome:** *(pending)*
