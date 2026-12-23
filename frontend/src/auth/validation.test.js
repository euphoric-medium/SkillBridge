import { describe, expect, it } from "vitest";

import { displayNameError, emailError, newPasswordError, safeRedirect, validate } from "@/auth/validation";

describe("validation mirrors the backend rules", () => {
  it("checks email shape", () => {
    expect(emailError("")).toMatch(/Enter your email/);
    expect(emailError("asha@")).toMatch(/valid email/);
    expect(emailError("  asha@example.com ")).toBeNull();
  });

  it("enforces 15 to 128 characters for new passwords, counting spaces", () => {
    expect(newPasswordError("short pass")).toBe("Password must be at least 15 characters (you have 10).");
    expect(newPasswordError("blue river stone")).toBeNull();
    expect(newPasswordError("x".repeat(129))).toMatch(/at most 128/);
  });

  it("requires a trimmed name of at most 100 characters", () => {
    expect(displayNameError("   ")).toMatch(/Enter your name/);
    expect(displayNameError("x".repeat(101))).toMatch(/at most 100/);
    expect(validate({ displayName: "Asha" }, { displayName: displayNameError })).toEqual({});
  });

  it.each([
    [undefined, "/"],
    ["/", "/"],
    ["/matches?page=2", "/matches?page=2"],
    ["//evil.example", "/"],
    ["/\\evil.example", "/"],
    ["https://evil.example", "/"],
    ["/sign-in", "/"],
  ])("safeRedirect(%s) -> %s", (path, expected) => {
    expect(safeRedirect(path)).toBe(expected);
  });
});
