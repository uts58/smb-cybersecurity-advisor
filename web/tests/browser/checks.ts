import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export const widths = [320, 390, 768, 1280];

/** Collects browser errors, including anything the content security policy blocked. */
export function collectProblems(page: Page): string[] {
  const problems: string[] = [];
  page.on("console", (message) => {
    if (message.type() === "error") problems.push(message.text());
  });
  page.on("pageerror", (error) => problems.push(error.message));
  return problems;
}

export async function expectAccessible(page: Page) {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa", "best-practice"])
    .analyze();
  expect(violations.map(({ id, nodes }) => ({ id, targets: nodes.map((node) => node.target.join(" ")) }))).toEqual([]);
}

export async function expectNoSidewaysScroll(page: Page) {
  const extra = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(extra).toBe(0);
}

/** Links inside a sentence are exempt, as in WCAG 2.5.8. */
export async function expectTallControls(page: Page) {
  const short = await page.evaluate(() =>
    [...document.querySelectorAll<HTMLElement>("button, select, summary, label:has(input), input:not([type=radio], [type=checkbox]), header a, nav a, .actions a")]
      .filter((element) => element.offsetParent !== null && element.getBoundingClientRect().height < 44)
      .map((element) => `${element.tagName} ${element.textContent}`),
  );
  expect(short).toEqual([]);
}
