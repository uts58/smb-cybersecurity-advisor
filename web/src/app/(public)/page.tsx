import type { Metadata } from "next";
import { ButtonLink } from "@/components/Button";
import { cx } from "@/components/cx";
import { LevelBadge, type Level } from "@/components/LevelBadge";
import { Sheet } from "@/components/Sheet";
import { paths } from "@/navigation";
import styles from "./welcome.module.css";

const heading = "Find your biggest cyber risks, and what to fix first";

export const metadata: Metadata = { title: heading };

/* The top of the made-up Fernhollow example in content/examples.json, labelled as a sample. Real risks come from the API. */
const sample: readonly { name: string; level: Level }[] = [
  { name: "You pay a fake invoice", level: "high" },
  { name: "Your files get locked and work stops", level: "high" },
  { name: "Someone gets into a work email account", level: "high" },
];

export default function WelcomePage() {
  return (
    <>
      <div className={cx("wrap", styles.hero)}>
        <div>
          <h1 className={styles.heading}>{heading}</h1>
          <p className={cx("lead", styles.intro)}>
            Answer 15 plain questions about your business. You get a ranked list of risks, a plan in the right order, and a report you
            can share.
          </p>
          <div className={cx("actions", styles.actions)}>
            <ButtonLink href={paths.signIn} prefetch={false}>
              Start the check-up
            </ButtonLink>
            <ButtonLink href={paths.signIn} prefetch={false} variant="quiet">
              Sign in
            </ButtonLink>
          </div>
          <p className={cx("muted", styles.intro)}>
            Takes about 10 minutes. You don’t need to be technical, and “not sure” is a fine answer.
          </p>
        </div>
        <Sheet padded accent aria-labelledby="sample-heading">
          <h2 id="sample-heading">What you’ll get</h2>
          <p className={cx("muted", styles.sampleNote)}>Sample results for a 12-person plumbing company</p>
          <ol className={styles.sample}>
            {sample.map(({ name, level }) => (
              <li key={name}>
                <span>{name}</span> <LevelBadge level={level} />
              </li>
            ))}
          </ol>
        </Sheet>
      </div>
      <div className={cx("wrap", styles.about)}>
        <h2>How it works</h2>
        <ol className={styles.steps}>
          <li>
            <h3>Answer 15 questions</h3>
            <p>They’re about everyday things: email, payments, phones, backups. Stop any time and pick up later.</p>
          </li>
          <li>
            <h3>See what matters most</h3>
            <p>Each risk is marked high, medium or low, with the answers that put it there.</p>
          </li>
          <li>
            <h3>Work through your plan</h3>
            <p>The steps that help most for the least effort come first. Many of them are free.</p>
          </li>
        </ol>
        <h2>What this is not</h2>
        <p>
          It’s guidance, not a guarantee. It doesn’t scan your computers, and it doesn’t certify that you meet a law or standard. The
          advice is based on free guidance from NIST, the U.S. government’s standards agency.
        </p>
      </div>
    </>
  );
}
