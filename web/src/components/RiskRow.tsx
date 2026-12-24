import Link from "next/link";
import type { ReactNode } from "react";
import { Disclosure } from "./Disclosure";
import { KeyValueList } from "./KeyValueList";
import { LevelBadge, type Level } from "./LevelBadge";
import styles from "./RiskRow.module.css";

interface AnswerReference {
  text: string;
  questionNumber: number;
  href: string;
}

export interface RiskRowProps {
  rank: number;
  name: string;
  level: Level;
  why: string;
  likely: Level;
  harm: Level;
  /** The answers that led to this level. */
  answers: readonly AnswerReference[];
  /** What a "not sure" answer leaves open. */
  notSure?: AnswerReference;
}

/** Wraps RiskRow items, most serious first. */
export function RiskList({ children }: { children: ReactNode }) {
  return <ol className={styles.list}>{children}</ol>;
}

export function RiskRow({ rank, name, level, why, likely, harm, answers, notSure }: RiskRowProps) {
  return (
    <li className={styles.risk}>
      <span className={styles.rank} aria-hidden="true">
        {rank}
      </span>
      <div className={styles.what}>
        <h2>{name}</h2>
        <p>{why}</p>
      </div>
      <div className={styles.level}>
        <LevelBadge level={level} large />
      </div>
      {notSure && (
        <p className={styles.more}>
          <mark>{notSure.text}</mark> <Link href={notSure.href}>Answer question {notSure.questionNumber}</Link>
        </p>
      )}
      <div className={styles.more}>
        <Disclosure summary={`Why it’s ${level}`} context={name}>
          <h3>Answers behind this</h3>
          <ul className={styles.answers}>
            {answers.map(({ text, questionNumber, href }) => (
              <li key={questionNumber}>
                {text} <Link href={href}>Change question {questionNumber}</Link>
              </li>
            ))}
          </ul>
          <div className={styles.facts}>
            <KeyValueList
              items={[
                { label: "How likely it is", value: <LevelWord level={likely} /> },
                { label: "How much harm it would do", value: <LevelWord level={harm} /> },
              ]}
            />
          </div>
        </Disclosure>
      </div>
    </li>
  );
}

function LevelWord({ level }: { level: Level }) {
  return <b className={styles.word}>{level}</b>;
}
