import styles from "./WorkSteps.module.css";

export type WorkState = "done" | "now" | "next";

const stateText: Record<WorkState, string> = { done: "Done", now: "Working on it", next: "Next" };

/** What we're doing while someone waits. Show it only after one second. */
export function WorkSteps({ steps }: { steps: readonly { label: string; state: WorkState }[] }) {
  return (
    <ol className={styles.steps}>
      {steps.map(({ label, state }) => (
        <li key={label} className={styles[state]}>
          <span className={styles.dot} aria-hidden="true" />
          {label} <span className={styles.state}>{stateText[state]}</span>
        </li>
      ))}
    </ol>
  );
}
