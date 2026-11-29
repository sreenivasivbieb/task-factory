# `ZodArray.unique()`: reject duplicate array elements

Zod v4 arrays support `min`, `max`, `length` and `nonempty`, but there is no
built-in way to require that every element is distinct. Add a `unique()` check
method to classic `ZodArray` schemas (`packages/zod/src/v4/classic/schemas.ts`),
usable as `z.array(z.string()).unique()` from `import * as z from "zod/v4"`
(and the `"zod"` entry point).

## New public API

### `ZodArray.unique(params?)`

```ts
unique(params?: string | ZodArrayUniqueParams<core.output<T>>): this;
```

- Added to the `ZodArray<T>` interface and implemented with the other array
  methods. Like `min`/`max`, it returns a new schema of the same type (the
  original schema is not modified), so it chains with other array methods and
  keeps working when the method is detached (`const u = schema.unique; u()`).
- `params` may be a string (the issue message) or an object of the new exported
  type below.

### `ZodArrayUniqueParams<T = unknown>`

New exported interface (available as `z.ZodArrayUniqueParams`):

```ts
interface ZodArrayUniqueParams<T = unknown> {
  message?: string | undefined;
  by?: ((item: T) => unknown) | undefined;
}
```

- `message` — issue message. Default: `"Array items must be unique"`.
- `by` — optional key selector called with each **parsed** element (the
  element schema's output type); elements are compared by the returned key
  instead of by the element itself.

## Behaviour

- Elements (or their `by` keys) are compared with **SameValueZero** (the
  equality used by `Map`/`Set`): primitives by value, `NaN` equals `NaN`, `0`
  equals `-0`, and objects/arrays by reference identity.
- The first occurrence of a value is valid. **Every later occurrence** produces
  one issue, so `[1, 2, 1, 1]` yields two issues. Each issue has:
  - `code: "custom"`;
  - `message`: the configured message;
  - `path`: the index of the repeated element, appended to the array's own
    path (e.g. `["tags", 3]` for an array at key `tags`);
  - `input`: the repeated (parsed) element — like every Zod issue, it is only
    present in the final error when parsing with `{ reportInput: true }`;
  - `params: { duplicateOf: <index of the first occurrence> }`.
- An empty array and arrays without repeats pass and return the parsed array
  unchanged.
- The check runs on parsed element values, so it composes with element
  transforms (e.g. `z.array(z.string().toLowerCase()).unique()` treats `"A"`
  and `"a"` as duplicates).

## Errors

- If `by` is given and is not a function, `unique()` throws a `TypeError`
  immediately when called (not at parse time).
