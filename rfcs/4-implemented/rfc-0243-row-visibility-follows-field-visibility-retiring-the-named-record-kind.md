---
id: rfc-0243
title: "Row Visibility Follows Field Visibility: Retiring the Named Record Kind"
date: '2026-11-19'
status: implemented
updated: '2026-12-10'
tracking: 'https://github.com/metel-lang/metel-core/issues/2099'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2138'
impl_status: implemented
coverage:
  "1": { spec: "spec.types.generics.row-bounds.legality-4" }
  "2": { spec: "spec.declarations.records.legality-1" }
---

> **Status — under review (2026-11-19).** Given a design-settlement tracker (2026-11-19, #2099); unmilestoned

> **Status — accepted (2026-11-30).** Accepted as a cluster with RFC-0208, 0243, 0253 and 0254 for the v0.17.0 stage Row visibility and named records, after five adversarial review rounds (language owner, 2026-11-30)

> **Status — integrated (2026-11-30).** Integrated into reference/spec/ with the rest of the Row visibility cluster (RFC-0208, 0243, 0253, 0254); unimplemented parts carry Pending markers

> **Status — implemented (2026-12-10).** Implemented in v0.17.0 (Row visibility and named records); the implementation issue is closed.

## Summary

A struct and a `record` are the same declaration except for one bit (RFC-0120): a `record`'s declared row is visible to
structural matching, and because publishing the row publishes its fields, every field of a `record` is public. This RFC asks
whether that bit deserves a separate declaration kind, now that three things have changed since RFC-0120 and RFC-0137 argued for
it: named views name, narrow and destructure a struct's row (RFC-0109, RFC-0144, RFC-0146 to RFC-0148); the opt-in for
row-conditional impls moves from the declaration kind to an explicit, per-grant check (RFC-0202 section 6, RFC-0250
section 0 — RFC-0209's own header-entry proposal for this is superseded); and RFC-0202 needs tuple structs to satisfy
row predicates.

It lists every option discussed, with worked examples of what each gains and costs, and states a non-binding lean for what is
left after the decisions below. **The core questions are decided** (2026-11-25): bounds see the public row, the `record`
declaration kind is retired, and a nominal type must explicitly opt in to a row-based aspect *implementation*. The opt-in
mechanism is deferred, all of it, including RFC-0250 section 0's narrow named form (language owner, 2026-11-28): v0.17.0
ships no way for a nominal type to receive a row-based implementation, and a struct migrated from a `record` loses any
blanket match it had, an accepted break (see Migration). Residual matching is decided (open question 5). What remains
open is enums (RFC-0210), grants and derivation selection (RFC-0250), opaque views (RFC-0252) and aspects on residuals
(RFC-0214, RFC-0217); a few non-blocking tooling questions were pruned rather than carried forward (see Open
questions). The Settled design block in Design space states what is accepted: each nominal type has an interface
row (its public fields) and a representation row (all fields, where visible); bounds see the first and read only,
residuals anchored on a named type see the second, and a struct converts to its anonymous row only explicitly, by
an owned spread `.{ ..s }`, where all its fields are visible.

This is a design draft, now mostly settled. Proposed row bounds and binders follow RFC-0208. Other new spellings below are illustrative.

---

## Motivation

### What `record` is today

RFC-0120: `record X { … }` is identical to `struct X { … }` in every respect except that its brand is *structurally visible*, so
its declared row satisfies row bounds (RFC-0118) and is matched by row-conditional impl resolution (RFC-0121). A plain struct's row
is never visible to either (RFC-0137 section 3). Checked against the current build on 2026-11-19:

```metel
struct Handle { fd: i64, name: String }
record NamedHandle { fd: i64, name: String }
fun wants_a_record<record T: .{ .fd: i64, .. }>(t: T) -> i64 { t.fd }

wants_a_record(r)   // r: NamedHandle, accepted
wants_a_record(h)   // T0012: `Handle` is a struct, but a struct never satisfies a row bound;
                    //        declare it as a `record` instead
```

### What changed

1. **Views.** RFC-0109 names a residual (`view TicketView for Ticketing { golden_tickets }`), RFC-0144 destructures a reference into
   disjoint sub-references, and RFC-0146 to RFC-0148 bind a method's receiver to a row parameter with a bound. A struct's row is
   already named, narrowed and bound-matched inside its module. RFC-0109 section 8 says its own rule for the module boundary is
   "deliberately blunt: it forbids rather than hides", and names the missing piece: *opacity*.
2. **RFC-0209 (superseded by this RFC and RFC-0250, metel-core#1790).** Proposed row visibility as a property of a
   (type, aspect) pair, granted by a header entry (`: A` or `derives A`, RFC-0207), with a `record` gated the same way
   for marker and derivable aspects. That mechanism is what first identified `record`'s two remaining capabilities: (a)
   satisfying a row *bound* on a function parameter, and (b) matching the blanket `extend`s of *plain* aspects (granted
   by `extend` only). Neither capability is settled by RFC-0209's own mechanism anymore — (a) is this RFC's own
   Decisions block, and (b) is RFC-0250 section 0's named `using` form.
3. **RFC-0202.** A struct never satisfies a row bound, so a tuple struct (RFC-0151 section 7) cannot satisfy `Tuple` or `Dense`
   without the colon-list's checked `satisfying` entry (RFC-0202 section 6), now specified but not in v0.17.0.
4. **No partial exposure.** A struct cannot expose some fields to matching, and a `record` must publish all of them. A type with a
   public `token` and a private `user` can be neither matched on `token` nor kept private on `user`.
5. **Core and the formal model.** RFC-0241 would carry one nominal-with-row kind instead of two that differ by a flag.

### The cost of keeping the kind

A third declaration kind, a parallel spec chapter (`spec.declarations.records`), a one-way "upgrade" path from struct to record,
two code paths for the same representation, and the keyword's second job as a generic parameter kind (`<record T: …>`, RFC-0186,
RFC-0208), which the declaration kind makes easy to confuse.

---

## Background: the rules in force

| Source | Rule |
|---|---|
| RFC-0120 | `record` differs from `struct` by one bit: its row is visible to bounds and row-conditional impls. All fields of a record are public and carry no modifier. Upgrading struct to record is a one-way door. |
| RFC-0137 section 3 | Every struct has a `(brand, row)`. Having a row is universal; *visibility to structural matching* is opt-in, fixed at declaration, and inherited by every residual and view. Even a full-width projection `h.{ .fd, .name }` does not satisfy a bound. |
| RFC-0109 section 8 | Residuals do not widen visibility. A private field's name may not be written in a residual type outside its module, nor in a public signature (`spec.modules.visibility.legality-3` and `legality-8`). |
| RFC-0119 | `ToRecord`/`FromRecord` are by-value, zero-cost relabellings. `to_record()` is legal only where *every* field is visible at the call site, and its result always names the full row. The struct never implicitly satisfies a row bound. |
| RFC-0221 | A name is dotted when it is a label of a row, and bare when it is a member a nominal type declares for itself. |

---

## 1. Design space

**Decisions for this review (2026-11-25).** Structural bounds see the public fields of
the matched type, consistently inside and outside its declaring module. An exact bound
requires that public row to contain exactly the listed fields; `..` permits more. Exactness
asserts nothing about private fields and does not grant access to or construction of them. A
nominal type must explicitly opt in to a row-based aspect implementation. Anonymous
records continue to match applicable row implementations automatically. A derive request
authorizes its selected derivation to inspect the target's private fields, without exposing
those fields to ordinary structural bounds (a direction only: no new authority ships in v0.17.0,
Settled design point 7). The mechanism selecting the derivation
(RFC-0250, RFC-0238) and the treatment of residual aspects (RFC-0214, RFC-0217) remain open. These decisions refine the options below.
For a residual or named view, structural matching sees the intersection of the fields
present in the residual and the public fields of its brand. The named `record`
declaration kind is retired (language owner, 2026-11-25).
Migrated named records may lose plain-aspect implementations previously obtained through
row-based blanket matching; that breaking change is accepted (language owner,
2026-11-25). A future explicit grant mechanism remains open.

**Scope decision (language owner, 2026-11-25):** row-based implementations for nominal
types and their explicit selection mechanism are deferred from this settlement. The
explicit-opt-in decision remains a constraint on a future design, not a feature being
integrated now. RFC-0250 explores one possible mechanism. Existing compiler-provided
derivations remain governed by the current specification. Migration must document the
accepted loss of named records' automatically matched plain-aspect behavior.

**Deferral (language owner, 2026-11-28):** RFC-0250 section 0's named `using` grant, briefly
committed to v0.17.0 as a migration bridge (2026-11-26), is deferred with the rest of RFC-0250.
The scope decision above stands without exception: v0.17.0 retires the `record` kind and lets
bounds see the public row, and no nominal type receives a row-based implementation, named or
otherwise. Where the options and examples below cite RFC-0250 section 0 or RFC-0202 section 6
as a grant, they describe the deferred design, not what ships.

**Settled design for acceptance (language owner, 2026-11-28).** What v0.17.0 integrates and implements from this
RFC, after an adversarial review of it and its siblings (RFC-0253, RFC-0254). This block is authoritative where the
options, examples and lean below say otherwise.

**Two rows per type.** Every nominal type has an *interface row*, its public fields, the same everywhere, and a
*representation row*, all its fields, visible only where every one of them is visible. An anonymous record's two
rows coincide: it has no private fields, no brand and no `Drop`. The interface row supports reading, borrowing and
structural matching; the representation row supports narrowing, moving fields out, `Drop` receivers and
construction. Points 1 to 3 are one rule: **a structural requirement on a type the code does not know sees the
interface row; one anchored on a type the code names sees the representation row, and is legal only where that
representation is visible.**

1. **Requirements on an unknown type see the interface row.** Bounds on type parameters and row binders, and the
   conditions of row-conditional impls, see a type's extracted row as RFC-0254 section 1 defines it: public fields
   only, the same inside and outside the declaring module; for a residual or named view, its present fields
   intersected with its brand's public fields. An exact bound constrains only that public row.
2. **Requirements anchored on a named type see the representation row.** A residual written on a named nominal type,
   `Handle.{ .fd }`, `Handle.{ .fd, R }`, or the same through `Self` or an alias that expands to one, narrows that
   type's full row, private fields included, and is legal only where that representation is visible: every field it
   names must be visible there (`spec.modules.visibility.legality-3`). This is what RFC-0146 to RFC-0148's receivers
   and `spec.ownership.drop-dispatch-against-a-narrowed-residual.legality-3` rely on:
   `fun drop<..R>(&var self: Self.{ .fd, R })` works on a private `fd` (the spec's current spelling of the same
   receiver is `Self.R where R: { fd, .. }`, respelled at integration). It is not a `Self` exception: `Self` is a name
   for the type. It does not revive E6's rejected site-visible row, because an anchored requirement is fixed where it
   is written; a caller elsewhere can name it only if it involves public fields (otherwise `T0009`), so its meaning
   never varies by caller. RFC-0253 checks aliases by the same rule.

   **An open tail binds the representation remainder (language owner, 2026-11-29).** In `Handle.{ .name, R }`, `R`
   binds every remaining field of `Handle`, private ones included. `R` is *opaque* wherever the anchor's declaration
   has a field, not named in the residual, that is not visible in the module that declares `R`'s binder; this is
   decided at the definition (declared fields do not depend on type arguments) and never by what `R` binds at a call.
   An opaque `R` cannot be formed into `.{ R }`, extracted or spread; it may not appear in any `where` clause (bound,
   absence, equation or aspect bound) and may not be given an explicit row argument, so outside code cannot probe a
   private field's name or type; it is only inferred, and diagnostics print its private part elided, as for
   inferred residuals (RFC-0253). It can only be passed on in another residual anchored on the same type. A `pub`
   signature may mention such an `R` only inside an anchored residual of the same type, which extends
   `spec.modules.visibility.legality-8`. Open tails stay parameter-only
   (`spec.types.generics.open-rows`: a tail in a return type, an annotation, a field or under `&` is a parse error);
   the receiver form `&var self: Self.{ .fd, R }` is admitted by the stage "Narrowed drop receivers" (RFC-0147),
   which owns that amendment:

   ```metel
   // Handle's module
   pub struct Handle { pub name: String, fd: i64 }
   pub fun rows<..R>(h: Handle.{ .name: String, R }) -> .{ .name: String, R } { .{ ..h } }
                                       // error: a pub signature exposes `R`, which binds the private `fd`
   pub fun fwd<..R>(h: Handle.{ .name: String, R }) -> String { inner(h) }   // OK: R is only passed on
   // outside Handle's module:
   fun probe<..R, ..Rest>(h: Handle.{ .name: String, R }) where R = ..{ .fd: i64, Rest } { }
                                       // error: an opaque `R` may not appear in a `where` clause
   ```
3. **Moving and writing need the representation, so a bound only reads (language owner, 2026-11-28 and
   2026-11-29).** A bound on an unknown `T` gives the interface. A field reached through an abstract `T` can be read,
   copied if its type is Copy, or shared-borrowed. It is never moved out, assigned, or `&var`-borrowed: `T` may be a
   shared reference (`..&Session` is `..Session`, and write access through references comes from the innermost
   layer, `spec.expressions.references`), a `Drop` type or a type with private linear state, and the body is checked
   once (RFC-0173). A pattern against a value of type `T` treats it as a place: it always needs `..`, binds only by
   copy or shared borrow, and neither consumes nor discards the value; `spec.types.generics.row-bounds.legality-7`
   ("discards the rest") is amended accordingly (RFC-0254 section 2). Code that moves or mutates fields generically
   works on an anonymous record: `fun take_row<..R>(v: .{ .name: String, R })` owns its argument, and
   `fun set<..R>(v: &var .{ .token: Token, R })` writes through it. A bound says what the code can see; a row type
   says what it owns.
3a. **Conversion to a row is explicit (language owner, 2026-11-28; explicit since 2026-11-30).** A value of a nominal
   type never becomes an anonymous record implicitly: not at a call, a `let` annotation, a return, a field
   initializer, a container element or a branch. The conversion is written as an owned spread, `.{ ..s }`, or with
   updates, `.{ ..ledger, .owner = name }`. A value spread is shorthand for the field accesses it stands for where it
   is written (RFC-0254 section 1a, language owner 2026-11-30): it carries every field reachable there. When every
   field is reachable, the owned spread is the whole conversion: the value is consumed (copied, if it is Copy), its
   brand is forgotten and every field is transferred; the fields the literal replaces are then dropped as for any
   owned record spread (`spec.types.generics.open-rows.legality-4`). When some field is not reachable, the owned
   spread would leave it behind in a residual, which is RFC-0255's deferred case B and is rejected in v0.17.0.
   - **Conditions** (checked against the concrete type where the spread is written): the value is owned; every field
     is visible there, so a struct with a private field converts only in its own module; its type has no `Drop` impl
     (`T0036`, as today). Field types are not restricted (2026-11-30): a whole-value spread is total destructuring,
     which `spec.ownership.ownership-classes.legality-6` already allows for a value that is not known `Discard`, and
     the anonymous record carries any linear field's obligation forward. A field the literal *replaces* must be
     `Discard` when the struct is not known `Discard` (`spec.types.generics.open-rows.legality-4`). So
     `struct Wrap<U> { pub v: U, pub n: i64 }` spreads in generic code, `.{ ..w }`, and replacing `v` there needs
     `U: Discard`. A value whose type is a type parameter or an unresolved associated type is never spread by value
     (RFC-0254 section 1a).
   - **Borrowed row views do not convert.** `&.{ …R }` and `&var .{ …R }` accept only anonymous-record referents
     (language owner, 2026-11-29). A borrowed struct goes to a bounded `&T` (point 3, read-only) or is copied by a
     borrowed spread, `.{ ..&s, … }`, which copies the reachable fields (RFC-0254 section 1a).
   - **Diagnostics.** The owned and borrowed spreads of one source carry the same fields at the same place and differ
     only in ownership, so the errors point between them:
     - a struct meeting an anonymous-record type suggests `.{ ..person }` where that is legal, and otherwise
       `.{ ..&person }` when the reachable fields are Copy;
     - `T0033` on a borrowed spread mentions the owned form when it is legal there;
     - an owned spread rejected because a private field would remain (case B) suggests the borrowed form, or a
       projection of the public fields, `.{ ..&person.{ .name, .id } }`;
     - a call `f(..s)` (RFC-0256, which expands fields into arguments) whose labels match no parameter, made to a
       callee with one record parameter, suggests `f(.{ ..s })`.

   Making the conversion explicit keeps the brand under the same rule as the rest of the language: residuals are
   never narrowed implicitly at a call (`spec.ownership.passing-a-residual-to-a-function.legality-1`), and RFC-0255
   admits no implicit spreading by argument type. Consumption and the loss of the brand's methods and aspects are
   visible where they happen. Nothing else needs an exception: method receivers, impl matching, overload resolution,
   containers and inference never see a conversion, because none exists implicitly. The spec's implicit conversion
   of named records (`spec.types.generics.open-rows`, "converting an owned branded record to its anonymous row", and
   the nominal-argument case of `legality-3`) is removed with the `record` kind. This is not RFC-0255's case B,
   which concerns partial extraction with replacement and stays deferred there.

   ```metel
   struct Ledger { pub entries: List<i64>, pub owner: String }    // a migrated record
   take_row(ledger);                       // error: `Ledger` is not an anonymous record; write `.{ ..ledger }`
   take_row(.{ ..ledger });                // OK: ledger consumed, brand forgotten
   let next := .{ ..ledger2, .owner = "b".to_string() };         // OK: old owner dropped
   let o: Option<.{ .entries: List<i64>, .owner: String }> := Some(.{ ..ledger3 });

   pub struct Session { pub token: Token, pub id: i32, user: String }
   log_row(.{ ..session });                // outside the module: error, `user` is private here
   let s3 := .{ ..&session, .id = 2 };     // outside the module: copies the public `token`, replaces `id`; the
                                           // private `user` is not reachable here; needs `Token: Copy`
                                           // (inside the module it would copy `user` too, so `String` fails T0033)
   fun peek<..R>(v: &.{ .id: i32, R }) { … }
   peek(&session);                         // error: a borrowed row view takes anonymous records only
   ```
4. **The `record` declaration kind is retired.** `record X { a, b }` is rewritten by hand to `struct X { pub a, pub b }`;
   no migration tool ships. The `record` *parameter* kind is retired by RFC-0254 in the same stage.
5. **Row-based implementations, defined.** A row-based implementation is an impl whose target is a structural row
   (`.{ R }`, `.{ .x: T, R }`). In v0.17.0 no nominal type matches one: only anonymous records do. An impl whose target
   names a brand (`extend<..R> Session<R>: Describe where R: …`) is an ordinary nominal impl with a row-argument
   condition, unaffected. The explicit opt-in for nominal types (RFC-0250, including section 0) is deferred.
6. **The accepted break, enumerated (see Migration).** Std's record blankets for `Display`, `Clone` and `Copy`, and any
   user blanket over `.{ ..R }`, stop applying to migrated records.
7. **Derive authority.** Existing compiler derivations are unchanged. No new private-field authority ships; how a
   selected derivation is chosen and what it may inspect is RFC-0250's general case together with RFC-0238.
8. **Owners for what stays open.** Enums and variant rows: RFC-0210. Grants, provider selection and derivation
   selection: RFC-0250. Opaque views: RFC-0252. Aspects on residuals: RFC-0214 and RFC-0217.
9. **Spec work at integration.** Delete `spec.declarations.records`; amend the row-bounds rules (legality-1, -4, -7,
   -10), `spec.types.generics.open-rows` (the implicit branded-record conversion removed and borrowed views
   restricted, point 3a; nominal spread sources, RFC-0254 section 1a; legality-3 and -4), `spec.modules.visibility.legality-8` (opaque tails, point 2),
   field access through a type parameter (read-only, point 3), opaque tails in `where` clauses and diagnostics
   (point 2), the drop-receiver spelling in
   `spec.ownership.drop-dispatch-against-a-narrowed-residual.legality-3`, the narrowing rules that cite record
   visibility, RFC-0137 section 3's worked example, and T0012's text (E3).

Five questions, answered independently by the options below.

- **A. Declaration.** Is exposure a declaration *kind*, a *modifier or clause* on a struct, or *derived from field visibility*?
- **B. What does matching see?** The fields exposed by the declaration, the public fields, or the fields visible at the use site.
- **C. What does exposure grant?** (i) Row *bounds* on function parameters, where the caller passes the value explicitly. (ii) Blanket
  row-conditional `extend`s declared by a third party, which apply without the caller doing anything. (iii) Row-conditional impls the
  type's own module writes. (iv) Aspects that mean only shape (`Dense`, `Tuple`, RFC-0202).
- **D. Who consents?** The type's author (at the declaration), the impl's author (in the label names), the caller (by a conversion),
  or both parties through an explicit impl.
- **E. How do callers reach private parts of a row?** Not at all, or through a name the module chooses.

Row-conditional impls written by the type's own module (C iii) and shape-only aspects (C iv) raise no accident risk in any option
and are allowed throughout.

---

## Options

### Declaration and consent

**O1. Keep `record` as a declaration kind.** The status quo. No change to bounds or plain-aspect blanket impls.

**O2. Public row, ambient.** A struct's row, as seen by structural matching, is the row of its `pub` fields. It satisfies bounds and
matches blanket impls with no declaration. `record` is retired as a kind; "all fields public" is a struct whose fields are all `pub`.

**O3. Public row for bounds, nominal granting for impls.** Row bounds on function parameters see the public row (as O2). Foreign
blanket row-conditional impls apply to brandless rows only. A nominal type receives an aspect through an explicit,
shape-checked grant, split by whether the aspect has a body: a predicate aspect (no methods) is granted through the colon
list's checked `satisfying` entry (RFC-0202 section 6 — `struct T: satisfying A`, never `extend`); an ordinary,
by-reference-only aspect backed by an existing row-conditional impl is granted through `extend T: A using Name;`, always
named (RFC-0250 section 0). The broader case — selecting among several providers, or reusing a field-wise template that
constructs `Self` — remains open design work, explored by the rest of RFC-0250; RFC-0209's own header-entry proposal for
it is superseded, not merely deferred.

**O4. Exposure per field, through a derive.** A field is matchable only if it is exposed: `derives Exposed(.token)` names the fields,
and an optional `exposed struct` could be sugar for exposing all public fields. Exposure implies `pub`, because a bound lets generic
code read the field. It gates bounds and blanket impls alike. Two variants: **O4a** per type (`derives Exposed`, all public fields)
and **O4b** per field (with an argument list). The argument list would reinterpret RFC-0227's derivation arguments, which today name
type parameters, as labels.

**O5. Hybrid.** Bounds see the public row (O2). Exposure (O4) gates only blanket-impl matching. O3's per-(type, aspect) gate
(RFC-0202 section 6, RFC-0250 section 0) is already finer than O5's per-type gate, so O5 adds nothing for impls over O3; it
remains relevant only if per-field granularity is wanted.

**O6. `ToRecord` instead of exposure.** Two readings.
- *Reading A: convert at the call site.* To use a row-generic function with a struct, call `to_record()` first. It consumes the
  struct (RFC-0119 is by-value), is illegal outside the module if any field is private, yields a different value so mutation through
  a reference reaches a temporary, and rebuilding with `from_record` needs every field visible and bypasses constructor invariants.
  It does serve *one-off by-value* structural use (`invoice.to_record().describe()`), which needs no exposure at all.
- *Reading B: `derives ToRecord` as the exposure marker.* Possible, and RFC-0120 says tier 3 "gets tier 2's conversions for free".
  It conflates "my full row can be relabelled by code that sees every field" with "my public fields are matchable", and inherits
  ToRecord's all-or-nothing visibility, so per-field choice is lost. RFC-0209 (superseded) already declined reusing
  `ToRecord` for derivation for a reason that still holds regardless: both directions are by-value and `clone` takes
  `&self`.

**O7. Label namespacing (a complement to any of the above).** A label gains an owner, so `.ids::id` differs from `.id`. The author of
a blanket impl bounds on the namespaced label, and only fields that explicitly adopt it match. No RFC proposes this; labels today
are plain identifiers (RFC-0188, RFC-0175, RFC-0221's dotted spelling is not a namespace). It fixes accidental conformance at the
party who creates the risk, and it says *which* meaning a field has, which exposure alone cannot ("matchable" is not "as what"). It
does not protect default-namespace labels (anonymous records and ordinary functions keep ambient `.x`, `.id`), does not address
disjointness or private parts, and is a larger new concept than the exposure options.

### Rejected within question B

**Site-visible row.** Matching sees whichever fields are accessible where the program stands. Inside the declaring module a value
would match a blanket impl over `{ token, user }` and outside it would not, so one value has different methods in different modules
and coherence depends on the use site. Rejected: every option above matches against a module-independent row (public or exposed).

### Private parts of a row

**V1. Status quo.** A public signature may not name a private field (RFC-0109 `legality-8`); a method that touches private state
takes the whole `&var self`.

**V2. Opaque views.** A `pub` view declared in the struct's module whose field list is not visible outside it, usable in public
signatures and borrowable by callers (RFC-0109 section 8's "missing piece", Niko Matsakis's abstract fields). To keep disjointness
from public fields free, an opaque view covers *private fields only*, so it is disjoint from every `pub` field by construction.
Callers can hold, pass and split the borrow; they cannot read, write or destructure it. Four policies for disjointness *between*
opaque views:
- **D1.** Overlapping unless declared `disjoint`.
- **D2.** Disjointness derived from the module's own check and exported automatically.
- **D3.** Parts declared on the struct (partitions), so disjointness is the definition.
- **D4.** Treated as ordinary API, listed by tooling, no new syntax.

### Add-ons

- **Lint.** Flag a blanket impl bounded on a bare primitive field type (`id: i64`); a semantic type (RFC-0200 newtype) is far harder
  to match by accident.
- **Aspect in scope.** Require the aspect to be in scope for method-call syntax, if Metel does not already (not checked). It narrows
  where an accidental method is visible and does not remove it.

### Comparison

| | Existing structs unchanged | Bounds on a struct | Third-party blanket impls on a struct | Partial exposure | New concept | RFC disruption |
|---|---|---|---|---|---|---|
| O1 | yes | records only | records only (plain aspects) | no | none | none |
| O2 | no, they start matching | all `pub` fields | all, ambient | via `pub` | none | RFC-0120 retired; RFC-0137 section 3 amended |
| O3 | no for bounds | all `pub` fields | by explicit entry per aspect | via `pub` | colon-list `satisfying` (RFC-0202); `extend ... using Name` (RFC-0250) | RFC-0121 narrowed; builds on RFC-0202 and RFC-0250 |
| O4a | yes | exposed types | exposed types | no | `Exposed` | small |
| O4b | yes | exposed fields | exposed fields | yes | `Exposed` + labels as derive args | small, plus RFC-0227 |
| O5 | no for bounds | all `pub` fields | exposed (per type or field) | yes | `Exposed` | small |
| O6 A | yes | by conversion | by conversion | no | none | none |
| O7 | depends | with adoption | with adoption | via adoption | namespaced labels | RFC-0175, RFC-0188 |

---

## Worked examples

Marked *verified* when run against the build on 2026-11-19. The rest are illustrations: the spellings are invented, row-conditional
impl resolution is still gated on RFC-0121, and the borrow examples cannot run because RFC-0122 is not enforced.

**E0. Baseline (verified).** The `Handle` / `NamedHandle` program in the Motivation: the record is accepted, the struct fails with
`T0012` and a message that tells the author to change the declaration kind.

**E1. Partial exposure (O2, O4b).**

```metel
struct Session { pub token: Token, user: String }       // O2: only `token` is public, so only `token` matches
fun token_of<T: .{ .token: Token }>(t: &T) -> &Token { &t.token }
token_of(&session);                                     // OK from any module (reads only, point 3)
```

In this proposed bound, `T` retains the Session brand. Extracting `..T` for public structural matching yields only `token`; a row binder matching the remaining fields receives an empty row.

Today `Session` is a struct (never matches) or a record (`user` forced public). Under O4b the same would be
`struct Session { pub token: Token, pub id: i64, user: String } derives Exposed(.token)`, and a bound on `.id` would be rejected with
"field `id` is public but not exposed".

**E2. Callers borrow private state through a public name (V2).**

```metel
struct Experiments { names: List<String>, data: List<f64>, pub label: String }
pub opaque view Entries for Experiments { names, data }          // invented spelling
extend Experiments { pub fun add(&var self: Entries, n: String, d: f64) { … } }

// another module
let entries := &var e.Entries;     // private part, by its public name
let label   := &e.label;           // `pub`, disjoint from Entries by construction
e.add("run-1", 0.5);
```

Under V1, `add` must take the whole `&var self`, which also borrows `label`.

**E3. A better diagnostic (O2, O3).** T0012 stops saying "declare it as a record". Outside the declaring module it says the type
has no public field `.user`, revealing nothing about private fields (RFC-0254 section 4); inside the module it may add that the
field is private, a local fix at the field.

**E4. Accidental conformance (O2).**

```metel
// library
pub aspect Identified { fun describe(&self) -> String; }
extend<..R> .{ .id: i64, R }: Identified { … }

// downstream
struct Invoice { pub id: i64, pub total: f64 }    // id = invoice number
struct Order   { pub id: i64 }                    // id = database key
invoice.describe();    // compiles under O2: the blanket impl applies to both, unasked
```

Under O1 neither type matches. This is the ambient-matching worry of RFC-0116 section 5 and RFC-0090 section 8, and the strongest
argument for keeping an opt-in.

**E5. Adding a public field (O2).** A library adds `pub port: i64` to `Config { pub host: String }`. If two other libraries'
blanket impls over `{ host }` and `{ port }` provide the same method name for *different* aspects, `cfg.describe()` becomes
ambiguous in downstream code that did not change. Under an *exact* bound the effect runs the other way: a type that matched
`T: .{ .host: String }` stops matching once `port` is public, so making a field `pub` can break callers. For the *same* aspect the overlap should be rejected at the impls' definition,
whatever structs exist: the implemented row-conditional coherence rule rejects conditions that are not provably disjoint
(RFC-0121 and `spec.types.generics.row-conditional-impls.legality-3`). The remaining hazard is a
call-site ambiguity across aspects, resolved by a qualified call. Adding a *private* field is invisible outside the module.

**E6. Why matching uses the public row (rejected site-visible row).** With `struct Session { pub token: Token, user: String }` and
blanket impls A over `{ token }` and B over `{ token, user }`, a site-visible rule gives `s.describe()` = B inside the module and A
outside.

**E7. Disjointness is a promise (V2).** `Entries` over `{ names }` and `Audit` over `{ data }` let a caller hold `&var e.Entries`
and `&var e.Audit` together. If the module later makes `Audit` also need `names`, those callers stop compiling. D1 makes the promise
an explicit `disjoint` declaration.

**E8. `to_record` as the mechanism (O6 A).**

```metel
let r := session.to_record();        // consumes `session`; illegal outside the module (private `user`)
touch(&var r);                       // `fun touch<..R>(r: &var .{ .token: Token, R })`: mutates the record,
                                     // not the original
session := Session::from_record(r);  // needs every field visible; bypasses constructor invariants
```

**E9. Explicit nominal granting (O3): RFC-0250 section 0, for an aspect with a body. Decided design, deferred from v0.17.0
(2026-11-28).**

```metel
// two live declaration spellings, neither ruled out (RFC-0250 section 6):
pub named extend IdentifiedById<..R> .{ .id: i64, R }: Identified { fun describe(&self) -> String { … } }
// or:
pub extend IdentifiedById<..R> .{ .id: i64, R } for Identified { fun describe(&self) -> String { … } }

struct Invoice { pub id: i64, pub total: f64 }
invoice.describe();                          // error: Invoice does not implement Identified
extend Invoice: Identified using IdentifiedById;  // checked against the shape: the public row has `.id: i64`
invoice.describe();                          // OK
```

`Order` never opts in and never gets `describe`. The provider is always named, even though `IdentifiedById` is the only
legal match for `Identified` here (RFC-0121's coherence forbids a second, overlapping one) — naming is for the reader,
not to disambiguate. It would also be the migration bridge: a `record Invoice` retired into a `struct` that automatically
matched `Identified`'s blanket impl would regain it with this one line, per lost (type, aspect) pair. Until it ships, the
author writes `extend Invoice: Identified { … }` by hand (see Migration). A *pure marker* aspect
(no methods, like `Positive`) uses the colon list instead (RFC-0202 section 6: `struct Config: satisfying Positive;`),
never this form.

**E10. Migration (O2, O3).**

```metel
record Handle { fd: i64, name: String }   →   struct Handle { pub fd: i64, pub name: String }
```

Mechanical. This RFC retires the declaration kind; RFC-0254 retires `record` as a parameter kind (`<record T: …>`, RFC-0186) in
the same stage. Under O4 the exact
equivalent is `struct Handle { pub fd: i64, pub name: String } derives Exposed`, which changes no existing struct.

---

## Non-binding lean

Stated so the discussion has a target. Points 1 and 3 are now decided (2026-11-25, Design space above); the rest remain a
non-binding lean.

1. **Bounds see the public row** (the bound half of O2). **Decided.** The caller passes the value explicitly, a bound only
   reads fields already public, so gating bounds buys little. Adding a public field widens what satisfies an open bound
   and narrows what satisfies an exact one (E5).
2. **Impl granting is per (type, aspect).** A predicate aspect (no methods) is granted through the colon list's checked
   `satisfying` entry, specified: RFC-0202 section 6. A by-reference-only aspect backed by an existing row-conditional
   impl is granted through `extend T: A using Name;`, always named: the narrow case is specified, RFC-0250 section 0,
   and deferred from v0.17.0 (2026-11-28). The
   general case, several candidate providers, label mapping, or an aspect's own declared template, is deferred to the
   rest of RFC-0250. This makes a per-type `Exposed` marker unnecessary for impls, and it is finer than O5.
3. **Retire the `record` declaration kind.** **Decided.** A record is now a struct with public fields plus whatever grant
   mechanism applies — RFC-0202 section 6 for a predicate aspect, RFC-0250 section 0 for a behavior-bearing one, the rest
   of RFC-0250 for the general case. None of these grants ships in v0.17.0, so the retirement does not wait for them;
   until one does, a handwritten impl is the only way back. The `record` parameter kind is retired by RFC-0254.
4. **Opaque views (V2) with D1**, staged after reference rules and borrow checking, because they need disjointness reasoning.
5. **`ToRecord` unchanged** (O6): convert when you want a different value, grant when you want the same one accepted.
6. **Label namespacing later** (O7), in the label RFCs. It composes with the above: adoption only narrows what a field matches.
7. **The primitive-label lint** as a convention enforced by tooling, not a language rule — tracked as tooling work, not an
   open design question.

If the per-field granularity of O4b is wanted regardless, it can be added later as a finer gate without changing the rest.

---

## 2. Migration

Under O2 or O3, every `record X { a, b }` becomes `struct X { pub a, pub b }` (mechanical), and the spec's struct-to-record upgrade
section is deleted.

**Lost blanket matches (decided 2026-11-25, no bridge in v0.17.0 since 2026-11-28).** A `record` whose row matched a
plain aspect's blanket row-conditional impl loses that implementation when it becomes a struct, and v0.17.0 offers no
grant to restore it (RFC-0250 section 0 is deferred). v0.17.0 ships no migration tool (language owner, 2026-11-28):
the rewrite is done by hand, and the loss is a documented breaking change in the release notes. The author restores
the behavior with a handwritten `extend X: A { … }`, or leaves it lost. Anonymous records are unaffected: they keep matching blanket impls automatically.

Std gives every named record three aspects through blankets today (`stdlib/core.mtl`: `extend<record R> .{ ..R }: Display`,
`: Clone` and `: Copy`, each where every field has the aspect). After retirement none applies to a migrated struct. The
release notes list each with its remedy:

| Lost blanket | Remedy on the migrated struct |
|---|---|
| `Display` | a handwritten `extend X: Display { … }` (no derivation exists) |
| `Clone` | `derives Clone`, or a handwritten `extend<..R> X<R>: Clone where R: Clone` when fields depend on the row |
| `Copy` | `copy struct` (with `derives Clone`) |

The blankets themselves stay for anonymous records, respelled with RFC-0208's binder (RFC-0254 section 3). Record
update, `.{ ..ledger, .owner = x }`, keeps working: a migrated record has only `pub` fields, so its owned spread is
legal everywhere (Settled design, point 3a). These record behaviours change and are listed in the release notes:

- **Conversion is written.** A named record converted implicitly to an anonymous record wherever one was expected: a
  by-value open-row argument (`take_row(ledger)`), a `let` annotation, a return, a field. A migrated struct does not;
  write `.{ ..ledger }` at each such site. The type error suggests exactly that, so each site is a one-line change.
- **Borrowed row views.** A `&.{ ..R }` / `&.{ .x: i64, R }` parameter no longer accepts a borrowed migrated struct
  (point 3a). Rewrite the parameter as a bounded `&T` (`<T: .{ .x: i64, .. }>(v: &T)`, read-only), or pass a borrowed
  spread, `&.{ ..&s }`, which needs every field it reaches to be Copy (outside the module, the public ones).
- **Generic in-place writes.** `fun bump<record T: .{ .count: i64, .. }>(p: &var T) { p.count += 1; }` has no v0.17.0
  form for a struct: a bounded `T` is read-only (point 3) and `&var .{ .count: i64, R }` takes anonymous records only.
  Write a function on the concrete type, or go by value through `.{ ..s }` and rebuild the struct.
- **Rest patterns keep the brand.** `let .{ .x, ..rest } := p` binds `rest` as a residual of `p`'s type, as for any
  struct, not as an anonymous record, so it no longer reaches anonymous-record blankets (`rest.key()` becomes `T0012`
  where only a row impl provided `key`). Convert explicitly, `.{ ..rest }`, where that is wanted.

Under O4 a record would become `struct … derives Exposed`. Existing structs start satisfying bounds under O2 and O3;
under O1 and O4 they do not.

## Interactions

- **RFC-0120** (implemented): superseded in part by O2, O3 or O4 (the kind goes; the capability moves).
- **RFC-0137** (integrated): section 3's eligibility becomes a property of the public (or exposed) row instead of a brand flag. Its
  worked example (`h.{ .fd, .name }` rejected "because if it satisfied the bound, declaring `record` would buy nothing") describes the
  outcome O2 accepts. Residuals: a narrowed residual's public row is its present fields intersected with the brand's public
  fields (open question 5).
- **RFC-0109** section 8: V2 is its open "opacity" question. Self-view narrowing never crosses the module boundary, and `Self`
  residuals, like any residual anchored on a named type, see the representation row (Settled design, point 2), so it is
  unaffected.
- **RFC-0209** (superseded by this RFC and RFC-0250): originally the per-aspect gate O3 was framed on; O3's actual
  mechanism no longer needs it. Its open question 4 (a template reading fields the module keeps private) lapsed with it
  and moves to RFC-0250's general case, the only design that could need private-field authority.
- **RFC-0119** (accepted): unchanged under every option except O6 B, with one lapse: RFC-0120 section 1 gave record types
  `to_record`/`from_record` "for free" as tier 3, which lapses with the kind (on paper only; it was never implemented).
- **RFC-0121, RFC-0060**: row-conditional impls and their coherence; O3 narrows the first, and the same-aspect overlap check in E5
  depends on the second.
- **RFC-0202**: shape predicates (`Tuple`, `Dense`) are not granted ambiently to nominal types in v0.17.0. A tuple struct would
  receive them only through section 6's colon-list `satisfying` entry, which is not in this release. A tuple struct with a
  private `.2` has a public row `.0, .1` that must not read as a closed `Tuple` (RFC-0151 section 5a).
- **RFC-0250**: section 0's `extend T: A using Name;` is O3's spelling for a by-reference-only plain aspect backed by an
  existing row-conditional impl, always named; this RFC's migration gap is its motivating example. Deferred from v0.17.0
  (2026-11-28), so the gap ships open (see Migration).
- **RFC-0207, RFC-0212, RFC-0227**: `derives` and its arguments, the vehicle for O4; RFC-0212's `declared` property is
  what RFC-0202's `satisfying` refines for the predicate-aspect case above.
- **RFC-0221, RFC-0188, RFC-0175**: the dotted-label rule (bare members versus row labels) supports "a struct's fields are not labels
  until projected through the exposed row"; O7 lives here.
- **RFC-0186, RFC-0192, RFC-0208**: the `record` parameter kind is retired by RFC-0254, replaced by RFC-0208's `<..R>`
  binder; both land in the same stage as this RFC.
- **RFC-0116, RFC-0225**: anonymous records keep matching every template.
- **RFC-0151**: tuples as rows; tuple structs.
- **RFC-0241** section 7.3 and 7.9: one nominal-with-row kind in Core; opaque views as abstract places are the worked example for
  Stage 2 (structural disjointness). **RFC-0242** (library-defined references and place access) overlaps V2 and should be read with it.
- **RFC-0200** (newtypes): the semantic-field-type convention in the lint.

## Alternatives considered

1. **Make every struct row-visible, impls included.** Declined by RFC-0137 and RFC-0209 (superseded); E4 is the
   reason, and it stands on its own regardless of RFC-0209's fate.
2. **A brand parameter kind** (`extend<struct S, ..R> …`). Declined by RFC-0209 (superseded): the gate returns under
   another name — still true of O3's actual mechanism.
3. **Matching against the site-visible row.** Rejected (E6).
4. **Abolish views or keep the blunt rule.** V1 keeps the gap between "public name" and "private parts" that RFC-0109 section 8 names.
5. **Make every struct a record** (the thesis "every struct is `(brand, row)` and visible"). RFC-0120 deliberately does not claim it;
   it is the endpoint of O2 with impls included.

## Risks

- **Accidental conformance** is the real semantic cost of dropping the opt-in for impls (E4). O3, O4, O5 and O7 each address it.
- **Public fields become a matching contract** under O2 and O3: adding one is visible to bounds, and breaks callers that use an
  exact bound. It is bounded and explicit (E5).
- **Two visibility axes** (access versus matching) under O4, and a per-(type, aspect) axis under O3's actual mechanism
  (RFC-0202 section 6, RFC-0250 section 0).
- **Opaque views need a place algebra** the borrow checker does not have yet.
- **Churn on integrated and implemented RFCs** (RFC-0120, RFC-0137, RFC-0121).

## Open questions

1. **Resolved (2026-11-25).** Bounds see the public row (the bound half of O2); the `record` kind is retired; a nominal type
   opts in to a row-based impl explicitly. The narrow opt-in cases are RFC-0202 section 6 (a predicate aspect) and RFC-0250
   section 0 (a by-reference-only aspect backed by an existing impl, always named); the general case is deferred to the
   rest of RFC-0250. RFC-0250 section 0 is itself deferred from v0.17.0 (2026-11-28); no grant ships with this RFC.
2. Bounds: public row, as decided above. *(Resolved — see 1.)*
3. **Resolved for the narrow case:** a plain aspect's opt-in is `extend T: A using Name;` (RFC-0250 section 0), always
   named, and deferred from v0.17.0 (2026-11-28). RFC-0209's header-entry mechanism, which this question originally asked about extending to plain aspects, is
   superseded — the question of a header-entry-style grant lapses with it rather than carrying forward as unresolved.
4. A selected derivation may inspect private fields as decided above, as a direction; no new authority ships in
   v0.17.0 (Settled design point 7). How that authority is represented and constrained is owned by RFC-0250's
   general case with RFC-0238.
5. A narrowed residual's public row is its present fields intersected with the brand's
   public fields. RFC-0137 section 3's worked example needs amendment at integration.
6. **Enums:** variant rows and first-class variant types are under review in RFC-0210. A
   struct-style row bound does not match an enum merely because one variant has the
   required fields. This settlement does not define a variant-wise matching mechanism.
7. **Generic nominal grants:** a grant may be conditional on generic arguments. Its
   declared condition is part of the applicable aspect interface and must be sufficient
   for the selected implementation's requirements (language owner, 2026-11-25). Exact
   grant syntax, provider selection and overlap checking are explored in RFC-0250;
   derived field-wise flows remain governed by their own rules.
8. Opaque views are deferred to RFC-0252, including disjointness and composition.
9. **Row coherence:** the current spec rejects same-aspect row-conditional impls unless
   their conditions are provably disjoint; the frontend implements overlap checking and
   has a `T0015` fixture for `{ a, .. }` versus `{ b, .. }`. Current brand-specific impls
   take priority over matching row-conditional impls; RFC-0250 section 0's grant, when it
   ships, materializes an ordinary impl, so this priority already covers it with no new rule. How
   explicit *provider* selection interacts with that priority for the general, multi-provider
   case remains an RFC-0250 question, non-blocking for this RFC's own narrower scope.

Three non-blocking items were pruned from this list rather than carried forward (PROCESS.md's "prune harder" rule): the
primitive-label lint and aspect-in-scope rule are tooling conventions, not open design questions (lean point 7); label
namespacing already has an owner, "later, in the label RFCs" (lean point 6); and the `#derive(ToRecord, FromRecord)`
spelling in RFC-0119 predating the `derives` clause is confirmed true but is RFC-0119's own open question 1 to resolve, not
a question this RFC needs to carry.

## Implementation notes

Not started. v0.17.0 (stage "Row visibility and named records", metel-core#2138) ships: the public-row bounds rule
with read-only access through a bounded `T`; anchored residuals with opaque tails; explicit conversion to a row by
nominal spread sources (point 3a, RFC-0254 section 1a), removing the implicit record conversion; and retiring the `record` declaration kind with RFC-0137 section 3
and the spec chapter amended. No migration tool
ships (see Migration), and T0012 stops advising "declare it as a record". Deferred
(2026-11-28): RFC-0250 section 0's named `using` form, and any other row-based implementation for a nominal type. Later,
in no fixed order: the colon-list `satisfying` entry (RFC-0202 section 6); RFC-0250; then opaque views after
reference rules and borrow checking (RFC-0122), as a user of RFC-0241's place algebra; then label namespacing if wanted.
RFC-0209's superseded header-entry mechanism contributes nothing further to this order.

---

## Decision

**Outcome:** Accepted (language owner, 2026-11-30). The accepted design is the "Settled design for acceptance"
block in Design space; the options, examples and lean are its record. In short: each nominal type has an interface
row (public fields) and a representation row (all fields, where visible); bounds see the interface and only read;
residuals anchored on a named type see the representation, with opaque tails; a struct converts to its anonymous row
only explicitly, by an owned spread, under the value-spread rule of RFC-0254 section 1a; the `record` declaration
kind is retired, with the breaks listed in Migration; nominal row-based implementations, including RFC-0250 section
0, are deferred. Accepted together with the rest of the cluster (RFC-0208, RFC-0243, RFC-0253, RFC-0254) for the v0.17.0 stage "Row visibility and named records", after five adversarial review rounds (metel-docs#776). Integration into `reference/spec/` and implementation are the stage's remaining work.
