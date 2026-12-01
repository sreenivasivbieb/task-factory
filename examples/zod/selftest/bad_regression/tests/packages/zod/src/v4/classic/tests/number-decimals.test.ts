import { expect, expectTypeOf, test } from "vitest";
import * as z from "zod/v4";

test("accepts up to and including max decimal places", () => {
  const schema = z.number().decimals(2);
  for (const ok of [0, 3, -7, 1.5, 1.25, -0.99, 5.0, 100.1]) expect(schema.parse(ok)).toBe(ok);
  for (const bad of [1.255, -0.125, 0.001]) expect(schema.safeParse(bad).success).toBe(false);
});

test("decimals(0) accepts only whole numbers", () => {
  const schema = z.number().decimals(0);
  expect(schema.safeParse(42).success).toBe(true);
  expect(schema.safeParse(-3).success).toBe(true);
  expect(schema.safeParse(0.5).success).toBe(false);
});

test("issue shape and default message", () => {
  const result = z.number().decimals(2).safeParse(1.2345);
  expect(result.error!.issues).toEqual([
    {
      code: "custom",
      message: "Expected at most 2 decimal places",
      path: [],
      params: { maxDecimals: 2, decimals: 4 },
    },
  ]);
  expect(z.number().decimals(1).safeParse(0.25).error!.issues[0]!.message).toBe("Expected at most 1 decimal places");
});

test("counts exponent notation", () => {
  const issueParams = (max: number, value: number) => (z.number().decimals(max).safeParse(value).error?.issues[0] as any)?.params;
  expect(issueParams(6, 1e-7)).toEqual({ maxDecimals: 6, decimals: 7 });
  expect(z.number().decimals(7).safeParse(1e-7).success).toBe(true);
  expect(issueParams(8, 1.25e-7)).toEqual({ maxDecimals: 8, decimals: 9 });
  expect(z.number().decimals(9).safeParse(1.25e-7).success).toBe(true);
  expect(z.number().decimals(0).safeParse(1.5e21).success).toBe(true);
  expect(z.number().decimals(0).safeParse(1e21).success).toBe(true);
  expect(z.number().decimals(0).safeParse(-2e22).success).toBe(true);
});

test("counts floating point artefacts as written", () => {
  expect((z.number().decimals(2).safeParse(0.1 + 0.2).error!.issues[0] as any).params).toEqual({
    maxDecimals: 2,
    decimals: 17,
  });
  expect(z.number().decimals(2).safeParse(0.07).success).toBe(true);
  expect(z.number().decimals(3).safeParse(-12.375).success).toBe(true);
  expect((z.number().decimals(2).safeParse(-12.375).error!.issues[0] as any).params.decimals).toBe(3);
});

test("custom message via string or object", () => {
  expect(z.number().decimals(1, "one place").safeParse(1.23).error!.issues[0]!.message).toBe("one place");
  expect(z.number().decimals(1, { message: "obj" }).safeParse(1.23).error!.issues[0]!.message).toBe("obj");
});

test("reportInput includes the value", () => {
  const result = z.number().decimals(1).safeParse(2.75, { reportInput: true });
  expect(result.error!.issues[0]).toMatchObject({ input: 2.75 });
});

test("nested path", () => {
  const result = z.object({ price: z.number().decimals(2) }).safeParse({ price: 9.999 });
  expect(result.error!.issues[0]!.path).toEqual(["price"]);
});

test("chains, is immutable, and keeps the type", () => {
  const base = z.number();
  const money = base.positive().decimals(2).max(1000);
  expect(base.safeParse(1.234).success).toBe(true);
  expect(money.safeParse(-1).success).toBe(false);
  expect(money.safeParse(1001).success).toBe(false);
  expect(money.safeParse(999.99).success).toBe(true);
  expectTypeOf(money).toEqualTypeOf<z.ZodNumber>();
  expect(money).toBeInstanceOf(z.ZodNumber);
});

test("available on int, float64 and coerce.number", () => {
  expect(z.coerce.number().decimals(1).parse("2.5")).toBe(2.5);
  expect(z.coerce.number().decimals(1).safeParse("2.55").success).toBe(false);
  expect(z.float64().decimals(3).safeParse(1.2345).success).toBe(false);
  expect(z.int().decimals(0).parse(7)).toBe(7);
});

test("works when detached", () => {
  const schema = z.number();
  const decimals = schema.decimals;
  expect(decimals(1).safeParse(0.12).success).toBe(false);
  expect(decimals(2).safeParse(0.12).success).toBe(true);
});

test("invalid max throws RangeError eagerly", () => {
  expect(() => z.number().decimals(0)).not.toThrow();
  expect(() => z.number().decimals(20)).not.toThrow();
  for (const bad of [-1, 1.5, Number.NaN, Number.POSITIVE_INFINITY, 2 ** 53]) {
    expect(() => z.number().decimals(bad)).toThrow(RangeError);
  }
});
