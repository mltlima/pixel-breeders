import { describe, expect, it } from "vitest";

import { validateSelectedFile } from "./validation";

describe("validateSelectedFile", () => {
  it("accepts supported files below the size limit", () => {
    const file = new File(["hello"], "notes.txt", { type: "text/plain" });

    expect(validateSelectedFile(file)).toBeNull();
  });

  it("rejects unsupported extensions", () => {
    const file = new File(["hello"], "script.exe", {
      type: "application/x-msdownload"
    });

    expect(validateSelectedFile(file)).toBe("Only PNG, JPG, PDF, and TXT files are allowed.");
  });

  it("rejects oversized files", () => {
    const file = new File([new Uint8Array(10 * 1024 * 1024 + 1)], "large.pdf", {
      type: "application/pdf"
    });

    expect(validateSelectedFile(file)).toBe("Selected file cannot exceed 10MB.");
  });
});
