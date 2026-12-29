---
id: rfc-0313
title: "Bitwise Operators and Integer Literal Bases"
date: '2026-12-29'
status: under-review
bucket: core
tracking: 'https://github.com/metel-lang/metel-core/issues/2623'
---

> **Status — under review (2026-12-29).** Drafted at the language owner's request and committed the same day to the
> v0.18.0 stage Numeric and operator model (metel-core#2623), so it is under review (PROCESS.md). Nothing here is
> accepted or implemented.

## Summary

Integers gain the bitwise operators `&`, `|`, `^`, `<<`, `>>` and `!`, their compound assignments, and literals in base
16, 8 and 2:

```metel
const READ: u32 := 0b100;
const WRITE: u32 := 0b010;

fun can_write(mode: u32) -> boolean { mode & WRITE != 0 }       // (mode & WRITE) != 0

fun pack(r: u8, g: u8, b: u8) -> u32 {
    ((r as u32) << 16) | ((g as u32) << 8) | (b as u32)
}

var flags: u32 := 0;
flags |= READ;
let low_byte := (0xDEAD_BEEFu32 >> 8) & 0xFF;                  // 0xBE
```

Each operator is an aspect call, as RFC-0011 makes arithmetic, and on the integer types it is an intrinsic operation
(RFC-0249). Bitwise operators bind tighter than comparison, so the C mistake `x & MASK == 0` reads as intended, and
mixing them with arithmetic or with each other needs parentheses. A shift by a negative amount or by at least the
type's width panics, as overflow does. `boolean` keeps `&&`, `||` and `!` as its only spelling.

---

## Motivation

1. **Systems code needs them.** Flags, masks, packed formats, hashing, checksums, bit sets, protocol headers and
   hardware registers are written with bitwise operators in every systems language. Metel has none, and no base other
   than decimal for literals, so `0xFF` or a bit mask cannot be written readably.
2. **The spec already assumes them.** `spec.declarations.variables.constants` lists "the arithmetic, bitwise,
   comparison and logical operators" among a constant's operations, and RFC-0249 lists bitwise operators among the
   intrinsic scalar operators. Neither exists in the grammar (`spec.grammar`) or the operator table
   (`spec.lexical`), so the spec names operations that do not exist.
3. **Integrated RFCs reserved room for them.** RFC-0258 chose `>->` for composition because `<<` and `>>` are expected
   for shifts, and RFC-0154 left the ambiguity of `|` against a pipe closure to the RFC that adds `|`.
4. **Libraries need the aspects.** A bit set, a flags type or a big integer implements `|` and `&` through the same
   aspects as the integers, as RFC-0011 does for `+`.

---

## Proposal

### 1. The operators

| Operator | Meaning | Aspect, lang key | Compound | Aspect, lang key |
|---|---|---|---|---|
| `a & b` | bitwise and | `BitAnd<Rhs = Self>`, `bit_and` | `a &= b` | `BitAndAssign`, `bit_and_assign` |
| `a \| b` | bitwise or | `BitOr<Rhs = Self>`, `bit_or` | `a \|= b` | `BitOrAssign`, `bit_or_assign` |
| `a ^ b` | bitwise exclusive or | `BitXor<Rhs = Self>`, `bit_xor` | `a ^= b` | `BitXorAssign`, `bit_xor_assign` |
| `a << n` | shift left | `Shl<Rhs>`, `shl` | `a <<= n` | `ShlAssign`, `shl_assign` |
| `a >> n` | shift right | `Shr<Rhs>`, `shr` | `a >>= n` | `ShrAssign`, `shr_assign` |
| `!a` | complement | `Not`, `not` | — | — |

The aspects follow RFC-0011: an associated `Output`, the operand modes it settles (proposed there: declared by
value, an implementation may borrow), and a separate aspect for each compound assignment, with a method on `&var self`
(RFC-0011, Operand modes, rule 4). For example:

```metel
@lang::bit_or pub aspect BitOr<Rhs = Self> { type Output; fun bit_or(self, rhs: Rhs) -> Self::Output; }
@lang::shl    pub aspect Shl<Rhs>          { type Output; fun shl(self, n: Rhs) -> Self::Output; }
@lang::not    pub aspect Not               { type Output; fun not(self) -> Self::Output; }
```

The declarations are illustrative; their final shape is RFC-0011's. **`!` is one operator, `Not`,** for `boolean`
(logical complement, as today) and for the integers (bitwise complement), so `!` has one meaning: the complement of its
operand. RFC-0011 lists a `Not` aspect among its open questions; this RFC answers it for both types.

std implements `BitAnd`, `BitOr`, `BitXor` and `Not` for each integer type `I` with `Rhs = I` and `Output = I`, and
`Shl` and `Shr` for each integer type with every integer type as `Rhs` (section 3). On the integer types every one of
them is an intrinsic operation, as RFC-0249 states for scalar operators: the implementation names the operation and
does not replace it, so a constant may use them (section 6).

### 2. Precedence and grouping

The bitwise operators bind tighter than comparison and looser than unary operators and `as`. They do **not** combine
with arithmetic operators or with each other without parentheses:

| Expression | Reads as |
|---|---|
| `x & MASK == 0` | `(x & MASK) == 0` |
| `a \| b \| c` | `(a \| b) \| c`: one operator repeated is a chain |
| `!x & y`, `x as u32 << 2` | `(!x) & y`, `(x as u32) << 2` |
| `a & b \| c` | error: write `(a & b) \| c` or `a & (b \| c)` |
| `a + b << 2`, `a << 2 + b` | error: parentheses required |
| `a << 1 << 2` | error: a shift does not chain |

This is the rule of a **partial order** of precedence, as Carbon has: each pair of operators either has an order or
must be parenthesized. The languages that rank every operator disagree: C places `&` below `==`, Rust places it above
`==` and below `+` and the shifts, Go places it with `*`, and Swift places shifts above `*`. Readers carry one of those orders
from another language. Requiring parentheses where they disagree makes each expression read the same to all of them,
at the cost of parentheses in mixed expressions, where they are good style anyway.

```text
BitwiseExpression → BitOperand "<<" BitOperand
                  | BitOperand ">>" BitOperand
                  | BitOperand ( "&" BitOperand )+
                  | BitOperand ( "|" BitOperand )+
                  | BitOperand ( "^" BitOperand )+
                  | TermExpression
BitOperand        → CastExpression
CompositionExpression → BitwiseExpression ( ">->" BitwiseExpression )*
AssignOp          → … | "&=" | "|=" | "^=" | "<<=" | ">>="
```

A `BitOperand` is a cast, a unary expression or a primary, never a `+`, `*` or another bitwise operator, so
`a & b + c` and `a + b & c` do not parse and the error asks for parentheses.

**Tokens shared with other forms.** Each is decided by whether the parser expects an operand or an operator, as `-`
and `*` already are:
- `&` in operand position is a borrow, after an operand it is bitwise and: `a & &b` is `a & (&b)`;
- `|` in operand position opens a pipe closure (RFC-0154), after an operand it is bitwise or. A pipe closure is an
  ordinary primary, as RFC-0154 requires, so `a | |x| x` parses and is rejected by its types;
- `||` and `&&` stay logical, as one token each, after an operand; `a | |` is not a token sequence any operator uses;
- `>>` and `>>=` in type position close two generic argument lists, as in `List<List<i64>>`: the parser splits the
  token there, as Rust's does;
- `^` is used by no other form, since RFC-0140's `^` effect syntax was reconciled to `effects` (metel-core#2139);
- `~` is not used: bitwise complement is `!` (section 1), and `~` stays the bound form `~Sized` (RFC-0172).

### 3. Integer semantics

**Representation.** A signed integer type holds its values in two's complement, and the bitwise operators act on that
representation. The spec states this for the first time; `as` between integer types already assumes it, since
`1000 as i8` is `-24` (`spec.types.ascription-and-casting`).

**`&`, `|`, `^` and `!`** act bit by bit and never fail.

**Shifts.** For `a << n` and `a >> n` on an integer type of width `W` bits:
- `n` may have any integer type; it is not converted to `a`'s type, so `x << i` needs no cast;
- `n < 0` or `n >= W` **panics**, as overflow does (`spec.types.sized-numeric-types.dynamics-1`, RFC-0142). A shift
  by the full width has no agreed meaning: C leaves it undefined, x86 masks the amount, and Rust panics in debug
  builds and masks in release. Metel has no build modes, and panics, as it does for overflow;
- `<<` moves bits towards the most significant end and fills with zeros; bits shifted out are discarded, and this is
  not overflow, so `0x80u8 << 1` is `0`. This is the rule of Rust, Go, Swift and Zig's `<<`;
- `>>` on an unsigned type fills with zeros (logical); on a signed type it fills with the sign bit (arithmetic), so
  `-8i32 >> 1` is `-4`.

Shifts that wrap the amount, or report a bit lost by `<<`, are methods of RFC-0142's `checked_` and `wrapping_`
families (`checked_shl`, `wrapping_shl`), specified with them.

### 4. Integer literal bases

An integer literal may be written in base 16, 8 or 2:

```metel
0xFF            // 255, hexadecimal; digits 0-9, a-f, A-F
0o755           // 493, octal
0b1010_0101     // 165, binary
0xDEAD_BEEFu32  // a suffix as on a decimal literal
```

- The prefix is lowercase (`0x`, `0o`, `0b`); hexadecimal digits may be either case.
- `_` separates digits as in a decimal literal, and at least one digit follows the prefix.
- A suffix pins the type as for a decimal literal (`spec.lexical.literals.legality-1`). A hexadecimal literal has no
  float form, so `0x1f32` is the integer `0x1F32`, not `1` with a suffix.
- The value must fit the type it adopts, as for decimal literals (`spec.lexical.literals.legality-6`, `P0002`): `0xFFi8`
  is an error, since 255 does not fit `i8`. A bit pattern of a signed type is written through its unsigned type,
  `0xFFu8 as i8`, which is `-1`.

### 5. `boolean`

`&`, `|` and `^` are not implemented for `boolean`. `&&` and `||` are its conjunction and disjunction, and `!` its
negation (section 1). Rust's non-short-circuiting `&` and `|` on `bool` would be a second spelling of each with a
difference in evaluation that the reader must notice; exclusive or of two booleans is `a != b`.

### 6. Constants

A constant may apply the bitwise operators to integers, as it may the arithmetic ones: they are intrinsic operations on
primitive scalars (RFC-0249, RFC-0297 section 1). A shift that panics in a constant is a compile-time error, as an
overflowing constant expression is. With this RFC, `spec.declarations.variables.constants` describes operators that
exist.

---

## Specification changes

- `grammar.md`: `BitwiseExpression` and `BitOperand` (section 2); `CompositionExpression` takes `BitwiseExpression`;
  `UnaryExpression` keeps `!`; `AssignOp` gains five forms; the integer literal production gains the three bases.
- `lexical.md`:
  - the operator table gains a *Bitwise* row (`&`, `|`, `^`, `<<`, `>>`, `!` on integers) and five compound forms;
  - *Literals* gains section 4, with a legality rule for the prefixes, digits and separators;
  - the token rules of section 2, `>>` split in type position included.
- `types/primitives.md`: two's complement (section 3), and the dynamic semantics of the bitwise operators and shifts,
  with the panic of a shift out of range beside the overflow rule.
- `declarations/variables/constants.md`: unchanged in wording; section 6 makes it true. Until this RFC is integrated,
  its mention of bitwise operators needs a Pending note naming metel-core#2623.
- `attributes/lang-items.md`: the eleven lang keys of section 1.
- `functions/closures`: a cross-reference to section 2's rule for `|` (RFC-0154).

---

## Interactions

- **RFC-0011** (under review). Gives the aspects their shape, `Output` and operand modes; this RFC adds eleven
  operator aspects in that shape and answers its question on `Not`.
- **RFC-0142** (under review). Overflow and division panic unconditionally; a shift out of range does too. The
  `checked_` and `wrapping_` shifts belong to its families.
- **RFC-0249** (integrated). Scalar operators stay intrinsic; the bitwise ones already appear in its list.
- **RFC-0297.** Constants may use intrinsic scalar operators (section 6).
- **RFC-0154** (implemented). `|` against a pipe closure, decided by operand position (section 2).
- **RFC-0258** (integrated). `>->` left `<<` and `>>` to shifts.
- **RFC-0172.** `~` stays the bound form; bitwise complement is `!`.
- **RFC-0140, metel-core#2139.** `^` is free since effects are written `effects`.

---

## Non-goals

- Bit-manipulation methods: `count_ones`, `leading_zeros`, `trailing_zeros`, `rotate_left`, `rotate_right`,
  `swap_bytes`, `reverse_bits`, `to_be`/`to_le`. These are std methods on the integer types, a follow-up in Standard
  library additions.
- `checked_` and `wrapping_` shifts (RFC-0142).
- Bitwise operators on floats, on `char` or on `boolean` (section 5).
- An and-not operator (Go's `&^`): `a & !b` says the same.
- A bit-set or flags type in std. Section 1's aspects let a library write one.

---

## Alternatives considered

1. **C's precedence** (`&` below `==`). Rejected: `x & MASK == 0` is a known source of bugs, which Rust, Go and Swift
   each fixed by ranking `&` above `==`.
2. **Rust's, Go's or Swift's levels** (`&` with `*`, `|` and `^` with `+`; Swift's shifts above `*`). A total order that avoids
   the C mistake, but readers from these languages expect different orders for `a & b + c` and `a + b << 2`. Parentheses
   where the languages disagree serve all of them (section 2).
3. **`~` for complement**, as C, Go's `^x` and Swift have. Rejected: `!` on integers keeps one complement operator and one
   aspect, `Not`, and `~` already means a relaxed bound (RFC-0172).
4. **Masking the shift amount** (`n % W`), as x86 and Java do. Rejected: a wrong shift becomes a silent wrong value;
   `wrapping_shl` offers it explicitly (RFC-0142).
5. **Shift amount of a fixed type** (`u32`, as Rust's methods take). Rejected: `x << i` with `i: i64` would need a
   cast in every loop; any integer type is accepted, and its value is checked (section 3).
6. **`&` and `|` on `boolean`.** Rejected (section 5).
7. **Methods only** (`a.bit_and(b)`, as Ada and early Kotlin). Rejected: masks and packing read badly as method chains,
   and every systems language has the operators.

| Language | `&` vs `==` | Mixing with arithmetic | Complement | Shift amount `>= W` | Signed `>>` |
|---|---|---|---|---|---|
| C | `&` below `==` | ranked | `~` | undefined behaviour | implementation-defined |
| Rust | `&` above `==`, below `+` and shifts | ranked | `!` | panic in debug, mask in release | arithmetic |
| Go | `&` with `*` | ranked | `^x` | result is 0 (or sign fill) | arithmetic |
| Swift | `&` with `*`, shifts above | ranked | `~` | `<<`, `>>` saturate to 0 or sign; `&<<` masks | arithmetic |
| Zig | ranked | ranked | `~` | the amount's type is `Log2Int`, so it cannot be out of range | arithmetic |
| Carbon | partial order | parentheses required | `^x` | | |
| **Metel** | above `==` | parentheses required | `!` | panic | arithmetic |

---

## Open questions

1. **Shift amount type.** Any integer type (section 3), or a single one, such as `u32`, with literals inferred to it?
   Zig's `Log2Int` makes an out-of-range shift a type error, at the cost of casts.
2. **Chaining shifts.** Section 2 forbids `a << 1 << 2`. Is a chain of one shift operator, read left to right, clear
   enough to allow?
3. **Octal.** Keep `0o`, or drop it until a use appears? Its main use is file permissions.
4. **Compound assignment of a mixed pair.** `a <<= n` with `n` of another integer type follows section 3; the other
   compound forms take `Rhs = Self`. Is that asymmetry acceptable?

---

## Decision

**Outcome:** *(pending)*
