---
sidebar_position: 12
---

# Generics

Types and functions can be parameterized with `<T>` syntax.

```metel
struct Stack<T> {
    items: [T],
}

fun first<T>(arr: [T]) -> Option<T> {
    if (arr.len() == 0) {
        return None;
    }
    return Some(value = arr[0]);
}

fun main() -> i64 {
    let stack := Stack(items = [1, 2, 3]);
    match (first(stack.items)) {
        Some { value } => value,
        None => 0,
    }
}
```

## Generic scope in methods

> **Pending** metel-core#2254

A method may [reuse an enclosing generic name](#spec.types.generics.method-generic-scope.legality-1). In
`extend<T> Box<T> { fun independent<T>(&self, value: T) -> T { value } }`,
a `Box<i64>` can call `independent(true)` and get a `boolean`.

<details>
<summary>Formal rules</summary>

##### Legality Rule {#spec.types.generics.method-generic-scope.legality-1}

Within an `extend` block, a method's generic parameters are in scope in its signature,
including parameter bounds and its `where` clause, and in its body. A method generic shadows
an enclosing generic of the same name. The receiver and `Self` use the target resolved in the enclosing `extend` block's
scope. These rules apply to both type parameters and row binders. Resolve the name before
checking its kind.

<!-- rfc.py:last_reviewed 25b730ec4eaae84e0bcc69dfe5b219d5596c07c4 -->

</details>
