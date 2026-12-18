---
sidebar_position: 0
---

# Modules

## Files and Modules

Every `.mtl` source file is a module. There is no `mod` declaration — the module graph is built entirely from `import` declarations.

The root file passed to the toolchain is the root module:

```bash
metel src/main.mtl
```

In that example, `root::` refers to `src/main.mtl`. A module holds declarations only, and the root
module's `fun main()` is the entry point ([Module-Level Declarations](module-graph.md#module-level-declarations)).

## Known gaps

<!-- records:gaps -->
