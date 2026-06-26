import { describe, expect, it } from "vitest";

import { getFileErrorMessage } from "./errors";

function apiError(status: number, data: unknown = {}) {
  return {
    response: {
      status,
      data
    }
  };
}

describe("getFileErrorMessage", () => {
  it("shows a friendly message for expired sessions", () => {
    expect(getFileErrorMessage(apiError(401))).toBe(
      "Your session expired. Please sign in again."
    );
  });

  it("does not leak ownership details for missing files", () => {
    expect(getFileErrorMessage(apiError(404))).toBe(
      "File not found or no longer available."
    );
  });
});
