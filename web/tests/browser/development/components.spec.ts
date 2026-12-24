import { expect, test } from "@playwright/test";
import { expectAccessible, expectNoSidewaysScroll, expectTallControls, widths } from "../checks";

for (const width of widths) {
  test(`every component works at ${width}px`, async ({ page }, info) => {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/dev/components", { waitUntil: "load" });
    const closed = page.locator("main details:not([open]) > summary");
    while ((await closed.count()) > 0) await closed.first().click();
    await expectAccessible(page);
    await expectNoSidewaysScroll(page);
    await expectTallControls(page);
    await expect(page.getByRole("navigation", { name: "Main" })).toHaveCount(1);
    await page.screenshot({ path: info.outputPath("components.png"), fullPage: true });
  });
}

test("the phone tab bar never covers the focused control", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 700 });
  await page.goto("/dev/components");
  const stops = await page.locator("main :is(a, button, input, select, summary):visible").count();
  await page.locator("main").focus();
  for (let stop = 0; stop < stops; stop++) {
    await page.keyboard.press("Tab");
    const covered = await page.evaluate(() => {
      const focused = document.activeElement;
      const bar = document.querySelector("body > nav");
      if (!focused?.closest("main") || !bar) return false;
      return focused.getBoundingClientRect().bottom > bar.getBoundingClientRect().top;
    });
    expect(covered, `stop ${stop}`).toBe(false);
  }
});

test("arrow keys move between answers", async ({ page }) => {
  await page.goto("/dev/components");
  await page.getByRole("radio", { name: "First answer" }).focus();
  await page.keyboard.press("ArrowDown");
  await expect(page.getByRole("radio", { name: /^Second answer/ })).toBeChecked();
});

test("nothing moves when reduced motion is on", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/dev/components");
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
});

test("the error page says what is safe and hides the error itself", async ({ page }, info) => {
  await page.goto("/dev/error");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("This page didn’t load");
  await expect(page.getByRole("button", { name: "Try again" })).toBeVisible();
  await expect(page.locator("main")).not.toContainText("private details");
  await page.screenshot({ path: info.outputPath("error.png") });
});

test("moving to another page puts focus on its heading and changes the title", async ({ page }) => {
  await page.goto("/dev/components", { waitUntil: "networkidle" });
  await page.getByRole("region", { name: "Header, signed out" }).getByRole("link", { name: "Cybersecurity Advisor" }).click();
  await expect(page.getByRole("heading", { level: 1, name: /^Find your biggest/ })).toBeFocused();
  await expect(page).toHaveTitle(/^Find your biggest cyber risks/);
});
