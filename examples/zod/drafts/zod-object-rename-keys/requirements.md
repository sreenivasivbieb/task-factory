# `ZodObject.renameKeys()`: typed output key renaming

Mapping wire formats to internal names (`{ user_id }` → `{ userId }`) currently
needs a hand-written `.transform()` and a hand-written output type. Add a
`renameKeys()` method to classic object schemas
(`packages/zod/src/v4/classic/schemas.ts`), usable from
`import * as z from "zod/v4"` (and the `"zod"` entry point).

## New public API

### `ZodObject.renameKeys(map)`

```ts
renameKeys<const M extends ZodObjectRenameMap<Shape>>(
  map: M
): ZodPipe<this, ZodTransform<util.Flatten<RenameKeys<core.output<this>, M>>, core.output<this>>>;
```

- Declared on the `ZodObject<Shape, Config>` interface and implemented with the
  other object methods. It returns a `ZodPipe` (an instance of `z.ZodPipe`)
  whose `in` is the object schema it was called on and whose `out` is a
  `z.ZodTransform` — the same shape of result as `schema.transform(fn)`. The
  original schema is not modified. It works when detached
  (`const r = schema.renameKeys; r({ a: "b" })`).

### New exported types

```ts
type ZodObjectRenameMap<Shape extends core.$ZodShape = core.$ZodShape> = {
  readonly [K in keyof Shape & string]?: string | undefined;
};

type RenameKeys<T, M> = {
  [K in keyof T as K extends keyof M ? (M[K] extends string ? M[K] : K) : K]: T[K];
};
```

Both are exported as `z.ZodObjectRenameMap` and `z.RenameKeys`.

## Type behaviour

- `z.input<typeof renamed>` is the original object's input type (unchanged).
- `z.output<typeof renamed>` is the original output type with every key listed
  in `map` renamed to its (literal) new name; unlisted keys keep their names,
  value types are unchanged, and optional (`?`) / `readonly` modifiers are
  preserved on renamed keys. Example:
  `z.object({ user_id: z.number(), nick: z.string().optional() }).renameKeys({ user_id: "userId" })`
  outputs `{ userId: number; nick?: string | undefined }`.
- `map` keys are constrained to the object's shape keys.

## Runtime behaviour

- The object is parsed first (with all its usual rules); renaming happens on
  the parsed output, so if parsing fails the error is the object's error,
  with the original key names in issue paths.
- The result is a **new** plain object built by walking the parsed output's own
  keys in order; each key listed in `map` is written under its new name, every
  other key (including extra keys kept by `z.looseObject()` / `.catchall()`)
  under its own name. Output key order follows the parsed output's key order.
- Keys absent from the parsed output (e.g. a missing optional key) stay absent
  — no `undefined` entry is created under the new name.
- An entry whose value is `undefined` in `map` is ignored (no rename).
- Swapping names is allowed (`{ a: "b", b: "a" }`), as is renaming a key to its
  own name.
- Every output key is created as an own, enumerable, writable data property —
  renaming to `"__proto__"` creates an own `"__proto__"` key and does not change
  the result's prototype.

## Errors

`renameKeys()` throws immediately (when called, not at parse time):

- `Error` if a `map` key is not an own key of the object's shape;
- `TypeError` if a new name is not a string or is the empty string;
- `Error` if two shape keys would end up with the same output name (two keys
  renamed to the same name, or a key renamed to the name of another key that
  is not itself renamed away).
