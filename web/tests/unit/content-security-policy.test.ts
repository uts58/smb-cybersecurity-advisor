import { expect, test } from "vitest";
import { contentSecurityPolicy } from "@/content-security-policy";

test("production allows no outside address and no unsafe sources", () => {
  const policy = contentSecurityPolicy("abc", false);
  expect(policy).not.toMatch(/unsafe|https?:|\*|data:/);
  expect(policy).toContain("default-src 'none'");
  expect(policy).toContain("script-src 'self' 'nonce-abc' 'strict-dynamic';");
});

test("only development gets the exceptions", () => {
  expect(contentSecurityPolicy("abc", true)).toContain("'unsafe-eval'");
});
