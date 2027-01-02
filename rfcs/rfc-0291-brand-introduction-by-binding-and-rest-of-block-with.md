---
id: rfc-0291
title: "Brand Introduction by Binding and Rest-of-Block With"
date: '2026-12-14'
status: draft
bucket: core
---

> **Respelled 2026-12-21** for RFC-0067's merged anchors (language owner): a brand is an anchor opened at a binding,
> written `'arena` and declared `<'b>`. It holds no loans (RFC-0067 section 3); a loan of the binding is the ordinary
> place anchor, `'(arena)`.

## Summary

Two mechanisms replace the written brand introduction of RFC-0076 in ordinary code:

1. **A binding introduces a brand.** A function that makes something fresh returns a brand existential,
   `exists<'b> Arena<'b>` (RFC-0274). A `let` binding opens it, and the brand is named after the binding.

   ```metel
   let arena := Arena::new();                     // a fresh brand, named 'arena
   let a := arena.alloc(Node(value = 1));         // Box<Node, ArenaRef<'(arena)>>: a loan of `arena`, not its brand
   ```

2. **`with` takes the rest of the block as its body.** `with x := f(args);` calls `f` with the rest of the enclosing
   block as a call-once function of `x`. Things that need a dynamic extent rather than a value (a mutation domain, an effect
   handler, a lock, a cleanup) are written without a new block keyword and without nesting.

   ```metel
   fun total() -> i64 effects .{} {
       with d := domain();                        // the rest of the block runs inside the domain
       let b := Button(label = "ok", clicks = Cell::new(0));
       press(&b);
       b.clicks.get()
   }
   ```

`brand 'b { .. }` and `with_brand` stay as what both forms mean (RFC-0076), and are rarely written. RFC-0076's
allocation-site rule becomes a case of the first mechanism. All syntax is illustrative. Nothing here is accepted or
implemented.

---

## Motivation

Brands give identity to things that are otherwise alike: two arenas, two shared pointers, two tokens, two mutation
domains. RFC-0076 introduces them three ways:

| Form | Written | Cost |
|---|---|---|
| Brand block | `brand 'b { .. }` | A level of nesting that does nothing else. Every user of brands nests inside it, or invents a block keyword of its own (RFC-0290's `domain 'd { }`) |
| Function form | `with_brand(fun<'b>(t: PhantomBrand<'b>) -> R { .. })` (RFC-0076's spelling) | A rank-2 closure; the whole body moves into it |
| Allocation site | `let a := Rc::new(n)`, a fresh brand per call | Short, but a rule that each type opts into, and a hidden one |

In almost every use the brand belongs to something that already has a scope: the arena's binding, the token's binding,
the domain's or handler's extent. The brand should come with that thing, not be introduced beside it.

Two independent needs point at the same shape:

- **Opening an existential** (RFC-0274) is a pattern, `let <T> v := x;`, whose type cannot leave its scope, the rest of
  the block. A `let` that opens a brand without naming it is the same pattern with the binder left out.
- **Effect handlers** (RFC-0140), context values (RFC-0113's `with (heap) { .. }`), mutation domains (RFC-0290), locks and
  cleanup each need "run this code inside that". Each has grown, or would grow, a block form of its own.

---

## Proposal

### 1. Brand existentials

A function returns a value with a brand that only it chooses:

```metel
fun Arena::new() -> exists<'b> Arena<'b>;
fun Rc::new<T>(value: T) -> exists<'b> Rc<T, 'b>;
fun Token::new() -> exists<'b> Token<'b>;
```

This is RFC-0274's existential with a brand parameter instead of a type parameter. It has no bounds and needs no evidence: a
brand has no run-time content. Packing happens at the `return` of a function whose result type is a brand existential: the
returned value's brand is hidden.

### 2. Opening at `let`

When the initializer of a `let` or `var` has a brand existential type and the pattern is a single name, the binding opens
it:

```metel
let arena := Arena::new();
// arena: Arena<'arena>, where 'arena is fresh
```

1. **The brand is named after the binding.** `'arena` can be written in types in the rest of the block. A binding with an
   annotation names the brand itself: `let a: Arena<'x> := Arena::new();`.
2. **It is fresh.** It equals only itself, as RFC-0076 and RFC-0274 rule 1 require.
3. **Its scope is the rest of the enclosing block.** No value whose type mentions `'arena` leaves that block, neither as its
   result nor by assignment to an outer place (RFC-0274 rule 2). A value that has to leave is packed again, by being returned
   from a function whose result type is a brand existential.
4. **One opening, one brand.** The binding is opened once, so every use of `arena` sees the same `'arena`. Copying or moving
   the value keeps its brand; a moved value still has type `Arena<'arena>`.
5. **Shadowing does not merge.** A second `let arena := Arena::new();` opens a new brand. The first is no longer nameable,
   and stays distinct. Diagnostics name a brand with its binding and line: `'arena (line 3)`.
6. **Patterns.** A tuple or record pattern does not open without a binder: it is written with RFC-0274's type-binder
   pattern, `let <'b> .{ .a, .b } := x;` (2026-12-30), or the initializer is opened by a single-name `let` first. This
   keeps the brand's name obvious.
7. **Assignment.** `var a := Arena::new(); a = Arena::new();` is rejected: the new value has another brand. A variable that
   must hold different arenas holds a brand existential, `var a: exists<'b> Arena<'b>`, and is opened where used.
8. **Brands are parametric** *(2026-12-29, RFC-0290's soundness review)*. Brands are erased, and code generic over a brand
   is compiled once, so nothing may tell two brands apart beyond the checker's rules for distinctness:
   - comptime code (RFC-0132) does not observe a brand: `typeinfo` and type equality see a brand parameter, never which
     brand it is;
   - an implementation header names no specific brand and repeats no brand parameter (`extend<'d> Pair<'d, 'd>: A` is
     an error), and the overlap check treats brand parameters as possibly equal, so implementations for `Pair<'d, 'd>`
     and `Pair<'d, 'e>` could not both exist;
   - a run-time type identity, if one is added, excludes every type that mentions a brand.

   Rust's `Any` can cast between erased brands, which a 2025 request for compiler-supported brands lists as a hazard.

Only brand existentials open implicitly. Whether type existentials also open at `let` is left to RFC-0274.

### 3. What it replaces

| Before (RFC-0076) | After |
|---|---|
| `brand 'a { let arena: Arena<'a> := Arena::new_in::<'a>(); .. }` | `let arena := Arena::new();` |
| the allocation-site rule for `Rc` and `Arc` | `Rc::new` returns a brand existential; `let` opens it |
| `brand 'b { let t := Token::<'b>::new(); .. }` | `let t := Token::new();` |
| `fun clone<T, 'b>(self: &Rc<T, 'b>) -> Rc<T, 'b>` | unchanged: a brand that a function receives is an ordinary parameter |

RFC-0076's "fresh per call site" becomes "fresh per opening". A function that makes something fresh says so in its
result type, rather than in a property of the type it makes.

### 4. `with`

```metel
with f(a, b);              // statement form, no binding
with x := f(a, b);         // binds what f passes to the body
with (x, y) := f(a, b);    // a tuple pattern
```

`with x := f(a, b); rest` means `f(a, b, |x| { rest })`, where `rest` is every statement after the `with` up to the
end of the enclosing block, and the value of the block is the value of the call. The last parameter of `f` is a call-once
callable (RFC-0232), and `f` is called with it exactly where the `with` stands.

```metel
fun domain<R, ..E>(body: once fun<'d>(Domain<'d>): R effects .{ .m: Mutate<'d>, ..E }) -> R effects .{ ..E };

fun with_lock<T, R, ..E>(m: &Mutex<T>, body: once fun(&var T): R effects .{ ..E }) -> R effects .{ ..E };

fun print_all(m: &Mutex<List<String>>) {
    with items := with_lock(m);
    for (let s in items) { println(s); }
}                                              // the lock is released when the body returns
```

1. **It never adds nesting.** The rest of the block is the body, so a sequence of `with` statements reads top to bottom.
2. **A brand comes with it.** When the body parameter is generic over a brand (`once fun<'d>(Domain<'d>): R`), the
   binding names the brand after itself, as in section 2: `with d := domain();` gives `'d`. This is RFC-0076's function form
   written without the closure.
3. **Effects flow through.** The body's row is the callee's `..E`, so a callee that handles an effect, such as `domain`, removes
   it, and one that does not passes it on (RFC-0245).
4. **The callee cannot see the body's result.** The body's result type must be a type parameter of the callee that the callee
   returns. That is what makes section 5 work, and it means the callee can wrap the body but never change what it gives.

### 5. Exits from the body

`return`, `break`, `continue` and `?` inside the rest of the block exit the enclosing function or loop, as they would without
the `with`. Under the hood the body returns a value that says how it ended, and the `with` site acts on it once the callee
returns:

```metel
// rest returns Flow<R, X>: Done(R), or one of the enclosing exits carried as X
// the callee passes it through unchanged (section 4, rule 4), and runs its own cleanup on the way out
// the `with` site then completes the block, returns, breaks or propagates the error
```

So an early exit leaves the lock, the domain or the handler through its normal return, and its cleanup runs. Nothing
unwinds. For RFC-0067's packing rule (its section 3, rule 4) the rest of the block is still the enclosing function: a
value it packs, or returns as a package, is packed by that function. An anchor the callee supplies as the body's own
parameter (`with d := domain();`) is not opened by the enclosing function, and cannot be hidden by it. The cost is a small enum at the boundary, which a compiler removes when the body has no early exits.

This is how Kotlin's inline lambdas and Ruby's blocks give non-local `return`; Swift and Rust closures do not, which is part
of why their `with`-style APIs are clunky.

### 6. What else `with` covers

| Use | Written |
|---|---|
| A mutation domain (RFC-0290) | `with d := domain();` instead of `domain 'd { }` |
| A brand on its own (RFC-0076) | `with t := with_brand();` instead of `brand 'b { }` |
| A context value (RFC-0113) | `with provide(heap);` instead of `with (heap) { }` |
| An effect handler (RFC-0140) | `with handle_console(fake_terminal);`, the handler as a function taking the body |
| A lock | `with items := with_lock(m);` |
| Cleanup | `with defer(fun() { close(file); });` |

None of these needs its own syntax. Each is a library function whose last parameter is the body.

### 7. `brand 'b { }` stays

The brand block remains the meaning of both mechanisms: an opening at `let` is a brand block from the `let` to the end of the
block, and `with` over a brand-generic body is the function form of RFC-0076. It stays in the spec and in Metel-Core, and a
program may still write it. Ordinary code should not need to.

---

## Prior art

| System | Mechanism | Here |
|---|---|---|
| **Swift** (SE-0352) | Existentials passed to generic functions are opened implicitly | Section 2, for brands only |
| **OCaml** | `let module M = (val m)` unpacks a first-class module to a fresh abstract type | Section 2's opening by binding |
| **Rust `generativity`** | `make_guard!(g)`: a let-style macro for a fresh lifetime brand, made because closures were too clumsy | Section 2's motivation |
| **GhostCell** | A rank-2 closure introduces the brand | RFC-0076's function form, which section 4 writes without the closure |
| **Koka** | `with x <- f(..); rest` passes the rest of the block to `f` | Section 4 |
| **Gleam** | `use x <- f(..)` | Section 4 |
| **Roc** | Backpassing, `x <- f(..)` | Section 4 |
| **OCaml** | Binding operators, `let* x = f(..) in rest` | Section 4 |
| **Kotlin, Ruby** | Non-local `return` from inline lambdas and blocks | Section 5 |
| **C#, Python** | `using` and `with` for one fixed protocol (dispose, context manager) | Section 6 shows the general form; one protocol is a special case |

## Interactions

- **RFC-0076.** The brand block and function form stay as meaning; the allocation-site rule is replaced (section 3).
- **RFC-0274.** Brand existentials and implicit opening at `let` are a case of its packing and opening.
- **RFC-0290.** `domain 'd { }` becomes `with d := domain();`; its open question 2 is answered. The binding `d:
  Domain<'d>` is the owner of loans under `'d` (RFC-0067, "Loans under a brand", rules 1 and 6), so RFC-0290 has no
  block form.
- **RFC-0113.** Its `with (x) { }` block and this RFC's `with` statement share a keyword. Proposed: the block form becomes
  `with provide(x);`.
- **RFC-0140.** A handler can be a function that takes the body.
- **RFC-0245.** Rows of the body and of the callee (section 4, rule 3).
- **RFC-0232, RFC-0164.** The body is call-once; a propagating `?` inside it is section 5.
- **RFC-0289, RFC-0143.** Arena boxes are branded by the arena's binding.
- **RFC-0139, RFC-0242.** Garbage-collected arenas and brand anchors: an operation that invalidates a brand's storage
  takes the anchor exclusively, and no value live after the call may depend on the brand. Both need the rule that a
  closure, a function type or an existential that hides a value mentioning a brand cannot drop the brand from its type;
  otherwise a brand could leave its block, and a handle its anchor, through one.
- **RFC-0159.** Brands as one role of the region index; nothing here depends on which channel they use.
- **B1.** The body is a closure that may capture references to locals; it is called before the block ends, so the borrows
  are block-scoped, as the first checker, B1, allows (RFC-0067 section 10).

## Alternatives considered

1. **Keep `brand 'b { }` as the main form.** Explicit, already designed. It nests, and every brand user grows a block
   keyword.
2. **A block label is a brand,** `'b: { .. }`, with `break 'b v` as labeled break. Cheaper than `brand 'b { }` and gives a
   labeled break, which Metel lacks. Still a block, and still nesting.
3. **Path-dependent types,** as Scala: `arena.Box<Node>` instead of `Box<Node, ArenaRef<'(arena)>>`. The most direct surface; it
   needs types that mention values, a much larger feature.
4. **A protocol per use,** as C#'s `using` and Python's `with`. One aspect (enter and exit) instead of a function taking the
   body. It cannot bind a brand that the body is generic over, and cannot handle effects.
5. **`with` without non-local exits,** as Gleam. Simpler to specify; `return` inside the body would return from the body
   only, which surprises readers when the body looks like ordinary statements.

## Open questions

1. Should a fresh brand in a result type have a shorter form than `exists<'b> Arena<'b>`, for example `Arena<'new>`?
2. Do type existentials also open at `let` (RFC-0274), or only brand existentials?
3. Keyword: `with` (Koka, RFC-0113), `use` (Gleam), or `using`?
4. Is `with` allowed in every block, or only in function bodies and blocks that end in a value?
5. Does RFC-0113's `with (x) { }` become `with provide(x);`, or keep its block?
6. Answered 2026-12-18 and revised 2026-12-21 (language owner): a brand is an anchor opened at a binding, written
   `'name` and declared `<'b>`, with `'_` for an anonymous one, as Rust writes lifetimes (RFC-0067). It is a hidden
   parameter of an RFC-0274 existential (its section 1) and holds no loans; a value that also needs a loan of the binding
   takes an ordinary anchor (RFC-0067 section 5).

## Decision

**Outcome:** *(pending)*
