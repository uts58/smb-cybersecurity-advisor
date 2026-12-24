import type { Metadata } from "next";
import type { ReactNode } from "react";
import { AnswerGroup, AnswerOption } from "@/components/AnswerOption";
import { AnswerList } from "@/components/AnswerList";
import { Button, ButtonLink } from "@/components/Button";
import { Disclosure } from "@/components/Disclosure";
import { Field, Select } from "@/components/Field";
import { Header } from "@/components/Header";
import { KeyValueList } from "@/components/KeyValueList";
import { LevelBadge } from "@/components/LevelBadge";
import { Notice } from "@/components/Notice";
import { QuestionProgress } from "@/components/QuestionProgress";
import { RiskList, RiskRow } from "@/components/RiskRow";
import { Sheet } from "@/components/Sheet";
import { SiteShell } from "@/components/SiteShell";
import { StatusBox } from "@/components/StatusBox";
import { WorkSteps } from "@/components/WorkSteps";
import styles from "./gallery.module.css";

export const metadata: Metadata = { title: "Components" };

function Example({ name, children }: { name: string; children: ReactNode }) {
  const id = `example-${name.toLowerCase().replaceAll(/\W+/g, "-")}`;
  return (
    <section aria-labelledby={id} className={styles.example}>
      <h2 id={id}>{name}</h2>
      {children}
    </section>
  );
}

const here = "/dev/components";

const questions = [
  { section: "Section A", answered: true },
  { section: "Section A", answered: true },
  { section: "Section A", answered: true },
  { section: "Section B", answered: false },
  { section: "Section B", answered: false },
  { section: "Section C", answered: false },
];

/** Development only. Every component in its states, with made-up data. */
export default function ComponentsPage() {
  return (
    <SiteShell signedIn current="risks">
      <div className="wrap">
        <h1>Components</h1>
        <p className="lead">For design review. Everything here is made up, and this page isn’t part of the product.</p>

        <Example name="Button">
          <div className="actions">
            <Button>Primary</Button>
            <Button variant="quiet">Quiet</Button>
            <Button variant="link">Link</Button>
            <Button disabled>Disabled</Button>
            <ButtonLink href={here}>Goes somewhere</ButtonLink>
          </div>
          <Button wide>Wide</Button>
        </Example>

        <Example name="Field and Select">
          <Sheet padded className={styles.form}>
            <Field label="Sample field" />
            <Field label="With a hint" hint="An example hint." defaultValue="Sample text" />
            <Field label="With an error" hint="An example hint." error="Enter a number, like 12." short inputMode="numeric" defaultValue="twelve" />
            <Select label="Sample choice">
              <option>Choice one</option>
              <option>Choice two</option>
            </Select>
            <Select label="Choice with an error" error="Pick one to go on." defaultValue="">
              <option value="">Choose</option>
              <option>Choice one</option>
            </Select>
          </Sheet>
        </Example>

        <Example name="AnswerOption, pick one">
          <AnswerGroup question="Sample question with one answer?" hint="An example hint.">
            <AnswerOption type="radio" name="one" value="First answer" defaultChecked />
            <AnswerOption type="radio" name="one" value="Second answer" description="With a line of detail." />
            <AnswerOption type="radio" name="one" value="Third answer, long enough to wrap onto a second line on a narrow phone screen" />
            <AnswerOption type="radio" name="one" value="Not sure" notSure />
          </AnswerGroup>
        </Example>

        <Example name="AnswerOption, pick several">
          <AnswerGroup question="Sample question with several answers?" error="Pick an answer to go on. “Not sure” is fine.">
            <AnswerOption type="checkbox" name="several" value="First answer" />
            <AnswerOption type="checkbox" name="several" value="Second answer" />
            <AnswerOption type="checkbox" name="several" value="Not sure" notSure defaultChecked />
          </AnswerGroup>
        </Example>

        <Example name="QuestionProgress">
          <QuestionProgress questions={questions} current={4} />
        </Example>

        <Example name="Sheet">
          <Sheet padded>
            <p>Padded</p>
          </Sheet>
          <Sheet padded accent>
            <p>Padded, with the green line</p>
          </Sheet>
        </Example>

        <Example name="Notice">
          <Notice title="Sample next step" actions={<Button>Carry on</Button>}>
            <p>What it is and why it helps.</p>
          </Notice>
          <Notice
            kind="error"
            title="Sample problem"
            actions={
              <>
                <Button>Try again</Button>
                <Button variant="quiet">Something else</Button>
              </>
            }
          >
            <p>What happened, and what is safe.</p>
          </Notice>
        </Example>

        <Example name="StatusBox">
          <StatusBox kind="info">Sample information.</StatusBox>
          <StatusBox kind="ok">
            <strong>It worked.</strong> Sample detail.
          </StatusBox>
          <StatusBox kind="error">
            <strong>It didn’t work.</strong> Sample detail.
          </StatusBox>
        </Example>

        <Example name="WorkSteps">
          <WorkSteps
            steps={[
              { label: "Sample step one", state: "done" },
              { label: "Sample step two", state: "now" },
              { label: "Sample step three", state: "next" },
            ]}
          />
        </Example>

        <Example name="LevelBadge">
          <div className="actions">
            <LevelBadge level="low" />
            <LevelBadge level="medium" />
            <LevelBadge level="high" />
            <LevelBadge level="high" large />
          </div>
        </Example>

        <Example name="RiskRow">
          <Sheet accent>
            <RiskList>
              <RiskRow
                rank={1}
                name="Sample risk A"
                level="high"
                why="A sentence saying why it matters here."
                likely="medium"
                harm="high"
                answers={[
                  { text: "A made-up answer.", questionNumber: 1, href: here },
                  { text: "Another made-up answer.", questionNumber: 2, href: here },
                ]}
                notSure={{ text: "You weren’t sure about this sample, so we made a careful guess.", questionNumber: 3, href: here }}
              />
              <RiskRow
                rank={2}
                name="Sample risk B, with a name long enough to wrap on a phone"
                level="low"
                why="A sentence saying why it matters here."
                likely="low"
                harm="medium"
                answers={[{ text: "A made-up answer.", questionNumber: 4, href: here }]}
              />
            </RiskList>
          </Sheet>
        </Example>

        <Example name="Disclosure">
          <Disclosure summary="Closed" context="sample">
            <p>Hidden until opened.</p>
          </Disclosure>
          <Disclosure summary="Open" context="sample" defaultOpen>
            <p>Shown from the start.</p>
          </Disclosure>
        </Example>

        <Example name="AnswerList">
          <Sheet>
            <AnswerList
              sections={[
                {
                  title: "Section A",
                  rows: [
                    { number: 1, question: "Sample question one?", answer: ["Sample answer"], href: here },
                    { number: 2, question: "Sample question two?", answer: ["First pick", "Second pick"], href: here },
                  ],
                },
                {
                  title: "Section B",
                  rows: [
                    { number: 3, question: "Sample question three?", answer: "not-sure", href: here },
                    { number: 4, question: "Sample question four?", answer: null, href: here },
                  ],
                },
              ]}
            />
          </Sheet>
        </Example>

        <Example name="KeyValueList">
          <KeyValueList
            items={[
              { label: "Sample name", value: "Example Company" },
              { label: "Long value", value: "https://a-long-address-without-spaces.example/that/has/to/wrap/on/a/phone" },
            ]}
          />
        </Example>

        <Example name="Header, signed out">
          <Header signedIn={false} />
        </Example>
      </div>
    </SiteShell>
  );
}
