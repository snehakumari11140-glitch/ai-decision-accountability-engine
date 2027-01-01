import { AxiosError, type AxiosResponse } from "axios";
import { describe, expect, it } from "vitest";

import { errorMessage } from "./api";

function failure(status: number, data: unknown) {
  const response = { status, data } as AxiosResponse;
  return new AxiosError("failed", undefined, undefined, undefined, response);
}

describe("errorMessage", () => {
  it("shows the message from the API", () => {
    expect(errorMessage(failure(409, { detail: "Already reviewed" }))).toBe("Already reviewed");
  });

  it("lists validation errors by field", () => {
    const data = { detail: [{ loc: ["body", "reason"], msg: "Too short" }] };
    expect(errorMessage(failure(422, data))).toBe("reason: Too short");
  });

  it("explains a server that cannot be reached", () => {
    expect(errorMessage(new AxiosError("Network Error"))).toContain("backend running");
  });

  it("hides unknown errors", () => {
    expect(errorMessage(new Error("secret details"))).toBe("Something went wrong");
  });
});