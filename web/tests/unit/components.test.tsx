import { render, screen, within } from "@testing-library/react";
import { beforeEach, expect, test, vi } from "vitest";
import { AnswerGroup, AnswerOption } from "@/components/AnswerOption";
import { AnswerList } from "@/components/AnswerList";
import { Button } from "@/components/Button";
import { Field, Select } from "@/components/Field";
import { FocusOnPageChange } from "@/components/FocusOnPageChange";
import { LevelBadge } from "@/components/LevelBadge";
import { Notice } from "@/components/Notice";
import { QuestionProgress } from "@/components/QuestionProgress";
import { RiskList, RiskRow } from "@/components/RiskRow";
import { SiteShell } from "@/components/SiteShell";
import { StatusBox } from "@/components/StatusBox";
import { WorkSteps } from "@/components/WorkSteps";

let pathname = "/";
vi.mock("next/navigation", () => ({ usePathname: () => pathname }));
beforeEach(() => {
  pathname = "/";
});

const describedBy = (element: HTMLElement) =>
  (element.getAttribute("aria-describedby") ?? "")
    .split(" ")
    .filter(Boolean)
    .map((id) => document.getElementById(id)?.textContent);

test("a button doesn't submit a form unless asked to", () => {
  render(<Button>Go</Button>);
  expect(screen.getByRole("button", { name: "Go" }).getAttribute("type")).toBe("button");
});

test("a field links its label, hint and error", () => {
  render(<Field label="People" hint="Count yourself." error="Enter a number." />);
  const input = screen.getByRole("textbox", { name: "People" });
  expect(describedBy(input)).toEqual(["Count yourself.", "Enter a number."]);
  expect(input.getAttribute("aria-invalid")).toBe("true");
});

test("a field without an error isn't marked invalid", () => {
  render(<Select label="Kind"><option>One</option></Select>);
  const select = screen.getByRole("combobox", { name: "Kind" });
  expect(select.hasAttribute("aria-invalid")).toBe(false);
  expect(select.hasAttribute("aria-describedby")).toBe(false);
});

test("a late error lands in an alert that was already on the page", () => {
  const { rerender } = render(<Field label="People" />);
  const alert = screen.getByRole("alert");
  rerender(<Field label="People" error="Enter a number." />);
  expect(screen.getByRole("alert")).toBe(alert);
  expect(alert.textContent).toBe("Enter a number.");
});

test("answers are native radios in a group named by the question", () => {
  render(
    <AnswerGroup question="Sample question?" isPageHeading hint="A hint." error="Pick an answer.">
      <AnswerOption type="radio" name="a" value="First" />
      <AnswerOption type="radio" name="a" value="Not sure" notSure />
    </AnswerGroup>,
  );
  const group = screen.getByRole("group", { name: "Sample question?" });
  expect(describedBy(group)).toEqual(["A hint.", "Pick an answer."]);
  expect(within(group).getAllByRole("radio")).toHaveLength(2);
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Sample question?");
  expect(screen.getByRole("radio", { name: /^Not sure/ })).toBeTruthy();
});

test("progress says in words where you are", () => {
  render(<QuestionProgress current={2} questions={[{ section: "A", answered: true }, { section: "B", answered: false }]} />);
  expect(screen.getByText("Question 2 of 2")).toBeTruthy();
  expect(screen.getByText("B")).toBeTruthy();
});

test.each([
  ["low", "Low", 1],
  ["medium", "Medium", 2],
  ["high", "High", 3],
] as const)("the %s level has its word and %3$s filled blocks", (level, word, count) => {
  const { container } = render(<LevelBadge level={level} />);
  expect(screen.getByText(word)).toBeTruthy();
  expect(container.querySelectorAll("i[class]:not([class=''])")).toHaveLength(count);
});

test("only errors interrupt", () => {
  render(
    <>
      <Notice title="Next">Text</Notice>
      <StatusBox kind="ok">Saved</StatusBox>
      <StatusBox kind="error">Not saved</StatusBox>
    </>,
  );
  expect(screen.getAllByRole("alert").map((alert) => alert.textContent)).toEqual(["Not saved"]);
  expect(screen.getByRole("status").textContent).toBe("Saved");
});

test("work steps say their state in words", () => {
  render(<WorkSteps steps={[{ label: "One", state: "done" }, { label: "Two", state: "now" }, { label: "Three", state: "next" }]} />);
  expect(screen.getAllByRole("listitem").map((item) => item.textContent)).toEqual(["One Done", "Two Working on it", "Three Next"]);
});

test("a risk row gives its reasons, with a link to each answer", () => {
  render(
    <RiskList>
      <RiskRow
        rank={1}
        name="Sample risk"
        level="high"
        why="Because."
        likely="medium"
        harm="high"
        answers={[{ text: "An answer.", questionNumber: 4, href: "/q/4" }]}
        notSure={{ text: "A guess.", questionNumber: 9, href: "/q/9" }}
      />
    </RiskList>,
  );
  expect(screen.getByText("Why it’s high").textContent).toBe("Why it’s high: Sample risk");
  expect(screen.getByText("Change question 4").getAttribute("href")).toBe("/q/4");
  expect(screen.getByText("Answer question 9").getAttribute("href")).toBe("/q/9");
  expect(screen.getByText("A guess.").tagName).toBe("MARK");
});

test("the answer list tells apart answered, not sure and missing", () => {
  const row = { question: "Q?", href: "/q" };
  render(
    <AnswerList
      sections={[{
        title: "S",
        rows: [
          { ...row, number: 1, answer: ["A", "B"] },
          { ...row, number: 2, answer: "not-sure" },
          { ...row, number: 3, answer: null },
        ],
      }]}
    />,
  );
  expect(screen.getByText("A; B")).toBeTruthy();
  expect(screen.getByText("Not sure").tagName).toBe("MARK");
  expect(screen.getByRole("link", { name: "Change question 1" })).toBeTruthy();
  expect(screen.getByRole("link", { name: "Answer question 3" })).toBeTruthy();
});

test("signed-out pages have no main links", () => {
  render(<SiteShell>Page</SiteShell>);
  expect(screen.queryByRole("navigation")).toBeNull();
  expect(screen.getByRole("link", { name: "Sign in" })).toBeTruthy();
  expect(screen.getByRole("link", { name: "Skip to main content" }).getAttribute("href")).toBe("#main");
});

test("signed-in pages mark the current section", () => {
  pathname = "/risks";
  render(<SiteShell signedIn>Page</SiteShell>);
  const current = screen.getAllByRole("link", { name: "Risks" });
  expect(current.map((link) => link.getAttribute("aria-current"))).toEqual(["page", "page"]);
  expect(screen.getAllByRole("link", { name: "Home" })[0]?.hasAttribute("aria-current")).toBe(false);
});

test("focus moves to the heading on a new page, but not on the first one", () => {
  const page = () => (
    <>
      <main>
        <h1>Heading</h1>
      </main>
      <FocusOnPageChange />
    </>
  );
  const { rerender } = render(page());
  expect(document.activeElement).toBe(document.body);
  pathname = "/next";
  rerender(page());
  expect(document.activeElement?.tagName).toBe("H1");
});
