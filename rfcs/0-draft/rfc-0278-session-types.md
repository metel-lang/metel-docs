---
id: rfc-0278
title: "Session Types"
date: '2026-12-04'
status: draft
bucket: extended
---

## Summary

A session type describes a conversation between two fibers: who sends what, in which order, and when it ends. Each step
consumes the channel and returns a channel for the rest of the conversation. A program that sends the wrong message, or
stops in the middle, is rejected.

This RFC proposes to write session types as a library on top of linear types, with no new language feature, and to use
that library as a test of the kernel. It is exploratory. Nothing here is accepted, and nothing waits for it.

## Motivation

A channel `Chan<T>` (RFC-0003) carries messages of one type. Protocols have an order: log in, then send requests, then
close. Today the order would be checked at run time, if at all.

It is also a good test. A session needs linear values, generic types with associated types, recursive types and choices at
the same time. If one of them is missing a rule, this library shows it.

---

## 1. The library

```metel
linear struct Send<T, Next> { .. }     // send a T, then continue as Next
linear struct Recv<T, Next> { .. }     // receive a T, then continue as Next
linear struct End { .. }               // close

aspect Session { type Dual: Session; }
extend<T, N: Session> Send<T, N>: Session { type Dual := Recv<T, N::Dual>; }
extend<T, N: Session> Recv<T, N>: Session { type Dual := Send<T, N::Dual>; }
extend End: Session { type Dual := End; }

fun open<S: Session>() -> (S, S::Dual);     // the two ends
```

Every method takes `self` and returns the rest:

```metel
type Add := Recv<i64, Recv<i64, Send<i64, End>>>;

fun serve(c: Add) {
    let (a, c) := c.recv();
    let (b, c) := c.recv();
    let c := c.send(a + b);
    c.close();
}
```

| Mistake | Why it is rejected |
|---|---|
| Sending before receiving | `Recv` has no method `send` |
| Using an end twice | it was moved |
| Leaving out `close` or the last `send` | the rest is linear and must be consumed |
| Two ends that do not fit | `open` gives one end and its dual |

## 2. Choices

One side chooses, and the other side follows. The choice is a message whose content is the rest of the conversation:

```metel
linear enum Request {
    Add { rest: Recv<i64, Recv<i64, Send<i64, End>>> },
    Quit { rest: End },
}
```

The receiver matches on it and gets the right channel in each arm. The sender creates the two ends for its choice and
sends one of them. A union (RFC-0165) can replace the enum when the cases need no names.

## 3. Repetition

A protocol that repeats refers to itself:

```metel
linear enum Request {
    Next { rest: Recv<i64, Send<i64, Recv<Request, End>>> },
    Quit { rest: End },
}
```

The type is recursive through a declared name, which Metel allows. It is also the hardest part: the checker has to compute
`Dual` of a type that contains itself. The names keep this finite, because `Dual` of `Recv<Request, ..>` does not look
inside `Request`.

## 4. What the language must provide

| Need | Where |
|---|---|
| A value that must be consumed, also as a field and in an enum | RFC-0089 |
| A linear value sent through a channel | RFC-0003 |
| Associated types that are computed from other associated types | Associated types with bounds, and inference through them |
| A linear value held by a closure that starts a fiber | RFC-0194 |
| Generic code over a type that may be linear | RFC-0089, RFC-0260 |

## 5. Failure

A fiber that panics has not finished its conversation. Linear values cannot simply be dropped, and the other side must not
wait for ever. Proposed: a panic closes the channel, and the next operation on the other side fails. Whether `recv` then
panics or returns a `Result` decides how the library looks. The same question exists for every linear value during a
panic (RFC-0014).

## 6. What is not promised

Two fibers with two conversations can each wait for the other. Session types between two sides do not exclude this
when a fiber holds several channels. Conversations with more than two sides are also out of scope.

---

## Prior art

- Honda, Vasconcelos and Kubo (1998) introduced session types for two sides. Caires and Pfenning (2010) related them to
  linear logic, which also excludes deadlocks when the channels of a program form a tree.
- A Rust library (Jespersen, Munksgaard and Larsen, 2015) encodes them in ordinary types. Rust values can be forgotten, so
  an unfinished session is only found at run time. Linear types close this gap.

## Alternatives considered

1. **Protocols in the syntax**, such as `protocol Add { recv i64; recv i64; send i64 }`. Easier to read, with better errors.
   It can be added later, with the library types as its meaning.
2. **One channel type with the protocol as a comptime value** (RFC-0132). The protocol could then be printed and checked by
   ordinary code. The methods would need types computed at comptime (RFC-0272).

## Open questions

1. Section 5: what does the other side see?
2. Can a session be packed behind a common type, so that a list of connections in different states can be stored
   (RFC-0274)?
3. Is the message for a wrong step understandable? "no method `send` on `Recv<..>`" may be enough.
4. Does it work between processes? The type says nothing about the other program, so the first message would have to
   agree on the protocol.

## Decision

**Outcome:** *(pending)*
