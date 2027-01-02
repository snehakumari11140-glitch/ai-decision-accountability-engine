import { describe, expect, it } from "vitest";

import { parseObject, parseValue } from "./forms";

describe("parseObject", () => {
  it("accepts a JSON object", () => {
    expect(parseObject('{"amount": 5}', "Input")).toEqual({ amount: 5 });
  });

  it.each(["{bad", "[1]", "5", "null", "{}"])("rejects %s", (text) => {
    expect(() => parseObject(text, "Input")).toThrow("Input");
  });
});

describe("parseValue", () => {
  it("keeps the chosen type", () => {
    expect(parseValue("100", "number")).toBe(100);
    expect(parseValue("100", "text")).toBe("100");
    expect(parseValue("false", "boolean")).toBe(false);
  });

  it("rejects values that do not match the type", () => {
    expect(() => parseValue("", "number")).toThrow();
    expect(() => parseValue("yes", "boolean")).toThrow();
  });
});