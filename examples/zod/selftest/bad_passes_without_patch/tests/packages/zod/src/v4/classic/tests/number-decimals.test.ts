import { expect, test } from "vitest";
import * as z from "zod/v4";

test("numbers still parse", () => {
  expect(z.number().parse(1.25)).toBe(1.25);
});

test("strings are still rejected", () => {
  expect(z.number().safeParse("1").success).toBe(false);
});
