import { useId, type ComponentProps, type ReactNode } from "react";
import { cx } from "./cx";
import styles from "./AnswerOption.module.css";

interface AnswerGroupProps {
  question: string;
  /** On a check-up page the question is the page's main heading. */
  isPageHeading?: boolean;
  hint?: ReactNode;
  error?: string;
  /** AnswerOption rows that share one name. */
  children: ReactNode;
}

/** The fieldset that ties a question to its answers. */
export function AnswerGroup({ question, isPageHeading = false, hint, error, children }: AnswerGroupProps) {
  const id = useId();
  const hintId = `${id}-hint`;
  const errorId = `${id}-error`;
  return (
    <fieldset className={styles.group} aria-describedby={cx(hint !== undefined && hintId, !!error && errorId) || undefined}>
      <legend className={styles.legend}>{isPageHeading ? <h1 className={styles.heading}>{question}</h1> : question}</legend>
      {hint !== undefined && (
        <p id={hintId} className={cx("muted", styles.hint)}>
          {hint}
        </p>
      )}
      <p id={errorId} role="alert" className={styles.error}>
        {error}
      </p>
      {children}
    </fieldset>
  );
}

type AnswerOptionProps = {
  type: "radio" | "checkbox";
  name: string;
  value: string;
  /** Defaults to the value. */
  label?: string;
  description?: string;
  /** The "Not sure" row, set apart and yellow when chosen. */
  notSure?: boolean;
} & Omit<ComponentProps<"input">, "type" | "name" | "value">;

export function AnswerOption({
  value,
  label = value,
  notSure = false,
  description = notSure ? "That’s fine. We’ll use a careful guess and mark it." : undefined,
  className,
  ...input
}: AnswerOptionProps) {
  return (
    <label className={cx(styles.option, notSure && styles.notSure, className)}>
      <input {...input} value={value} className={styles.input} />
      <span>
        {label}
        {description && <small className={styles.description}>{description}</small>}
      </span>
    </label>
  );
}
