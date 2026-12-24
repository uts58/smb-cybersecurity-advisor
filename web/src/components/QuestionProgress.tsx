import { cx } from "./cx";
import styles from "./QuestionProgress.module.css";

interface QuestionProgressProps {
  /** Every question in order. A new section name leaves a small gap in the bar. */
  questions: readonly { section: string; answered: boolean }[];
  /** The question on screen, counted from 1. */
  current: number;
}

export function QuestionProgress({ questions, current }: QuestionProgressProps) {
  return (
    <div>
      <p className={styles.text}>
        <strong>
          Question {current} of {questions.length}
        </strong>{" "}
        <span className="muted">{questions[current - 1]?.section}</span>
      </p>
      <div className={styles.bar} aria-hidden="true">
        {questions.map(({ section, answered }, index) => (
          <i
            key={index}
            className={cx(
              index === current - 1 ? styles.current : answered && styles.answered,
              index > 0 && questions[index - 1]?.section !== section && styles.newSection,
            )}
          />
        ))}
      </div>
    </div>
  );
}
