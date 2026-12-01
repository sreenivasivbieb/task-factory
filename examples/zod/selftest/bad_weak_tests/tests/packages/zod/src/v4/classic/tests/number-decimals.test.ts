import { expect, test } from "vitest";
import * as z from "zod/v4";

test("decimals exists", () => {
  expect(typeof z.number().decimals).toBe("function");
});
