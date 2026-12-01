import { expect, expectTypeOf, test } from "vitest";
import * as z from "zod/v4";

test("passes distinct items and returns them unchanged", () => {
  const schema = z.array(z.number()).unique();
  expect(schema.parse([])).toEqual([]);
  expect(schema.parse([1])).toEqual([1]);
  expect(schema.parse([3, 1, 2])).toEqual([3, 1, 2]);
});

test("reports every repeated occurrence with its index and the first index", () => {
  const result = z.array(z.number()).unique().safeParse([1, 2, 1, 3, 1, 2]);
  expect(result.success).toBe(false);
  expect(result.error!.issues).toEqual([
    { code: "custom", message: "Array items must be unique", path: [2], params: { duplicateOf: 0 } },
    { code: "custom", message: "Array items must be unique", path: [4], params: { duplicateOf: 0 } },
    { code: "custom", message: "Array items must be unique", path: [5], params: { duplicateOf: 1 } },
  ]);
});

test("reportInput exposes the repeated element", () => {
  const result = z.array(z.string()).unique().safeParse(["q", "r", "q"], { reportInput: true });
  expect(result.error!.issues[0]).toMatchObject({ path: [2], input: "q", params: { duplicateOf: 0 } });
});

test("adjacent duplicates at the end of the array", () => {
  const result = z.array(z.string()).unique().safeParse(["a", "b", "b"]);
  expect(result.error!.issues.map((i) => [i.path, (i as any).params])).toEqual([[[2], { duplicateOf: 1 }]]);
  expect(z.array(z.string()).unique().safeParse(["a", "a"]).error!.issues).toHaveLength(1);
});

test("uses SameValueZero semantics", () => {
  const schema = z.array(z.any()).unique();
  expect(schema.safeParse([Number.NaN, Number.NaN]).success).toBe(false);
  expect(schema.safeParse([0, -0]).success).toBe(false);
  expect(schema.safeParse([1, "1"]).success).toBe(true);
  expect(schema.safeParse([null, undefined]).success).toBe(true);
  expect(schema.safeParse([{ a: 1 }, { a: 1 }]).success).toBe(true);
  const shared = { a: 1 };
  expect(schema.safeParse([shared, shared]).error!.issues[0]!.path).toEqual([1]);
});

test("string params sets the message", () => {
  const result = z.array(z.string()).unique("no repeats").safeParse(["x", "x"]);
  expect(result.error!.issues[0]!.message).toBe("no repeats");
  const obj = z.array(z.string()).unique({ message: "dup!" }).safeParse(["x", "x"]);
  expect(obj.error!.issues[0]!.message).toBe("dup!");
});

test("by selects the comparison key from parsed items", () => {
  const schema = z.array(z.object({ id: z.number(), name: z.string() })).unique({ by: (u) => u.id });
  expect(schema.safeParse([{ id: 1, name: "a" }, { id: 2, name: "a" }]).success).toBe(true);
  const result = schema.safeParse([{ id: 1, name: "a" }, { id: 2, name: "b" }, { id: 1, name: "c" }]);
  expect(result.error!.issues).toHaveLength(1);
  expect(result.error!.issues[0]).toMatchObject({ path: [2], params: { duplicateOf: 0 } });
});

test("by is typed with the element output type", () => {
  z.array(z.object({ id: z.number() })).unique({
    by: (item) => {
      expectTypeOf(item).toEqualTypeOf<{ id: number }>();
      return item.id;
    },
  });
  // @ts-expect-error unknown property on element
  z.array(z.object({ id: z.number() })).unique({ by: (item) => item.nope });
});

test("compares transformed element values", () => {
  const schema = z.array(z.string().toLowerCase()).unique();
  expect(schema.safeParse(["A", "a"], { reportInput: true }).error!.issues[0]).toMatchObject({
    path: [1],
    input: "a",
    params: { duplicateOf: 0 },
  });
});

test("nested path is prefixed with the array location", () => {
  const schema = z.object({ tags: z.array(z.string()).unique() });
  const result = schema.safeParse({ tags: ["x", "y", "x"] });
  expect(result.error!.issues[0]!.path).toEqual(["tags", 2]);
});

test("returns a new schema and chains with other checks", () => {
  const base = z.array(z.number());
  const unique = base.unique().min(2);
  expect(base.safeParse([1, 1]).success).toBe(true);
  expect(unique.safeParse([1]).success).toBe(false);
  expect(unique.safeParse([1, 1]).success).toBe(false);
  expect(unique.safeParse([1, 2]).success).toBe(true);
  expect(unique).toBeInstanceOf(z.ZodArray);
  expectTypeOf(unique).toEqualTypeOf<z.ZodArray<z.ZodNumber>>();
});

test("works when detached", () => {
  const schema = z.array(z.number());
  const unique = schema.unique;
  expect(unique().safeParse([4, 4]).success).toBe(false);
});

test("rejects a non-function by eagerly", () => {
  const ok = z.array(z.number()).unique({ by: (n) => n % 2 });
  expect(ok.safeParse([1, 3]).success).toBe(false);
  expect(() => z.array(z.number()).unique({ by: "id" as any })).toThrow(TypeError);
  expect(() => z.array(z.number()).unique({ by: undefined })).not.toThrow();
});

test("exported params type", () => {
  const params: z.ZodArrayUniqueParams<number> = { by: (n) => n, message: "m" };
  expect(z.array(z.number()).unique(params).safeParse([2, 2]).error!.issues[0]!.message).toBe("m");
});
