import { describe, expect, it } from "vitest";

import { loginSchema, registerSchema } from "./schemas";

describe("auth schemas", () => {
  it("accepts valid login values", () => {
    const result = loginSchema.safeParse({
      email: "person@example.com",
      password: "strong-passphrase-123"
    });

    expect(result.success).toBe(true);
  });

  it("rejects invalid login values", () => {
    const result = loginSchema.safeParse({
      email: "not-an-email",
      password: "short"
    });

    expect(result.success).toBe(false);
  });

  it("requires matching register passwords", () => {
    const result = registerSchema.safeParse({
      email: "person@example.com",
      password: "strong-passphrase-123",
      confirmPassword: "different-passphrase"
    });

    expect(result.success).toBe(false);

    if (!result.success) {
      expect(result.error.flatten().fieldErrors.confirmPassword).toContain(
        "Passwords must match."
      );
    }
  });
});
