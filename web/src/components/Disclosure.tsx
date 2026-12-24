import type { ReactNode } from "react";
import styles from "./Disclosure.module.css";

interface DisclosureProps {
  summary: string;
  /** Read out after the summary, so that several "How to do it" links can be told apart. */
  context?: string;
  defaultOpen?: boolean;
  children: ReactNode;
}

export function Disclosure({ summary, context, defaultOpen = false, children }: DisclosureProps) {
  return (
    <details open={defaultOpen}>
      <summary className={styles.summary}>
        {summary}
        {context && <span className="visually-hidden">: {context}</span>}
      </summary>
      <div className={styles.content}>{children}</div>
    </details>
  );
}
