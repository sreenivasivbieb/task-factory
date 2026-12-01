import { expect, expectTypeOf, test } from "vitest";
import * as zm from "zod/mini";
import * as z from "zod/v4";

const Order = z.object({
  customer: z.object({ name: z.string(), email: z.email() }),
  items: z.array(z.object({ sku: z.string(), qty: z.number().int().positive() })),
  note: z.string().max(3),
});

function errorOf(schema: z.ZodType, data: unknown): z.ZodError {
  const result = schema.safeParse(data);
  if (result.success) throw new Error("expected failure");
  return result.error;
}

test("groups messages by full dot path in issue order", () => {
  const error = errorOf(Order, {
    customer: { name: 1, email: "nope" },
    items: [{ sku: "a", qty: 1 }, { sku: 2, qty: -1 }],
    note: "long",
  });
  const grouped = z.issuesByPath(error);
  expect(Object.keys(grouped)).toEqual(["customer.name", "customer.email", "items[1].sku", "items[1].qty", "note"]);
  expect(grouped["customer.name"]).toEqual([error.issues[0]!.message]);
  expect(grouped["items[1].qty"]).toHaveLength(1);
  expect(grouped.note).toEqual([error.issues[4]!.message]);
});

test("several issues on one path keep their order", () => {
  const schema = z.object({
    pw: z
      .string()
      .min(8, "too short")
      .regex(/\d/, "needs a digit")
      .refine((s) => s !== "x", "not x"),
  });
  expect(z.issuesByPath(errorOf(schema, { pw: "x" }))).toEqual({ pw: ["too short", "needs a digit", "not x"] });
});

test("root issues use the empty string key", () => {
  const schema = z
    .object({ a: z.number(), b: z.number() })
    .refine((v) => v.a < v.b, "a must be < b")
    .refine((v) => v.a !== 0, "a is zero");
  expect(z.issuesByPath(errorOf(schema, { a: 0, b: -1 }))).toEqual({ "": ["a must be < b", "a is zero"] });
  expect(z.issuesByPath(errorOf(z.string(), 1))).toEqual({ "": [errorOf(z.string(), 1).issues[0]!.message] });
});

test("path formatting matches toDotPath", () => {
  const schema = z.object({ "a b": z.string(), list: z.array(z.array(z.number())) });
  const error = errorOf(schema, { "a b": 1, list: [[1, "x"]] });
  expect(Object.keys(z.issuesByPath(error))).toEqual(['["a b"]', "list[0][1]"]);
  expect(Object.keys(z.issuesByPath(errorOf(z.array(z.number()), [1, "2"])))).toEqual(["[1]"]);
  for (const issue of error.issues) expect(z.issuesByPath(error)).toHaveProperty([z.core.toDotPath(issue.path)]);
});

test("mapper transforms each issue", () => {
  const error = errorOf(Order, { customer: { name: "n", email: "x" }, items: [], note: 5 });
  const codes = z.issuesByPath(error, (issue) => issue.code);
  expect(codes).toEqual({ "customer.email": ["invalid_format"], note: ["invalid_type"] });
  expectTypeOf(codes).toEqualTypeOf<Record<string, z.core.$ZodIssueCode[]>>();
  expectTypeOf(z.issuesByPath(error)).toEqualTypeOf<Record<string, string[]>>();
  const paths = z.issuesByPath(error, (issue) => issue.path.length);
  expect(paths).toEqual({ "customer.email": [2], note: [1] });
});

test("no issues gives an empty object", () => {
  expect(z.issuesByPath(new z.ZodError([]))).toEqual({});
});

test("prototype member names become own keys", () => {
  const schema = z.looseObject({}).superRefine((_v, ctx) => {
    ctx.addIssue({ code: "custom", message: "m1", path: ["toString"] });
    ctx.addIssue({ code: "custom", message: "m2", path: ["constructor"] });
    ctx.addIssue({ code: "custom", message: "m3", path: ["__proto__"] });
    ctx.addIssue({ code: "custom", message: "m4", path: ["toString"] });
  });
  const grouped = z.issuesByPath(errorOf(schema, {}));
  expect(Object.keys(grouped)).toEqual(["toString", "constructor", "__proto__"]);
  expect(Object.prototype.hasOwnProperty.call(grouped, "__proto__")).toBe(true);
  expect(Object.getPrototypeOf(grouped)).toBe(Object.prototype);
  expect(grouped.toString).toEqual(["m1", "m4"]);
  expect(grouped.constructor).toEqual(["m2"]);
  expect(Object.getOwnPropertyDescriptor(grouped, "__proto__")!.value).toEqual(["m3"]);
});

test("does not descend into union branch errors", () => {
  const schema = z.object({ v: z.union([z.string(), z.number()]) });
  const error = errorOf(schema, { v: true });
  expect(z.issuesByPath(error, (i) => i.code)).toEqual({ v: ["invalid_union"] });
});

test("available from core and mini", () => {
  expect(z.core.issuesByPath).toBe(z.issuesByPath);
  expect(zm.issuesByPath).toBe(z.issuesByPath);
  const r = zm.safeParse(zm.object({ n: zm.number() }), { n: "x" });
  expect(Object.keys(zm.issuesByPath(r.error!))).toEqual(["n"]);
});
