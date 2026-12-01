# `ZodNumber.decimals()`: limit fractional digits

Money amounts, percentages and measurements often allow only a fixed number of
digits after the decimal point. `multipleOf(0.01)` is unreliable for this
because of binary floating point (`0.07` is not an exact multiple of `0.01`).
Add a `decimals(max)` check method to classic number schemas
(`packages/zod/src/v4/classic/schemas.ts`), usable as `z.number().decimals(2)`
from `import * as z from "zod/v4"` (and the `"zod"` entry point).

## New public API

### `ZodNumber.decimals(max, params?)`

```ts
decimals(max: number, params?: string | { message?: string | undefined }): this;
```

- Declared on the `_ZodNumber` interface and implemented with the other number
  methods, so it is available on `z.number()`, on number formats that build on
  it (`z.int()`, `z.float64()`, …) and on `z.coerce.number()`. It returns a new
  schema (the original is unchanged), chains with other number checks, and
  works when detached (`const d = schema.decimals; d(2)`).
- `params` may be a string (the issue message) or `{ message }`.

## Behaviour

- The number of decimal places of a value is counted from JavaScript's
  shortest round-trip string form (`String(value)`), ignoring the sign:
  - plain notation: digits after the `.` (`1.25` → 2, `3` → 0, `-0.125` → 3,
    `5.0` → 0 because it is the number `5`);
  - exponent notation: `fraction digits of the mantissa − exponent`, and never
    below 0 (`1e-7` → 7, `1.25e-7` → 9, `1.5e+21` → 0, `1e21` → 0);
  - floating-point artefacts count as written (`0.1 + 0.2` is
    `0.30000000000000004` → 17).
- A value with **at most** `max` decimal places passes (exactly `max` is
  valid); `decimals(0)` accepts only whole numbers.
- A value with more decimal places produces one issue:
  - `code: "custom"`;
  - `message`: the configured message, default
    `` `Expected at most ${max} decimal places` `` (e.g.
    `"Expected at most 2 decimal places"`);
  - `path`: the number's own path (e.g. `["price"]` inside an object);
  - `params: { maxDecimals: max, decimals: <counted decimal places> }`.
- The parsed value is returned unchanged (no rounding).

## Errors

- `decimals(max)` throws a `RangeError` immediately (when the method is
  called, not at parse time) if `max` is not a safe integer `>= 0` — e.g.
  `-1`, `1.5`, `NaN`, `Infinity`.
