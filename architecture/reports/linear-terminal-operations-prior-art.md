---
title: "Who may end a linear value?"
date: '2026-11-30'
status: report
relates: rfc-0089
---

# Who may end a linear value?

Consider a receipt with one public integer field. Publishing its ID lets a caller log or compare it. Should that same caller be able to unpack the receipt, discard the integer and walk away? RFC 89 previously allowed this. The proposal under review would require an author-designated operation to end an explicitly linear nominal value, even when every field is public and discardable. [RFC 89, §2.4](../../rfcs/1-under-review/rfc-0089-linear-types.md#24-design-alternative-under-consideration-a-checked-dismantle-operation)

## Prior art

**Vale permits several author-chosen endings.** Its guide disables automatic destruction for a spaceship and supplies a consuming function that takes an extra argument and returns an integer. The language designer describes move-destructuring as confined to the file defining the struct. An owner outside that file must pass the value to an operation the author exposes, or transfer it elsewhere. This gives a transaction room for both commit and rollback, each with its own inputs and result. Vale's file boundary still trusts helpers inside the file. [Vale language guide](https://vale.dev/guide/structs) · [Designer’s account of Higher RAII](https://verdagon.dev/blog/higher-raii-uses-linear-types)

**Move protects an actual settlement protocol.** A public Move struct can travel across modules while unpacking belongs to its defining module. In Sui's framework, a transfer request has no drop ability. Clients can read its item ID and price through accessors. To settle it, they pass it to the framework's confirmation function, which unpacks it, checks collected receipts against the transfer policy and returns the transaction details on success. The language enforces control of unpacking. The function implements the policy checks. Metel could offer public field reads with the same separation of authorities. [Move reference on struct visibility](https://move-book.com/reference/structs/) · [Sui transfer policy implementation](https://github.com/MystenLabs/sui/blob/main/crates/sui-framework/packages/sui-framework/sources/kiosk/transfer_policy.move)

**Austral separates linear ownership from representation access.** Its specification allows linear records to be destructured and distinguishes declared linearity from linearity inherited from contents. Its database example exposes an opaque handle with a close operation. An unconstrained-by-universe parameter of kind `Type` accepts both free and linear arguments and can move either. For Metel, this suggests restricting the elimination of an explicitly linear receipt while letting generic containers rearrange receipts freely. [Austral specification](https://austral-lang.org/spec/spec.html) · [Austral database example](https://austral-lang.org/linear-types) · [Module interfaces](https://austral-lang.org/tutorial/modules)

**The Checker Framework checks named obligations.** A Java class can specify a required method such as `Socket.close`, and the Resource Leak Checker tracks transfers of responsibility. Metel's proposed postcondition asks an additional question about the implementation. A call to `finish(self)` that places the intact receiver on a queue satisfies ownership transfer. A caller promised the original receiver ended must be able to reject that implementation. [Resource Leak Checker manual, chapter 8](https://checkerframework.org/manual/#resource-leak-checker)

## Recommendation for Metel

Give the defining module authority to designate individual operations that can end an explicitly linear nominal value. A public field remains readable under ordinary ownership rules. This goes further than Vale's file boundary or Move's module boundary: even a new helper in the defining module must use an authorized operation to end the value. The cost is a designation on the bodies that actually need the privilege.

| Worked case | Proposed outcome |
|---|---|
| Read the public integer `receipt.id` | The caller copies the ID. The receipt stays live. |
| Return a receipt from `identity<T>` or enqueue it | The obligation follows the intact receipt. Bare `T` suffices. |
| Unpack `Receipt { id }` in an ordinary helper | Reject the owning pattern, including inside the defining module. |
| Destructure and rebuild an ordinary `Pair<Receipt>` | Both receipts survive. Generic swap needs no bound. |
| Redeem a receipt | A designated operation may open the receipt. A checked terminal contract proves it ended on every normal return. |
| Retry a failed commit | The success path may end the transaction. Failure can return the original live transaction if the result contract permits it. |

Keep public `Dismantle` optional. A parcel can expose its payload as `Parts`. A transaction can expose several named endpoints or return a linear settlement continuation. In the continuation design, opening the transaction and capturing its handle establishes that the original transaction ended. Capturing the intact transaction only transfers it. An operation's authority to open its receiver and the promise it publishes about returning paths need separate checks.

The generic rules follow the operation performed. Implicitly dropping a parameter needs `Discard`. Explicit decomposition can require `Dismantle`. Discarding its result needs `T::Parts: Discard`. Owning row extraction and spread must respect the same authority as an owning pattern. The distinct privilege to suppress an affine wrapper's outer destructor belongs to the design of `Drop`.

The spelling of designation, how a caller expresses conditional discharge, and how a checked promise propagates through a helper call remain review questions. The prior art supports author control over client code. Requiring operation-level designation within the module is a Metel design recommendation.
