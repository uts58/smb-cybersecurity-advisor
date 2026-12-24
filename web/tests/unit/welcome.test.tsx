import { render, screen, within } from "@testing-library/react";
import { expect, test } from "vitest";
import WelcomePage from "@/app/(public)/page";
import examples from "../../../content/examples.json";
import content from "../../../content/risks.json";

test("the sample results match what the rules give, in level and order", () => {
  render(<WelcomePage />);
  const sample = within(screen.getByRole("region", { name: "What you’ll get" })).getAllByRole("listitem");
  const expected = examples.examples
    .find(({ id }) => id === "fernhollow")
    ?.expected.risks.slice(0, 3)
    .map(([risk, level]) => `${content.risks.find(({ id }) => id === risk)?.name} ${level}`);
  expect(sample.map((item) => item.textContent?.toLowerCase())).toEqual(expected?.map((text) => text.toLowerCase()));
});
