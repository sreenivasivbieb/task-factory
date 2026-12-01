# `z.issuesByPath()`: group error issues by dot path

`z.flattenError()` only groups issues by the **first** path segment, and
`z.treeifyError()` returns a nested tree. Form libraries usually want a flat
map from a field's full path (`"address.street"`, `"items[0].qty"`) to its
messages. Add an `issuesByPath()` error utility.

## New public API

```ts
function issuesByPath(error: $ZodError<any>): Record<string, string[]>;
function issuesByPath<U>(error: $ZodError<any>, mapper: (issue: $ZodIssue) => U): Record<string, U[]>;
```

- Implemented in `packages/zod/src/v4/core/errors.ts` next to
  `flattenError`/`prettifyError`, so it is available as `z.core.issuesByPath`
  and from `zod/v4/core`.
- Re-exported next to `flattenError` in
  `packages/zod/src/v4/classic/external.ts` and
  `packages/zod/src/v4/mini/external.ts`, so it is available as
  `z.issuesByPath` from `import * as z from "zod/v4"` (and `"zod"`) and from
  `import * as z from "zod/mini"` (and `"zod/v4/mini"`).

## Behaviour

- Iterates `error.issues` in order (top-level issues only; it does not descend
  into the nested `errors` of `invalid_union` issues).
- Each issue's key is `z.core.toDotPath(issue.path)` — the same formatting
  `z.prettifyError()` uses — and is `""` for an issue at the root (empty path).
  For example `["items", 0, "qty"]` → `"items[0].qty"`, `["a b"]` →
  `'["a b"]'`, `[0]` → `"[0]"`.
- The value pushed for each issue is `mapper(issue)`; without a mapper it is
  `issue.message`. Values for the same key keep issue order.
- The result is a plain object whose keys appear in the order their first
  issue appears. Only keys that have issues are present; an error with no
  issues gives `{}`.
- Keys are always created as **own** properties, even when the dot path names
  an `Object.prototype` member: a path of `["toString"]` or `["constructor"]`
  gives an own key with an array value, and `["__proto__"]` gives an own,
  enumerable `"__proto__"` key without changing the result's prototype.
