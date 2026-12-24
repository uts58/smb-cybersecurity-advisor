import { expect, test } from "@playwright/test";
import { collectProblems, expectAccessible, expectNoSidewaysScroll, expectTallControls, widths } from "../checks";

for (const width of widths) {
  test(`welcome and not-found pages work at ${width}px`, async ({ page, baseURL }, info) => {
    const problems = collectProblems(page);
    const outside: string[] = [];
    page.on("request", (request) => {
      if (!request.url().startsWith(`${baseURL}/`)) outside.push(request.url());
    });
    await page.setViewportSize({ width, height: 900 });

    await page.goto("/", { waitUntil: "networkidle" });
    await expect(page).toHaveTitle("Find your biggest cyber risks, and what to fix first | Cybersecurity Advisor");
    expect(await page.evaluate(() => document.fonts.check("700 17px publicSans"))).toBe(true);
    await expectAccessible(page);
    await expectNoSidewaysScroll(page);
    await expectTallControls(page);
    await page.screenshot({ path: info.outputPath("welcome.png"), fullPage: true });
    expect(problems).toEqual([]);

    const response = await page.goto("/no-such-page", { waitUntil: "networkidle" });
    expect(response?.status()).toBe(404);
    await expect(page).toHaveTitle("We can’t find that page | Cybersecurity Advisor");
    await expectAccessible(page);
    await expectNoSidewaysScroll(page);
    await expectTallControls(page);
    await page.screenshot({ path: info.outputPath("not-found.png"), fullPage: true });

    expect(outside).toEqual([]);
  });
}

test("the keyboard reaches everything in order, with a visible ring", async ({ page }) => {
  await page.goto("/");
  const focused = page.locator(":focus");
  for (const name of ["Skip to main content", "Cybersecurity Advisor", "Sign in", "Start the check-up", "Sign in"]) {
    await page.keyboard.press("Tab");
    await expect(focused).toHaveText(name);
    await expect(focused).toBeInViewport({ ratio: 1 });
    await expect(focused).toHaveCSS("outline", "3px solid rgb(26, 86, 219)");
  }
});

test("the skip link moves focus to the page content", async ({ page }) => {
  await page.goto("/");
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  await expect(page.locator("main")).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Start the check-up" })).toBeFocused();
});

test("the review pages aren't in a production build", async ({ request }) => {
  for (const path of ["/dev/components", "/dev/error", "/dev"]) {
    expect((await request.get(path)).status(), path).toBe(404);
  }
});

test("every response carries the security headers, with a new nonce each time", async ({ request }) => {
  const nonces = new Set<string>();
  for (const path of ["/", "/", "/no-such-page"]) {
    const response = await request.get(path);
    const headers = response.headers();
    const nonce = /'nonce-([^']+)'/.exec(headers["content-security-policy"] ?? "")?.[1] ?? "";
    expect(nonce).not.toBe("");
    nonces.add(nonce);
    const scripts = (await response.text()).match(/<script[^>]*>/g) ?? [];
    expect(scripts.length).toBeGreaterThan(0);
    for (const script of scripts) expect(script).toContain(`nonce="${nonce}"`);
    expect(headers["content-security-policy"]).not.toContain("unsafe");
    expect(headers["x-content-type-options"]).toBe("nosniff");
    expect(headers["x-frame-options"]).toBe("DENY");
    expect(headers["referrer-policy"]).toBe("same-origin");
    expect(headers["x-powered-by"]).toBeUndefined();
  }
  expect(nonces.size).toBe(3);
});

test("the browser blocks an injected script", async ({ page }) => {
  await page.goto("/");
  const ran = await page.evaluate(() => {
    document.body.insertAdjacentHTML("beforeend", '<img src="x" onerror="window.injected = true">');
    return new Promise((resolve) => setTimeout(() => resolve("injected" in window), 500));
  });
  expect(ran).toBe(false);
});
