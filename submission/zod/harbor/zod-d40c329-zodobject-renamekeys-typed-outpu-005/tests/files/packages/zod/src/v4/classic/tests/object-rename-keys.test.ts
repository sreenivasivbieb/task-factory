import { expect, expectTypeOf, test } from "vitest";
import * as z from "zod/v4";

const Wire = z.object({
  user_id: z.number(),
  display_name: z.string(),
  nick: z.string().optional(),
  age: z.number(),
});

test("renames listed keys and keeps the rest in order", () => {
  const schema = Wire.renameKeys({ user_id: "userId", display_name: "displayName" });
  const out = schema.parse({ user_id: 1, display_name: "Ann", nick: "a", age: 30 });
  expect(out).toEqual({ userId: 1, displayName: "Ann", nick: "a", age: 30 });
  expect(Object.keys(out)).toEqual(["userId", "displayName", "nick", "age"]);
});

test("output and input types", () => {
  const schema = Wire.renameKeys({ user_id: "userId", nick: "nickname" });
  expectTypeOf<z.output<typeof schema>>().toEqualTypeOf<{
    userId: number;
    display_name: string;
    nickname?: string | undefined;
    age: number;
  }>();
  expectTypeOf<z.input<typeof schema>>().toEqualTypeOf<z.input<typeof Wire>>();
  expectTypeOf(schema).toEqualTypeOf<
    z.ZodPipe<typeof Wire, z.ZodTransform<z.RenameKeys<z.output<typeof Wire>, { readonly user_id: "userId"; readonly nick: "nickname" }>, z.output<typeof Wire>>>
  >();
  const map: z.ZodObjectRenameMap<typeof Wire.shape> = { age: "years" };
  expect(Wire.renameKeys(map).parse({ user_id: 1, display_name: "d", age: 2 })).toEqual({
    user_id: 1,
    display_name: "d",
    years: 2,
  });
});

test("returns a pipe over the original schema", () => {
  const schema = Wire.renameKeys({ age: "years" });
  expect(schema).toBeInstanceOf(z.ZodPipe);
  expect(schema.in).toBe(Wire);
  expect(schema.out).toBeInstanceOf(z.ZodTransform);
  expect(Wire.parse({ user_id: 1, display_name: "d", age: 2 })).toEqual({ user_id: 1, display_name: "d", age: 2 });
});

test("absent optional keys stay absent", () => {
  const out = Wire.renameKeys({ nick: "nickname" }).parse({ user_id: 1, display_name: "d", age: 2 });
  expect(out).toEqual({ user_id: 1, display_name: "d", age: 2 });
  expect("nickname" in out).toBe(false);
  expect("nick" in out).toBe(false);
});

test("parse errors use the original key names", () => {
  const result = Wire.renameKeys({ user_id: "userId" }).safeParse({ user_id: "x", display_name: "d", age: 1 });
  expect(result.success).toBe(false);
  expect(result.error!.issues.map((i) => i.path)).toEqual([["user_id"]]);
});

test("swap and identity renames are allowed", () => {
  const ab = z.object({ a: z.string(), b: z.number() });
  expect(ab.renameKeys({ a: "b", b: "a" }).parse({ a: "s", b: 1 })).toEqual({ b: "s", a: 1 });
  expect(ab.renameKeys({ a: "a" }).parse({ a: "s", b: 1 })).toEqual({ a: "s", b: 1 });
  const swapped = ab.renameKeys({ a: "b", b: "a" });
  expectTypeOf<z.output<typeof swapped>>().toEqualTypeOf<{ b: string; a: number }>();
});

test("undefined entries in the map are ignored", () => {
  const ab = z.object({ a: z.string(), b: z.number() });
  const partial = ab.renameKeys({ a: undefined, b: "bee" });
  expect(partial.parse({ a: "s", b: 1 })).toEqual({ a: "s", bee: 1 });
  expectTypeOf<z.output<typeof partial>>().toEqualTypeOf<{ a: string; bee: number }>();
  expect(() => ab.renameKeys({ a: undefined, b: "a" })).toThrow('renameKeys(): duplicate output key "a"');
});

test("extra keys of loose objects keep their names", () => {
  const schema = z.looseObject({ a: z.string() }).renameKeys({ a: "alpha" });
  expect(schema.parse({ a: "x", extra: 1 })).toEqual({ alpha: "x", extra: 1 });
  const strip = z.object({ a: z.string() }).renameKeys({ a: "alpha" });
  expect(strip.parse({ a: "x", extra: 1 })).toEqual({ alpha: "x" });
});

test("renaming to __proto__ creates an own key", () => {
  const out = z.object({ p: z.number() }).renameKeys({ p: "__proto__" }).parse({ p: 7 }) as Record<string, unknown>;
  expect(Object.getPrototypeOf(out)).toBe(Object.prototype);
  expect(Object.keys(out)).toEqual(["__proto__"]);
  expect(Object.getOwnPropertyDescriptor(out, "__proto__")).toEqual({
    value: 7,
    writable: true,
    enumerable: true,
    configurable: true,
  });
});

test("result is a new object", () => {
  const input = { a: "s" };
  const out = z.looseObject({ a: z.string() }).renameKeys({ a: "a" }).parse(input);
  expect(out).toEqual({ a: "s" });
  expect(out).not.toBe(input);
});

test("works when detached and inside other schemas", () => {
  const renameKeys = Wire.renameKeys;
  const schema = z.array(renameKeys({ age: "years" }));
  expect(schema.parse([{ user_id: 1, display_name: "d", age: 3 }])).toEqual([{ user_id: 1, display_name: "d", years: 3 }]);
});

test("invalid maps throw eagerly", () => {
  expect(() => Wire.renameKeys({})).not.toThrow();
  expect(() => Wire.renameKeys({ zzz: "x" } as any)).toThrow('renameKeys(): unknown key "zzz"');
  expect(() => Wire.renameKeys({ toString: "x" } as any)).toThrow('renameKeys(): unknown key "toString"');
  expect(() => Wire.renameKeys({ age: "" })).toThrow(TypeError);
  expect(() => Wire.renameKeys({ age: 5 } as any)).toThrow(TypeError);
  expect(() => Wire.renameKeys({ user_id: "id", age: "id" })).toThrow('renameKeys(): duplicate output key "id"');
  expect(() => Wire.renameKeys({ age: "nick" })).toThrow('renameKeys(): duplicate output key "nick"');
  expect(() => Wire.renameKeys({ age: "nick", nick: "nickname" })).not.toThrow();
});
