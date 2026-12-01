import { expect, expectTypeOf, test } from "vitest";
import * as z from "zod/v4";

const Lookup = z.object({
  id: z.number().optional(),
  email: z.string().nullable().optional(),
  name: z.string().optional(),
  note: z.string().optional(),
});

test("zero or one key set passes and returns the object unchanged", () => {
  const schema = Lookup.exclusive(["id", "email", "name"]);
  expect(schema.parse({})).toEqual({});
  expect(schema.parse({ id: 1, note: "x" })).toEqual({ id: 1, note: "x" });
  expect(schema.parse({ email: "a@b.c" })).toEqual({ email: "a@b.c" });
  expect(schema.parse({ name: "n", id: undefined })).toEqual({ name: "n", id: undefined });
});

test("two or more set keys raise one issue listing the set keys in given order", () => {
  const schema = Lookup.exclusive(["id", "email", "name"]);
  expect(schema.safeParse({ name: "n", id: 2 }).error!.issues).toEqual([
    { code: "custom", message: 'Only one of "id", "email", "name" may be set', path: [], params: { keys: ["id", "name"] } },
  ]);
  const three = schema.safeParse({ email: "e", name: "n", id: 3 });
  expect(three.error!.issues).toHaveLength(1);
  expect((three.error!.issues[0] as any).params).toEqual({ keys: ["id", "email", "name"] });
});

test("null, 0, empty string and false count as set; undefined does not", () => {
  const schema = z.object({ a: z.any().optional(), b: z.any().optional() }).exclusive(["a", "b"]);
  expect(schema.safeParse({ a: null, b: 0 }).success).toBe(false);
  expect(schema.safeParse({ a: "", b: false }).success).toBe(false);
  expect(schema.safeParse({ a: undefined, b: 0 }).success).toBe(true);
  expect(schema.safeParse({ a: null }).success).toBe(true);
  expect(Lookup.exclusive(["id", "email"]).safeParse({ id: 0, email: null }).success).toBe(false);
});

test("required: true demands exactly one", () => {
  const schema = Lookup.exclusive(["id", "email"], { required: true });
  expect(schema.safeParse({ note: "x" }).error!.issues).toEqual([
    { code: "custom", message: 'One of "id", "email" is required', path: [], params: { keys: ["id", "email"] } },
  ]);
  expect(schema.safeParse({ id: undefined, email: undefined }).success).toBe(false);
  expect(schema.parse({ email: "e" })).toEqual({ email: "e" });
  const both = schema.safeParse({ id: 1, email: "e" });
  expect(both.error!.issues).toHaveLength(1);
  expect(both.error!.issues[0]!.message).toBe('Only one of "id", "email" may be set');
});

test("required defaults to false", () => {
  expect(Lookup.exclusive(["id", "email"], {}).safeParse({}).success).toBe(true);
  expect(Lookup.exclusive(["id", "email"], { required: false }).safeParse({}).success).toBe(true);
});

test("custom message applies to both issue kinds", () => {
  expect(Lookup.exclusive(["id", "email"], "pick one").safeParse({ id: 1, email: "e" }).error!.issues[0]!.message).toBe(
    "pick one"
  );
  const req = Lookup.exclusive(["id", "email"], { required: true, message: "need one" });
  expect(req.safeParse({}).error!.issues[0]!.message).toBe("need one");
  expect(req.safeParse({ id: 1, email: "x" }).error!.issues[0]!.message).toBe("need one");
});

test("nested path and reportInput", () => {
  const schema = z.object({ lookup: Lookup.exclusive(["id", "name"]) });
  const result = schema.safeParse({ lookup: { id: 1, name: "n" } }, { reportInput: true });
  expect(result.error!.issues[0]).toMatchObject({ path: ["lookup"], input: { id: 1, name: "n" } });
});

test("multiple groups combine and the original is untouched", () => {
  const schema = Lookup.exclusive(["id", "email"]).exclusive(["name", "note"], { required: true });
  expect(Lookup.safeParse({ id: 1, email: "e" }).success).toBe(true);
  expect(schema.safeParse({ id: 1, name: "n" }).success).toBe(true);
  const result = schema.safeParse({ id: 1, email: "e" });
  expect(result.error!.issues.map((i) => i.message)).toEqual([
    'Only one of "id", "email" may be set',
    'One of "name", "note" is required',
  ]);
  expectTypeOf(schema).toEqualTypeOf<typeof Lookup>();
  expect(schema).toBeInstanceOf(z.ZodObject);
});

test("keys are typed against the shape", () => {
  expectTypeOf(Lookup.exclusive).parameter(0).toEqualTypeOf<readonly ("id" | "email" | "name" | "note")[]>();
  // @ts-expect-error not a key of the shape
  expect(() => Lookup.exclusive(["id", "nope"])).toThrow('exclusive(): unknown key "nope"');
});

test("invalid key lists throw eagerly", () => {
  expect(() => Lookup.exclusive(["id", "email"])).not.toThrow();
  expect(() => Lookup.exclusive([])).toThrow(Error);
  expect(() => Lookup.exclusive(["id"])).toThrow("exclusive() requires at least two keys");
  expect(() => Lookup.exclusive(["id", "toString" as any])).toThrow('exclusive(): unknown key "toString"');
  expect(() => Lookup.exclusive(["id", "email", "id"])).toThrow("exclusive(): duplicate key");
});

test("works when detached and exports the params type", () => {
  const exclusive = Lookup.exclusive;
  const params: z.ZodObjectExclusiveParams = { required: true };
  expect(exclusive(["id", "name"], params).safeParse({}).success).toBe(false);
  expect(exclusive(["id", "name"]).safeParse({ id: 1, name: "n" }).success).toBe(false);
});
