import Link from "next/link";
import styles from "./AnswerList.module.css";

export interface AnswerListRow {
  number: number;
  question: string;
  /** Chosen answers, "not-sure", or null when there's no answer yet. */
  answer: readonly string[] | "not-sure" | null;
  href: string;
}

/** Every answer by section, each with a link to change it. */
export function AnswerList({ sections }: { sections: readonly { title: string; rows: readonly AnswerListRow[] }[] }) {
  return sections.map(({ title, rows }) => (
    <div key={title} className={styles.section}>
      <h2 className={styles.title}>{title}</h2>
      <dl>
        {rows.map(({ number, question, answer, href }) => (
          <div key={number} className={styles.row}>
            <dt>
              {number}. {question}
            </dt>
            <dd className={styles.answer}>
              {answer === null ? (
                <span className={styles.missing}>Not answered yet</span>
              ) : answer === "not-sure" ? (
                <mark className={styles.notSure}>Not sure</mark>
              ) : (
                answer.join("; ")
              )}
            </dd>
            <dd className={styles.change}>
              <Link href={href}>
                {answer === null ? "Answer" : "Change"} <span className="visually-hidden">question {number}</span>
              </Link>
            </dd>
          </div>
        ))}
      </dl>
    </div>
  ));
}
