---
id: rfc-0248
title: "Default parameter values and the rest marker"
date: '2026-11-24'
status: implemented
updated: '2026-12-06'
tracking: 'https://github.com/metel-lang/metel-core/issues/2181'
bucket: addition
coverage:
  "1": { spec: "spec.functions.default-parameter-values.legality-1" }
  "2": { spec: "spec.functions.default-parameter-values.legality-3" }
  "3": { spec: "spec.functions.default-parameter-values.dynamics-1" }
  "4": { spec: "spec.functions.default-parameter-values.legality-4" }
  "5": { kind: blocked, reason: "Defaults of a rest parameter need rest parameters, which RFC-0247 proposes and which are not implemented.", ref: "metel-core#2173" }
  "6": { spec: "spec.functions.default-parameter-values.legality-3" }
  "7": { spec: "spec.functions.default-parameter-values.legality-3" }
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2352'
impl_status: implemented
---

> **Status — under review.** Scheduled in Function types (metel-core#2181).

> **Status — accepted (2026-12-05).** Accepted by the language owner (2026-12-05); declaration-side defaults use := per RFC-0136/RFC-0183

> **Status — integrated (2026-12-05).** Integrated into reference/spec/functions/calls.md; every rule carries a Planned marker until defaults land (metel-core#2352)

> **Status — implemented (2026-12-06).** Implemented by metel-core#2353 and its follow-up for generic aspect methods and aspect functions without a receiver (metel-core#2352)

## Summary

A parameter may declare a default value. A final bare `..` binds remaining fixed parameters
to their defaults and can select a whole-rest default. A fixed parameter left out without `..`
is an error.

```metel
fun connect(host: String, port: i64 := 5432, tls: boolean := true) -> Conn { /* .. */ }

connect("db", ..)                // port = 5432, tls = true
connect("db", port = 1, ..)      // tls = true
connect("db", 6000, false)       // no defaults used
connect("db")                    // error: `port` and `tls` are not bound; write `..` to use their defaults
```

RFC-0246 owns the application of these rules to derivation clauses and the visibility
of computed flows. Existing `derives A(..)` remains governed by RFC-0244.

---

## Motivation

1. **Metel has no default values.** RFC-0223 rule 3 says a call binds every parameter, and lists default values as out of scope;
   RFC-0136 leaves declaration-side defaults to a future RFC. A function with an option that is almost always the same value makes
   every caller write it.
2. **`..` already means "the rest".** A row tail (`.{ .x: i64, ..R }`), a pattern (`let .{ .x, .. } := p`) and a record spread
   (`.{ ..s, .a = 10 }`) all read `..` as "the rest". In an argument list it can read the same way: the rest of the parameters, from
   their defaults.

---

## Proposal

### 1. Declaring a default

A parameter of a function, method, associated function or aspect method may declare a default after its type:

```metel
fun pad(s: String, width: i64 := 8, fill: String := " ") -> String { /* .. */ }
```

- Any parameter may have one, positional or keyword (decided 2026-11-24). A default before a parameter without one is allowed, since
  defaults are only ever used through `..` (section 2) and so never make a positional call ambiguous.
- `self` has no default.
- A default belongs to the declaration, not to a type. A row type has no defaults; a written function type has none either.

For an aspect method, the aspect declaration supplies the defaults. An implementation declares the full
parameter list without default expressions. Calls resolved to that aspect method use the same defaults
through a concrete receiver, an aspect bound, or an aspect object where the method is object-safe. The
implementation receives the completed argument list.

```metel
aspect Scale {
    fun scale(self, by: i64 := 2) -> i64;
}

extend i64: Scale {
    fun scale(self, by: i64) -> i64 { self * by }
}
```

#### The separator is `:=`

A default sits at a separator site: a separator between a name and a value. RFC-0136 fixed the token for such sites,
and RFC-0183 reworded the rule: `:=` when the site introduces a name into scope, `=` everywhere else. A parameter
introduces its name into the body, so its default is written `width: i64 := 8`, as `let width: i64 := 8` is. RFC-0136
named this case in advance ("the invariant points at `x: T := e`"). The keyword argument that overrides the default
stays `pad(s, width = 4)`: it labels an existing parameter and introduces nothing, like a field in a struct literal.

### 2. Using defaults: `..`

`..` as the **last** argument of a call binds every parameter not bound by an earlier argument to its default (decided 2026-11-24:
defaults are used only explicitly).

A bare `..` followed by another argument is an error. For example, rewrite
`connect("db", .., tls = false)` as `connect("db", tls = false, ..)`.

1. Positional and keyword arguments bind first, by RFC-0223's rules.
2. `..` then binds each remaining fixed parameter to its default and can select a rest default under section 5.
   A remaining fixed parameter with no default makes `..` an error that names it.
3. Without `..`, every fixed parameter must be bound. A diagnostic lists the unbound parameters and suggests
   adding `..` only if every missing parameter has a default.
4. `..` binds only what is unbound. `f(1, ..)` and `f(1, 2, ..)` are both fine; `..` after every parameter is bound is accepted and
   does nothing.

So a call shows when it relies on a default. A reader of `connect("db", ..)` knows that something was left to the declaration; a
reader of `connect("db")` knows nothing was.

In a free-function pipeline stage (RFC-0204), insert the input before applying the default marker.
`xs |> pad(4, ..)` binds as `pad(xs, 4, ..)`. A bare hole does not receive the piped input.
Use an explicit hole section under RFC-0205 to choose a position, as in `(pad(_, ..))(xs)`.

### 3. Evaluation

A default is an ordinary expression checked at the declaration against the parameter's declared type. It can
refer to earlier parameters and uses the ordinary type, ownership, borrowing, and effect rules. It may read
or borrow an earlier parameter, provided the parameter remains available for the function body. For example,
`fun run(tx: Tx, audit: Audit := make_audit(&tx))` may inspect `tx` to compute `audit`. A default expression
that passes `tx` to a consuming helper and leaves it moved is an error at the declaration.

An argument default does not introduce a function or closure body. A `return` or `?` in a
default needs an ordinary enclosing function or closure body inside that expression, such as
a nested closure. It cannot return from either the caller or the declaration whose parameter
has the default.

At each call that uses defaults, evaluate the explicit arguments first, then the requested defaults in
parameter order. A default of a `comptime` function is evaluated at comptime. The call accounts for the
effects of the defaults it evaluates (RFC-0245). Providing the argument explicitly skips the default and
its effects.

### 4. Function values and types

A default is a property of a declaration, so `..` works only in a direct call to a named function, method or associated function,
like a keyword argument (RFC-0223: a keyword in a call through a function value is `T0041`). A call through a function value is
positional and binds every parameter. The type of a function with defaults is its full-arity type: `pad` above is a
`fun(String, i64, String): String` (RFC-0240), and assigning it to a value of that type is unchanged.

A function value that applies defaults is an ordinary closure around a direct call:

<!-- doc-example: skip reason="proposal -- not accepted by the interpreter" -->
```metel
let dial := |host| connect(host, ..);                 // port and tls take their defaults at each call
let secure := |host, port| connect(host, port, ..);   // the caller chooses the port
```

The defaults are evaluated at each call of the closure, and nothing beyond this RFC is needed. Once RFC-0205 is accepted,
a hole section such as `(connect(_, ..))` is a shorthand for the first; its review has to confirm how an unannotated
section gets its parameter types. One stored value that can be called both with and without its defaults is not covered
here; it is left to RFC-0265.

### 5. Rest parameters (RFC-0247)

Explicit positional arguments fill the fixed positions first, and the extras form the rest tuple. If
there are no explicit extras, a final bare `..` selects the rest's declared default, if it has one.
Otherwise the rest receives the explicit tuple, which may be empty. In either case the whole tuple must
match the rest type. Supplying any extras bypasses the rest default. Defaults do not fill individual
positions in a partly supplied rest tuple.

```metel
fun draw(..point: .{ .0: i64, .1: i64 } := (1, 2)) { /* ... */ }

draw(..)        // point = (1, 2)
draw(9, 8, ..) // point = (9, 8)
draw(9, ..)    // error: the explicit rest has one element
draw()         // error: the empty tuple does not match the closed rest type
```

### 6. Overloads

There are none: overloading of free functions is removed before this RFC is implemented (metel-core#2112, decided
2026-12-04). The called function is known from its name, so `..` selects nothing and only binds defaults.

### 7. Documentation and diagnostics

Generated API documentation prints the declared default expression in the parameter list, for example
`port: i64 := 5432`. An unbound-parameter diagnostic names the parameters. `connect("db")` can suggest
`connect("db", ..)`. `connect(..)` identifies the required `host` parameter.

---

## Prior art

Recalled, not re-checked against each language's current documentation.

| Language | Defaults | Used how |
|---|---|---|
| Kotlin, Swift, C#, Python, C++ | on the declaration | implicitly, by leaving the argument out |
| Rust | none for functions | struct update syntax `Config { port: 1, ..Default::default() }`: an explicit `..` for "the rest from defaults" in a struct literal |
| OCaml | optional labelled arguments `?(x = 0)` | implicitly, with rules for when an optional argument is erased |
| Haskell | none | record update on a default value, or builder functions |

The explicit `..` follows Rust's struct update syntax, which writes "the rest from defaults" at the use site, and extends it from
struct literals to calls.

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| Implicit defaults | A call would hide which arguments come from the declaration. |
| Defaults on keyword parameters only | A final `..` already gives positional calls an unambiguous binding rule. |
| Defaults in a row type | Defaults belong to callable declarations, and putting values inside a row type would affect its identity and unification. |
| Call-site spread `f(a, ..t)` | Expansion is a separate operation owned by RFC-0256 and follow-up work. |

---

## Interaction with other work

- **RFC-0223** (implemented): rule 3 ("there are no default values") is amended: a call binds every parameter, through its arguments
  or through `..`.
- **RFC-0136** (implemented): its out-of-scope note on declaration-side defaults is answered here.
- **RFC-0205** (under review): a hole section would shorten the closure that applies defaults (section 4).
- **RFC-0247** (under review): a rest parameter can select a whole-tuple default as in section 5.
- **RFC-0265** (under review, not scheduled): defaults promised by a callable value itself.
- **RFC-0246** (under review): owns derivation argument lowering and public-flow visibility. RFC-0244
  continues to govern built-in derivation clauses.
- **RFC-0240** (under review): a function type has full arity. Defaults belong to the declaration.
- **RFC-0245** (draft): a default contributes its effects to calls that use it.
- **RFC-0132** (comptime): defaults of comptime functions evaluate at comptime.
- **RFC-0256** (under review): ordinary call expansion uses a sole section such as `f(..args)`.
  Combining expansion with the bare default marker (`f(..args, ..)`) is outside that proposal.

---

## Costs

- **A call that uses defaults writes `..`.** That is one token more than Kotlin or Swift, and it is the point.
- **Evaluation at the call.** A default is code that runs at each call that uses it, in the callee's parameter scope.

---

## Design resolutions

1. **Default expressions.** Resolved. Ordinary expressions may use effects and may read or borrow earlier
   parameters, subject to the usual rules and the requirement that the parameters remain available for the
   body. Only defaults the call uses contribute effects.
2. **Defaults on aspect methods.** Resolved. The aspect declaration supplies defaults for calls to its
   method. An implementation cannot repeat or override them.
3. **Position of `..`.** Resolved. The bare default marker is final, after all positional and keyword arguments.
4. **Documentation and diagnostics.** Resolved. API documentation shows declared defaults. Diagnostics
   suggest adding `..` only when doing so can complete the binding.
5. **Pipelines and holes.** Resolved. Ordinary pipeline insertion precedes default binding. Bare holes
   in a pipeline stage are rejected. Explicit hole sections use the ordinary call and default rules.

---

## Integration: worked examples

Integrated into `reference/spec/functions/calls.md` (Default Parameter Values) on 2026-12-05. These examples
combine defaults with features already in the spec and with sibling RFCs still in flight, looking for a
contradiction at the intersection. None was found; the notes record what each example pins down.

<!-- doc-example: skip reason="proposal -- default parameter values are not implemented" -->
```metel
fun pad(s: String, width: i64 := 8, fill: String := " ") -> String { /* .. */ }

// Keyword arguments (RFC-0223): keywords bind first, `..` fills only what is left, and it is last.
pad("x", fill = "-", ..);        // width = 8
pad("x", .., fill = "-");        // P0001: `..` must end the argument list

// Pipelines (RFC-0204): the input is inserted before `..` applies.
"x" |> pad(4, ..);               // pad("x", 4, ..)

// Function types (RFC-0240): full arity, no defaults through a value.
let f: fun(String, i64, String): String := pad;
f("x", 4, " ");                  // fine
f("x", ..);                      // T0041: a call through a function value binds every parameter
let short := |s: String| pad(s, ..);   // the defaults are applied by a direct call inside a closure

// Turbofish: explicit type arguments and `..` combine.
fun repeat<T: Clone>(x: T, times: i64 := 2) -> T[] { /* .. */ }
repeat::<String>("a", times = 3);
repeat::<String>("a", ..);

// Generic parameters: a default is checked once, against the declared type, for every instantiation.
fun pick<T>(a: T, b: T := a) -> T { b }        // moves `a` into `b` when T is not Copy: an ownership
                                                // error at the declaration, as section 3 requires
fun pick_copy<T: Copy>(a: T, b: T := a) -> T { b }   // fine: reading a Copy parameter leaves it available

// Aspect methods: the aspect's defaults, through a receiver or a bound; an impl declares none.
aspect Scale { fun scale(self, by: i64 := 2) -> i64; }
extend i64: Scale { fun scale(self, by: i64) -> i64 { self * by } }
3.scale(..);                     // 6
fun twice<S: Scale>(s: S) -> i64 { s.scale(..) }
extend i32: Scale { fun scale(self, by: i64 := 3) -> i64 { /* .. */ } }   // T0049
```

- **Separator (RFC-0136, RFC-0183).** `width: i64 := 8` introduces `width`; `width = 4` at a call labels it. The
  pair matches `let` against a struct-literal field, so no site in the audit table changes.
- **Overloading.** Removed (metel-core#2344), so a call's callee is known from its name and `..` never
  selects between candidates.
- **Rest parameters (RFC-0247, under review).** A rest default applies only with no explicit extras and a final
  `..` (section 5). RFC-0247's binding rule leaves fixed parameters to `..` in the same way, so the two agree.
- **Callable defaults (RFC-0265, draft)** and **effects (RFC-0245, draft)** build on this RFC without changing it:
  a default is a declaration property, and only the defaults a call evaluates contribute effects.

## Decision

**Acceptance review (2026-12-05).** The five design resolutions above stand. The separator check that
`rfcs/PROCESS.md` requires of a new separator site found the draft's `=` at odds with RFC-0136 and RFC-0183;
the declaration side now uses `:=` (section 1). The final bare `..` does not collide with existing syntax:
ranges are binary (`a..b`), and in a call `..` follows a comma or the open parenthesis. Overloading of free
functions is removed (metel-core#2344), so section 6 holds as written.

**Outcome:** Accepted (language owner, 2026-12-05). Defaults on the declaration, written `name: T := value`,
used only through a final bare `..`; a call without `..` binds every parameter.
