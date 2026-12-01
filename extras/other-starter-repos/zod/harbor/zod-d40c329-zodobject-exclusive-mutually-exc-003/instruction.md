# `ZodObject.exclusive()`: mutually exclusive object keys

APIs often accept one of several alternative fields (`{ id }` *or* `{ email }`,
`{ json }` *or* `{ yaml }`), which today needs a hand-written
`superRefine`. Add an `exclusive()` check method to classic object schemas
(`packages/zod/src/v4/classic/schemas.ts`), usable from
`import * as z from "zod/v4"` (and the `"zod"` entry point).

## New public API

### `ZodObject.exclusive(keys, params?)`

```ts
exclusive(keys: readonly (keyof Shape & string)[], params?: string | ZodObjectExclusiveParams): this;
```

- Declared on the `ZodObject<Shape, Config>` interface and implemented with the
  other object methods. `keys` is typed against the object's shape, so an
  unknown key is a TypeScript error. It returns a new schema of the same type
  (the original is unchanged), chains with other checks (several `exclusive()`
  groups may be combined), and works when detached
  (`const ex = schema.exclusive; ex(["a", "b"])`).
- `params` may be a string (used as the message of every issue this check
  raises) or an object of the new exported type below.

### `ZodObjectExclusiveParams`

New exported interface (available as `z.ZodObjectExclusiveParams`):

```ts
interface ZodObjectExclusiveParams {
  message?: string | undefined;
  required?: boolean | undefined; // default false
}
```

## Behaviour

A key counts as **set** when the parsed output object has a value for it that
is not `undefined` (`null`, `0`, `""` and `false` count as set; a missing key
or an explicit `undefined` does not).

After the object has parsed, with `list` being the keys in the given order,
each wrapped in double quotes and joined with `", "` (e.g. `"a", "b", "c"`):

1. If **two or more** of the keys are set, one issue is raised:
   - `code: "custom"`, `path`: the object's own path (`[]` at the root);
   - `message`: the configured message, default
     `` `Only one of ${list} may be set` ``;
   - `params: { keys: <the set keys, in the order given to exclusive()> }`.
2. Otherwise, if `required: true` and **none** of the keys is set, one issue is
   raised with `code: "custom"`, the object's path, message default
   `` `One of ${list} is required` `` and `params: { keys: <all keys, in the
   given order> }`.
3. Otherwise (exactly one set, or none set with `required` false) the object
   passes and is returned unchanged.

Like every Zod issue, the parsed object is reported as `input` only when
parsing with `{ reportInput: true }`.

## Errors

`exclusive()` throws an `Error` immediately (when called, not at parse time)
if:

- fewer than two keys are given;
- a key is not a key of the object's shape (checked with an own-property test
  against the shape, so inherited names like `"toString"` are unknown);
- the same key appears more than once.
